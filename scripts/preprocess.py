"""Prétraitement de MovieLens (ml-latest-small) et du dump TMDB API.

Entrées (jamais modifiées) :
  ml-latest-small/{movies,ratings,links}.csv
  TMDb/tmdb_api_movies.json            (produit par scripts/fetch_tmdb.py)

Sorties dans data/clean/ :
  ml_movies.csv        movieId, title, alt_title, year
  ml_movie_genres.csv  movieId, genre_id, genre       (genres harmonisés)
  ml_ratings.csv       userId, movieId, rating, datetime (ISO 8601 UTC)
  links.csv            movieId, imdbId (tt0000000), tmdbId
  tmdb_movies.json     films TMDB allégés et nettoyés
  genre_mapping.csv    source, source_genre, genre_id, genre, action (tous les genres des 2 sources)
  REPORT.md            chiffres de chaque étape

Usage : python3 scripts/preprocess.py
"""
import json
import re
import unicodedata
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
ML = ROOT / "ml-latest-small"
TMDB_RAW = ROOT / "TMDb" / "tmdb_api_movies.json"
OUT = ROOT / "data" / "clean"

# Seuils (choix arbitraires, à faire varier)
MIN_BUDGET = 1000          # budget/revenue < 1000 $ -> valeur manquante
MAX_RUNTIME = 300          # durée > 300 min -> valeur manquante (séries, compilations)
MAX_CAST_ORDER = 10        # on garde les acteurs avec order < 10
MAX_YEAR_GAP = 1           # écart d'année toléré entre MovieLens et TMDB

# Harmonisation des genres vers un vocabulaire commun (noms TMDB).
# None = pas un genre (format ou support), retiré.
GENRE_MAP = {
    "movielens": {
        "Sci-Fi": "Science Fiction",
        "Children": "Family",
        "Musical": "Music",
        "IMAX": None,
        "(no genres listed)": None,
    },
    "tmdb": {
        "TV Movie": None,
    },
}

# Articles déplacés en fin de titre par MovieLens ("Usual Suspects, The")
ARTICLES = r"The|A|An|Le|La|Les|L'|Un|Une|Der|Die|Das|El|Los|Las|Il|Lo|Gli"
ARTICLE_RE = re.compile(rf"^(.*), ({ARTICLES})$")
YEAR_RE = re.compile(r"\s*\((\d{4})(?:[-–]\d{0,4})?\)\s*$")
TRAILING_PAREN_RE = re.compile(r"^(.*\S)\s*\(([^()]+)\)$")

report = []


def log(section, line=None):
    if line is None:
        report.append(f"\n## {section}\n")
    else:
        report.append(f"- {line}")


def clean_text(s):
    """Normalisation Unicode NFC + espaces superflus."""
    if s is None or (isinstance(s, float) and pd.isna(s)):
        return None
    s = re.sub(r"\s+", " ", unicodedata.normalize("NFC", str(s))).strip()
    return s or None


def fix_article(title):
    """'Usual Suspects, The' -> 'The Usual Suspects'."""
    if not title:
        return title
    m = ARTICLE_RE.match(title)
    if not m:
        return title
    art, rest = m.group(2), m.group(1)
    return f"{art}{rest}" if art.endswith("'") else f"{art} {rest}"


def parse_ml_title(raw):
    """'City of Lost Children, The (Cité des enfants perdus, La) (1995)'
    -> ('The City of Lost Children', 'La Cité des enfants perdus', 1995)"""
    raw = clean_text(raw)
    year = None
    m = YEAR_RE.search(raw)
    if m:
        year = int(m.group(1))
        raw = raw[: m.start()]
    alt = None
    m = TRAILING_PAREN_RE.match(raw)
    if m:
        raw, alt = m.group(1), re.sub(r"^a\.k\.a\.\s*", "", m.group(2))
    return fix_article(raw.strip()), fix_article(alt), year


SEEN_GENRES = set()  # (source, genre brut) rencontrés, pour genre_mapping.csv


def map_genre(source, g):
    SEEN_GENRES.add((source, g))
    return GENRE_MAP[source].get(g, g)


def genre_slug(g):
    """'Science Fiction' -> 'science-fiction' (sert à construire l'IRI du genre)."""
    return re.sub(r"[^a-z0-9]+", "-", g.lower()).strip("-") if g else None


