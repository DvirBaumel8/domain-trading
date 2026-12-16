#!/usr/bin/env bash
# Undo apply.sh: restore the newest Caddyfile backup made by it, validate, reload, then stop the test instance.
#   bash rollback.sh            # Gavriel, as root. Production (/opt/avc, avc-app-1) is not touched.
set -euo pipefail
CADDY=/opt/ghl/Caddyfile
CADDY_CT=ghl-caddy-1
BAK=$(ls -1t "$CADDY".bak-pre-avc-test-* 2>/dev/null | head -n1 || true)
if [ -n "$BAK" ]; then
  docker cp "$BAK" "$CADDY_CT:/tmp/Caddyfile.rollback"
  docker exec "$CADDY_CT" caddy validate --config /tmp/Caddyfile.rollback --adapter caddyfile
  cat "$BAK" > "$CADDY"
  docker exec "$CADDY_CT" caddy reload --config /etc/caddy/Caddyfile --adapter caddyfile
  echo "caddy: restored $BAK"
else
  echo "caddy: no apply.sh backup found; unchanged"
fi
docker compose -p avc-test -f /opt/avc-test/compose.yml down || true
echo "test instance stopped (volume avc-test-data kept; remove it with: docker volume rm avc-test_avc-test-data)"
echo "production /health: $(curl -s -o /dev/null -w '%{http_code}' https://check.answertrackerai.com/health) (want 200)"
