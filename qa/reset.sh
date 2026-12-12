#!/usr/bin/env bash
# qa/reset.sh = down + brand-new state dir (empty data for every service) + up
set -euo pipefail
D="$(dirname "$0")"
"$D/down.sh"
unset QA_STATE
"$D/up.sh"
