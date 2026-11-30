# Description du graphe RDF MovieAdvice

Le graphe intègre deux sources indépendantes sur les films :
- **MovieLens** (`ml-latest-small`) : 100 836 notes données par 610 utilisateurs anonymes à 9 742 films.
- **TMDB** (The Movie Database) : métadonnées de 9 620 films (date, durée, langue, budget, recettes, genres, saga, acteurs, réalisateurs).

## Préfixes

```sparql
PREFIX schema: <http://schema.org/>
PREFIX dbo:    <http://dbpedia.org/ontology/>
PREFIX owl:    <http://www.w3.org/2002/07/owl#>
PREFIX xsd:    <http://www.w3.org/2001/XMLSchema#>
PREFIX mv:     <http://example.org/movieadvice/vocab#>
```

## Lien entre les deux sources (point essentiel)

Un même film a **deux ressources distinctes**, une par source, toutes deux de type `schema:Movie` :
- film MovieLens : `<http://example.org/movieadvice/movielens/movie/{movieId}>`
- film TMDB : `<http://example.org/movieadvice/tmdb/movie/{tmdbId}>`

Elles sont reliées par `owl:sameAs`, **dans le sens MovieLens → TMDB** :
`<…/movielens/movie/1> owl:sameAs <…/tmdb/movie/862>`.

Aucun raisonnement n'est activé : `owl:sameAs` est un triplet ordinaire, il faut le traverser explicitement dans la requête.

Répartition des informations :
- **côté MovieLens** : les notes (elles pointent vers le film MovieLens), le titre (`schema:name`), un titre alternatif, les genres MovieLens ;
- **côté TMDB** : titre, date de sortie, durée, langue originale, budget, recettes, genres TMDB, saga, acteurs, réalisateurs.

Donc toute question qui combine des notes et une caractéristique du film (budget, acteur, genre TMDB, durée…) passe par :
`?review schema:itemReviewed ?filmML . ?filmML owl:sameAs ?filmTMDB .`

Quelques films MovieLens (113) n'ont pas d'équivalent TMDB ; deux films MovieLens différents peuvent pointer vers le même film TMDB (un doublon dans MovieLens).

## Modélisation

**Notes** (modèle Schema.org) : une note est une `schema:Review` qui pointe vers un `schema:Rating` portant la valeur.
- `?review schema:author ?utilisateur` — l'utilisateur (`schema:Person` sans nom, IRI `…/movielens/user/{userId}`)
- `?review schema:itemReviewed ?filmML` — le film MovieLens noté
- `?review schema:dateCreated ?date` — `xsd:dateTime`
- `?review schema:reviewRating ?rating` puis `?rating schema:ratingValue ?note` — `xsd:decimal` de 0.5 à 5 par pas de 0.5
- un utilisateur ne note qu'une fois un même film ; IRI de la note : `…/movielens/review/{userId}-{movieId}` et `…/movielens/rating/{userId}-{movieId}`

**Acteurs** : deux chemins existent.
- direct : `?filmTMDB schema:actor ?personne` (les 10 premiers rôles de chaque film) ;
- avec l'ordre au générique : `?filmTMDB mv:casting ?role . ?role schema:actor ?personne . ?role mv:castOrder ?ordre .` où `?role` est un `schema:PerformanceRole` et `?ordre` un `xsd:integer` (0 = premier rôle, 1 = deuxième…). Rares cas : un acteur jouant deux rôles dans un film a deux valeurs de `mv:castOrder`.

**Réalisateurs** : `?filmTMDB schema:director ?personne` (un film peut en avoir plusieurs).

**Personnes TMDB** : `schema:Person` avec `schema:name`, IRI `…/tmdb/person/{id}`. Un acteur qui est aussi réalisateur est une seule et même ressource.

**Saga** : `?filmTMDB schema:isPartOf ?saga`, `?saga` est un `schema:MovieSeries` avec `schema:name` (ex. « Toy Story Collection »). Tous les films ne sont pas dans une saga.

**Genres** : 19 genres **communs aux deux sources**, `schema:DefinedTerm` avec `schema:name`, IRI `…/genre/{slug}` (ex. `…/genre/science-fiction`). Les films MovieLens et TMDB pointent vers les mêmes IRI de genre via `schema:genre`. Le genre `Film-Noir` n'existe que côté MovieLens, `History` que côté TMDB.

**Langue originale** : `?filmTMDB schema:inLanguage ?langue`, où `?langue` est une IRI Lexvo : `<http://lexvo.org/id/iso639-1/{code ISO 639-1}>` (anglais : `<http://lexvo.org/id/iso639-1/en>`, français : `…/fr`).

