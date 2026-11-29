"""Prototype NL -> SPARQL : traduit une question en français en requête SPARQL avec Claude,
l'exécute dans Corese et, au niveau N4, renvoie les erreurs au LLM pour correction.

Niveaux d'aide (chaque niveau inclut le précédent) :
  N0  la question seule
  N1  + description du graphe            (llm/prompts/schema.md)
  N2  + exemples question -> SPARQL      (llm/prompts/exemples.md)
  N3  + contraintes du moteur Corese     (llm/prompts/contraintes_corese.md)
  N4  N3 + boucle de correction : erreur, résultat vide ou dépassement de temps
      renvoyés au LLM (MAX_ATTEMPTS tentatives au total)

Le LLM est Claude, appelé via Claude Code en mode non interactif (`claude -p`, abonnement,
sans API payante), ISOLÉ : aucun outil, aucun MCP, aucun réglage utilisateur, lancé depuis
un dossier vide, avec un prompt système propre. Il ne voit que le prompt construit ici.

Chaque essai est tracé dans llm/runs/<modele>/<niveau>/<question>_<forme>/tentative_<k>/ :
prompt.txt, reponse.txt, requete.rq, resultat.csv, corese_erreurs.txt, meta.json.

Usage : python3 llm/nl2sparql.py --question Q3 --forme precise --niveau N3 [--modele opus]
"""
import argparse
import json
import re
import subprocess
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LLM = ROOT / "llm"
PROMPTS = LLM / "prompts"
RUNS = LLM / "runs"
RDF = [str(ROOT / "rdf" / f) for f in ("genres.ttl", "movielens.ttl", "tmdb.ttl", "vocab.ttl")]
CORESE = ["java", "-Xmx6g", "-jar", str(ROOT / "tools" / "corese-command.jar"), "query", "-i", *RDF]
CLAUDE = sorted(Path.home().glob(".vscode/extensions/anthropic.claude-code-*/resources/native-binary/claude"))[-1]

MODELES = {"opus": "claude-opus-5-5", "haiku": "claude-haiku-5-5"}
EFFORT = "high"
NIVEAUX = ["N0", "N1", "N2", "N3", "N4"]
MAX_ATTEMPTS = 3                      # N4 : 1 génération + 2 corrections
CORESE_TIMEOUT = 300 + 60             # 5 min de requête + ~25 s de chargement du graphe
CLAUDE_TIMEOUT = 900

SYSTEM_PROMPT = (
    "Tu traduis des questions posées en langage naturel en requêtes SPARQL 1.1 exécutables "
    "sur un graphe RDF de films. Réponds avec exactement une requête SPARQL complète "
    "(préfixes compris) dans un unique bloc de code ```sparql ... ```, puis, après le bloc, "
    "explique en trois phrases au plus les hypothèses que tu as faites (seuils, "
    "interprétation de la question). La requête doit répondre à la question en une seule exécution."
)


def build_prompt(question, niveau):
    """Assemble le prompt utilisateur selon le niveau d'aide."""
    parts = []
    if niveau in ("N1", "N2", "N3", "N4"):
        parts.append((PROMPTS / "schema.md").read_text())
    if niveau in ("N2", "N3", "N4"):
        parts.append((PROMPTS / "exemples.md").read_text())
    if niveau in ("N3", "N4"):
        parts.append((PROMPTS / "contraintes_corese.md").read_text())
    parts.append(f"# Question\n\n{question}")
    return "\n\n---\n\n".join(parts)


def correction_prompt(base_prompt, previous_query, diagnostic):
    """Prompt de la tentative suivante (N4) : prompt initial + requête fautive + diagnostic."""
    return (f"{base_prompt}\n\n---\n\n# Tentative précédente\n\n"
            f"Ta requête précédente était :\n\n```sparql\n{previous_query}\n```\n\n"
            f"Résultat de son exécution dans Corese : {diagnostic}\n\n"
            "Corrige la requête pour qu'elle s'exécute et réponde à la question. "
            "Réponds dans le même format (un bloc ```sparql``` puis tes hypothèses).")


def call_claude(prompt, modele):
    """Appelle Claude Code en mode non interactif, isolé, depuis un dossier vide."""
    with tempfile.TemporaryDirectory(prefix="nl2sparql_") as empty_dir:
        cmd = [str(CLAUDE), "-p", "--model", MODELES[modele], "--effort", EFFORT,
               "--system-prompt", SYSTEM_PROMPT, "--tools", "", "--strict-mcp-config",
               "--setting-sources", "", "--disable-slash-commands", "--no-session-persistence",
               "--output-format", "json"]
        start = time.time()
        proc = subprocess.run(cmd, input=prompt, capture_output=True, text=True,
                              cwd=empty_dir, timeout=CLAUDE_TIMEOUT)
        elapsed = time.time() - start
    try:
        data = json.loads(proc.stdout)
    except json.JSONDecodeError:
        return {"texte": "", "erreur": (proc.stdout + proc.stderr)[:2000], "duree_s": elapsed}
    return {"texte": data.get("result") or "", "erreur": data.get("result") if data.get("is_error") else None,
            "duree_s": elapsed, "usage": data.get("usage"), "modeles": list((data.get("modelUsage") or {}))}


def extract_sparql(texte):
    """Extrait la requête : premier bloc ```sparql, sinon premier bloc ```, sinon rien."""
    for pattern in (r"```sparql\s*\n(.*?)```", r"```[a-zA-Z]*\s*\n(.*?)```"):
        m = re.search(pattern, texte, re.S | re.I)
        if m:
            return m.group(1).strip()
    return None


