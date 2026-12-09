#!/usr/bin/env bash
# Stop every Solr node and the Tika server started in Exercise 3.
source "$(dirname "$0")/env.sh" || exit 1
"$SOLR" stop --all || true

PIDFILE="$PROJECT_DIR/downloads/tika.pid"
if [ -f "$PIDFILE" ] && kill "$(cat "$PIDFILE")" 2>/dev/null; then
  echo "Stopped Tika server (PID $(cat "$PIDFILE"))"
fi
rm -f "$PIDFILE"
# Fallback: Tika started from another terminal
if curl -s -m 2 http://localhost:9998/tika >/dev/null; then
  if [ "$IS_WINDOWS" = 1 ]; then
    for pid in $(netstat -ano | awk '$2 ~ /:9998$/ && $4 == "LISTENING" {print $5}' | sort -u); do
      taskkill //PID "$pid" //F >/dev/null && echo "Stopped Tika server (PID $pid)"
    done
  else
    pkill -f tika-server-standard && echo "Stopped Tika server"
  fi
fi
