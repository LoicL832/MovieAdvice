"""Lance la grille d'essais du prototype NL -> SPARQL et produit llm/resultats.md.

Grille :
  1. Opus 5.5  × niveaux N0..N4 × Q1..Q3 × formulations vague/précise   (30 essais)
  2. Haiku 5.5 × N4 × Q1..Q3 × vague/précise                            (6 essais)
  3. Opus 5.5  × N4 × Q1..Q3 précises, 2 répétitions (variabilité)      (6 essais)

Vérification automatique des formulations précises (llm/questions.json) sur le résultat
de la dernière tentative : chaque valeur attendue doit apparaître dans une cellule du
résultat (tolérance ; un taux peut être en % ou en fraction) ; pour Q3, nombre de titres
attendus présents. Verdict : correct / partiel / faux, ou le statut d'échec de Corese.
Les formulations vagues ne sont pas vérifiables automatiquement (seuils libres) : on
relève le statut, le nombre de lignes et l'usage de owl:sameAs ; l'analyse est manuelle.

Les essais déjà présents dans llm/runs/ sont réutilisés (reprise après interruption).

Usage : python3 llm/evaluer.py            (lance ce qui manque, puis écrit le rapport)
        python3 llm/evaluer.py --rapport  (réécrit seulement le rapport)
"""
import argparse
import csv
import io
import json
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import IngeConn.MovieAdvice.MovieAdvice_rendu.llm.nl2sparql as P  # noqa: E402

QUESTIONS = {q["id"]: q for q in json.loads((P.LLM / "questions.json").read_text())["questions"]}
FORMES = ["precise", "vague"]
WORKERS = 2


def grille():
    g = [("opus", n, q, f, "") for n in P.NIVEAUX for q in QUESTIONS for f in FORMES]
    g += [("haiku", "N4", q, f, "") for q in QUESTIONS for f in FORMES]
    g += [("opus", "N4", q, "precise", f"_rep{r}") for r in (2, 3) for q in QUESTIONS]
    return g


def run_dir(modele, niveau, qid, forme, tag):
    return P.RUNS / modele / niveau / f"{qid}_{forme}{tag}"


def last_attempt(d):
    metas = sorted(d.glob("tentative_*/meta.json"), key=lambda p: int(p.parent.name.split("_")[1]))
    return [json.loads(m.read_text()) for m in metas]


def is_done(attempts, niveau):
    if not attempts:
        return False
    last = attempts[-1]
    return last["corese_statut"] == "ok" or niveau != "N4" or last["tentative"] >= P.MAX_ATTEMPTS


def numbers_in(csv_text):
    vals = []
    for row in csv.reader(io.StringIO(csv_text)):
        for cell in row:
            try:
                vals.append(float(cell))
            except ValueError:
                pass
    return vals


def verifier(qid, forme, meta):
    """Renvoie (verdict, détail) pour la dernière tentative."""
    if meta["corese_statut"] != "ok":
        return meta["corese_statut"], ""
    csv_text = (P.ROOT / meta["dossier"] / "resultat.csv").read_text()
    if P.is_degenerate(csv_text):  # essais antérieurs à la détection dans nl2sparql
        return "vide", "uniquement des 0 ou des valeurs vides"
    if forme == "vague":
        return "s'exécute", f"{meta['corese_lignes']} lignes"
    spec = QUESTIONS[qid]["verification"]
    if "titres" in spec:
        cells = {c.strip().lower() for row in csv.reader(io.StringIO(csv_text)) for c in row}
        found = [t for t in spec["titres"] if t.lower() in cells]
        n, need = len(found), spec["titres_minimum"]
        verdict = "correct" if n >= need else ("partiel" if n > 0 else "faux")
        return verdict, f"{n}/{len(spec['titres'])} titres"
    nums = numbers_in(csv_text)
    ok = []
    for v in spec["valeurs"]:
        cands = [(x, v["tolerance"]) for x in [v["valeur"], *v.get("alternatives", [])]]
        if v.get("pourcentage"):
            cands.append((v["valeur"] / 100, v["tolerance"] / 100))
        ok.append(any(abs(x - val) <= tol + 1e-9 for x in nums for val, tol in cands))
    n = sum(ok)
    verdict = "correct" if n == len(ok) else ("partiel" if n > 0 else "faux")
    manquantes = [v["nom"] for v, good in zip(spec["valeurs"], ok) if not good]
    return verdict, f"{n}/{len(ok)} valeurs" + (f" (manque : {', '.join(manquantes)})" if manquantes else "")


def uses_sameas(meta):
    rq = P.ROOT / meta["dossier"] / "requete.rq"
    return rq.exists() and bool(re.search(r"owl:sameAs|2002/07/owl#sameAs", rq.read_text()))


