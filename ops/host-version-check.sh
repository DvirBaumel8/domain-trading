#!/usr/bin/env bash
# CR-live-manifest-and-drift-check-2026-12-19, Part B.3: the deployed SHAs that CI cannot read, read on the VM by Gavriel.
# Read-only: GETs on loopback only. Prints one line per app with app, version and sha (hex only) and nothing else.
# The cron secrets are read from the env files inside this script, sent to curl on stdin (never on a command line), never
# printed, and unset after use. Report the printed lines back; DOM copies the SHAs into ops/live-manifest.json.
#
#   sudo bash ops/host-version-check.sh
#
# Settings (environment, all optional):
#   AVC_CONTAINER   the AVC container name; /health/full is read inside it (docker exec), as in deploy/GO-LIVE.md
#   AVC_FULL_URL    instead of AVC_CONTAINER: a loopback URL of /health/full (it answers only a loopback request with no proxy header)
#   GHL_URL         App 1 base, default http://127.0.0.1:8080;   GHL_ENV_FILE,   default /opt/ghl/.env   (GHL_CRON_SECRET)
#   AUDIT_URL       App 2 base, default http://127.0.0.1:8090;   AUDIT_ENV_FILE, default /opt/audit/.env (AUDIT_CRON_SECRET)
# Exit 0 when every app answered, 1 when any line says "unreadable".
set -u
GHL_URL=${GHL_URL:-http://127.0.0.1:8080}
GHL_ENV_FILE=${GHL_ENV_FILE:-/opt/ghl/.env}
AUDIT_URL=${AUDIT_URL:-http://127.0.0.1:8090}
AUDIT_ENV_FILE=${AUDIT_ENV_FILE:-/opt/audit/.env}
status=0

# Prints only the allowed keys of a JSON answer, each value cut to a safe shape (a SHA must be hex).
pick() {
  python3 -c '
import json, re, sys
label, keys = sys.argv[1], sys.argv[2].split(",")
try:
    d = json.loads(sys.stdin.read() or "null")
except ValueError:
    d = None
if not isinstance(d, dict):
    print(f"{label}: unreadable (not a JSON object)"); sys.exit(1)
out = []
for k in keys:
    v = d.get(k)
    v = v if isinstance(v, str) else "unknown"
    v = v if (re.fullmatch(r"[0-9a-f]{7,40}", v) if k.endswith("sha") else re.fullmatch(r"[\w .:-]{1,60}", v)) else "unknown"
    out.append(f"{k}={v}")
print(label + ": " + " ".join(out))' "$1" "$2"
}

loopback() { [[ "$1" =~ ^http://(127\.0\.0\.1|localhost|\[::1\])(:[0-9]+)?(/|$) ]]; }

# Reads NAME=value from an env file without printing it (quotes trimmed; the last line wins).
secret_from() {
  [ -r "$1" ] || return 1
  sed -n "s/^$2=//p" "$1" | tail -n 1 | sed -e 's/^["'\'']//' -e 's/["'\'']$//'
}

# AVC: /health/full, git_sha only.
if [ -n "${AVC_CONTAINER:-}" ]; then
  if ! docker exec "$AVC_CONTAINER" python3 -c "import urllib.request;print(urllib.request.urlopen('http://localhost:8080/health/full',timeout=10).read().decode())" 2>/dev/null | pick avc git_sha; then status=1; fi
elif [ -n "${AVC_FULL_URL:-}" ]; then
  if ! loopback "$AVC_FULL_URL"; then echo "avc: unreadable (refused: not a loopback URL)"; status=1
  elif ! curl -sS -m 10 "$AVC_FULL_URL" 2>/dev/null | pick avc git_sha; then status=1; fi
else
  echo "avc: unreadable (set AVC_CONTAINER to the AVC container name)"; status=1
fi

# GHL App 1 and App 2: /api/ops/version with the cron bearer.
ops_version() { # label base env-file secret-name
  local label=$1 base=$2 file=$3 name=$4 s code body
  if ! loopback "$base"; then echo "$label: unreadable (refused: not a loopback URL)"; return 1; fi
  s=$(secret_from "$file" "$name") || s=""
  if [ -z "$s" ]; then echo "$label: unreadable ($name not found in its env file)"; return 1; fi
  body=$(printf 'Authorization: Bearer %s\n' "$s" | curl -sS -m 10 -H @- -w '\n%{http_code}' "${base%/}/api/ops/version" 2>/dev/null)
  unset s
  code=${body##*$'\n'}
  body=${body%$'\n'*}
  if [ "$code" != "200" ]; then echo "$label: unreadable (HTTP ${code:-none})"; return 1; fi
  printf '%s' "$body" | pick "$label" app,version,sha
}
ops_version ghl-app "$GHL_URL" "$GHL_ENV_FILE" GHL_CRON_SECRET || status=1
ops_version ghl-audit-app "$AUDIT_URL" "$AUDIT_ENV_FILE" AUDIT_CRON_SECRET || status=1
exit $status
