#!/usr/bin/env bash
# Exercise 3 - Index Your Own Data (PDF, HTML, TXT, MD...) via Apache Tika
# Tutorial: https://solr.apache.org/guide/solr/latest/getting-started/tutorial-diy.html
# Difference from the tutorial: no Docker needed - the Tika server runs as a plain
# Java jar (downloads/tika-server-standard-3.4.0.jar).
HERE="$(cd "$(dirname "$0")" && pwd)"
source "$HERE/../00_setup/env.sh" || exit 1
TIKA_JAR="$PROJECT_DIR/downloads/tika-server-standard-3.4.0.jar"
PIDFILE="$PROJECT_DIR/downloads/tika.pid"
mkdir -p "$PROJECT_DIR/downloads"
if [ ! -f "$TIKA_JAR" ]; then
  echo "Downloading Tika server..."
  curl -fL -o "$TIKA_JAR" https://dlcdn.apache.org/tika/3.4.0/tika-server-standard-3.4.0.jar || exit 1
fi

echo "=== 1. Start the external Tika server on port 9998 (background) ==="
if curl -s -m 3 http://localhost:9998/tika >/dev/null; then
  echo "Tika already running"
else
  nohup java -jar "$(winpath "$TIKA_JAR")" --port 9998 > "$PROJECT_DIR/downloads/tika.log" 2>&1 &
  echo $! > "$PIDFILE"
  for _ in $(seq 1 30); do curl -s -m 2 http://localhost:9998/tika >/dev/null && break; sleep 2; done
  echo "Tika started (PID $(cat "$PIDFILE"), log: downloads/tika.log)"
fi
# Docker equivalent from the tutorial:
#   docker run --rm -p 9998:9998 --name tika -d apache/tika:3.2.3.0-full

echo "=== 2. Restart BOTH cluster nodes with the extraction module enabled ==="
"$SOLR" stop --all || true
"$SOLR" start -p 8983 --solr-home "$(winpath "$SOLR_DIR_POSIX/example/cloud/node1/solr")" -Dsolr.modules=extraction
"$SOLR" start -p 7574 --solr-home "$(winpath "$SOLR_DIR_POSIX/example/cloud/node2/solr")" -z localhost:9983 -Dsolr.modules=extraction

echo "=== 3. Create our own collection ==="
"$SOLR" delete -c localDocs >/dev/null 2>&1 || true
"$SOLR" create -c localDocs --shards 2 -rf 2

echo "=== 4. Register the /update/extract handler (Config API) ==="
"$PY" "$(winpath "$HERE/diy.py")" handler

echo "=== 5. Index a folder of our own files (lecture PDF, notes, html, md) ==="
"$SOLR" post -c localDocs --filetypes pdf,html,txt,md "$(winpath "$HERE/sample_docs")"

echo "=== 6. Search, update and delete ==="
"$PY" "$(winpath "$HERE/diy.py")" demo
echo "Done (ex3)"
