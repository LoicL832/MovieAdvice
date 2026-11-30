# Exemples de questions et de requêtes SPARQL sur ce graphe

Ces requêtes ont été exécutées et vérifiées sur le graphe.

## Exemple 1

**Question** : Quelle est la note moyenne MovieLens du film Toy Story, et combien de notes a-t-il reçues ?

```sparql
PREFIX schema: <http://schema.org/>
PREFIX owl:    <http://www.w3.org/2002/07/owl#>

SELECT ?titre (COUNT(?note) AS ?nbNotes) (AVG(?note) AS ?noteMoyenne)
WHERE {
  ?filmTMDB schema:name ?titre .
  FILTER (?titre = "Toy Story")
  ?filmML owl:sameAs ?filmTMDB .
  ?review schema:itemReviewed ?filmML .
  ?review schema:reviewRating ?rating .
  ?rating schema:ratingValue ?note .
}
GROUP BY ?titre
```

## Exemple 2

**Question** : Quels sont les trois premiers rôles du film Inception, dans l'ordre du générique ?

```sparql
PREFIX schema: <http://schema.org/>
PREFIX mv:     <http://example.org/movieadvice/vocab#>

SELECT ?ordre ?acteur
WHERE {
  ?film schema:name "Inception" .
  ?film mv:casting ?role .
  ?role mv:castOrder ?ordre .
  FILTER (?ordre < 3)
  ?role schema:actor ?personne .
  ?personne schema:name ?acteur .
}
ORDER BY ?ordre
```

## Exemple 3

**Question** : Pour chaque genre, combien de films TMDB ont été notés sur MovieLens, et quelle est leur note moyenne ?

```sparql
PREFIX schema: <http://schema.org/>
PREFIX owl:    <http://www.w3.org/2002/07/owl#>

SELECT ?genre (COUNT(DISTINCT ?filmTMDB) AS ?nbFilms) (AVG(?note) AS ?noteMoyenne)
WHERE {
  ?filmTMDB schema:genre ?g .
  ?g schema:name ?genre .
  ?filmML owl:sameAs ?filmTMDB .
  ?review schema:itemReviewed ?filmML .
  ?review schema:reviewRating ?rating .
  ?rating schema:ratingValue ?note .
}
GROUP BY ?genre
ORDER BY DESC(?noteMoyenne)
```

## Exemple 4

**Question** : Quels réalisateurs ont au moins 5 films notés par l'utilisateur 414, et quelle note moyenne leur donne-t-il ? Classer du mieux noté au moins bien noté.

```sparql
PREFIX schema: <http://schema.org/>
PREFIX owl:    <http://www.w3.org/2002/07/owl#>

SELECT ?realisateur ?nbFilms ?noteMoyenne
WHERE {
  {
    SELECT ?personne (COUNT(?filmTMDB) AS ?nbFilms) (AVG(?note) AS ?noteMoyenne)
    WHERE {
      ?review schema:author <http://example.org/movieadvice/movielens/user/414> .
      ?review schema:itemReviewed ?filmML .
      ?review schema:reviewRating ?rating .
      ?rating schema:ratingValue ?note .
      ?filmML owl:sameAs ?filmTMDB .
      ?filmTMDB schema:director ?personne .
    }
    GROUP BY ?personne
  }
  FILTER (?nbFilms >= 5)
  ?personne schema:name ?realisateur .
}
ORDER BY DESC(?noteMoyenne) ?realisateur
```