def run_corese(query, out_dir):
    """Exécute la requête. Statut : ok, vide, erreur_syntaxe, erreur, fonction_inconnue, temps_depasse."""
    rq = out_dir / "requete.rq"
    rq.write_text(query + "\n")
    start = time.time()
    try:
        proc = subprocess.run([*CORESE, "-q", str(rq), "-r", "csv"], capture_output=True,
                              text=True, timeout=CORESE_TIMEOUT)
    except subprocess.TimeoutExpired:
        return {"statut": "temps_depasse", "duree_s": time.time() - start, "lignes": 0,
                "diagnostic": "la requête a dépassé la limite de 5 minutes sans se terminer "
                              "(elle est probablement trop coûteuse : jointure mal ordonnée ou trop large)."}
    elapsed = time.time() - start
    (out_dir / "resultat.csv").write_text(proc.stdout)
    errors = [l for l in proc.stderr.splitlines() if "ERROR" in l or l.startswith("Error")]
    (out_dir / "corese_erreurs.txt").write_text(proc.stderr)
    rows = max(0, len([l for l in proc.stdout.splitlines() if l.strip()]) - 1)
    if proc.returncode != 0:
        kind = "erreur_syntaxe" if "ParseException" in proc.stderr else "erreur"
        msg = proc.stderr.strip()[:1500]
        return {"statut": kind, "duree_s": elapsed, "lignes": 0, "diagnostic": f"erreur : {msg}"}
    if any("Undefined expression" in l for l in errors):
        bad = " / ".join(sorted({l.split(" - ")[-1] for l in errors if " - " in l}))[:500]
        return {"statut": "fonction_inconnue", "duree_s": elapsed, "lignes": rows,
                "diagnostic": f"Corese ne connaît pas une fonction utilisée : {bad}"}
    if rows == 0:
        return {"statut": "vide", "duree_s": elapsed, "lignes": 0,
                "diagnostic": "la requête s'exécute mais ne renvoie aucun résultat "
                              "(propriété, IRI, sens d'un lien ou filtre probablement incorrect)."}
    if is_degenerate(proc.stdout):
        return {"statut": "vide", "duree_s": elapsed, "lignes": rows,
                "diagnostic": "la requête s'exécute mais ne renvoie que des 0 ou des valeurs vides "
                              "(les agrégats portent sur zéro donnée : propriété, IRI, sens d'un lien "
                              "ou filtre probablement incorrect)."}
    return {"statut": "ok", "duree_s": elapsed, "lignes": rows, "diagnostic": None}


def is_degenerate(csv_text):
    """Vrai si toutes les cellules de données sont vides ou valent 0 (agrégats sur zéro donnée)."""
    import csv
    import io
    data = list(csv.reader(io.StringIO(csv_text.strip())))[1:]
    cells = [c.strip() for row in data for c in row]

    def zero_or_empty(c):
        if c == "":
            return True
        try:
            return float(c) == 0
        except ValueError:
            return False
    return bool(cells) and all(zero_or_empty(c) for c in cells)


def run_one(qid, forme, niveau, modele="opus", tag=""):
    """Un essai complet ; renvoie la liste des tentatives (une seule sauf en N4)."""
    q = next(x for x in json.loads((LLM / "questions.json").read_text())["questions"] if x["id"] == qid)
    base = build_prompt(q[forme], niveau)
    run_dir = RUNS / modele / niveau / f"{qid}_{forme}{tag}"
    attempts, prompt = [], base
    for k in range(1, (MAX_ATTEMPTS if niveau == "N4" else 1) + 1):
        out = run_dir / f"tentative_{k}"
        out.mkdir(parents=True, exist_ok=True)
        (out / "prompt.txt").write_text(prompt)
        llm = call_claude(prompt, modele)
        (out / "reponse.txt").write_text(llm["texte"] or (llm["erreur"] or ""))
        query = extract_sparql(llm["texte"])
        if query is None:
            res = {"statut": "pas_de_requete", "duree_s": 0, "lignes": 0,
                   "diagnostic": "ta réponse ne contenait pas de bloc ```sparql```."}
        else:
            res = run_corese(query, out)
        meta = {"question": qid, "forme": forme, "niveau": niveau, "modele": MODELES[modele],
                "effort": EFFORT, "tentative": k, "date": time.strftime("%Y-%m-%d %H:%M:%S"),
                "llm_duree_s": round(llm["duree_s"], 1), "llm_erreur": llm["erreur"],
                "usage": llm.get("usage"), **{f"corese_{key}": v for key, v in res.items()},
                "dossier": str(out.relative_to(ROOT))}
        (out / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1))
        attempts.append(meta)
        print(f"[{modele} {niveau} {qid} {forme} t{k}] {res['statut']} "
              f"({res['lignes']} lignes, LLM {llm['duree_s']:.0f} s, Corese {res['duree_s']:.0f} s)", flush=True)
        if res["statut"] == "ok" or niveau != "N4":
            break
        prompt = correction_prompt(base, query or llm["texte"], res["diagnostic"])
    return attempts


def main():
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--question", required=True, choices=["Q1", "Q2", "Q3"])
    p.add_argument("--forme", required=True, choices=["vague", "precise"])
    p.add_argument("--niveau", required=True, choices=NIVEAUX)
    p.add_argument("--modele", default="opus", choices=list(MODELES))
    a = p.parse_args()
    run_one(a.question, a.forme, a.niveau, a.modele)


if __name__ == "__main__":
    main()
