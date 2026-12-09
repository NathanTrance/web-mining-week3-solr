#!/usr/bin/env bash
# Exercise 1 - Index Techproducts Data (two-node SolrCloud on one machine)
# Tutorial: https://solr.apache.org/guide/solr/latest/getting-started/tutorial-techproducts.html
HERE="$(cd "$(dirname "$0")" && pwd)"
source "$HERE/../00_setup/env.sh" || exit 1
cd "$SOLR_DIR_POSIX"

echo "=== 1. Stop anything already running ==="
"$SOLR" stop --all || true

echo "=== 2. Start a 2-node cluster: node1=8983 (embedded ZooKeeper 9983), node2=7574 ==="
# Interactive version used in class:   bin/solr start -e cloud
#   answers: 2 nodes, 8983, 7574, name=techproducts, shards=2, replicas=2, config=sample_techproducts_configs
# Non-interactive version (scriptable):
"$SOLR" start -e cloud --no-prompt

echo "=== 3. Create the techproducts collection: 2 shards x 2 replicas ==="
# (delete first in case Exercise 0's single-shard techproducts is still in ZooKeeper)
"$SOLR" delete -c techproducts >/dev/null 2>&1 || true
"$SOLR" create -c techproducts --conf-dir sample_techproducts_configs --shards 2 -rf 2

echo "=== 4. Index all sample docs ==="
"$SOLR" post -c techproducts "$(winpath "$SOLR_DIR_POSIX/example/exampledocs")"

echo "=== 5. Run the searches ==="
"$PY" "$(winpath "$HERE/queries.py")"
echo; echo "Admin UI:  http://localhost:8983/solr/#/~cloud?view=graph"
