# MovieAdvice — récapitulatif de la session de travail

Ingénierie des connaissances : intégration de MovieLens et TMDB en RDF (RML, RMLMapper, Corese, SPARQL).
Ce document résume ce qui a été fait (missions 1, 2 et 3), les choix faits et pourquoi, les difficultés rencontrées et ce qu'il reste à faire.

---

## 1. Sources de données

| Source | Contenu | Format | Accès |
|---|---|---|---|
| MovieLens `ml-latest-small` (GroupLens) | 100 836 notes de 610 utilisateurs sur 9 742 films | CSV | dump local |
| TMDB (The Movie Database) | métadonnées des films : budget, durée, langue, genres, saga, casting, réalisateurs | JSON | Web API |

**Jointure** : `links.csv` de MovieLens donne pour chaque `movieId` le `tmdbId` (et l'`imdbId`).

### Abandon du CSV TMDB de Kaggle au profit de l'API

Le dump Kaggle `tmdb_movies_data.csv` ne contenait pas des champs nécessaires aux questions :

| Besoin | CSV Kaggle | API TMDB |
|---|---|---|
| `original_language` (Q3) | absent | présent |
| `belongs_to_collection` (Q2) | absent | 2 111 films dans une saga |
| casting avec `order` (Q2) | 5 premiers acteurs | casting complet |
| réalisateur | colonne texte | `crew` avec `job = Director` |
| couverture des films MovieLens | 6 214 / 9 742 | 9 621 / 9 742 |
| couverture des notes | 88 % | 99,7 % |
| encodage | mojibake (`AutÃ³mata`) | UTF-8 propre |

`scripts/fetch_tmdb.py` appelle `/movie/{id}?append_to_response=credits` pour chacun des 9 733 `tmdbId` (16 requêtes en parallèle, reprise possible grâce au cache `TMDb/api_cache/`). Résultat : 9 620 films, 113 identifiants en 404 (films supprimés de TMDB). Le dump brut fait 309 Mo et n'est pas versionné (`.gitignore`).

---

## 2. Prétraitement (`scripts/preprocess.py` → `data/clean/`)

Les données brutes ne sont jamais modifiées. Les chiffres de chaque étape sont dans `data/clean/REPORT.md`.

### MovieLens

- **Titres** : année extraite du titre (12 titres sans année), article remis en tête (« Usual Suspects, The » → « The Usual Suspects », 1 850 titres), titre alternatif extrait (« Amelie » / « Le Fabuleux destin d'Amélie Poulain », 1 071 titres).
- **Genres** : éclatés en une table longue `(movieId, genre_id, genre)` ; `(no genres listed)` et `IMAX` retirés.
- **Notes** : timestamp Unix converti en `xsd:dateTime` ISO 8601 (UTC). Aucune note invalide ni doublon.

### TMDB

- **Allègement** : seuls les champs utiles sont gardés ; acteurs avec `order < 10` et réalisateurs uniquement. Le fichier passe de 309 Mo à 14 Mo. Chaque acteur et réalisateur porte le `movie_id` de son film (nécessaire pour RML, qui ne remonte pas au parent en JSONPath).
- **Valeurs manquantes déguisées** : budget = 0 (3 182 films) et revenue = 0 (2 613) mis à vide.
- **Valeurs aberrantes** : budget ou revenue < 1 000 $ mis à vide (12 et 19 films) ; durée > 300 min mise à vide (6 séries ou compilations, ex. *The Godfather Trilogy*, 583 min) ; langue `xx` mise à vide (3 films).

### Jointure (`links.csv`)

- 8 liens sans `tmdbId` et 113 `tmdbId` absents de l'API retirés.
- 25 `imdbId` différents entre les deux sources : 23 sont le même film (identifiants IMDb fusionnés, même titre et même année), gardés ; **2 liens faux rejetés** (imdbId différent et écart d'année > 1 an) : « Romance (1999) » relié au film de 2012, « Camille Claudel (1988) » relié à « Camille Claudel 1915 » (2013).
- Doublon côté MovieLens : `movieId` 6003 et 144606 (*Confessions of a Dangerous Mind*) pointent vers le même film TMDB ; les deux sont gardés.
- **Résultat** : 9 619 liens valides, 99,7 % des notes portent sur un film relié à TMDB.

### Harmonisation des genres (`genre_mapping.csv`)

Table complète des 39 genres des deux sources vers **19 genres communs**, avec un identifiant `genre_id` (slug) qui sert à construire l'IRI du genre :
- renommés : `Sci-Fi` → `Science Fiction`, `Children` → `Family`, `Musical` → `Music` ;
- retirés (formats, pas des genres) : `IMAX`, `(no genres listed)`, `TV Movie` ;
- propres à une source : `Film-Noir` (MovieLens), `History` (TMDB).

---

## 3. Modélisation RDF

### Vocabulaires

| Préfixe | Vocabulaire | Utilisé pour |
|---|---|---|
| `schema:` | Schema.org | `Movie`, `Person`, `Review`, `Rating`, `MovieSeries`, `PerformanceRole`, `DefinedTerm`, `genre`, `actor`, `director`, `duration`, `inLanguage`… |
| `dbo:` | DBpedia Ontology | `dbo:budget`, `dbo:gross` (absents de Schema.org) |
| `owl:` | OWL | `owl:sameAs` entre un film MovieLens et le même film TMDB |
| lexvo | Lexvo.org | IRI des langues (`http://lexvo.org/id/iso639-1/en`) |
| `mv:` | vocabulaire maison (`rdf/vocab.ttl`) | `mv:casting` et `mv:castOrder` uniquement |

- **Notes** : modèle Schema.org standard, une `schema:Review` (auteur, film, date) qui pointe par `schema:reviewRating` vers un `schema:Rating` (valeur, bornes 0,5 et 5).
- **Ordre au générique** : nœud `schema:PerformanceRole` (modèle « Role » de Schema.org) portant `mv:castOrder` ; le lien direct `schema:actor` est gardé pour les requêtes simples.
- **Durée** : `schema:duration "PT81M"^^xsd:duration` (format standard ISO 8601).

### Stratégie d'IRI

Base fictive `http://example.org/movieadvice/`, un espace par source, identifiants issus des sources (jamais des noms) :

| Ressource | IRI |
|---|---|
| film / utilisateur MovieLens | `…/movielens/movie/{movieId}`, `…/movielens/user/{userId}` |
| note | `…/movielens/review/{userId}-{movieId}`, `…/movielens/rating/{userId}-{movieId}` |
| film / personne / saga TMDB | `…/tmdb/movie/{id}`, `…/tmdb/person/{id}`, `…/tmdb/collection/{id}` |
| rôle d'acteur | `…/tmdb/casting/{movie_id}-{person_id}` |
| genre (commun aux deux sources) | `…/genre/{genre_id}` |

### Jointure dans le graphe

Deux IRI par film (une par source) reliées par `owl:sameAs`, générées à partir de `links.csv`. Cela évite une jointure RML coûteuse entre les 100 000 notes et `links.csv`, et garde visible l'origine de chaque triplet. Second chemin de contrôle : les deux sources pointent vers la même page IMDb (`schema:sameAs`).

---

## 4. Mappings RML et exécution

- Outil : **RMLMapper 8.1.0** (jar, Java 21), dans `tools/` (non versionné, 192 Mo).
- Mappings : `mappings/movielens.ttl` (CSV), `mappings/tmdb.ttl` (JSON, itérateurs `$[*]`, `$[*].cast[*]`, `$[*].directors[*]`, `$[*].collection`), `mappings/genres.ttl`.
- Exécution : `sh scripts/run_rml.sh` (environ 20 s) → `rdf/genres.ttl`, `rdf/movielens.ttl` (53 Mo), `rdf/tmdb.ttl` (35 Mo).
- **1 629 817 triplets** : 19 362 films, 100 836 Review et autant de Rating, 43 098 personnes, 93 011 rôles, 1 162 sagas, 19 genres.
- Vérifications : les 9 619 `owl:sameAs` pointent vers un film TMDB existant ; toutes les notes pointent vers un film défini ; aucun littéral vide (une cellule vide ou un `null` ne produit pas de triplet) ; Toy Story conforme à l'exemple de RDF visé.
- Point connu : 4 acteurs tiennent deux rôles dans un même film, leur nœud de rôle a donc deux `mv:castOrder`.
- Chargé dans **Corese** : 1 629 829 triplets (avec les 12 de `vocab.ttl`), raisonnement désactivé (sinon `owl:sameAs` fusionnerait les films des deux sources).

---

## 5. Questions et requêtes SPARQL (`queries/`)

Chaque requête a été vérifiée contre un script Python indépendant qui recalcule le résultat directement à partir de `data/clean/`, sans RDF (`scripts/verify_q1.py`, `verify_q2.py`, `verify_q3.py`). Les valeurs attendues sont dans `queries/qN_resultats_attendus.txt`. Les 18 requêtes donnent les mêmes résultats dans Corese (seul le nombre de décimales diffère).

### Q1 — Existe-t-il des profils d'utilisateurs selon le budget des films qu'ils notent ?

| Requête | Résultat |
|---|---|
| `q1_1_budget_connu` | 6 426 films sur 9 620 ont un budget (33,2 % exclus) ; 93 110 notes sur 100 836 (7,7 % exclues) |
| `q1_2_seuils_terciles` | seuils : 7 500 000 $ et 26 000 000 $ |
| `q1_3_parts_globales` | petit 20,28 % des notes, moyen 29,85 %, gros 49,87 % |
| `q1_4_profils` | 597 utilisateurs : gros budgets 57 (note moyenne 3,775), mixte 512 (3,479), petits budgets 28 (3,893) |

Les deux profils minoritaires notent plus haut que les mixtes, dans toutes les variantes de l'analyse de sensibilité (50 films ; écart de 15 ou 35 points).

### Q2 — Un utilisateur qui a aimé un film avec un acteur aime-t-il aussi les autres films de cet acteur ?

| Requête | Résultat |
|---|---|
| `q2_1_paires` | 501 902 paires avant exclusions, 455 166 après (même saga ou même réalisateur) |
| `q2_2_taux_global` | taux observé 37,27 %, attendu 34,00 %, écart +3,27 points |
| `q2_3` / `q2_4` | plus grand écart : Steve McQueen (+43,4) ; plus petit : Mickey Rourke (−30,7) |
| `q2_5_taux_par_utilisateur` | écart moyen par utilisateur +0,76 point (567 utilisateurs) |
| `q2_6_concentration` | les 5 premiers utilisateurs fournissent 29,5 % des paires |

L'effet acteur est faible et porté surtout par quelques gros utilisateurs. Critère ajouté pour le classement par acteur : **au moins 5 utilisateurs différents** en plus des 30 paires. Sans lui, Masako Nozawa (voix de Goku) arrivait premier avec 110 paires venant d'un seul utilisateur : TMDB coupe la saga Dragon Ball en deux collections et laisse 3 films sans collection, donc l'exclusion des sagas ne s'applique pas à ces paires.

**Défaut connu des requêtes Q2** (révélé par le prototype LLM de la mission 3) : elles comptent des paires de *notes* et non de *films*. L'utilisateur 111 a noté les deux entrées MovieLens d'un même film TMDB (*Confessions of a Dangerous Mind*, `movieId` 6003 et 144606), donc quelques paires sont comptées deux fois : 137 178 paires où A est aimé au lieu de 137 154 en paires de films distincts (+24). Les taux observé (37,27 %) et attendu (34,00 %) sont inchangés au centième ; seuls les nombres de paires (`q2_1`, `q2_2`, `q2_6`) sont très légèrement surestimés. Non corrigé, signalé.

### Q3 — Quels films divisent le plus les utilisateurs, et qu'ont-ils en commun ?

| Requête | Résultat |
|---|---|
| `q3_1_films_retenus` | 689 films (≥ 30 notes, moyenne entre 3 et 4) |
| `q3_2` / `q3_3` | plus clivant : *The Thin Red Line* (variance 1,95) ; plus consensuel : *The Dirty Dozen* (0,31) |
| `q3_4_comparaison` | durée moyenne ~117–118 min dans les deux groupes ; 2 % de films non anglophones |
| `q3_5_genres` | clivants : plus de Comedy (40 % contre 22 %), Romance, Science Fiction, Horror ; consensuels : plus de Thriller (38 % contre 18 %) et d'Action |
| `q3_6_realisateurs` | réalisateurs présents au moins 2 fois dans un groupe |
| `q3_7` / `q3_8` | durée médiane 113 / 116 / 114 min ; année médiane 1996 / 2002 / 1998 (clivant / consensuel / tous) |

La langue ne différencie pas les groupes (le filtre des 30 notes ne laisse quasiment que des films anglophones). Les films consensuels sont plus récents en médiane.

---

## 6. Mission 3 — prototype LLM qui traduit une question en SPARQL (`llm/`)

### Choix du LLM

**Claude**, appelé via **Claude Code en mode non interactif** (`claude -p`), compris dans l'abonnement Claude Team (l'API Claude est facturée à part, écartée pour cette raison). Modèle principal **Opus 5.5**, comparaison avec **Haiku 5.5**, effort `high`. Chaque appel est **isolé** : aucun outil, aucun connecteur, aucun réglage utilisateur, lancé depuis un dossier vide, prompt système fixe. Vérifié : le modèle ne peut pas lire les requêtes de référence du projet.

### Méthode : comparer des niveaux d'aide

| Niveau | Contenu du prompt |
|---|---|
| N0 | la question seule |
| N1 | + description du graphe (`llm/prompts/schema.md`) : notes écrites à la main (jointure `owl:sameAs`, répartition des informations entre les sources, modèle des notes et des rôles, formats des valeurs, exemple Toy Story) + profil **extrait automatiquement du graphe** par une requête SPARQL (propriétés de chaque type de ressource, par espace d'IRI, avec exemples réels) |
| N2 | + 4 exemples question → SPARQL vérifiés, sur des questions plus simples et différentes des nôtres (`exemples.md`) |
| N3 | + contraintes du moteur Corese constatées pendant la mission 2 (`contraintes_corese.md`) |
| N4 | N3 + boucle de correction : erreur, résultat vide ou dépassement de 5 min renvoyés au LLM, 3 tentatives au plus |

Chaque question est posée en **formulation vague** (le texte de la question) et **précise** (avec les définitions de la méthode). Les formulations précises sont vérifiées automatiquement contre les requêtes de référence de la mission 2 (valeurs attendues cherchées dans le résultat, quelle que soit la nomenclature des colonnes ; titres pour Q3). Grille : Opus × N0–N4 × 3 questions × 2 formulations, Haiku en N4, et 2 répétitions d'Opus N4 → **42 essais**, traces complètes dans `llm/runs/`.

### Résultats (formulations précises)

| | Q1 | Q2 | Q3 |
|---|---|---|---|
| Opus N0 | ∅ | ∅ | ⛔ syntaxe |
| Opus N1 | ⏱️ | ✅ | ✅ |
| Opus N2 | ⏱️ | ⏱️ | ✅ |
| Opus N3 | ✅ | ✅ | ✅ |
| Opus N4 | 🟡 | ✅ | ✅ |
| Haiku N4 | 🟡 (2 t.) | ✅ (2 t.) | ✅ |

✅ correct · 🟡 partiel · ∅ résultat nul · ⛔ erreur · ⏱️ > 5 min · (k t.) tentatives. Opus N4 répété 3 fois : Q2 et Q3 corrects à chaque fois, Q1 partiel à chaque fois (même résultat).

### Ce qu'on en retient (détail dans `llm/analyse.md`)

- **Sans schéma, le LLM invente le vocabulaire** (`ex:budget`, `mv:user`…) : les requêtes s'exécutent mais leurs agrégats portent sur zéro donnée.
- **Avec le schéma, la jointure est toujours juste** : toutes les requêtes traversent `owl:sameAs` correctement dès N1.
- **Les contraintes du moteur sont le levier principal** : sans elles (N0–N2), en dehors du vocabulaire inventé en N0, les échecs sont des problèmes de moteur, pas de compréhension : 4 erreurs `HAVING` + `ORDER BY` et 5 jointures trop coûteuses (ex. un rang de film calculé en comparant chaque film à tous les autres, 41 millions de comparaisons). Avec elles (N3–N4), aucune erreur de syntaxe ; 5 premières tentatives trop lentes (1 Opus, 4 Haiku), toutes rattrapées par la boucle de correction.
- **Les exemples n'ont pas d'effet mesurable** ; **la boucle de correction rattrape les requêtes trop lentes** (Haiku atteint les résultats d'Opus grâce à elle).
- **Les deux écarts avec la référence ne sont pas des erreurs du LLM** : en Q2, le LLM compte des paires de films (137 154) et révèle le doublon MovieLens de notre référence (137 178, voir section 5) ; en Q1, il calcule les terciles en une seule requête par comptage cumulé, et l'écart vient du traitement des budgets égaux, que la question ne précise pas.
- **Formulations vagues** : le LLM choisit ses seuils et les annonce. En Q2, sans note centrée ni exclusion des sagas, il trouve un effet acteur d'environ +12 points contre +3,3 avec notre méthode ; en Q3, sans filtre sur la moyenne, des films mal notés (*Blair Witch*, 2,80) entrent dans le classement. Les choix méthodologiques des questions changent les conclusions.

---

## 7. Difficultés rencontrées et solutions

| Difficulté | Solution |
|---|---|
| CSV Kaggle incomplet (langue, sagas, casting) | téléchargement via l'API TMDB |
| Dump API de 309 Mo, au-delà de la limite GitHub | allègement à 14 Mo au prétraitement |
| Genres nommés différemment selon la source | table d'harmonisation et IRI de genre communes |
| RMLMapper 8 refuse les IRI relatives `<#Map>` (« Not a valid (absolute) IRI ») | `@base` en tête de chaque mapping |
| SPARQL 1.1 n'a ni écart-type, ni médiane, ni `OFFSET` calculé | variance `AVG(r²) − AVG(r)²` ; médiane et terciles par `ORDER BY … OFFSET` constant (taille des groupes connue) |
| Corese refuse `HAVING` suivi d'`ORDER BY` (alors que SPARQL 1.1 l'autorise) | sous-requêtes imbriquées (`GROUP BY`+`HAVING` dedans, `ORDER BY`+`LIMIT` dehors) ou `FILTER` après regroupement |
| Requêtes Q2 interminables dans Corese, même pour un seul utilisateur | diagnostic étape par étape avec Corese en ligne de commande : un chemin de propriétés (`schema:reviewRating/schema:ratingValue`) au milieu de la jointure faisait exploser le temps ; écrit en motifs simples, q2_1 passe en ~2 min |
| Classement par acteur dominé par un seul utilisateur | minimum de 5 utilisateurs différents par acteur |
| API Claude payante en plus de l'abonnement | Claude Code en mode non interactif (`claude -p`), isolé (sans outils, dossier vide) |
| Un résultat « une ligne de 0 » était classé comme réussi (agrégats sur zéro donnée) et ne déclenchait pas la boucle de correction | détection des résultats dégénérés (uniquement des 0 ou des cellules vides), classés « vide » |
| Le LLM ne peut pas deviner les pièges propres à Corese | contraintes du moteur ajoutées au prompt (niveau N3), le plus efficace des niveaux |

---

## 8. Reproduire

```sh
python3 scripts/fetch_tmdb.py      # API TMDB (token dans .env, non versionné)
python3 scripts/preprocess.py      # -> data/clean/ + REPORT.md
sh scripts/run_rml.sh              # RMLMapper -> rdf/
python3 scripts/verify_q1.py       # résultats attendus (idem q2, q3)
java -Xmx6g -jar tools/corese-command.jar query \
  -i rdf/genres.ttl rdf/movielens.ttl rdf/tmdb.ttl rdf/vocab.ttl \
  -q queries/q2_2_taux_global.rq -r csv
python3 llm/extraire_schema.py     # régénère llm/prompts/schema.md depuis le graphe
python3 llm/nl2sparql.py --question Q3 --forme precise --niveau N3   # un essai
python3 llm/evaluer.py             # grille complète (~1 h), puis llm/resultats.md
```

Outils non versionnés à placer dans `tools/` : `rmlmapper.jar` (RMLMapper 8.1.0) et `corese-command.jar` (Corese 4.6.2). La mission 3 utilise l'exécutable `claude` fourni par l'extension VS Code de Claude Code, connecté à un abonnement Claude.

---

## 9. Reste à faire

- **Captures d'écran** des requêtes principales dans Corese (q1_4, q2_2, q3_2 ou q3_5) pour le rapport.
- **Rapport final** et **zip** (mappings, RDF, code).
