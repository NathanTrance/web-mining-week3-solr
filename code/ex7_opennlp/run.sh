#!/usr/bin/env bash
# Exercise 7 - Sentiment Analysis with OpenNLP (ONNX BERT model inside Solr)
# Tutorial: https://solr.apache.org/guide/solr/latest/getting-started/tutorial-opennlp.html
HERE="$(cd "$(dirname "$0")" && pwd)"
source "$HERE/../00_setup/env.sh" || exit 1
MODEL_DIR="$PROJECT_DIR/downloads/sentiment"
HF=https://huggingface.co/onnx-community/bert-base-multilingual-uncased-sentiment-ONNX

echo "=== 1. Download the model + vocabulary (once, ~170 MB) ==="
mkdir -p "$MODEL_DIR"
[ -f "$MODEL_DIR/model.onnx" ] || curl -fL -o "$MODEL_DIR/model.onnx" "$HF/resolve/main/onnx/model_quantized.onnx"
[ -f "$MODEL_DIR/vocab.txt" ]  || curl -fL -o "$MODEL_DIR/vocab.txt"  "$HF/raw/main/vocab.txt"

echo "=== 2. Restart Solr with analysis-extras module + packages, security manager off ==="
"$SOLR" stop --all || true
export SOLR_SECURITY_MANAGER_ENABLED=false
# Tutorial uses -m 4g; 2g is enough for this small demo on an 8 GB laptop.
"$SOLR" start -m 2g -Dsolr.modules=analysis-extras -Dsolr.packages.enabled=true

echo "=== 3-8. Collection, fields, FileStore upload, update processor, index, query ==="
"$PY" "$(winpath "$HERE/sentiment.py")" "$(winpath "$MODEL_DIR")"
echo "Done (ex7)"
