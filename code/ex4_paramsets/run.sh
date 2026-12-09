#!/usr/bin/env bash
# Exercise 4 - ParamSets. Needs a running Solr (the cluster from Exercise 1 is fine).
HERE="$(cd "$(dirname "$0")" && pwd)"
source "$HERE/../00_setup/env.sh" || exit 1
solr_up || "$SOLR" start
"$PY" "$(winpath "$HERE/paramsets.py")"