# --------------------------------------------------------------------------- #
def preprocess_movielens():
    log("MovieLens — movies.csv")
    movies = pd.read_csv(ML / "movies.csv")
    parsed = movies.title.map(parse_ml_title)
    out = pd.DataFrame({
        "movieId": movies.movieId,
        "title": parsed.str[0],
        "alt_title": parsed.str[1],
        "year": parsed.str[2].astype("Int64"),
    })
    log("", f"{len(out)} films")
    log("", f"année extraite du titre : {out.year.notna().sum()} (sans année : {out.year.isna().sum()})")
    log("", f"article remis en tête : {movies.title.str.contains(rf', (?:{ARTICLES})(?: \(|$)').sum()} titres")
    log("", f"titre alternatif extrait : {out.alt_title.notna().sum()}")

    genres = (movies.assign(genre=movies.genres.str.split("|"))
              .explode("genre")[["movieId", "genre"]])
    genres["genre"] = genres.genre.map(lambda g: map_genre("movielens", g))
    dropped = genres.genre.isna().sum()
    genres = genres.dropna().drop_duplicates()
    genres.insert(1, "genre_id", genres.genre.map(genre_slug))
    log("", f"{len(genres)} couples (film, genre) ; {dropped} retirés (IMAX, no genres listed)")

    log("MovieLens — ratings.csv")
    ratings = pd.read_csv(ML / "ratings.csv")
    ratings["datetime"] = pd.to_datetime(ratings.timestamp, unit="s", utc=True).dt.strftime("%Y-%m-%dT%H:%M:%SZ")
    ratings = ratings.drop(columns="timestamp")
    bad = ~ratings.rating.between(0.5, 5)
    dup = ratings.duplicated(["userId", "movieId"])
    orphan = ~ratings.movieId.isin(movies.movieId)
    ratings = ratings[~(bad | dup | orphan)]
    log("", f"{len(ratings)} notes, {ratings.userId.nunique()} utilisateurs")
    log("", f"notes hors [0.5, 5] : {bad.sum()}, doublons : {dup.sum()}, film inconnu : {orphan.sum()}")
    log("", "timestamp Unix converti en xsd:dateTime (UTC)")
    return out, genres, ratings


def preprocess_tmdb():
    log("TMDB — tmdb_api_movies.json")
    raw = json.loads(TMDB_RAW.read_text())
    log("", f"{len(raw)} films bruts")
    c = dict(budget=0, budget_low=0, revenue=0, revenue_low=0, runtime0=0, runtime_long=[],
             date=0, lang=0, vote=0, genres_drop=0, no_director=0, no_cast=0, cast=0, crew=0)
    seen, movies = set(), []
    for m in raw:
        if m["id"] in seen:
            continue
        seen.add(m["id"])
        mid = m["id"]

        def money(v, key):
            if not v:
                c[key] += 1
                return None
            if v < MIN_BUDGET:
                c[key + "_low"] += 1
                return None
            return v

        runtime = m.get("runtime") or None
        if runtime is None:
            c["runtime0"] += 1
        elif runtime > MAX_RUNTIME:
            c["runtime_long"].append(f"{m['title']} ({runtime} min)")
            runtime = None

        date = m.get("release_date") or None
        if date is None:
            c["date"] += 1
        lang = m.get("original_language")
        if lang in (None, "", "xx"):           # 'xx' = pas de langue (films muets…)
            c["lang"] += 1
            lang = None

        genres = []
        for g in m["genres"]:
            h = map_genre("tmdb", g["name"])
            if h is None:
                c["genres_drop"] += 1
            elif all(x["name"] != h for x in genres):
                genres.append({"id": genre_slug(h), "name": h})

        cast = [{"movie_id": mid, "id": p["id"], "name": clean_text(p["name"]), "order": p["order"]}
                for p in m["credits"]["cast"] if p["order"] < MAX_CAST_ORDER]
        directors, seen_dir = [], set()
        for p in m["credits"]["crew"]:
            if p["job"] == "Director" and p["id"] not in seen_dir:
                seen_dir.add(p["id"])
                directors.append({"movie_id": mid, "id": p["id"], "name": clean_text(p["name"])})
        c["no_cast"] += not cast
        c["no_director"] += not directors
        c["cast"] += len(cast)
        c["crew"] += len(directors)

        vote_avg = m.get("vote_average") if m.get("vote_count") else None
        c["vote"] += vote_avg is None
        coll = m.get("belongs_to_collection")

        movies.append({
            "id": mid,
            "imdb_id": m.get("imdb_id") or None,
            "title": clean_text(m["title"]),
            "original_title": clean_text(m["original_title"]),
            "original_language": lang,
            "release_date": date,
            "year": int(date[:4]) if date else None,
            "runtime": runtime,
            "budget": money(m.get("budget"), "budget"),
            "revenue": money(m.get("revenue"), "revenue"),
            "vote_average": vote_avg,
            "vote_count": m.get("vote_count"),
            "genres": genres,
            "collection": {"id": coll["id"], "name": clean_text(coll["name"])} if coll else None,
            "production_countries": [p["iso_3166_1"] for p in m.get("production_countries", [])],
            "cast": cast,
            "directors": directors,
        })

    log("", f"{len(movies)} films après dédoublonnage ({len(raw) - len(movies)} doublons)")
    log("", f"budget manquant (0) : {c['budget']} ; budget < {MIN_BUDGET} $ mis à vide : {c['budget_low']}")
    log("", f"revenue manquant (0) : {c['revenue']} ; revenue < {MIN_BUDGET} $ mis à vide : {c['revenue_low']}")
    log("", f"durée manquante : {c['runtime0']} ; durée > {MAX_RUNTIME} min mise à vide : "
            f"{len(c['runtime_long'])} — {', '.join(c['runtime_long'])}")
    log("", f"date de sortie manquante : {c['date']}")
    log("", f"langue originale manquante ou 'xx' : {c['lang']}")
    log("", f"vote_average mis à vide (0 vote) : {c['vote']}")
    log("", f"genres retirés (TV Movie) : {c['genres_drop']}")
    log("", f"films dans une collection (saga) : {sum(m['collection'] is not None for m in movies)}")
    log("", f"acteurs gardés (order < {MAX_CAST_ORDER}) : {c['cast']} ; films sans acteur : {c['no_cast']}")
    log("", f"réalisateurs : {c['crew']} ; films sans réalisateur : {c['no_director']}")
    return movies


