# Contraintes du moteur SPARQL (Corese)

Les requêtes sont exécutées par **Corese** sur un graphe de 1,6 million de triplets, avec une **limite de 5 minutes**. Ces contraintes ont toutes été constatées sur ce moteur et ce graphe.

## Syntaxe refusée par Corese

- **`HAVING` suivi de `ORDER BY` dans la même requête ou sous-requête est refusé** (erreur de syntaxe), alors que SPARQL 1.1 l'autorise. Contournements :
  - mettre le `GROUP BY` + `HAVING` dans une sous-requête, et le `ORDER BY` / `LIMIT` dans la requête qui l'englobe ;
  - ou remplacer `HAVING` par un `FILTER` sur la variable agrégée, dans la requête englobante.
  `HAVING` seul (sans `ORDER BY` dans la même requête) fonctionne.

## Performance

- **Éviter les chemins de propriétés (`schema:reviewRating/schema:ratingValue`) dans les grosses jointures** : Corese les évalue très mal à cet endroit (une requête passe de quelques secondes à plus de 3 minutes). Écrire des triplets simples avec une variable intermédiaire :
  `?review schema:reviewRating ?rating . ?rating schema:ratingValue ?note .`
- Écrire les motifs dans un ordre qui part du plus sélectif (une constante, une petite liste) et suit les liens de proche en proche.
- Le graphe a 100 836 notes : une jointure qui combine les notes deux à deux sans les restreindre par un lien commun (même utilisateur, même acteur…) produit des milliards de combinaisons et ne finira pas.

## Fonctions disponibles et absentes

- **Absentes** : écart-type, variance, médiane, racine carrée (ni `math:sqrt` ni autre). Les grandeurs dérivées se calculent avec les agrégats standard (`COUNT`, `SUM`, `AVG`, `MIN`, `MAX`) ; par exemple une variance vaut `AVG(?x * ?x) - AVG(?x) * AVG(?x)`.
- **`OFFSET` et `LIMIT` n'acceptent que des constantes** : on ne peut pas écrire un `OFFSET` calculé dans la requête.
- **Disponibles et vérifiées** : `YEAR()` sur un `xsd:date` ; `STR`, `STRSTARTS`, `STRAFTER`, `STRBEFORE`, `SUBSTR`, `REPLACE`, `CONCAT` ; conversions `xsd:integer(...)`, `xsd:decimal(...)` ; `IF`, `BOUND`, `COALESCE`, `EXISTS` / `NOT EXISTS`.

## Sémantique

- **Aucun raisonnement** : `owl:sameAs` n'est pas interprété, il faut le traverser explicitement.
- Les sous-requêtes sont évaluées indépendamment : une variable liée à l'extérieur n'est pas visible à l'intérieur.
- Les notes sont des `xsd:decimal` : les moyennes et divisions donnent des décimaux exacts, sans arrondi à l'entier.