**Valeurs numériques et dates (films TMDB)** :
- `schema:datePublished` : `xsd:date` (ex. `"1995-11-22"`) ;
- `schema:duration` : durée ISO 8601 en minutes, `xsd:duration` (ex. `"PT81M"` = 81 minutes) ;
- `dbo:budget`, `dbo:gross` : budget et recettes en dollars américains courants, `xsd:decimal`.

**Valeurs manquantes** : une information inconnue n'a **pas de triplet** (pas de valeur 0 ni de chaîne vide). Par exemple un tiers des films n'a pas de `dbo:budget`. Utiliser `OPTIONAL` si l'information n'est pas obligatoire.

**Liens externes** : `schema:sameAs` (à ne pas confondre avec `owl:sameAs`) relie les films MovieLens et TMDB à leur page IMDb (`<https://www.imdb.com/title/tt0114709/>`).

## Exemple réel : Toy Story

```turtle
@prefix schema: <http://schema.org/> .
@prefix dbo:    <http://dbpedia.org/ontology/> .
@prefix owl:    <http://www.w3.org/2002/07/owl#> .
@prefix xsd:    <http://www.w3.org/2001/XMLSchema#> .
@prefix mv:     <http://example.org/movieadvice/vocab#> .

# --- MovieLens ---
<http://example.org/movieadvice/movielens/movie/1> a schema:Movie ;
    schema:name "Toy Story" ;
    schema:genre <http://example.org/movieadvice/genre/adventure>, <http://example.org/movieadvice/genre/animation>,
                 <http://example.org/movieadvice/genre/family>, <http://example.org/movieadvice/genre/comedy>,
                 <http://example.org/movieadvice/genre/fantasy> ;
    schema:sameAs <https://www.imdb.com/title/tt0114709/> ;
    owl:sameAs <http://example.org/movieadvice/tmdb/movie/862> .

<http://example.org/movieadvice/movielens/review/1-1> a schema:Review ;
    schema:author <http://example.org/movieadvice/movielens/user/1> ;
    schema:itemReviewed <http://example.org/movieadvice/movielens/movie/1> ;
    schema:dateCreated "2000-07-30T18:45:03Z"^^xsd:dateTime ;
    schema:reviewRating <http://example.org/movieadvice/movielens/rating/1-1> .

<http://example.org/movieadvice/movielens/rating/1-1> a schema:Rating ;
    schema:ratingValue 4.0 ; schema:worstRating 0.5 ; schema:bestRating 5.0 .

# --- TMDB ---
<http://example.org/movieadvice/tmdb/movie/862> a schema:Movie ;
    schema:name "Toy Story" ;
    schema:datePublished "1995-11-22"^^xsd:date ;
    schema:duration "PT81M"^^xsd:duration ;
    schema:inLanguage <http://lexvo.org/id/iso639-1/en> ;
    schema:genre <http://example.org/movieadvice/genre/family>, <http://example.org/movieadvice/genre/comedy>,
                 <http://example.org/movieadvice/genre/animation>, <http://example.org/movieadvice/genre/adventure> ;
    dbo:budget 30000000.0 ;
    dbo:gross 401157969.0 ;
    schema:isPartOf <http://example.org/movieadvice/tmdb/collection/10194> ;
    schema:director <http://example.org/movieadvice/tmdb/person/7879> ;
    schema:actor <http://example.org/movieadvice/tmdb/person/31>, <http://example.org/movieadvice/tmdb/person/12898> ;
    mv:casting <http://example.org/movieadvice/tmdb/casting/862-31>, <http://example.org/movieadvice/tmdb/casting/862-12898> ;
    schema:sameAs <https://www.imdb.com/title/tt0114709/> .

<http://example.org/movieadvice/tmdb/casting/862-31> a schema:PerformanceRole ;
    schema:actor <http://example.org/movieadvice/tmdb/person/31> ; mv:castOrder 0 .
<http://example.org/movieadvice/tmdb/casting/862-12898> a schema:PerformanceRole ;
    schema:actor <http://example.org/movieadvice/tmdb/person/12898> ; mv:castOrder 1 .

<http://example.org/movieadvice/tmdb/person/31>    a schema:Person ; schema:name "Tom Hanks" .
<http://example.org/movieadvice/tmdb/person/12898> a schema:Person ; schema:name "Tim Allen" .
<http://example.org/movieadvice/tmdb/person/7879>  a schema:Person ; schema:name "John Lasseter" .
<http://example.org/movieadvice/tmdb/collection/10194> a schema:MovieSeries ; schema:name "Toy Story Collection" .
<http://example.org/movieadvice/genre/family> a schema:DefinedTerm ; schema:name "Family" .
```
