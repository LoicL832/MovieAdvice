"""Contrôle des cas particuliers cités dans les limites de Q2, sans RDF.

1. Classement par acteur avec le seul seuil de 30 paires où A est aimé (sans le minimum
   de 5 utilisateurs) : premier acteur, nombre de paires et d'utilisateurs.
2. Rattachement à une collection TMDB des films cités (Star Wars, Alien, Rocky/Creed,
   Dragon Ball) parmi les films reliés à MovieLens.
Mêmes règles que scripts/verify_q2.py.

Usage : python3 scripts/controles/q2_cas_particuliers.py
"""
import json
import re
from collections import defaultdict
from fractions import Fraction
from itertools import permutations
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
CLEAN = ROOT / "data" / "clean"

ratings = pd.read_csv(CLEAN / "ml_ratings.csv")
links = pd.read_csv(CLEAN / "links.csv")
tmdb = {m["id"]: m for m in json.loads((CLEAN / "tmdb_movies.json").read_text(encoding="utf-8"))}
main = {t: {c["id"] for c in m["cast"] if c["order"] < 3} for t, m in tmdb.items()}
coll = {t: (m["collection"] or {}).get("id") for t, m in tmdb.items()}
dirs = {t: {d["id"] for d in m["directors"]} for t, m in tmdb.items()}
name = {c["id"]: c["name"] for m in tmdb.values() for c in m["cast"]}

ratings["r"] = ratings.rating.map(lambda x: Fraction(str(x)))
mean = ratings.groupby("userId").r.apply(lambda s: sum(s, Fraction(0)) / len(s))
ratings["liked"] = ratings.r - ratings.userId.map(mean) >= Fraction(1, 2)
rev = ratings.merge(links[["movieId", "tmdbId"]], on="movieId")

rows = []
for user, g in rev.groupby("userId"):
    by_actor = defaultdict(list)
    for i, t, lk in zip(g.index, g.tmdbId, g.liked):
        for a in main.get(t, ()):
            by_actor[a].append((t, lk))
    for a, its in by_actor.items():
        for (ta, la), (tb, lb) in permutations(its, 2):
            if ta == tb or not la:
                continue
            if (coll[ta] is not None and coll[ta] == coll[tb]) or (dirs[ta] & dirs[tb]):
                continue
            rows.append((a, user))
df = pd.DataFrame(rows, columns=["acteur", "user"])
per = df.groupby("acteur").agg(paires=("user", "size"), utilisateurs=("user", "nunique"))
per = per[per.paires >= 30]
print("### Classement sans minimum d'utilisateurs : acteurs avec >= 30 paires où A est aimé,")
print("### triés par nombre de paires venant d'un seul utilisateur (utilisateurs = 1 ou 2)")
for a, r in per[per.utilisateurs <= 2].sort_values("paires", ascending=False).head(5).iterrows():
    print(f"  {name[a]} : {r.paires} paires, {r.utilisateurs} utilisateur(s)")

print("\n### Collections TMDB des films cités (films reliés à MovieLens)")
linked = set(links.tmdbId)
pat = re.compile(r"Star Wars|Rogue One|Solo: A Star Wars|Alien|Prometheus|Rocky|Creed|Dragon Ball", re.I)
for t in sorted(linked, key=lambda t: tmdb[t]["title"]):
    m = tmdb[t]
    if pat.search(m["title"]):
        c = m["collection"]["name"] if m["collection"] else "aucune collection"
        print(f"  {m['title']} ({m['year']}) : {c}")
