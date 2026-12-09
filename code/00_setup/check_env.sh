#!/usr/bin/env bash
# Sanity check: Java 21, Solr folder, Python deps, and whether Solr is up.
source "$(dirname "$0")/env.sh" || exit 1
echo; echo "--- Java ---"
"$JAVA_HOME/bin/java" -version
echo; echo "--- Python packages ---"
"$PY" -c "import requests; print('requests', requests.__version__)" || echo "  pip install requests"
"$PY" -c "import playwright; print('playwright OK (only needed for screenshots)')" 2>/dev/null || true
echo; echo "--- Solr ---"
if solr_up; then
  "$PY" "$PROJECT_DIR/code/common/solr_client.py"
  "$SOLR" status || true
else
  # (only call `status` when Solr is up: on Windows, Solr 10.1's status command
  #  throws "Error getting command lines for Windows" when no node is running)
  echo "Solr is not running (that's fine). Start it with: bash code/ex0_five_minutes/run.sh"
fi
