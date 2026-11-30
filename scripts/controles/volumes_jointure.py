"""Contrôle : volumes des sources et de la jointure MovieLens -> TMDB.

Usage : python3 scripts/controles/volumes_jointure.py
"""
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
ML = ROOT / "ml-latest-small"

movies = pd.read_csv(ML / "movies.csv")
ratings = pd.read_csv(ML / "ratings.csv")
links = pd.read_csv(ML / "links.csv")
missing = pd.read_csv(ROOT / "TMDb" / "tmdb_api_missing.csv")
valid = pd.read_csv(ROOT / "data" / "clean" / "links.csv")

print(f"films MovieLens : {len(movies)} ; notes : {len(ratings)} ; utilisateurs : {ratings.userId.nunique()}")
print(f"lignes de links.csv : {len(links)} ; sans tmdbId : {links.tmdbId.isna().sum()} ; "
      f"tmdbId distincts demandés à l'API : {links.tmdbId.dropna().nunique()}")
print(f"tmdbId introuvables sur l'API : {len(missing)} (motifs : {missing.reason.value_counts().to_dict()})")
lost = len(movies) - valid.movieId.nunique()
print(f"liens valides après prétraitement : {len(valid)} ; films MovieLens non reliés : {lost} "
      f"({100 * lost / len(movies):.2f} %)")
nl = (~ratings.movieId.isin(valid.movieId)).sum()
print(f"notes sur un film non relié : {nl} / {len(ratings)} ({100 * nl / len(ratings):.2f} %)")
