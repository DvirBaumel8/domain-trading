#!/usr/bin/env bash
# GHL App 1 on the Oracle VM, SQLite layout (main after d9d1ce70). Replaces /opt/ghl/up.sh, which pulls a moving
# main and builds the old ghl-app-only layout. Install: sudo install -m 755 <repo>/ghl-app/deploy/oracle/up-sqlite.sh /opt/ghl/up-sqlite.sh
#
#   up-sqlite.sh <sha> config   check out <sha> (sparse: ghl-app + libs/py), check the merged compose config (no values printed)
#   up-sqlite.sh <sha> build    check out <sha>, build the image from the repo root with GIT_SHA=<sha>; the running app is not touched
#   up-sqlite.sh <sha> start    check out <sha>, then (re)create ONLY the app container: no build, no db, no caddy
#
# Never runs git pull, --remove-orphans or down. Never prints .env. Runbook: ghl-app/deploy/oracle/MIGRATE-PG-TO-SQLITE.md
set -euo pipefail
REPO="${GHL_REPO:-/opt/ghl/repo}"
OVERLAY="${GHL_OVERLAY:-/opt/ghl/compose.oracle.yml}"
SHA_IN="${1:-}"; ACTION="${2:-}"

case "$SHA_IN" in (*[!0-9a-f]*|"") echo "usage: $0 <sha: 7-40 lowercase hex> config|build|start" >&2; exit 2;; esac
[ "${#SHA_IN}" -ge 7 ] && [ "${#SHA_IN}" -le 40 ] || { echo "sha must be 7-40 hex characters" >&2; exit 2; }
case "$ACTION" in (config|build|start) ;; (*) echo "usage: $0 <sha> config|build|start" >&2; exit 2;; esac

git -C "$REPO" fetch --quiet origin main
git -C "$REPO" sparse-checkout add libs/py
git -C "$REPO" checkout --quiet --detach "$SHA_IN"
SHA="$(git -C "$REPO" rev-parse HEAD)"
case "$SHA" in ("$SHA_IN"*) ;; (*) echo "checkout is $SHA, not $SHA_IN" >&2; exit 1;; esac
for d in ghl-app/Dockerfile libs/py/ghl_common libs/py/opslog libs/py/aicore; do
  [ -e "$REPO/$d" ] || { echo "missing $d in $REPO (sparse checkout?)" >&2; exit 1; }
done
export GIT_SHA="$SHA"
DC=(docker compose -p ghl -f "$REPO/ghl-app/docker-compose.yml" -f "$OVERLAY")

case "$ACTION" in
  config)
    "${DC[@]}" config --format json | python3 "$REPO/ghl-app/deploy/oracle/check_config.py" "$REPO"
    ;;
  build)
    "${DC[@]}" build app
    echo "built $SHA"
    ;;
  start)
    "${DC[@]}" up -d --no-deps --no-build app
    echo "started app at $SHA"
    ;;
esac
