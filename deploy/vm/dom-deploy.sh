#!/usr/bin/env bash
# dom-deploy: the only thing the deploy key may run on the Oracle VM (Dvir, 23 Dec 2026: every push to main deploys after its tests pass).
# Installed by hand once as /usr/local/sbin/dom-deploy (root, 755); the setup steps are in docs/playbooks/vm-deploy.md.
#
#   over SSH (authorized_keys forced command):  ssh <host> "<product> <40-hex sha>"
#   on the VM as root:                          dom-deploy <product> <40-hex sha>
#
# Products: api (/opt/domain-api), avc (/opt/avc), ghl (GHL App 1, /opt/ghl), letters (/opt/letters). The sha must be a commit on origin/main.
# Steps: fetch main, skip when the product's paths did not change since the live sha, build that sha, start only that product's
# container, then check that the live commit is the new sha (loopback; ops/host-version-check.sh for avc and ghl). A failed check
# starts the previous image again and exits 1. Never writes or prints an env file, mode.env or a Caddy file; never deletes an
# image or volume; never runs `down` or --remove-orphans. Prints product, step and SHAs only; build output goes to $LOG on the VM.
# Settings: KEY=VALUE lines in /etc/dom-deploy.conf (root, 600; read, never sourced); defaults below.
set -euo pipefail
PATH=${DOM_DEPLOY_TEST_PATH:+$DOM_DEPLOY_TEST_PATH:}/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin  # the test hook: fakes first (sudo resets the env)
CONF=${DOM_DEPLOY_CONF:-/etc/dom-deploy.conf}

usage() { echo "usage: dom-deploy api|avc|ghl|letters <40-hex sha>" >&2; exit 2; }
valid() { [[ "${1:-}" =~ ^(api|avc|ghl|letters)$ ]] && [[ "${2:-}" =~ ^[0-9a-f]{40}$ ]] && [ -z "${3:-}" ]; }

# Over SSH the arguments arrive in SSH_ORIGINAL_COMMAND; check them here, then run again as root through the one sudoers line.
if [ $# -eq 0 ] && [ -n "${SSH_ORIGINAL_COMMAND:-}" ]; then
  read -r a b c <<<"$SSH_ORIGINAL_COMMAND" || true
  valid "${a:-}" "${b:-}" "${c:-}" || usage
  if [ "$(id -u)" -ne 0 ] && [ -z "${DOM_DEPLOY_TEST_PATH:-}" ]; then exec sudo -n /usr/local/sbin/dom-deploy "$a" "$b"; fi
  set -- "$a" "$b"
fi
valid "${1:-}" "${2:-}" "${3:-}" || usage
PRODUCT=$1 SHA=$2

# Settings: only known keys, values without spaces or quotes.
SRC=/opt/dom-deploy/src LOG=/var/log/dom-deploy.log LOCK=/run/dom-deploy.lock VERIFY_TRIES=24 VERIFY_WAIT=5
API_DIR=/opt/domain-api API_CONTAINER=domain-api-api-1 API_URL=http://127.0.0.1:8094
AVC_DIR=/opt/avc AVC_SERVICE= AVC_IMAGE= AVC_IMAGE_TAG=local AVC_CONTAINER=
GHL_UP=/opt/ghl/up-sqlite.sh GHL_REPO=/opt/ghl/repo GHL_IMAGE= GHL_IMAGE_TAG=latest
LETTERS_DIR=/opt/letters LETTERS_CONTAINER=letters-app-1 LETTERS_URL=http://127.0.0.1:8096
if [ -r "$CONF" ]; then
  while IFS='=' read -r k v; do
    case "$k" in
      SRC|LOG|LOCK|VERIFY_TRIES|VERIFY_WAIT|API_DIR|API_CONTAINER|API_URL|AVC_DIR|AVC_SERVICE|AVC_IMAGE|AVC_IMAGE_TAG|AVC_CONTAINER|GHL_UP|GHL_REPO|GHL_IMAGE|GHL_IMAGE_TAG|LETTERS_DIR|LETTERS_CONTAINER|LETTERS_URL)
        [[ "$v" =~ ^[A-Za-z0-9_./:@-]*$ ]] || { echo "dom-deploy: bad value for $k in $CONF" >&2; exit 2; }
        printf -v "$k" '%s' "$v" ;;
      ''|'#'*) ;;
      *) echo "dom-deploy: unknown key $k in $CONF" >&2; exit 2 ;;
    esac
  done <"$CONF"
