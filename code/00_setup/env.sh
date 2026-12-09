#!/usr/bin/env bash
# ---------------------------------------------------------------
#  Shared environment for every exercise script.
#  Works on Linux, macOS and Windows (Git Bash, which ships with Git for Windows).
#  Usage inside a script:   source "$(dirname "$0")/../00_setup/env.sh"
#
#  Exports: PROJECT_DIR, SOLR_DIR, SOLR (launcher), JAVA_HOME (21+), PY, PYTHONPATH
#  Helpers: solr_up (is Solr answering?), winpath (path for Windows programs)
# ---------------------------------------------------------------
_ENV_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
export PROJECT_DIR="$(cd "$_ENV_DIR/../.." && pwd)"
export SOLR_VERSION="${SOLR_VERSION:-10.1.0}"

case "$(uname -s)" in
  MINGW*|MSYS*|CYGWIN*) IS_WINDOWS=1 ;;
  *)                    IS_WINDOWS=0 ;;
esac

# Paths handed to Windows programs (python.exe, solr.cmd) must look like C:\...
winpath() { if [ "$IS_WINDOWS" = 1 ]; then cygpath -w "$1"; else printf '%s' "$1"; fi; }

if [ "$IS_WINDOWS" = 1 ]; then
  # solr.cmd needs Windows' own find.exe/netstat, not Git Bash's GNU find
  export PATH="/c/Windows/System32:$PATH"
fi

# --- Python 3 with `requests` (skips the Windows Store "python3" stub) ---
PY=""
for c in python3 python; do
  if command -v "$c" >/dev/null 2>&1 && "$c" -c "import requests" >/dev/null 2>&1; then
    PY="$(command -v "$c")"; break
  fi
done
if [ -z "$PY" ]; then
  echo "[env] Python 3 with 'requests' not found -> pip install requests"
  return 1 2>/dev/null || exit 1
fi
export PY

# --- Java 21+ ------------------------------------------------------
_java_major() {
  "$1" -version 2>&1 | awk -F'"' '/version/ {split($2,a,"."); print (a[1]=="1" ? a[2] : a[1]); exit}'
}
_pick_java() {
  local c
  for c in "${JAVA_HOME:+$JAVA_HOME/bin/java}" "$(command -v java 2>/dev/null)" \
           /usr/lib/jvm/*/bin/java /opt/homebrew/opt/openjdk*/bin/java \
           /usr/local/opt/openjdk*/bin/java \
           /c/Program\ Files/Microsoft/jdk-*/bin/java.exe \
           /c/Program\ Files/Eclipse\ Adoptium/jdk-*/bin/java.exe \
           /c/Program\ Files/Java/jdk-*/bin/java.exe; do
    [ -n "$c" ] && [ -x "$c" ] || continue
    if [ "$(_java_major "$c")" -ge 21 ] 2>/dev/null; then echo "$c"; return 0; fi
  done
  if [ -x /usr/libexec/java_home ]; then                       # macOS
    c="$(/usr/libexec/java_home -v 21+ 2>/dev/null)/bin/java"
    [ -x "$c" ] && { echo "$c"; return 0; }
  fi
  return 1
}
if ! _JAVA="$(_pick_java)"; then
  echo "[env] Java 21+ not found (Solr 10 needs it). Install it, e.g.:"
  echo "      Windows:       winget install Microsoft.OpenJDK.21"
  echo "      Ubuntu/Debian: sudo apt install openjdk-21-jdk"
  echo "      macOS:         brew install openjdk@21"
  return 1 2>/dev/null || exit 1
fi
_JH="$(cd "$(dirname "$_JAVA")/.." && pwd)"
export PATH="$_JH/bin:$PATH"
export JAVA_HOME="$(winpath "$_JH")"     # solr.cmd reads JAVA_HOME as a Windows path

# --- Solr ------------------------------------------------------------
_SOLR_DIR_POSIX="$PROJECT_DIR/solr/solr-$SOLR_VERSION"
if [ "$IS_WINDOWS" = 1 ]; then SOLR="$_SOLR_DIR_POSIX/bin/solr.cmd"; else SOLR="$_SOLR_DIR_POSIX/bin/solr"; fi
export SOLR
export SOLR_DIR_POSIX="$_SOLR_DIR_POSIX"           # for bash (cd, mkdir, cp)
export SOLR_DIR="$(winpath "$_SOLR_DIR_POSIX")"   # for Python / solr.cmd
if [ "$IS_WINDOWS" = 1 ]; then
  export PYTHONPATH="$(winpath "$PROJECT_DIR/code/common")${PYTHONPATH:+;$PYTHONPATH}"
else
  export PYTHONPATH="$PROJECT_DIR/code/common${PYTHONPATH:+:$PYTHONPATH}"
fi

if [ ! -f "$SOLR" ]; then
  echo "[env] Solr not found in $_SOLR_DIR_POSIX. Run: bash code/00_setup/install_solr.sh"
  return 1 2>/dev/null || exit 1
fi
echo "[env] JAVA_HOME=$JAVA_HOME"
echo "[env] SOLR_DIR=$SOLR_DIR"

# true if Solr answers on localhost:8983
solr_up() { "$PY" "$PROJECT_DIR/code/common/solr_client.py" >/dev/null 2>&1; }
