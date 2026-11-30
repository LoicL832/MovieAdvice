#!/bin/sh
# Exécute les mappings RML et écrit le RDF dans rdf/.
# Usage (depuis n'importe où) : sh scripts/run_rml.sh
set -e
cd "$(dirname "$0")/.."
mkdir -p rdf
for m in genres movielens tmdb; do
    echo "== $m"
    java -Xmx4g -jar tools/rmlmapper.jar -m "mappings/$m.ttl" -o "rdf/$m.ttl" -s turtle
done
ls -lh rdf
