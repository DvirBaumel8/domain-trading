# Shared helpers for up.sh / down.sh (sourced).
QA="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
ROOT="$(cd "$QA/.." && pwd)"
VPY="$QA/.venv/bin/python"
PORT_FAKE=8900; PORT_DOMAIN=8901; PORT_AVC=8902; PORT_GHL=8903; PORT_AUDIT=8904
ALL_SERVICES="fakes domain-api avc ghl-app ghl-audit-app"
DOMAIN_TOKEN="qa-fake-domain-token-0123456789abcdef"

state_dir() {
  if [ -n "${QA_STATE:-}" ]; then echo "$QA_STATE"; elif [ -L "$QA/.state/current" ]; then (cd "$QA/.state/current" && pwd -P); fi
}

# env_for <service> <envfile|-> : prints NAME=VALUE lines for env -i (clean environment + the QA-computed ones)
base_env() {
  printf '%s\n' "PATH=$PATH" "HOME=$HOME" "TMPDIR=$QA_STATE/tmp" "LANG=C.UTF-8" "PYTHONDONTWRITEBYTECODE=1" "PYTHONUNBUFFERED=1" \
    "QA_STATE=$QA_STATE" "QA_FAKE_HOST=127.0.0.1" "QA_FAKE_PORT=$PORT_FAKE" "QA_SERVICE=$1" "PYTHONPATH=$QA/netguard" \
    "QA_FAKE_TARGETS=${QA_FAKE_TARGETS:-Bright Smile Dental,Riverbend Sample Plumbing}"
  if [ "$2" != "-" ] && [ -f "$2" ]; then grep -v '^[[:space:]]*#' "$2" | grep -v '^[[:space:]]*$' || true; fi
}

# start <name> <cwd> <envfile> <extra NAME=VALUE ...> -- command...
start_service() {
  local name="$1" cwd="$2" envfile="$3"; shift 3
  local extra=()
  while [ "$1" != "--" ]; do extra+=("$1"); shift; done; shift
  local envlines=(); while IFS= read -r l; do envlines+=("$l"); done < <(base_env "$name" "$envfile")
  (
    cd "$cwd" || exit 1
    nohup env -i "${envlines[@]}" ${extra[@]+"${extra[@]}"} "$@" >"$QA_STATE/logs/$name.log" 2>&1 </dev/null &
    echo $! >"$QA_STATE/pids/$name.pid"
  )
}

wait_http() {  # url seconds
  local url="$1" n="${2:-30}" i=0
  while [ $i -lt $((n * 4)) ]; do curl -fsS -o /dev/null --max-time 2 "$url" 2>/dev/null && return 0; sleep 0.25; i=$((i + 1)); done
  return 1
}
