#!/usr/bin/env bash
# Exercise 0 - Five Minutes to Searching!
# Tutorial: https://solr.apache.org/guide/solr/latest/getting-started/tutorial-five-minutes.html
HERE="$(cd "$(dirname "$0")" && pwd)"
source "$HERE/../00_setup/env.sh" || exit 1

echo; echo "=== Launch Solr (bin/solr start) - skipped if Solr is already up ==="
solr_up || "$SOLR" start

echo; echo "=== Optional: add a second node on port 8984 that joins the same ZooKeeper ==="
echo "    \"$SOLR\" start -z localhost:9983 -p 8984"; echo

"$PY" "$(winpath "$HERE/five_minutes.py")"
