"""Analyse de sensibilité de Q1 (profils d'utilisateurs selon le budget), sans RDF.

Mêmes règles que scripts/verify_q1.py et queries/q1_4_profils.rq ; on fait varier
un paramètre à la fois, l'autre restant à sa valeur de référence :
  - nombre minimal de films au budget connu par utilisateur : 10 / 20 (réf.) / 50
  - écart à la part globale (points) : 15 / 25 (réf.) / 35
Les seuils des terciles (7 500 000 $ et 26 000 000 $) ne dépendent pas de ces paramètres.

Usage : python3 scripts/sensibilite/sensibilite_q1.py
"""
import json
from math import ceil
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
CLEAN = ROOT / "data" / "clean"
REF = {"min_films": 20, "ecart": 25}
VARIANTES = [("min_films", 10), ("min_films", 20), ("min_films", 50),
             ("ecart", 15), ("ecart", 35)]

ratings = pd.read_csv(CLEAN / "ml_ratings.csv")
links = pd.read_csv(CLEAN / "links.csv")
tmdb = json.loads((CLEAN / "tmdb_movies.json").read_text(encoding="utf-8"))
budget = {m["id"]: m["budget"] for m in tmdb if m["budget"] is not None}

b = sorted(budget.values())
n = len(b)
s1, s2 = b[ceil(n / 3) - 1], b[ceil(2 * n / 3) - 1]
cat = lambda x: "petit" if x <= s1 else ("moyen" if x <= s2 else "gros")

r = ratings.merge(links[["movieId", "tmdbId"]], on="movieId", how="left")
r["budget"] = r.tmdbId.map(budget)
known = r.dropna(subset=["budget"]).copy()
known["cat"] = known.budget.map(cat)
glob = known.cat.value_counts(normalize=True) * 100

per_user_all = known.groupby("userId").agg(n=("cat", "size"),
                                           petit=("cat", lambda s: (s == "petit").mean() * 100),
                                           gros=("cat", lambda s: (s == "gros").mean() * 100))


def profils(min_films, ecart):
    pu = per_user_all[per_user_all.n >= min_films].copy()
    pu["profil"] = "mixte"
    pu.loc[pu.petit - glob["petit"] >= ecart, "profil"] = "petits budgets"
    pu.loc[pu.gros - glob["gros"] >= ecart, "profil"] = "gros budgets"   # prioritaire, comme q1_4
    k = known.merge(pu[["profil"]], left_on="userId", right_index=True)
    out = k.groupby("profil").agg(u=("userId", "nunique"), moy=("rating", "mean"))
    return len(pu), out


print(f"seuils : {s1:,} $ et {s2:,} $ ; parts globales : petit {glob['petit']:.2f} %, gros {glob['gros']:.2f} %")
print(f"{'variante':22} {'retenus':>7} {'gros':>5} {'moy':>6} {'mixte':>6} {'moy':>6} {'petits':>6} {'moy':>6}")
for param, val in VARIANTES:
    p = dict(REF, **{param: val})
    kept, out = profils(p["min_films"], p["ecart"])
    g = lambda prof, col: out.loc[prof, col] if prof in out.index else 0
    tag = " (réf.)" if p == REF else ""
    print(f"{param}={val}{tag:15}"[:22].ljust(22)
          + f" {kept:7d} {int(g('gros budgets', 'u')):5d} {g('gros budgets', 'moy'):6.3f}"
          f" {int(g('mixte', 'u')):6d} {g('mixte', 'moy'):6.3f}"
          f" {int(g('petits budgets', 'u')):6d} {g('petits budgets', 'moy'):6.3f}")
