#!/usr/bin/env bash
# The Actions side of deploy-vm.yml: asks the VM to deploy one product at one sha over SSH (the VM runs only dom-deploy).
#   deploy-client.sh <product> <40-hex sha>
# Reads VM_DEPLOY_SSH_KEY, VM_DEPLOY_HOST (user@host) and VM_DEPLOY_KNOWN_HOSTS (the pinned host key line) from the environment.
# Any of them empty: prints "deploy not configured, skipped" and exits 0, so main stays green until Dvir adds them.
# Never prints a secret: the key goes to a 600 file in RUNNER_TEMP and is deleted on exit; output is dom-deploy's lines only.
set -euo pipefail
PRODUCT=${1:-} SHA=${2:-}
[[ "$PRODUCT" =~ ^(api|avc|ghl|letters)$ ]] && [[ "$SHA" =~ ^[0-9a-f]{40}$ ]] || { echo "usage: deploy-client.sh api|avc|ghl|letters <40-hex sha>" >&2; exit 2; }
note() { echo "$1"; [ -n "${GITHUB_STEP_SUMMARY:-}" ] && echo "$1" >>"$GITHUB_STEP_SUMMARY" || true; }
if [ -z "${VM_DEPLOY_SSH_KEY:-}" ] || [ -z "${VM_DEPLOY_HOST:-}" ] || [ -z "${VM_DEPLOY_KNOWN_HOSTS:-}" ]; then
  note "deploy not configured, skipped ($PRODUCT $SHA): the oracle-vm environment needs VM_DEPLOY_SSH_KEY, VM_DEPLOY_HOST and VM_DEPLOY_KNOWN_HOSTS"
  exit 0
fi
[[ "$VM_DEPLOY_HOST" =~ ^[A-Za-z0-9._-]+@[A-Za-z0-9.-]+$ ]] || { note "VM_DEPLOY_HOST must look like user@host"; exit 2; }
dir=$(mktemp -d "${RUNNER_TEMP:-/tmp}/vm.XXXXXX")
trap 'rm -rf "$dir"' EXIT
( umask 077; printf '%s\n' "$VM_DEPLOY_SSH_KEY" >"$dir/key"; printf '%s\n' "$VM_DEPLOY_KNOWN_HOSTS" >"$dir/known_hosts" )
set +e
ssh -i "$dir/key" -o IdentitiesOnly=yes -o BatchMode=yes -o StrictHostKeyChecking=yes -o UserKnownHostsFile="$dir/known_hosts" \
  -o ConnectTimeout=20 -o ServerAliveInterval=30 "$VM_DEPLOY_HOST" "$PRODUCT $SHA" | tee "$dir/out"
code=${PIPESTATUS[0]}
set -e
note "$(grep '^dom-deploy ' "$dir/out" | tail -n 1 || echo "dom-deploy $PRODUCT: no answer (ssh exit $code)")"
exit "$code"
