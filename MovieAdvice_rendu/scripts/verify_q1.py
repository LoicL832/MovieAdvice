"""Vérification indépendante de Q1 (profils d'utilisateurs selon le budget), sans RDF.

Recalcule à partir de data/clean/ les résultats que doivent renvoyer les requêtes
queries/q1_*.rq dans Corese, avec les mêmes règles :
  - terciles : les N films TMDB au budget connu sont triés par budget ;
      seuil1 = budget du film de rang ceil(N/3), seuil2 = budget du film de rang ceil(2N/3)
      petit : budget <= seuil1 ; moyen : seuil1 < budget <= seuil2 ; gros : budget > seuil2
    (les égalités de budget restent dans la même catégorie, donc les tiers ne sont pas exacts) ;
  - une note = une Review MovieLens reliée par owl:sameAs à un film TMDB au budget connu ;
  - part globale d'une catégorie = part des notes (au budget connu) dans cette catégorie ;
  - utilisateur retenu : >= MIN_FILMS notes sur des films au budget connu ;
  - profil "gros budgets" si part_gros - part_globale_gros >= ECART points,
    sinon "petits budgets" si part_petit - part_globale_petit >= ECART, sinon "mixte" ;
  - note moyenne d'un profil = moyenne de toutes les notes (au budget connu) de ses utilisateurs.

Usage : python3 scripts/verify_q1.py
"""
import json
from math import ceil
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
CLEAN = ROOT / "data" / "clean"

ratings = pd.read_csv(CLEAN / "ml_ratings.csv")
links = pd.read_csv(CLEAN / "links.csv")
tmdb = json.loads((CLEAN / "tmdb_movies.json").read_text())
budget = {m["id"]: m["budget"] for m in tmdb if m["budget"] is not None}

# --- Q1.1 : films et notes au budget connu -------------------------------- #
r = ratings.merge(links[["movieId", "tmdbId"]], on="movieId", how="left")
r["budget"] = r.tmdbId.map(budget)
known = r.dropna(subset=["budget"]).copy()
print("### Budget connu  [q1_1]")
print(f"films TMDB : {len(tmdb)} ; avec budget : {len(budget)} "
      f"({100 * (1 - len(budget) / len(tmdb)):.1f} % exclus)")
print(f"notes : {len(r)} ; sur un film au budget connu : {len(known)} "
      f"({100 * (1 - len(known) / len(r)):.1f} % exclues)")

# --- Q1.2 : seuils des terciles ------------------------------------------- #
b = sorted(budget.values())
n = len(b)
s1, s2 = b[ceil(n / 3) - 1], b[ceil(2 * n / 3) - 1]
cat = lambda x: "petit" if x <= s1 else ("moyen" if x <= s2 else "gros")
films_cat = pd.Series([cat(x) for x in b]).value_counts()
print("\n### Seuils des terciles  [q1_2]")
print(f"N = {n} ; rangs {ceil(n / 3)} et {ceil(2 * n / 3)} (OFFSET {ceil(n / 3) - 1} et {ceil(2 * n / 3) - 1})")
print(f"seuil1 = {s1:,} $ ; seuil2 = {s2:,} $")
print("films par catégorie :", {c: int(films_cat[c]) for c in ("petit", "moyen", "gros")})

# --- Q1.3 : parts globales -------------------------------------------------- #
known["cat"] = known.budget.map(cat)
glob = known.cat.value_counts(normalize=True) * 100
print("\n### Part globale de chaque catégorie dans les notes  [q1_3]")
for c in ("petit", "moyen", "gros"):
    print(f"{c:6}: {glob[c]:.2f} % ({(known.cat == c).sum()} notes)")


# --- Q1.4 : profils ---------------------------------------------------------- #
def profiles(min_films, ecart):
    per_user = known.groupby("userId").agg(n=("cat", "size"),
                                           petit=("cat", lambda s: (s == "petit").mean() * 100),
                                           gros=("cat", lambda s: (s == "gros").mean() * 100))
    per_user = per_user[per_user.n >= min_films]

    def prof(u):
        if u.gros - glob["gros"] >= ecart:
            return "gros budgets"
        if u.petit - glob["petit"] >= ecart:
            return "petits budgets"
        return "mixte"

    per_user["profil"] = per_user.apply(prof, axis=1)
    both = ((per_user.gros - glob["gros"] >= ecart) & (per_user.petit - glob["petit"] >= ecart)).sum()
    k = known.merge(per_user[["profil"]], left_on="userId", right_index=True)
    out = k.groupby("profil").agg(utilisateurs=("userId", "nunique"), notes=("rating", "size"),
                                  note_moyenne=("rating", "mean"))
    return len(per_user), out, both


print("\n### Profils (seuil 20 films, écart 25 points)  [q1_4]")
kept, out, both = profiles(20, 25)
print(f"utilisateurs retenus : {kept} / {ratings.userId.nunique()} ; dans les 2 profils à la fois : {both}")
print(out.round(4).to_string())

print("\n### Analyse de sensibilité  [q1_4 en changeant ?minFilms et ?ecart]")
for mf, ec in [(50, 25), (20, 15), (20, 35)]:
    kept, out, _ = profiles(mf, ec)
    detail = ", ".join(f"{row.Index} {row.utilisateurs} (moy. {row.note_moyenne:.4f})" for row in out.itertuples())
    print(f"seuil {mf}, écart {ec} : {kept} retenus -> {detail}")
