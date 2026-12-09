#!/usr/bin/env bash
# Exercise 2 - Index Films Data + Faceting
# Tutorial: https://solr.apache.org/guide/solr/latest/getting-started/tutorial-films.html
# Needs the 2-node cluster from Exercise 1. If it is stopped, restart it with:
#   bin/solr start -p 8983 --solr-home example/cloud/node1/solr
#   bin/solr start -p 7574 --solr-home example/cloud/node2/solr -z localhost:9983
HERE="$(cd "$(dirname "$0")" && pwd)"
source "$HERE/../00_setup/env.sh" || exit 1

echo "=== 1. (re)create the films collection, _default configset, 2 shards x 2 replicas ==="
"$SOLR" delete -c films >/dev/null 2>&1 || true
"$SOLR" create -c films --shards 2 -rf 2

echo "=== 2. Fix the schema BEFORE indexing ==="
"$PY" "$(winpath "$HERE/films.py")" schema

echo "=== 3. Index films.json (films.xml / films.csv work too) ==="
"$SOLR" post -c films "$(winpath "$SOLR_DIR_POSIX/example/films/films.json")"
# CSV alternative (multi-valued columns are '|' separated):
# "$SOLR" post -c films example/films/films.csv --params "f.genre.split=true&f.directed_by.split=true&f.genre.separator=|&f.directed_by.separator=|"

echo "=== 4. Facets ==="
"$PY" "$(winpath "$HERE/films.py")" facets
echo "Done (ex2)"