fi

say() { echo "dom-deploy $PRODUCT: $*"; }
run() { "$@" >>"$LOG" 2>&1; }
fail() { say "FAILED: $*"; exit 1; }

exec 9>"$LOCK"
flock -w 600 9 || fail "another deploy holds the lock"

case "$PRODUCT" in
  api) PATHS=(src data shared package.json package-lock.json tsconfig.json tsconfig.build.json deploy/domain-api) ;;
  avc) PATHS=(ai-visibility-check libs/py/aicore libs/py/opslog)
       [ -n "$AVC_SERVICE" ] && [ -n "$AVC_IMAGE" ] && [ -n "$AVC_CONTAINER" ] || fail "AVC_SERVICE, AVC_IMAGE and AVC_CONTAINER must be set in $CONF" ;;
  ghl) PATHS=(ghl-app libs/py/ghl_common libs/py/opslog libs/py/aicore)
       [ -n "$GHL_IMAGE" ] || fail "GHL_IMAGE must be set in $CONF" ;;
  letters) PATHS=(letters libs/py/opslog) ;;
esac

run git -C "$SRC" fetch --quiet origin main || fail "git fetch"
git -C "$SRC" cat-file -e "$SHA^{commit}" 2>/dev/null || fail "$SHA is not a known commit"
git -C "$SRC" merge-base --is-ancestor "$SHA" origin/main || fail "$SHA is not on main"

live_sha() {
  case "$PRODUCT" in
    api) docker inspect -f '{{.Config.Image}}' "$API_CONTAINER" 2>/dev/null | sed -n 's/^domain-api://p' ;;
    letters) docker inspect -f '{{.Config.Image}}' "$LETTERS_CONTAINER" 2>/dev/null | sed -n 's/^letters://p' ;;
    avc) git -C "$AVC_DIR/repo" rev-parse HEAD 2>/dev/null ;;
    ghl) git -C "$GHL_REPO" rev-parse HEAD 2>/dev/null ;;
  esac
}
PREV=$(live_sha || true)
[[ "$PREV" =~ ^[0-9a-f]{40}$ ]] || PREV=""
if [ "$PREV" = "$SHA" ]; then say "already live at $SHA, nothing to do"; exit 0; fi
if [ -n "$PREV" ] && git -C "$SRC" cat-file -e "$PREV^{commit}" 2>/dev/null && git -C "$SRC" diff --quiet "$PREV" "$SHA" -- "${PATHS[@]}"; then
  say "skipped: no change in its paths from $PREV to $SHA"; exit 0
fi
say "deploying $SHA (live ${PREV:-unknown})"

# The live commit as the app itself reports it (loopback only); empty when unreadable.
read_live() {
  case "$PRODUCT" in
    api|letters) curl -sS -m 10 "$([ "$PRODUCT" = api ] && echo "$API_URL/health/ping" || echo "$LETTERS_URL/health")" 2>/dev/null | python3 -c 'import json,sys
try: print(json.load(sys.stdin).get("commit") or "")
except Exception: print("")' ;;
    avc|ghl)
      local hvc label
      hvc=$(mktemp); git -C "$SRC" show "$SHA:ops/host-version-check.sh" >"$hvc"
      label=$([ "$PRODUCT" = avc ] && echo avc || echo ghl-app)
      AVC_CONTAINER="$AVC_CONTAINER" bash "$hvc" 2>/dev/null | sed -n "s/^$label: .*sha=\([0-9a-f]*\).*/\1/p" | head -n 1 || true
      rm -f "$hvc" ;;
  esac
}
verify() { # sha: the live commit must be a prefix of it (AVC reports a short sha)
  local want=$1 got i
  for ((i = 0; i < VERIFY_TRIES; i++)); do
    got=$(read_live || true)
    if [ ${#got} -ge 7 ] && [ "${want#"$got"}" != "$want" ]; then say "live commit $got"; return 0; fi
    sleep "$VERIFY_WAIT"
  done
  say "live commit is ${got:-unreadable}, expected $want"; return 1
}

has_image() { docker image inspect "$1" >/dev/null 2>&1; }

# api and letters: the image is tagged by sha and built from an export of that sha.
build_sha() { # dir image dockerfile build-arg sha
  has_image "$2:$5" && return 0
  rm -rf "$1/repo.new" && mkdir -p "$1/repo.new" || return 1
  git -C "$SRC" archive "$5" | tar -x -C "$1/repo.new" || return 1
  rm -rf "$1/repo" && mv "$1/repo.new" "$1/repo" || return 1
  (cd "$1/repo" && run docker build -f "$3" --build-arg "$4=$5" -t "$2:$5" .)
}
start_sha() { # sha
  case "$PRODUCT" in
    api) (cd "$API_DIR" && DOMAIN_API_SHA=$1 run docker compose -p domain-api -f "$API_DIR/repo/deploy/domain-api/compose.yml" up -d) ;;
    letters) (cd "$LETTERS_DIR" && LETTERS_SHA=$1 run docker compose -p letters -f "$LETTERS_DIR/repo/letters/deploy/compose.yml" up -d) ;;
  esac
}

