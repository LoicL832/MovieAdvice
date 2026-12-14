# MovieAdvice
 
Projet d'ingénierie des connaissances (Polytech Nice Sophia, 5e année, mineure IA-ID), réalisé en binôme.
 
**Auteurs :** Loïc Lamour et [nom du binôme]
 
On intègre deux sources de données sur les films, **MovieLens** (notes d'utilisateurs) et **TMDB** (métadonnées), dans un **graphe de connaissances RDF**. On l'interroge ensuite en **SPARQL** pour répondre à trois questions d'analyse. Enfin, un prototype évalue si un **LLM** peut écrire ces requêtes SPARQL à partir de questions en langage naturel.
 
## Données
 
| Source | Contenu | Format |
|---|---|---|
| MovieLens `ml-latest-small` | 100 836 notes de 610 utilisateurs sur 9 742 films | CSV |
| TMDB (API) | budget, durée, langue, genres, sagas, casting, réalisateurs de 9 620 films | JSON |
 
Les deux sources sont jointes grâce à `links.csv` de MovieLens. Le CSV TMDB de Kaggle a été abandonné : il manquait la langue, les sagas et le casting complet. Les données sont donc récupérées par l'API TMDB.
 
## Pipeline
 
1. **Prétraitement** (`scripts/preprocess.py`) : nettoyage des titres, des genres, des dates, des valeurs manquantes ou aberrantes (budget à 0, durées de 583 min…), rejet de liens erronés entre les deux sources.
2. **Conversion en RDF** avec **RML** (`mappings/`, exécutés par RMLMapper 8.1.0) : 1 629 817 triplets (19 362 films, 100 836 notes, 43 098 personnes, 93 011 rôles, 1 162 sagas, 19 genres).
3. **Jointure dans le graphe** : une ressource par film et par source, reliées par `owl:sameAs`.
4. **Requêtes SPARQL** sous **Corese** (`queries/`, 18 requêtes), chacune vérifiée contre un script Python indépendant qui recalcule le résultat sans RDF (`scripts/verify_q*.py`).
 
## Questions et résultats
 
| Question | Résultat principal |
|---|---|
| **Q1.** Existe-t-il des profils d'utilisateurs selon le budget des films qu'ils notent ? | Oui : sur 597 utilisateurs, 57 « gros budgets » (note moyenne 3,78) et 28 « petits budgets » (3,89) notent plus haut que les 512 « mixtes » (3,48). |
| **Q2.** Un utilisateur qui a aimé un film avec un acteur aime-t-il les autres films de cet acteur ? | Effet faible : taux observé 37,3 % contre 34,0 % attendu (+3,3 points), porté surtout par quelques gros utilisateurs. |
| **Q3.** Quels films divisent le plus les utilisateurs ? | Les plus clivants contiennent plus de comédies, de romances et de science-fiction ; les plus consensuels plus de thrillers et d'action. |
 
## Prototype LLM : de la question à la requête SPARQL (`llm/`)
 
On mesure ce qui aide un LLM (Claude Opus et Haiku, via `claude -p`, appels isolés sans outils) à écrire une requête SPARQL correcte sur ce graphe. Cinq niveaux d'aide croissants :
 
| Niveau | Contenu du prompt |
|---|---|
| N0 | la question seule |
| N1 | + description du graphe, en partie extraite automatiquement par SPARQL |
| N2 | + exemples de requêtes vérifiées |
| N3 | + contraintes propres au moteur Corese |
| N4 | + boucle de correction (erreur, résultat vide ou dépassement de 5 min renvoyés au LLM, 3 tentatives au plus) |
 
**42 essais** (3 questions × formulations vague et précise × niveaux × modèles), avec traces complètes dans `llm/runs/` et résultats dans `llm/resultats.md`. Conclusions (détail dans `llm/analyse.md`) :
 
- Sans schéma, le LLM invente du vocabulaire : les requêtes s'exécutent mais portent sur zéro donnée.
- Avec le schéma, la jointure `owl:sameAs` est toujours correcte.
- Le gain principal vient des **contraintes du moteur** (N3) : les échecs de N0 à N2 sont des problèmes d'exécution (jointures trop coûteuses, syntaxe refusée par Corese), pas de compréhension.
- La boucle de correction rattrape les requêtes trop lentes : Haiku atteint les résultats d'Opus grâce à elle.
- Les exemples n'ont pas d'effet mesurable ici.
- Le prototype a révélé un défaut de notre propre requête de référence en Q2 (24 paires comptées deux fois à cause d'un doublon MovieLens).
 
## Structure du dépôt
 
```
mappings/    mappings RML (MovieLens, TMDB, genres)
rdf/         graphe RDF généré
queries/     18 requêtes SPARQL et résultats attendus
scripts/     récupération TMDB, prétraitement, exécution RML/Corese, vérifications
llm/         prototype NL → SPARQL, prompts, évaluation, traces
rapport/     rapport (LaTeX et PDF)
RECAP_SESSION.md   journal détaillé des choix et des difficultés
```
 
## Reproduire
 
```sh
python3 scripts/fetch_tmdb.py        # API TMDB (token dans .env, non versionné)
python3 scripts/preprocess.py        # -> data/clean/
sh scripts/run_rml.sh                # RMLMapper -> rdf/
python3 scripts/verify_q1.py         # résultats attendus (idem q2, q3)
java -Xmx6g -jar tools/corese-command.jar query \
  -i rdf/genres.ttl rdf/movielens.ttl rdf/tmdb.ttl rdf/vocab.ttl \
  -q queries/q2_2_taux_global.rq -r csv
python3 llm/nl2sparql.py --question Q3 --forme precise --niveau N3   # un essai LLM
```
 
Outils à placer dans `tools/` (non versionnés) : `rmlmapper.jar` (RMLMapper 8.1.0) et `corese-command.jar` (Corese 4.6.2). Le raisonnement de Corese doit rester désactivé, sinon `owl:sameAs` fusionne les films des deux sources.
 
## Technologies
 
RDF, RML, SPARQL 1.1, Corese, Python, API TMDB, Claude (Opus, Haiku), LaTeX.
