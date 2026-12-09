#!/usr/bin/env bash
# Exercise 6 - Getting Deeper with SolrCloud
# Tutorial: https://solr.apache.org/guide/solr/latest/getting-started/tutorial-solrcloud.html
# Assumes the 2-node example cluster (node1=8983 + ZooKeeper 9983, node2=7574) is running.
HERE="$(cd "$(dirname "$0")" && pwd)"
source "$HERE/../00_setup/env.sh" || exit 1

echo "=== 1. Cluster status (both nodes, ZooKeeper, live nodes) ==="
"$SOLR" status

echo "=== 2. Healthcheck a collection: per-replica state + doc counts ==="
"$SOLR" healthcheck -c techproducts

echo "=== 3. Scale out: start a THIRD node on port 8987 that joins the same ZooKeeper ==="
NODE3="$SOLR_DIR_POSIX/example/cloud/node3/solr"
mkdir -p "$NODE3"
cp "$SOLR_DIR_POSIX/server/solr/solr.xml" "$NODE3/"
"$SOLR" start --solr-home "$(winpath "$NODE3")" -p 8987 -z localhost:9983

echo "=== 4. Collections API: create, add replica, inspect, turn off schemaless ==="
"$PY" "$(winpath "$HERE/cloud.py")"
echo "Done (ex6)"
# Restart commands from the tutorial (after a "stop --all"):
#   bin/solr restart -p 8983 --solr-home example/cloud/node1/solr
#   bin/solr restart -p 7574 -z localhost:9983 --solr-home example/cloud/node2/solr