deploy() { # sha
  local s=$1
  case "$PRODUCT" in
    api) build_sha "$API_DIR" domain-api deploy/domain-api/Dockerfile RENDER_GIT_COMMIT "$s" && start_sha "$s" ;;
    letters) build_sha "$LETTERS_DIR" letters letters/Dockerfile GIT_SHA "$s" && start_sha "$s" ;;
    avc)
      run git -C "$AVC_DIR/repo" fetch --quiet origin main || return 1
      run git -C "$AVC_DIR/repo" checkout --quiet --detach "$s" || return 1
      cp "$AVC_DIR/repo/ai-visibility-check/deploy/vm/Dockerfile" "$AVC_DIR/Dockerfile" || return 1
      (cd "$AVC_DIR" && run docker compose build --build-arg "GIT_SHA=${s:0:8}" "$AVC_SERVICE" && run docker compose up -d --no-deps --no-build "$AVC_SERVICE") ;;
    ghl)
      run "$GHL_UP" "$s" build && run "$GHL_UP" "$s" start ;;
  esac
}

rollback() {
  [ -n "$PREV" ] || { say "no previous sha known, nothing to roll back to"; return 1; }
  say "rolling back to $PREV"
  case "$PRODUCT" in
    api|letters) local image; image=$([ "$PRODUCT" = api ] && echo domain-api || echo letters)
         has_image "$image:$PREV" || { say "image $image:$PREV is gone"; return 1; }
         start_sha "$PREV" ;;
    avc) run docker tag "$AVC_IMAGE:dom-prev" "$LIVE_IMAGE" && run git -C "$AVC_DIR/repo" checkout --quiet --detach "$PREV" \
           && (cd "$AVC_DIR" && run docker compose up -d --no-deps --no-build "$AVC_SERVICE") ;;
    ghl) run docker tag "$GHL_IMAGE:dom-prev" "$LIVE_IMAGE" && run "$GHL_UP" "$PREV" start ;;
  esac
  verify "$PREV" && say "rolled back to $PREV"
}

# Keep the running image under a fixed tag, so a rollback never needs a rebuild (api and letters images are already tagged by sha).
# The live tag is the one the VM's compose file names (24 Dec 2026: AVC runs as avc:local, GHL App 1 as ghl-app:latest).
# No live image under that name = no way back, so nothing is built.
case "$PRODUCT" in
  avc) LIVE_IMAGE=$AVC_IMAGE:$AVC_IMAGE_TAG ;;
  ghl) LIVE_IMAGE=$GHL_IMAGE:$GHL_IMAGE_TAG ;;
  *)   LIVE_IMAGE= ;;
esac
if [ -n "$LIVE_IMAGE" ]; then
  has_image "$LIVE_IMAGE" || fail "no image $LIVE_IMAGE to keep for a rollback; check the image settings in $CONF against docker ps"
  run docker tag "$LIVE_IMAGE" "${LIVE_IMAGE%:*}:dom-prev" || fail "could not keep $LIVE_IMAGE as dom-prev"
fi

if ! deploy "$SHA"; then
  say "build or start failed (see $LOG on the VM)"
  rollback || true
  exit 1
fi
if ! verify "$SHA"; then
  rollback || true
  exit 1
fi
say "deployed $SHA"
