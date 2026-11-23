"""Télécharge depuis l'API TMDB les détails + crédits de chaque film de MovieLens.

Entrée  : ml-latest-small/links.csv (colonne tmdbId)
Sortie  : TMDb/api_cache/{tmdbId}.json   (cache brut, permet de reprendre)
          TMDb/tmdb_api_movies.json      (tableau JSON de tous les films trouvés)
          TMDb/tmdb_api_missing.csv      (tmdbId introuvables sur l'API)

Usage : python3 scripts/fetch_tmdb.py
Le token est lu dans .env (APIReadToken=...).
"""
import csv
import json
import sys
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LINKS = ROOT / "ml-latest-small" / "links.csv"
CACHE = ROOT / "TMDb" / "api_cache"
OUT = ROOT / "TMDb" / "tmdb_api_movies.json"
MISSING = ROOT / "TMDb" / "tmdb_api_missing.csv"
URL = "https://api.themoviedb.org/3/movie/{id}?append_to_response=credits&language=en-US"
WORKERS = 16


def read_token():
    for line in (ROOT / ".env").read_text().splitlines():
        if line.startswith("APIReadToken="):
            return line.split("=", 1)[1].strip().strip('"')
    sys.exit("APIReadToken absent de .env")


TOKEN = read_token()


def fetch(tmdb_id):
    """Retourne 'ok', 'cached' ou 'missing:<code>'."""
    path = CACHE / f"{tmdb_id}.json"
    if path.exists():
        return tmdb_id, "cached"
    req = urllib.request.Request(
        URL.format(id=tmdb_id),
        headers={"Authorization": f"Bearer {TOKEN}", "Accept": "application/json",
                 "User-Agent": "movieadvice-student-project"},
    )
    for attempt in range(6):
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                path.write_bytes(resp.read())
            return tmdb_id, "ok"
        except urllib.error.HTTPError as e:
            if e.code == 429 or e.code >= 500:
                time.sleep(2 ** attempt)
                continue
            return tmdb_id, f"missing:{e.code}"
        except (urllib.error.URLError, TimeoutError):
            time.sleep(2 ** attempt)
    return tmdb_id, "missing:network"


def main():
    CACHE.mkdir(parents=True, exist_ok=True)
    with LINKS.open() as f:
        ids = sorted({int(float(r["tmdbId"])) for r in csv.DictReader(f) if r["tmdbId"]})
    print(f"{len(ids)} tmdbId distincts à récupérer")

    missing = []
    with ThreadPoolExecutor(WORKERS) as pool:
        for i, (tmdb_id, status) in enumerate(pool.map(fetch, ids), 1):
            if status.startswith("missing"):
                missing.append((tmdb_id, status.split(":", 1)[1]))
            if i % 500 == 0:
                print(f"  {i}/{len(ids)}")

    movies = [json.loads((CACHE / f"{i}.json").read_text()) for i in ids
              if (CACHE / f"{i}.json").exists()]
    OUT.write_text(json.dumps(movies, ensure_ascii=False))
    with MISSING.open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["tmdbId", "reason"])
        w.writerows(missing)
    print(f"{len(movies)} films écrits dans {OUT.relative_to(ROOT)}, {len(missing)} manquants")


if __name__ == "__main__":
    main()
