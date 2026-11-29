"""Génère llm/prompts/schema.md : la description du graphe donnée au LLM (niveau N1).

schema.md = notes écrites à la main (llm/prompts/schema_notes.md : préfixes, jointure,
modélisation, exemple Turtle) + profil extrait automatiquement du graphe par la requête
llm/prompts/schema_query.rq exécutée dans Corese (classes, espaces d'IRI, propriétés,
nombre d'occurrences, type des valeurs, exemple).

Usage : python3 llm/extraire_schema.py
"""
import csv
import io
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PROMPTS = ROOT / "llm" / "prompts"
RDF = [ROOT / "rdf" / f for f in ("genres.ttl", "movielens.ttl", "tmdb.ttl", "vocab.ttl")]
COMMAND = ["java", "-Xmx6g", "-jar", str(ROOT / "tools" / "corese-command.jar"), "query",
           "-i", *map(str, RDF), "-q", str(PROMPTS / "schema_query.rq"), "-r", "csv"]

PREFIXES = {  # du plus long au plus court, pour raccourcir les IRI affichées
    "http://example.org/movieadvice/vocab#": "mv:",
    "http://example.org/movieadvice/": "",
    "http://schema.org/": "schema:",
    "http://dbpedia.org/ontology/": "dbo:",
    "http://www.w3.org/2002/07/owl#": "owl:",
    "http://www.w3.org/2001/XMLSchema#": "xsd:",
}


def short(value):
    for iri, prefix in PREFIXES.items():
        if value.startswith(iri):
            return prefix + value[len(iri):]
    return value


def main():
    out = subprocess.run(COMMAND, capture_output=True, text=True, check=True).stdout
    rows = list(csv.DictReader(io.StringIO(out.strip())))

    lines = ["## Profil du graphe (extrait automatiquement)", "",
             "Pour chaque type de ressource : propriétés utilisées, nombre d'occurrences, "
             "type des valeurs et un exemple réel. Les IRI de ressources commencent toutes par "
             "`http://example.org/movieadvice/` (omis ci-dessous).", ""]
    current = None
    for r in rows:
        key = (r["espace"], r["classe"])
        if key != current:
            current = key
            espace = short(r["espace"]) + "{id}"
            lines += ["", f"### {short(r['classe'])} — IRI `{espace}`", "",
                      "| propriété | nb | type de la valeur | exemple |", "|---|---|---|---|"]
        exemple = short(r["exemple"])
        if len(exemple) > 60:
            exemple = exemple[:57] + "..."
        lines.append(f"| {short(r['propriete'])} | {r['nb']} | {short(r['type'])} | `{exemple}` |")

    notes = (PROMPTS / "schema_notes.md").read_text()
    (PROMPTS / "schema.md").write_text(notes.rstrip() + "\n\n" + "\n".join(lines) + "\n")
    print(f"schema.md écrit : {len(rows)} lignes de profil")


if __name__ == "__main__":
    main()
