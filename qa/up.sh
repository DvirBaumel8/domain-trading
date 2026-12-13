#!/usr/bin/env bash
# qa/up.sh [service...]  services: fakes domain-api avc ghl-app ghl-audit-app (default all). Fresh state dir on a full start.
# Ports: fakes 8900, domain API 8901, AVC 8902, ghl-app 8903, ghl-audit-app 8904.
set -euo pipefail
. "$(dirname "$0")/lib/common.sh"
[ -x "$VPY" ] || { echo "run qa/setup.sh first" >&2; exit 1; }
WANT="${*:-$ALL_SERVICES}"

if [ -z "${QA_STATE:-}" ]; then
  if [ "$#" -gt 0 ] && [ -L "$QA/.state/current" ] && [ -d "$QA/.state/current/pids" ]; then QA_STATE="$(cd "$QA/.state/current" && pwd -P)"
  else QA_STATE="$QA/.state/$(date +%Y%m%d-%H%M%S)"; fi
fi
mkdir -p "$QA_STATE"/{logs,pids,tmp,shots}; QA_STATE="$(cd "$QA_STATE" && pwd -P)"; export QA_STATE
ln -sfn "$QA_STATE" "$QA/.state/current"
: >>"$QA_STATE/net.log"; : >>"$QA_STATE/fake-calls.jsonl"
PUB="$(cat "$QA/.state/keys/ghl_ed25519_public.b64")"
has() { case " $WANT " in *" $1 "*) return 0;; esac; return 1; }
up() { # name port healthpath
  if wait_http "http://127.0.0.1:$2$3" 40; then echo "  $1 up on http://127.0.0.1:$2"; else echo "  $1 FAILED to start; see $QA_STATE/logs/$1.log" >&2; tail -20 "$QA_STATE/logs/$1.log" >&2; exit 1; fi
}
for p in $PORT_FAKE $PORT_DOMAIN $PORT_AVC $PORT_GHL $PORT_AUDIT; do :; done

if has fakes; then
  start_service fakes "$QA/fakes" - -- "$VPY" server.py --port $PORT_FAKE
  up fakes $PORT_FAKE /__qa/health
fi

if has domain-api; then
  (cd "$ROOT" && npm run build --silent) >"$QA_STATE/logs/domain-build.log" 2>&1 || { echo "domain build failed" >&2; cat "$QA_STATE/logs/domain-build.log" >&2; exit 1; }
  D="$QA_STATE/domain-api"; mkdir -p "$D/data"
  cp -R "$ROOT/dist" "$D/dist"; cp "$ROOT/package.json" "$D/package.json"; cp "$ROOT/data/state.json" "$D/data/state.json"
  ln -sfn "$ROOT/node_modules" "$D/node_modules"
  HASH="$(printf %s "$DOMAIN_TOKEN" | shasum -a 256 | cut -d' ' -f1)"
  printf '{ "qa-bot": "%s" }\n' "$HASH" >"$D/data/access.json"       # the repo's data/access.json is never touched
  start_service domain-api "$D" "$QA/env/domain-api.env" "PORT=$PORT_DOMAIN" "HOST=127.0.0.1" \
    "NODE_OPTIONS=--import=$QA/netguard/node-guard.mjs" -- node dist/main.js
  up domain-api $PORT_DOMAIN /health/ping
fi

if has avc; then
  A="$QA_STATE/avc"; mkdir -p "$A"/{orders,run,outbox}
  start_service avc "$ROOT/ai-visibility-check/site" "$QA/env/avc.env" "ORDERS_LOCAL_DIR=$A/orders" "AVC_RUN_DIR=$A/run" "AVC_OUTBOX_DIR=$A/outbox" \
    "AIVIS_PUBLIC_BASE_URL=http://127.0.0.1:$PORT_AVC" -- "$VPY" server.py --host 127.0.0.1 --port $PORT_AVC
  up avc $PORT_AVC /health
fi

if has ghl-app; then
  G="$QA_STATE/ghl-app"; mkdir -p "$G"
  # seed: sample business "sample-austin-plumber" (Pro, 8 weekly runs, 4 engines) from the product's own tools/seed_sample.py (no network)
  (cd "$ROOT/ghl-app" && env -i PATH="$PATH" HOME="$HOME" TMPDIR="$QA_STATE/tmp" PYTHONDONTWRITEBYTECODE=1 "$VPY" tools/seed_sample.py "$G/seed" >"$QA_STATE/logs/ghl-seed.log" 2>&1 </dev/null) \
    && cp "$G/seed/preview.db" "$G/ghl-app.db" || echo "  WARN: ghl-app seed failed (see logs/ghl-seed.log); chart scenarios will fail" >&2
  start_service ghl-app "$ROOT/ghl-app" "$QA/env/ghl-app.env" "DATABASE_URL=sqlite:///$G/ghl-app.db" "GHL_WEBHOOK_ED25519_KEYS=$PUB" \
    "GHL_PUBLIC_URL=http://127.0.0.1:$PORT_GHL" -- "$VPY" app.py --host 127.0.0.1 --port $PORT_GHL
  up ghl-app $PORT_GHL /health
fi

if has ghl-audit-app; then
  T="$QA_STATE/ghl-audit-app"; mkdir -p "$T"
  start_service ghl-audit-app "$ROOT/ghl-audit-app" "$QA/env/ghl-audit-app.env" "AUDIT_DB=$T/audit-app.db" "AUDIT_BASE_URL=http://127.0.0.1:$PORT_AUDIT" \
    "AUDIT_WEBHOOK_ED25519_KEYS=$PUB" -- "$VPY" app.py --host 127.0.0.1 --port $PORT_AUDIT
  up ghl-audit-app $PORT_AUDIT /health
fi

# services.json: what is running, urls, fake tokens (all fake), state dir
"$VPY" - <<PY
import json, os, glob
st = os.environ["QA_STATE"]
pids = {os.path.basename(p)[:-4]: int(open(p).read()) for p in glob.glob(st + "/pids/*.pid")}
urls = {"fakes": "http://127.0.0.1:$PORT_FAKE", "domain-api": "http://127.0.0.1:$PORT_DOMAIN", "avc": "http://127.0.0.1:$PORT_AVC",
        "ghl-app": "http://127.0.0.1:$PORT_GHL", "ghl-audit-app": "http://127.0.0.1:$PORT_AUDIT"}
json.dump({"state_dir": st, "pids": pids, "urls": {k: v for k, v in urls.items() if k in pids},
           "fake_tokens": {"domain_api": "$DOMAIN_TOKEN"}}, open(st + "/services.json", "w"), indent=1)
PY
echo "state: $QA_STATE   (symlink qa/.state/current)"
