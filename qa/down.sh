#!/usr/bin/env bash
# qa/down.sh: stop every service of the current state dir (pid files), plus anything still listening on the QA ports.
. "$(dirname "$0")/lib/common.sh"
S="$(state_dir || true)"
if [ -n "$S" ] && [ -d "$S/pids" ]; then
  for f in "$S"/pids/*.pid; do [ -f "$f" ] || continue; pid="$(cat "$f")"; kill "$pid" 2>/dev/null || true; done
  sleep 0.5
  for f in "$S"/pids/*.pid; do [ -f "$f" ] || continue; pid="$(cat "$f")"; kill -9 "$pid" 2>/dev/null || true; rm -f "$f"; done
fi
for p in $PORT_FAKE $PORT_DOMAIN $PORT_AVC $PORT_GHL $PORT_AUDIT; do
  pids="$(lsof -ti tcp:$p -sTCP:LISTEN 2>/dev/null || true)"; [ -n "$pids" ] && kill $pids 2>/dev/null || true
done
echo "qa services stopped"
