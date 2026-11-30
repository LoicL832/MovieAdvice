#!/bin/sh
# Exécute les requêtes SPARQL de queries/ dans Corese (corese-command 4.6.2) sur le RDF de rdf/.
# Résultats CSV dans queries/resultats_corese/, durées dans queries/resultats_corese/durees.txt.
# Usage (depuis n'importe où) : sh scripts/run_corese.sh [motif]   ex. : sh scripts/run_corese.sh q3_
# Jar attendu : ../tools/corese/corese-command.jar (ou variable CORESE_JAR).
set -e
cd "$(dirname "$0")/.."
JAR="${CORESE_JAR:-../tools/corese/corese-command.jar}"
OUT=queries/resultats_corese
mkdir -p "$OUT"
for q in queries/${1:-q}*.rq; do
    name=$(basename "$q" .rq)
    echo "== $name"
    start=$(date +%s)
    java -Xmx6g -jar "$JAR" query \
        -i rdf/genres.ttl rdf/movielens.ttl rdf/tmdb.ttl rdf/vocab.ttl \
        -q "$q" -r csv > "$OUT/$name.csv" 2> "$OUT/$name.err"
    end=$(date +%s)
    echo "$name $((end - start)) s" | tee -a "$OUT/durees.txt"
done
