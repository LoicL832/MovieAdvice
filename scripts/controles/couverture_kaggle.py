"""Contrôle : couverture du CSV TMDB de Kaggle (abandonné) comparée à celle de l'API TMDB.

Le CSV Kaggle tmdb_movies_data.csv a été retiré du dépôt (commit 3053307). Ce script le
relit depuis l'archive d'origine et mesure, avec la jointure links.csv (movieId -> tmdbId) :
  - le nombre de films MovieLens dont le tmdbId est présent dans le CSV ;
  - la part des notes MovieLens qui portent sur ces films ;
  - les titres contenant des séquences typiques d'un double encodage UTF-8 (mojibake, ex. "Ã³").
Même mesure pour le dump de l'API (data/clean/links.csv, liens valides après prétraitement).

Usage : python3 scripts/controles/couverture_kaggle.py "../archive (4).zip"
"""
import sys
import zipfile
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
archive = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT.parent / "archive (4).zip"

with zipfile.ZipFile(archive) as z:
    with z.open("tmdb_movies_data.csv") as f:
        kaggle = pd.read_csv(f, encoding="utf-8")

links = pd.read_csv(ROOT / "ml-latest-small" / "links.csv").dropna(subset=["tmdbId"])
links["tmdbId"] = links.tmdbId.astype(int)
ratings = pd.read_csv(ROOT / "ml-latest-small" / "ratings.csv")
n_films, n_notes = 9742, len(ratings)

ids = set(kaggle.id.astype(int))
films_k = links[links.tmdbId.isin(ids)].movieId
notes_k = ratings.movieId.isin(films_k).sum()
print(f"CSV Kaggle : {len(kaggle)} lignes")
print(f"films MovieLens couverts : {films_k.nunique()} / {n_films}")
print(f"notes couvertes : {notes_k} / {n_notes} ({100 * notes_k / n_notes:.1f} %)")

moji = kaggle[kaggle.original_title.astype(str).str.contains("Ã|Â", regex=True)]
print(f"titres avec mojibake (Ã ou Â) : {len(moji)} ; exemples : {', '.join(moji.original_title.head(3))}")

api = pd.read_csv(ROOT / "data" / "clean" / "links.csv")
notes_a = ratings.movieId.isin(api.movieId).sum()
print(f"API TMDB : films couverts {api.movieId.nunique()} / {n_films} ; "
      f"notes couvertes {notes_a} / {n_notes} ({100 * notes_a / n_notes:.1f} %)")
