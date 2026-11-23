# Rapport de prétraitement

Généré par `scripts/preprocess.py`.

## MovieLens — movies.csv

- 9742 films
- année extraite du titre : 9730 (sans année : 12)
- article remis en tête : 1850 titres
- titre alternatif extrait : 1071
- 21892 couples (film, genre) ; 192 retirés (IMAX, no genres listed)

## MovieLens — ratings.csv

- 100836 notes, 610 utilisateurs
- notes hors [0.5, 5] : 0, doublons : 0, film inconnu : 0
- timestamp Unix converti en xsd:dateTime (UTC)

## TMDB — tmdb_api_movies.json

- 9620 films bruts
- 9620 films après dédoublonnage (0 doublons)
- budget manquant (0) : 3182 ; budget < 1000 $ mis à vide : 12
- revenue manquant (0) : 2613 ; revenue < 1000 $ mis à vide : 19
- durée manquante : 0 ; durée > 300 min mise à vide : 6 — 1900 (317 min), The Best of Youth (367 min), Guest from the Future (334 min), Tie Xi Qu: West of the Tracks (551 min), The Godfather Trilogy: 1901-1980 (583 min), O.J.: Made in America (467 min)
- date de sortie manquante : 0
- langue originale manquante ou 'xx' : 3
- vote_average mis à vide (0 vote) : 1
- genres retirés (TV Movie) : 164
- films dans une collection (saga) : 2111
- acteurs gardés (order < 10) : 93015 ; films sans acteur : 29
- réalisateurs : 10496 ; films sans réalisateur : 4

## Jointure — links.csv

- 9742 liens ; sans tmdbId : 8
- tmdbId absent de l'API (404) : 113
- imdbId différent entre MovieLens et TMDB : 25 (la plupart sont des identifiants IMDb fusionnés : même titre, même année)
- liens rejetés (imdbId différent ET écart d'année > 1) : 2 — Romance (1999) ≠ Romance (2012), Camille Claudel (1988) ≠ Camille Claudel 1915 (2013)
- écart d'année > 1 avec imdbId identique (gardés, dates de festival vs sortie) : 34
- plusieurs movieId vers le même film TMDB (doublon côté MovieLens, gardés) : 6003 « Confessions of a Dangerous Mind », 144606 « Confessions of a Dangerous Mind » → tmdbId 4912
- 9619 liens valides ; films MovieLens reliés : 9619 / 9742

## Couverture

- notes sur un film relié à TMDB : 100512 / 100836 (99.7%)
