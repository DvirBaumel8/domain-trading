#!/usr/bin/env bash
# Start (or update) the AVC TEST instance on the VM and add its Caddy site block. Gavriel runs it as root, with Dvir's yes.
#   bash apply.sh <signed-off 40-char commit sha>
# Never touches /opt/avc, /opt/avc/repo, /opt/avc/.env, /opt/avc/mode.env or the production site blocks. Prints names only.
# Needs, before the first run: /opt/avc-test/mode.env (root-owned, chmod 600, names in mode.env.example), DNS live.
set -euo pipefail
SHA="${1:-}"
HOST=test.check.answertrackerai.com
VM_IP=92.4.213.108
DIR=/opt/avc-test
CADDY=/opt/ghl/Caddyfile
CADDY_CT=ghl-caddy-1
REPO_URL=https://github.com/DvirBaumel8/domain-trading.git
die() { echo "STOP: $*" >&2; exit 1; }

[[ "$SHA" =~ ^[0-9a-f]{40}$ ]] || die "give the signed-off commit as 40 hex characters"
[ "$(id -u)" = 0 ] || die "run as root"
[ "$(dig +short "$HOST" | tail -n1)" = "$VM_IP" ] || die "DNS: $HOST does not point at $VM_IP yet"
[ -f "$DIR/mode.env" ] || die "$DIR/mode.env is missing (names: mode.env.example)"
[ "$(stat -c '%a %U' "$DIR/mode.env")" = "600 root" ] || die "$DIR/mode.env must be owned by root with mode 600"
for k in ORDERS_GITHUB_TOKEN ORDERS_REPO POLAR_ACCESS_TOKEN POLAR_TOKEN POLAR_API_TOKEN OPENAI_API_KEY ANTHROPIC_API_KEY \
         GEMINI_API_KEY ALERT_GITHUB_TOKEN; do
  grep -qE "^${k}=." "$DIR/mode.env" && die "$DIR/mode.env holds the production-only name $k; remove it"
done
grep -qE '^AIVIS_TEST_MODE=1$' "$DIR/mode.env" || die "$DIR/mode.env must say AIVIS_TEST_MODE=1"
grep -qE '^AVC_TEST_INSTANCE=1$' "$DIR/mode.env" || die "$DIR/mode.env must say AVC_TEST_INSTANCE=1"

PROD_BEFORE=$(docker exec avc-app-1 python3 -c "import json,urllib.request;print(json.load(urllib.request.urlopen('http://127.0.0.1:8080/health/full',timeout=5))['git_sha'])")
echo "production git_sha before: $PROD_BEFORE"

# 1. the source of the signed-off commit, from the public repo (git archive, like avc-preview); /opt/avc/repo is not used
TMP=$(mktemp -d)
git clone -q --filter=blob:none --no-checkout "$REPO_URL" "$TMP/src"
git -C "$TMP/src" cat-file -e "$SHA^{commit}" || die "commit $SHA not found on the public repo"
rm -rf "$DIR/repo" && mkdir -p "$DIR/repo"
git -C "$TMP/src" archive "$SHA" | tar -x -C "$DIR/repo"
rm -rf "$TMP"
cp "$DIR/repo/ai-visibility-check/deploy/vm/Dockerfile" "$DIR/Dockerfile"
cp "$DIR/repo/ai-visibility-check/deploy/test-instance/compose.yml" "$DIR/compose.yml"

# 2. image avc-test:<sha> and the container avc-test-app-1 (network web, alias avc-test, 127.0.0.1:8083)
export GIT_SHA="$SHA"
docker compose -p avc-test -f "$DIR/compose.yml" build
docker compose -p avc-test -f "$DIR/compose.yml" up -d
ok=""
for _ in $(seq 1 30); do
  if curl -fsS -o /dev/null http://127.0.0.1:8083/health; then ok=1; break; fi
  sleep 2
done
[ -n "$ok" ] || { docker logs --tail 20 avc-test-app-1 2>&1 | grep -i "refusing" || true; die "the test instance did not answer /health (a 'refusing to start' line names the setting)"; }
docker exec avc-test-app-1 python3 -c "import json,urllib.request;d=json.load(urllib.request.urlopen('http://127.0.0.1:8080/health/full',timeout=5));print('test git_sha:',d['git_sha'],'test_mode:',d['test_mode'],'allow_paid:',d['allow_paid'])"

# 3. Caddy: back up, append the block once, validate a copy, then write in place (same inode) and reload
if ! grep -q "^$HOST {" "$CADDY"; then
  STAMP=$(date -u +%Y%m%dT%H%M%SZ)
  cp -p "$CADDY" "$CADDY.bak-pre-avc-test-$STAMP"
  NEW=$(mktemp)
  cat "$CADDY" "$DIR/repo/ai-visibility-check/deploy/test-instance/Caddyfile.block" > "$NEW"
  docker cp "$NEW" "$CADDY_CT:/tmp/Caddyfile.new"
  docker exec "$CADDY_CT" caddy validate --config /tmp/Caddyfile.new --adapter caddyfile || die "caddy validate failed; nothing changed"
  cat "$NEW" > "$CADDY"
  rm -f "$NEW"
  docker exec "$CADDY_CT" caddy reload --config /etc/caddy/Caddyfile --adapter caddyfile
  echo "caddy: block added (backup $CADDY.bak-pre-avc-test-$STAMP)"
else
  echo "caddy: the $HOST block is already there; unchanged"
fi

# 4. acceptance (Amendment 4 and A5.5)
sleep 5
code() { curl -s -o /dev/null -w '%{http_code}' "$@"; }
echo "test /health: $(code https://$HOST/health) (want 200, valid certificate)"
curl -s "https://$HOST/robots.txt" | grep -qx 'Disallow: /' && echo "test robots.txt: Disallow: / (ok)" || echo "test robots.txt: WRONG"
echo "test webhook bad signature: $(code -X POST -H 'webhook-id: x' -H 'webhook-timestamp: 1' -H 'webhook-signature: v1,bad' -d '{}' https://$HOST/api/polar/webhook) (want 401)"
curl -sI "https://$HOST/" | grep -qi '^x-robots-tag: noindex' && echo "test X-Robots-Tag: noindex (ok)" || echo "test X-Robots-Tag: MISSING"
echo "production /health: $(code https://check.answertrackerai.com/health) (want 200)"
PROD_AFTER=$(docker exec avc-app-1 python3 -c "import json,urllib.request;print(json.load(urllib.request.urlopen('http://127.0.0.1:8080/health/full',timeout=5))['git_sha'])")
[ "$PROD_AFTER" = "$PROD_BEFORE" ] && echo "production git_sha unchanged: $PROD_AFTER" || echo "production git_sha CHANGED: $PROD_BEFORE -> $PROD_AFTER"
