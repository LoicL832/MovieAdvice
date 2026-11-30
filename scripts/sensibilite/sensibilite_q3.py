"""Analyse de sensibilité de Q3 (films qui divisent), sans RDF.

Mêmes règles que scripts/verify_q3.py et queries/q3_*.rq ; on fait varier un paramètre
à la fois, l'autre restant à sa valeur de référence :
  - nombre minimal de notes par film : 20 / 30 (réf.) / 50
  - taille des groupes clivant / consensuel : 30 / 50 (réf.) / 100
La moyenne reste entre 3 et 4 (bornes incluses).
Pour chaque variante : films retenus, film le plus clivant, parts (%) des genres qui
distinguent les groupes à la référence (Comedy, Romance, Science Fiction, Horror,
Thriller, Action), durée et année médianes, part de films non anglophones.

Usage : python3 scripts/sensibilite/sensibilite_q3.py
"""
import json
from fractions import Fraction
from pathlib import Path
from statistics import median

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
CLEAN = ROOT / "data" / "clean"
IRI = "http://example.org/movieadvice/tmdb/movie/{}"
REF = {"min_notes": 30, "groupe": 50}
VARIANTES = [("min_notes", 20), ("min_notes", 30), ("min_notes", 50), ("groupe", 30), ("groupe", 100)]
GENRES = ["Comedy", "Romance", "Science Fiction", "Horror", "Thriller", "Action"]

ratings = pd.read_csv(CLEAN / "ml_ratings.csv")
links = pd.read_csv(CLEAN / "links.csv")
tmdb = {m["id"]: m for m in json.loads((CLEAN / "tmdb_movies.json").read_text(encoding="utf-8"))}

r = ratings.merge(links[["movieId", "tmdbId"]], on="movieId")
rows = []
for tid, g in r.groupby("tmdbId"):
    vals = [Fraction(str(x)) for x in g.rating]
    n = len(vals)
    m = sum(vals) / n
    rows.append({"tmdbId": tid, "iri": IRI.format(tid), "n": n, "mean": m, "var": sum(v * v for v in vals) / n - m * m})
stats = pd.DataFrame(rows)


def resume(df):
    ms = [tmdb[t] for t in df.tmdbId]
    gen = {g: 100 * sum(any(x["name"] == g for x in m["genres"]) for m in ms) / len(ms) for g in GENRES}
    return {"gen": gen, "duree": median(m["runtime"] for m in ms if m["runtime"]),
            "annee": median(m["year"] for m in ms if m["year"]),
            "nonen": 100 * sum(m["original_language"] not in (None, "en") for m in ms) / len(ms)}


head = " ".join(f"{g[:7]:>7}" for g in GENRES)
print(f"{'variante':17} {'films':>5} {'groupe':10} {head} {'durée':>6} {'année':>6} {'non-en':>6}  plus clivant")
for param, val in VARIANTES:
    p = dict(REF, **{param: val})
    kept = stats[(stats.n >= p["min_notes"]) & (stats["mean"] >= 3) & (stats["mean"] <= 4)]
    div = kept.assign(k=-kept["var"]).sort_values(["k", "iri"]).head(p["groupe"])
    con = kept.sort_values(["var", "iri"]).head(p["groupe"])
    label = f"{param}={val}" + (" (réf.)" if p == REF else "")
    for name, df in (("clivant", div), ("consensuel", con), ("tous", kept)):
        s = resume(df)
        top = tmdb[div.tmdbId.iloc[0]]["title"] if name == "clivant" else ""
        print(f"{label if name == 'clivant' else '':17} {len(kept) if name == 'clivant' else '':>5} {name:10} "
              + " ".join(f"{s['gen'][g]:7.1f}" for g in GENRES)
              + f" {s['duree']:6.1f} {s['annee']:6.1f} {s['nonen']:6.1f}  {top}")