def executer(item):
    modele, niveau, qid, forme, tag = item
    if is_done(last_attempt(run_dir(*item)), niveau):
        return
    try:
        P.run_one(qid, forme, niveau, modele, tag)
    except Exception as e:  # un essai qui plante ne doit pas arrêter la grille
        print(f"[{modele} {niveau} {qid} {forme}{tag}] ÉCHEC DU SCRIPT : {e}", flush=True)


SYMBOLES = {"correct": "✅", "partiel": "🟡", "faux": "❌", "s'exécute": "▶️", "vide": "∅",
            "erreur_syntaxe": "⛔ syntaxe", "erreur": "⛔ erreur", "fonction_inconnue": "⛔ fonction",
            "temps_depasse": "⏱️", "pas_de_requete": "— pas de requête"}


def rapport():
    rows = []
    for item in grille():
        modele, niveau, qid, forme, tag = item
        attempts = last_attempt(run_dir(*item))
        if not attempts:
            continue
        last = attempts[-1]
        verdict, detail = verifier(qid, forme, last)
        rows.append({"modele": modele, "niveau": niveau, "question": qid, "forme": forme,
                     "repetition": tag.lstrip("_") or "rep1", "verdict": verdict, "detail": detail,
                     "tentatives": len(attempts), "statuts": " → ".join(a["corese_statut"] for a in attempts),
                     "sameAs": uses_sameas(last), "lignes": last["corese_lignes"],
                     "llm_s": round(sum(a["llm_duree_s"] for a in attempts)),
                     "corese_s": round(sum(a["corese_duree_s"] for a in attempts)), "dossier": last["dossier"]})
    (P.LLM / "resultats.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1))

    def cell(modele, niveau, qid, forme, rep="rep1"):
        r = next((x for x in rows if (x["modele"], x["niveau"], x["question"], x["forme"], x["repetition"])
                  == (modele, niveau, qid, forme, rep)), None)
        if r is None:
            return "…"
        s = SYMBOLES.get(r["verdict"], r["verdict"])
        if r["tentatives"] > 1:
            s += f" ({r['tentatives']} t.)"
        return s

    out = ["# Résultats du prototype NL → SPARQL", "",
           "Généré par `llm/evaluer.py`. Légende : ✅ correct · 🟡 partiel · ❌ faux (s'exécute, mauvais "
           "résultat) · ▶️ s'exécute (formulation vague, analyse manuelle) · ∅ résultat vide · ⛔ erreur "
           "(syntaxe, exécution, fonction inconnue) · ⏱️ plus de 5 min · (k t.) = k tentatives (N4).", ""]
    for forme, titre in (("precise", "Formulations précises (vérification automatique)"),
                         ("vague", "Formulations vagues (exécution ; analyse qualitative à part)")):
        out += [f"## {titre}", "", "| modèle | niveau | Q1 | Q2 | Q3 |", "|---|---|---|---|---|"]
        for modele, niveaux in (("opus", P.NIVEAUX), ("haiku", ["N4"])):
            for n in niveaux:
                out.append(f"| {modele} | {n} | " + " | ".join(cell(modele, n, q, forme) for q in QUESTIONS) + " |")
        out.append("")
    out += ["## Variabilité (Opus, N4, formulations précises, 3 exécutions)", "",
            "| question | exécution 1 | exécution 2 | exécution 3 |", "|---|---|---|---|"]
    for q in QUESTIONS:
        out.append(f"| {q} | " + " | ".join(cell("opus", "N4", q, "precise", r) for r in ("rep1", "rep2", "rep3")) + " |")
    out += ["", "## Détail des essais", "",
            "| modèle | niveau | question | forme | rép. | verdict | détail | statuts des tentatives | owl:sameAs | LLM (s) | Corese (s) | traces |",
            "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in rows:
        out.append(f"| {r['modele']} | {r['niveau']} | {r['question']} | {r['forme']} | {r['repetition']} | "
                   f"{r['verdict']} | {r['detail']} | {r['statuts']} | {'oui' if r['sameAs'] else 'non'} | "
                   f"{r['llm_s']} | {r['corese_s']} | `{r['dossier']}` |")
    (P.LLM / "resultats.md").write_text("\n".join(out) + "\n")
    print(f"rapport écrit : {len(rows)} essais")


def main():
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--rapport", action="store_true", help="réécrit seulement le rapport")
    a = p.parse_args()
    if not a.rapport:
        todo = grille()
        print(f"{len(todo)} essais dans la grille ({WORKERS} en parallèle)", flush=True)
        with ThreadPoolExecutor(WORKERS) as pool:
            list(pool.map(executer, todo))
    rapport()


if __name__ == "__main__":
    main()
