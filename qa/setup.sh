#!/usr/bin/env bash
# Idempotent QA sandbox setup: npm ci (root and chrome-ext/), python venv with every product's requirements, playwright chromium.
# Needs network (package registries only). Safe to re-run; skips what is already done (stamp files).
set -euo pipefail
QA="$(cd "$(dirname "$0")" && pwd)"; ROOT="$(cd "$QA/.." && pwd)"
cd "$ROOT"

# 1. node deps + build of the domain API
if [ ! -d node_modules/fastify ] || [ ! -f "$QA/.node-stamp" ] || [ package-lock.json -nt "$QA/.node-stamp" ]; then
  echo "[setup] npm ci"; npm ci --no-audit --no-fund && touch "$QA/.node-stamp"
fi

# 2. python venv
PY="${QA_PYTHON:-}"
if [ -z "$PY" ]; then
  for c in python3.13 python3.12 python3.14 python3.11 python3; do command -v "$c" >/dev/null 2>&1 && { PY="$c"; break; }; done
fi
[ -d "$QA/.venv" ] || { echo "[setup] venv with $PY"; "$PY" -m venv "$QA/.venv"; }
VPY="$QA/.venv/bin/python"
REQ_HASH="$(cat ai-visibility-check/requirements.txt ghl-app/requirements.txt apify-actors/*/requirements.txt "$QA/requirements.txt" 2>/dev/null | shasum | cut -c1-16)"
if [ ! -f "$QA/.venv/.req-$REQ_HASH" ]; then
  echo "[setup] pip install"
  "$VPY" -m pip install -q --upgrade pip
  "$VPY" -m pip install -q -r "$QA/requirements.txt"
  "$VPY" -m pip install -q -r ai-visibility-check/requirements.txt || {
    echo "[setup] AVC requirements failed as a whole; retrying without psycopg"
    grep -v '^psycopg' ai-visibility-check/requirements.txt > "$QA/.venv/avc-req.txt"; "$VPY" -m pip install -q -r "$QA/.venv/avc-req.txt"; }
  if ! "$VPY" -m pip install -q -r ghl-app/requirements.txt; then
    echo "[setup] ghl-app requirements failed; retrying without psycopg"
    grep -v '^psycopg' ghl-app/requirements.txt > "$QA/.venv/ghl-req.txt"; "$VPY" -m pip install -q -r "$QA/.venv/ghl-req.txt"
  fi
  for r in apify-actors/*/requirements.txt; do "$VPY" -m pip install -q -r "$r" || echo "[setup] WARN: $r failed"; done
  rm -f "$QA"/.venv/.req-*; touch "$QA/.venv/.req-$REQ_HASH"
fi

# 3. chrome-ext deps (its tests need them)
if [ ! -f "$QA/.chrome-ext-stamp" ] || [ chrome-ext/package-lock.json -nt "$QA/.chrome-ext-stamp" ]; then
  echo "[setup] npm ci in chrome-ext"; (cd chrome-ext && npm ci --no-audit --no-fund) && touch "$QA/.chrome-ext-stamp"
fi

# 4. playwright chromium: a preinstalled browser (QA_CHROMIUM, or the cloud image's /opt/pw-browsers) skips the download
if [ -z "${QA_CHROMIUM:-}" ]; then
  for c in /opt/pw-browsers/chromium-*/chrome-linux*/chrome /opt/pw-browsers/chromium; do [ -x "$c" ] && [ -f "$c" ] && { QA_CHROMIUM="$c"; break; }; done
fi
if [ -n "${QA_CHROMIUM:-}" ] && [ -x "$QA_CHROMIUM" ]; then
  echo "[setup] using preinstalled chromium; run with QA_CHROMIUM=$QA_CHROMIUM"; touch "$QA/.venv/.pw-done"
fi
if [ ! -f "$QA/.venv/.pw-done" ]; then
  echo "[setup] playwright install chromium"
  if [ "$(uname)" = "Linux" ]; then "$VPY" -m playwright install --with-deps chromium || "$VPY" -m playwright install chromium
  else "$VPY" -m playwright install chromium; fi
  touch "$QA/.venv/.pw-done"
fi

# 5. QA keypair for GHL Ed25519 webhooks (private key stays in qa/.state/keys, never committed)
mkdir -p "$QA/.state/keys"
if [ ! -f "$QA/.state/keys/ghl_ed25519_private.pem" ]; then
  "$VPY" "$QA/lib/genkeys.py" "$QA/.state/keys"
fi
echo "[setup] ok"
