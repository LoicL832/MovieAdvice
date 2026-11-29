"""Vérification indépendante de Q2 (fidélité aux acteurs), sans RDF ni SPARQL.

Recalcule à partir de data/clean/ les résultats que doivent renvoyer les requêtes
queries/q2_*.rq dans Corese, avec les mêmes règles :
  - moyenne et part de films aimés d'un utilisateur : sur TOUTES ses notes ;
  - film aimé : note - moyenne de l'utilisateur >= +0,5 (calcul exact, fractions) ;
  - acteur principal d'un film TMDB : mv:castOrder < 3 ;
  - paire ordonnée (A, B) : deux notes du même utilisateur sur deux films TMDB
    différents ayant au moins un acteur principal commun (comptée une seule fois
    même s'ils en partagent plusieurs) ;
  - exclusion : même collection, ou au moins un réalisateur commun ;
  - taux observé : parmi les paires (après exclusion) où A est aimé, part où B est aimé ;
  - taux attendu : moyenne, sur ces mêmes paires, de la part de films aimés de l'utilisateur ;
  - par acteur : paires où cet acteur est principal dans A et B ; acteur retenu s'il
    apparaît dans au moins 30 paires où A est aimé, venant d'au moins 5 utilisateurs.

Usage : python3 scripts/verify_q2.py
"""
import json
from collections import Counter, defaultdict
from fractions import Fraction
from itertools import permutations
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
CLEAN = ROOT / "data" / "clean"
LIKE, MAX_ORDER, MIN_PAIRS, MIN_USERS = Fraction(1, 2), 3, 30, 5

ratings = pd.read_csv(CLEAN / "ml_ratings.csv")
links = pd.read_csv(CLEAN / "links.csv")
tmdb = {m["id"]: m for m in json.loads((CLEAN / "tmdb_movies.json").read_text())}

main_actors = {t: {c["id"] for c in m["cast"] if c["order"] < MAX_ORDER} for t, m in tmdb.items()}
collection = {t: (m["collection"] or {}).get("id") for t, m in tmdb.items()}
directors = {t: {d["id"] for d in m["directors"]} for t, m in tmdb.items()}
actor_name = {c["id"]: c["name"] for m in tmdb.values() for c in m["cast"]}

# --- note centrée, film aimé, part de films aimés (sur toutes les notes) ---- #
ratings["r"] = ratings.rating.map(lambda x: Fraction(str(x)))
mean = ratings.groupby("userId").r.apply(lambda s: sum(s, Fraction(0)) / len(s))
ratings["liked"] = ratings.r - ratings.userId.map(mean) >= LIKE
p_like = ratings.groupby("userId").liked.mean()

rev = ratings.merge(links[["movieId", "tmdbId"]], on="movieId")   # notes reliées à TMDB

# --- paires --------------------------------------------------------------- #
pairs_before = 0
join_rows = 0                     # lignes intermédiaires (utilisateur, acteur, A, B) côté SPARQL
pairs = []                        # (user, tA, tB, likedA, likedB, actors communs) après exclusion
for user, g in rev.groupby("userId"):
    items = list(zip(g.index, g.tmdbId, g.liked))
    by_actor = defaultdict(list)
    for it in items:
        for a in main_actors.get(it[1], ()):
            by_actor[a].append(it)
    shared = defaultdict(set)
    for a, its in by_actor.items():
        join_rows += len(its) * (len(its) - 1)
        for (ia, ta, la), (ib, tb, lb) in permutations(its, 2):
            if ta != tb:
                shared[(ia, ib)].add(a)
    pairs_before += len(shared)
    lk = dict(zip(g.index, g.liked))
    tm = dict(zip(g.index, g.tmdbId))
    for (ia, ib), acts in shared.items():
        ta, tb = tm[ia], tm[ib]
        if (collection[ta] is not None and collection[ta] == collection[tb]) or (directors[ta] & directors[tb]):
            continue
        pairs.append((user, ta, tb, lk[ia], lk[ib], acts))

df = pd.DataFrame(pairs, columns=["user", "A", "B", "likedA", "likedB", "actors"])
df["p"] = df.user.map(p_like)
liked = df[df.likedA]

print("### Paires  [q2_1]")
print(f"avant exclusions : {pairs_before} ; après exclusions : {len(df)} "
      f"({pairs_before - len(df)} retirées, {100 * (pairs_before - len(df)) / pairs_before:.1f} %)")
print(f"lignes intermédiaires de la jointure (charge SPARQL) : {join_rows}")

print("\n### Taux global  [q2_2]")
obs, exp = liked.likedB.mean(), liked.p.mean()
print(f"paires où A est aimé : {len(liked)}")
print(f"taux observé : {100 * obs:.2f} % ; taux attendu : {100 * float(exp):.2f} % ; "
      f"écart : {100 * (obs - float(exp)):+.2f} points")

print("\n### Taux moyen par utilisateur (chaque utilisateur pèse pareil)  [q2_5]")
pu = liked.groupby("user").agg(obs=("likedB", "mean"), exp=("p", lambda s: float(s.iloc[0])))
print(f"utilisateurs avec au moins une paire où A est aimé : {len(pu)}")
print(f"taux observé moyen : {100 * pu.obs.mean():.2f} % ; taux attendu moyen : {100 * pu.exp.mean():.2f} % ; "
      f"écart : {100 * (pu.obs.mean() - pu.exp.mean()):+.2f} points")
conc = df.user.value_counts()
print(f"\n### Concentration (toutes paires après exclusion, total {len(df)})  [q2_6]")
for k in (5, 10):
    print(f"{k} premiers utilisateurs : {conc.head(k).sum()} paires = {100 * conc.head(k).sum() / len(df):.1f} %")

print(f"\n### Par acteur (>= {MIN_PAIRS} paires où A est aimé, >= {MIN_USERS} utilisateurs)  [q2_3, q2_4]")
rows = liked.explode("actors")
per_actor = rows.groupby("actors").agg(paires=("likedB", "size"), users=("user", "nunique"), obs=("likedB", "mean"),
                                       exp=("p", lambda s: float(sum(s) / len(s))))
print(f"acteurs avec >= {MIN_PAIRS} paires : {(per_actor.paires >= MIN_PAIRS).sum()}")
per_actor = per_actor[(per_actor.paires >= MIN_PAIRS) & (per_actor.users >= MIN_USERS)]
per_actor["ecart"] = per_actor.obs - per_actor.exp
per_actor["nom"] = per_actor.index.map(actor_name)
print(f"acteurs retenus : {len(per_actor)}")
fmt = lambda d: "\n".join(f"  {r.nom:28} paires {r.paires:4d}  utilisateurs {r.users:3d}  observé {100 * r.obs:6.2f} %  "
                          f"attendu {100 * r.exp:6.2f} %  écart {100 * r.ecart:+7.2f}" for r in d.itertuples())
print("10 plus grands écarts  [q2_3]\n" + fmt(per_actor.sort_values(["ecart", "nom"], ascending=[False, True]).head(10)))
print("10 plus petits écarts  [q2_4]\n" + fmt(per_actor.sort_values(["ecart", "nom"]).head(10)))
