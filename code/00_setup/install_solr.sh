#!/usr/bin/env bash
# Download + verify (SHA-512) + extract Apache Solr into <project>/solr/
# Usage:  bash code/00_setup/install_solr.sh            # 10.1.0 (default)
#         bash code/00_setup/install_solr.sh 10.0.0     # another version
set -euo pipefail
VERSION="${1:-10.1.0}"
PROJECT_DIR="$(cd "$(dirname "$0")/../.." && pwd)"
DL="$PROJECT_DIR/downloads"; DEST="$PROJECT_DIR/solr"; TGZ="$DL/solr-$VERSION.tgz"
mkdir -p "$DL" "$DEST"

# 1. Java 21+ is mandatory for Solr 10 (we only check - installing needs sudo)
if ! java -version 2>&1 | awk -F'"' '/version/ {split($2,a,"."); exit !(a[1]>=21)}'; then
  echo "NOTE: the 'java' on PATH is older than 21. Solr 10 needs Java 21+ (env.sh will"
  echo "      also look for one in the usual install folders). If you have none:"
  echo "  Windows: winget install Microsoft.OpenJDK.21"
  echo "  Ubuntu/Debian: sudo apt install openjdk-21-jdk   |   macOS: brew install openjdk@21"
fi

# 2. Download: the CDN only hosts the current release; older ones are on the (slow) archive
if [ ! -f "$TGZ" ]; then
  for url in "https://dlcdn.apache.org/solr/solr/$VERSION/solr-$VERSION.tgz" \
             "https://archive.apache.org/dist/solr/solr/$VERSION/solr-$VERSION.tgz"; do
    echo "Downloading $url"
    curl -fL -o "$TGZ" "$url" && break || rm -f "$TGZ"
  done
fi
[ -f "$TGZ" ] || { echo "Download failed"; exit 1; }

# 3. Verify SHA-512 (sha512sum on Linux, shasum on macOS)
expected="$(curl -fsSL "https://archive.apache.org/dist/solr/solr/$VERSION/solr-$VERSION.tgz.sha512" | awk '{print tolower($1)}')"
if command -v sha512sum >/dev/null; then actual="$(sha512sum "$TGZ" | awk '{print $1}')"
else actual="$(shasum -a 512 "$TGZ" | awk '{print $1}')"; fi
[ "$expected" = "$actual" ] || { echo "Checksum mismatch for $TGZ"; exit 1; }
echo "SHA-512 OK"

# 4. Extract
tar -xzf "$TGZ" -C "$DEST"
echo "Solr extracted to $DEST/solr-$VERSION"
echo "Next:  bash code/00_setup/check_env.sh   then   bash code/ex0_five_minutes/run.sh"
