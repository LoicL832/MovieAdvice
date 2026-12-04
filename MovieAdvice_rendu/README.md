# MovieAdvice : MovieLens + TMDB en RDF

Auteurs : Loïc Lamour, Antoine de Chabannes — Ingénierie des connaissances.

Rapport : `Rapport_Inge_Conn.pdf`.

## Contenu

```
mappings/   mappings RML (genres, movielens, tmdb)
rdf/        RDF produit par RMLMapper (+ vocab.ttl, vocabulaire mv:)
queries/    18 requêtes SPARQL (q1_*, q2_*, q3_*)
scripts/    fetch_tmdb.py, preprocess.py   récupération et nettoyage des données
            run_rml.sh, run_corese.sh      exécution des mappings et des requêtes
            verify_q1.py … verify_q3.py    recalcul des résultats en Python (pandas)
data/clean/ données nettoyées, entrée des mappings
llm/        prototype langue naturelle -> SPARQL (mission 3), résultats dans llm/resultats.md
```

## Outils

- Java 21 ou plus, Python 3.12 ou plus avec pandas.
- RMLMapper 8.1.0 : https://github.com/RMLio/rmlmapper-java/releases, à enregistrer sous `tools/rmlmapper.jar`.
- Corese 4.6.2 (corese-command, jar standalone) : https://github.com/corese-stack/corese-command/releases, à enregistrer sous `tools/corese-command.jar`.

Sous Windows, lancer les scripts Python avec `PYTHONUTF8=1`.

## Relancer

Depuis la racine du dossier :

```sh
sh scripts/run_rml.sh                                         # data/clean/ -> rdf/
CORESE_JAR=tools/corese-command.jar sh scripts/run_corese.sh  # 18 requêtes -> queries/resultats_corese/*.csv
CORESE_JAR=tools/corese-command.jar sh scripts/run_corese.sh q2_2   # une seule requête
python scripts/verify_q1.py                                   # idem verify_q2.py, verify_q3.py
```

Les requêtes Q2 prennent 5 à 11 min chacune (`-Xmx6g`).

## Refaire `data/clean/` (facultatif)

1. Télécharger MovieLens ml-latest-small sur https://grouplens.org/datasets/movielens/ et le décompresser dans `ml-latest-small/`.
2. Créer `.env` (non fourni) avec `APIReadToken=<jeton de lecture TMDB>`, puis `python scripts/fetch_tmdb.py` (écrit `TMDb/`).
3. `python scripts/preprocess.py`.

## Mission 3

`python llm/nl2sparql.py --question Q3 --forme precise --niveau N3` lance un essai, `python llm/evaluer.py` la grille complète. Les deux demandent l'exécutable `claude` (Claude Code) et `tools/corese-command.jar`.
