"""Analyse de sensibilité de Q2 (fidélité aux acteurs), sans RDF.

Mêmes règles que scripts/verify_q2.py et queries/q2_2_taux_global.rq ; on fait varier
un paramètre à la fois, l'autre restant à sa valeur de référence :
  - seuil "aimé" sur la note centrée : +0,25 / +0,5 (réf.) / +1
  - acteur principal : order < 2 / < 3 (réf.) / < 5
Exclusions (même collection, réalisateur commun) inchangées.
Pour chaque variante : paires après exclusions, paires où A est aimé, taux observé,
taux attendu et écart (sur l'ensemble des paires), écart moyen par utilisateur.

Usage : python3 scripts/sensibilite/sensibilite_q2.py
"""
import json
from collections import defaultdict
from fractions import Fraction
from itertools import permutations
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
CLEAN = ROOT / "data" / "clean"
REF = {"like": Fraction(1, 2), "max_order": 3}
VARIANTES = [("like", Fraction(1, 4)), ("like", Fraction(1, 2)), ("like", Fraction(1)),
             ("max_order", 2), ("max_order", 5)]

ratings = pd.read_csv(CLEAN / "ml_ratings.csv")
links = pd.read_csv(CLEAN / "links.csv")
tmdb = {m["id"]: m for m in json.loads((CLEAN / "tmdb_movies.json").read_text(encoding="utf-8"))}
collection = {t: (m["collection"] or {}).get("id") for t, m in tmdb.items()}
directors = {t: {d["id"] for d in m["directors"]} for t, m in tmdb.items()}

ratings["r"] = ratings.rating.map(lambda x: Fraction(str(x)))
mean = ratings.groupby("userId").r.apply(lambda s: sum(s, Fraction(0)) / len(s))
ratings["centree"] = ratings.r - ratings.userId.map(mean)
rev = ratings.merge(links[["movieId", "tmdbId"]], on="movieId")   # notes reliées à TMDB


def paires(max_order):
    """Paires (utilisateur, index note A, index note B) après exclusions."""
    main = {t: {c["id"] for c in m["cast"] if c["order"] < max_order} for t, m in tmdb.items()}
    out = []
    for user, g in rev.groupby("userId"):
        by_actor = defaultdict(list)
        for i, t in zip(g.index, g.tmdbId):
            for a in main.get(t, ()):
                by_actor[a].append((i, t))
        seen = set()
        for its in by_actor.values():
            for (ia, ta), (ib, tb) in permutations(its, 2):
                if ta != tb:
                    seen.add((ia, ib, ta, tb))
        for ia, ib, ta, tb in seen:
            if (collection[ta] is not None and collection[ta] == collection[tb]) or (directors[ta] & directors[tb]):
                continue
            out.append((user, ia, ib))
    return pd.DataFrame(out, columns=["user", "ia", "ib"])


cache = {}
print(f"{'variante':18} {'paires':>8} {'A aimé':>7} {'observé':>8} {'attendu':>8} {'écart':>7} {'écart/utilis.':>13}")
for param, val in VARIANTES:
    p = dict(REF, **{param: val})
    if p["max_order"] not in cache:
        cache[p["max_order"]] = paires(p["max_order"])
    df = cache[p["max_order"]]
    liked_all = rev.centree >= p["like"]
    p_like = (ratings.centree >= p["like"]).groupby(ratings.userId).mean()   # sur toutes les notes
    d = df.assign(la=df.ia.map(liked_all), lb=df.ib.map(liked_all), p=df.user.map(p_like))
    d = d[d.la]
    obs, exp = d.lb.mean(), d.p.mean()
    pu = d.groupby("user").agg(o=("lb", "mean"), e=("p", "first"))
    label = f"{param}={float(val):g}" + (" (réf.)" if p == REF else "")
    print(f"{label:18} {len(df):8d} {len(d):7d} {100 * obs:7.2f}% {100 * exp:7.2f}% {100 * (obs - exp):+7.2f}"
          f" {100 * (pu.o.mean() - pu.e.mean()):+13.2f}")
