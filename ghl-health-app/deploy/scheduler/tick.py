#!/usr/bin/env python3
"""One scheduler run = one POST /cron/tick to the local health app (stdlib only, loopback only).

Started every 5 minutes by health-tick.timer. The app does the due work and holds a lease, so a repeat or an overlap never
double-runs. This script never prints, logs or stores the cron secret.

Env: HEALTH_ENV_FILE (/opt/health/.env), HEALTH_TICK_URL (default http://127.0.0.1:<PORT>/cron/tick; loopback only),
HEALTH_TICK_TIMEOUT (120, max 900). Exit: 0 ok or skipped; 1 failure.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
for _p in (HERE, os.path.join(HERE, "..", "..", "..", "libs", "py")):     # ghl_common beside the script (installed) or in the repo
    if os.path.isdir(os.path.join(_p, "ghl_common")):
        sys.path.insert(0, os.path.abspath(_p))
        break
from ghl_common.tick import now_iso, parse_env_file, post_tick as _post_tick, try_lock, url_problem

SECRET_KEY = "HEALTH_CRON_SECRET"


def _interpret(status, data):
    if status == 401:
        return "fail-auth", 401, "unauthorized"
    if status == 503:
        return "fail-config", 503, "the app has no HEALTH_CRON_SECRET"
    if status != 200:
        return "fail-http", status, ""
    if not isinstance(data, dict) or not isinstance(data.get("ran"), bool):
        return "fail-body", 200, "body is not the tick summary"
    if not data["ran"]:
        return "skipped", 200, "another tick holds the lease"
    nums = " ".join(f"{k}={data[k]}" for k in ("renewed", "failed", "retried", "charged", "errors") if isinstance(data.get(k), int))
    return "ok", 200, nums


def post_tick(url, secret, timeout):
    """-> (result, status, summary). The summary is built from parsed JSON fields only."""
    return _post_tick(url, secret, timeout, _interpret)


def main():
    file_env = parse_env_file(os.environ.get("HEALTH_ENV_FILE", "/opt/health/.env"))
    secret = (os.environ.get(SECRET_KEY) or file_env.get(SECRET_KEY) or "").strip()
    port = (os.environ.get("PORT") or file_env.get("PORT") or "8093").strip()
    url = os.environ.get("HEALTH_TICK_URL") or f"http://127.0.0.1:{port}/cron/tick"
    try:
        timeout = max(1, min(900, int(os.environ.get("HEALTH_TICK_TIMEOUT") or 120)))
    except ValueError:
        timeout = 120
    lock, held = try_lock(os.environ.get("HEALTH_TICK_LOCK", "/tmp/health-tick.lock"))      # noqa: S108
    if not held:
        print(f"{now_iso()} health-tick result=skipped summary=\"previous tick still running\"")
        return 0
    if not secret:
        result, status, summary = "fail-config", None, "HEALTH_CRON_SECRET not set in the env file or environment"
    elif url_problem(url):
        result, status, summary = "fail-config", None, "refused: the tick URL must be http on a loopback address"
    else:
        result, status, summary = post_tick(url, secret, timeout)
    line = f'{now_iso()} health-tick result={result} status={status if status is not None else "-"} summary="{summary}"'
    print(line.replace(secret, "[redacted]") if secret else line)
    return 0 if result in ("ok", "skipped") else 1


if __name__ == "__main__":
    sys.exit(main())
