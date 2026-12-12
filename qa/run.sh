#!/usr/bin/env bash
# qa/run.sh: setup check -> reset (fresh state, services up) -> scenarios -> compare -> summary. Exit 1 on regression or net violation.
# Options: --keep (leave services running afterwards), -k EXPR / paths are passed to pytest. Default: stop services at the end.
set -uo pipefail
QA="$(cd "$(dirname "$0")" && pwd)"
KEEP=0; ARGS=()
for a in "$@"; do [ "$a" = "--keep" ] && KEEP=1 || ARGS+=("$a"); done
"$QA/setup.sh" || { echo "setup failed" >&2; exit 2; }
trap '[ "$KEEP" = 1 ] || "$QA/down.sh" >/dev/null 2>&1' EXIT
"$QA/down.sh" >/dev/null 2>&1
unset QA_STATE
"$QA/up.sh" || { echo "services failed to start" >&2; exit 2; }
export QA_STATE="$(cd "$QA/.state/current" && pwd -P)"
echo "== scenarios (state $QA_STATE)"
(cd "$QA" && "$QA/.venv/bin/python" -m pytest ${ARGS[@]+"${ARGS[@]}"} 2>&1 | tee "$QA_STATE/pytest.log" | tail -40)
echo "== compare with baseline"
"$QA/.venv/bin/python" "$QA/compare.py"; RC=$?
echo "== net.log"
"$QA/.venv/bin/python" - <<PY || RC=1
import json, collections, os
rows = [json.loads(l) for l in open(os.environ["QA_STATE"] + "/net.log") if l.strip()]
c = collections.Counter((r["host"], r["action"]) for r in rows)
bad = [k for k in c if k[1] not in ("redirected", "connected-to-fake")]
print("net.log entries:", len(rows), "| refused or unexpected:", len(bad), bad[:5])
raise SystemExit(1 if bad else 0)
PY
echo "state dir: $QA_STATE   (results.json, net.log, fake-calls.jsonl, shots/, logs/)"
exit $RC