def preprocess_links(ml_movies, tmdb_movies):
    log("Jointure — links.csv")
    links = pd.read_csv(ML / "links.csv")
    n0 = len(links)
    links = links.dropna(subset=["tmdbId"])
    log("", f"{n0} liens ; sans tmdbId : {n0 - len(links)}")
    links["tmdbId"] = links.tmdbId.astype(int)
    links["imdbId"] = links.imdbId.map(lambda i: f"tt{int(i):07d}")

    tmdb = pd.DataFrame([{"tmdbId": m["id"], "imdb_tmdb": m["imdb_id"], "year_tmdb": m["year"],
                          "title_tmdb": m["title"]} for m in tmdb_movies])
    j = links.merge(tmdb, on="tmdbId", how="left").merge(ml_movies[["movieId", "title", "year"]], on="movieId")
    absent = j.imdb_tmdb.isna() & j.title_tmdb.isna()
    log("", f"tmdbId absent de l'API (404) : {absent.sum()}")

    imdb_diff = j.imdb_tmdb.notna() & (j.imdb_tmdb != j.imdbId)
    gap = (j.year - j.year_tmdb).abs()
    wrong = imdb_diff & (gap > MAX_YEAR_GAP)
    log("", f"imdbId différent entre MovieLens et TMDB : {imdb_diff.sum()} "
            f"(la plupart sont des identifiants IMDb fusionnés : même titre, même année)")
    log("", f"liens rejetés (imdbId différent ET écart d'année > {MAX_YEAR_GAP}) : {wrong.sum()} — "
            + ", ".join(f"{r.title} ({r.year}) ≠ {r.title_tmdb} ({r.year_tmdb:.0f})"
                        for r in j[wrong].itertuples()))
    log("", f"écart d'année > {MAX_YEAR_GAP} avec imdbId identique (gardés, dates de festival vs sortie) : "
            f"{((gap > MAX_YEAR_GAP) & ~imdb_diff & ~absent).sum()}")

    keep = j[~absent & ~wrong]
    dup = keep[keep.tmdbId.duplicated(keep=False)]
    if len(dup):
        log("", "plusieurs movieId vers le même film TMDB (doublon côté MovieLens, gardés) : "
                + ", ".join(f"{r.movieId} « {r.title} »" for r in dup.itertuples()) + f" → tmdbId {dup.tmdbId.iloc[0]}")
    log("", f"{len(keep)} liens valides ; films MovieLens reliés : {keep.movieId.nunique()} / {len(ml_movies)}")
    return keep[["movieId", "imdbId", "tmdbId"]]


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    report.append("# Rapport de prétraitement\n\nGénéré par `scripts/preprocess.py`.")

    ml_movies, ml_genres, ratings = preprocess_movielens()
    tmdb_movies = preprocess_tmdb()
    links = preprocess_links(ml_movies, tmdb_movies)

    linked = ratings.movieId.isin(links.movieId)
    log("Couverture")
    log("", f"notes sur un film relié à TMDB : {linked.sum()} / {len(ratings)} ({linked.mean():.1%})")

    mapping = []
    for s, g in sorted(SEEN_GENRES):
        h = map_genre(s, g)
        action = "retiré" if h is None else ("renommé" if h != g else "identique")
        mapping.append({"source": s, "source_genre": g, "genre_id": genre_slug(h) or "",
                        "genre": h or "", "action": action})

    ml_movies.to_csv(OUT / "ml_movies.csv", index=False)
    ml_genres.to_csv(OUT / "ml_movie_genres.csv", index=False)
    ratings.to_csv(OUT / "ml_ratings.csv", index=False)
    links.to_csv(OUT / "links.csv", index=False)
    pd.DataFrame(mapping).to_csv(OUT / "genre_mapping.csv", index=False)
    (OUT / "tmdb_movies.json").write_text(json.dumps(tmdb_movies, ensure_ascii=False, indent=1))
    (OUT / "REPORT.md").write_text("\n".join(report) + "\n")
    print("\n".join(report))


if __name__ == "__main__":
    main()
