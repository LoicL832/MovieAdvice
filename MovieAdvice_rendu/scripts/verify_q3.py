"""Vérification indépendante de Q3 (films qui divisent), sans RDF ni SPARQL.

Recalcule à partir de data/clean/ les résultats que doivent renvoyer les
requêtes queries/q3_*.rq dans Corese, avec les mêmes règles :
  - les notes sont regroupées par film TMDB (via links.csv), comme owl:sameAs ;
  - film retenu : >= 30 notes et moyenne entre 3 et 4 (bornes incluses) ;
  - dispersion : variance de population AVG(r²) - AVG(r)², calcul exact (fractions) ;
  - groupes : 50 plus grandes variances / 50 plus petites (égalités départagées par IRI).

Usage : python3 scripts/verify_q3.py
"""
import json
from collections import Counter
from fractions import Fraction
from math import sqrt
from pathlib import Path
from statistics import median

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
CLEAN = ROOT / "data" / "clean"
IRI = "http://example.org/movieadvice/tmdb/movie/{}"
MIN_RATINGS, LOW, HIGH, GROUP = 30, 3, 4, 50

ratings = pd.read_csv(CLEAN / "ml_ratings.csv")
links = pd.read_csv(CLEAN / "links.csv")
tmdb = {m["id"]: m for m in json.loads((CLEAN / "tmdb_movies.json").read_text())}

r = ratings.merge(links[["movieId", "tmdbId"]], on="movieId")
stats = []
for tid, g in r.groupby("tmdbId"):
    vals = [Fraction(str(x)) for x in g.rating]
    n = len(vals)
    mean = sum(vals) / n
    var = sum(v * v for v in vals) / n - mean * mean
    stats.append({"tmdbId": tid, "iri": IRI.format(tid), "n": n, "mean": mean, "var": var})
stats = pd.DataFrame(stats)

kept = stats[(stats.n >= MIN_RATINGS) & (stats["mean"] >= LOW) & (stats["mean"] <= HIGH)]
divisive = kept.assign(k=-kept["var"]).sort_values(["k", "iri"]).head(GROUP)
consensual = kept.sort_values(["var", "iri"]).head(GROUP)
groups = {"clivant": divisive, "consensuel": consensual, "tous": kept}


def show(df, label):
    print(f"\n### {label}")
    print(f"{'titre':45} {'n':>4} {'moyenne':>8} {'variance':>9} {'écart-type':>10}")
    for row in df.head(10).itertuples():
        print(f"{tmdb[row.tmdbId]['title'][:45]:45} {row.n:4d} {float(row.mean):8.3f} "
              f"{float(row.var):9.4f} {sqrt(row.var):10.4f}")


print(f"Films avec >= {MIN_RATINGS} notes : {(stats.n >= MIN_RATINGS).sum()}")
print(f"Films retenus (>= {MIN_RATINGS} notes, moyenne dans [{LOW}, {HIGH}]) : {len(kept)}  [q3_1]")
show(divisive, "10 films les plus clivants  [q3_2]")
show(consensual, "10 films les plus consensuels  [q3_3]")

print("\n### Comparaison des groupes  [q3_4 : moyennes, % non-en] [q3_7 : durée méd] [q3_8 : année méd]")
print(f"{'groupe':11} {'films':>5} {'durée moy':>9} {'durée méd':>9} {'% non-en':>8} {'année moy':>9} {'année méd':>9}")
for name, df in groups.items():
    ms = [tmdb[t] for t in df.tmdbId]
    rt = [m["runtime"] for m in ms if m["runtime"]]
    yr = [m["year"] for m in ms if m["year"]]
    non_en = sum(1 for m in ms if m["original_language"] not in (None, "en"))
    print(f"{name:11} {len(ms):5d} {sum(rt)/len(rt):9.2f} {median(rt):9.1f} "
          f"{100*non_en/len(ms):7.1f}% {sum(yr)/len(yr):9.2f} {median(yr):9.1f}")

print("\n### Part de chaque genre (% des films du groupe)  [q3_5]")
counts = {name: Counter(g["name"] for t in df.tmdbId for g in tmdb[t]["genres"]) for name, df in groups.items()}
genres = sorted(set().union(*counts.values()), key=lambda g: -counts["tous"][g])
print(f"{'genre':16} {'clivant':>8} {'consensuel':>10} {'tous':>7}")
for g in genres:
    print(f"{g:16} " + " ".join(f"{100*counts[n][g]/len(groups[n]):{w}.1f}"
                                 for n, w in [("clivant", 8), ("consensuel", 10), ("tous", 7)]))

print("\n### Réalisateurs présents au moins 2 fois dans un groupe  [q3_6]")
for name in ("clivant", "consensuel"):
    c = Counter(d["name"] for t in groups[name].tmdbId for d in tmdb[t]["directors"])
    print(f"{name:11}: " + (", ".join(f"{d} ({k})" for d, k in c.most_common() if k >= 2) or "aucun"))
