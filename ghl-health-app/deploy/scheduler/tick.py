#!/usr/bin/env python3
"""One scheduler run = one POST /cron/tick to the local health app (stdlib only, loopback only).

Started every 5 minutes by health-tick.timer. The app does the due work and holds a lease, so a repeat or an overlap never
double-runs. This script never prints, logs or stores the cron secret.

Env: HEALTH_ENV_FILE (/opt/health/.env), HEALTH_TICK_URL (default http://127.0.0.1:<PORT>/cron/tick; loopback only),
HEALTH_TICK_TIMEOUT (120, max 900). Exit: 0 ok or skipped; 1 failure.
"""
import datetime
import fcntl
import http.client
import ipaddress
import json
import os
import sys
import urllib.parse

SECRET_KEY = "HEALTH_CRON_SECRET"


def now_iso():
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def parse_env_file(path):
    """KEY=VALUE lines; comments and blank lines skipped, an optional `export ` and matching quotes stripped. Read, never sourced."""
    out = {}
    try:
        with open(path, encoding="utf-8") as f:
            lines = f.read().splitlines()
    except OSError:
        return out
    for line in lines:
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        if line.startswith("export "):
            line = line[len("export "):].lstrip()
        key, _, val = line.partition("=")
        key, val = key.strip(), val.strip()
        if len(val) >= 2 and val[0] == val[-1] and val[0] in "'\"":
            val = val[1:-1]
        if key:
            out[key] = val
    return out


def is_loopback(host):
    if host and host.lower() == "localhost":
        return True
    try:
        return ipaddress.ip_address(host or "").is_loopback
    except ValueError:
        return False


def post_tick(url, secret, timeout):
    """-> (result, status, summary). The summary is built from parsed JSON fields only."""
    u = urllib.parse.urlsplit(url)
    conn = http.client.HTTPConnection(u.hostname, u.port, timeout=timeout)
    try:
        conn.request("POST", u.path or "/", headers={"X-Cron-Secret": secret, "Content-Length": "0"})
        resp = conn.getresponse()
        raw = resp.read(1 << 20)
    except TimeoutError:
        return "fail-timeout", None, f"no answer within {timeout}s"
    except (OSError, http.client.HTTPException, ValueError) as e:
        return "fail-conn", None, type(e).__name__
    finally:
        conn.close()
    try:
        data = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, ValueError):
        data = None
    if resp.status == 401:
        return "fail-auth", 401, "unauthorized"
    if resp.status == 503:
        return "fail-config", 503, "the app has no HEALTH_CRON_SECRET"
    if resp.status != 200:
        return "fail-http", resp.status, ""
    if not isinstance(data, dict) or not isinstance(data.get("ran"), bool):
        return "fail-body", 200, "body is not the tick summary"
    if not data["ran"]:
        return "skipped", 200, "another tick holds the lease"
    nums = " ".join(f"{k}={data[k]}" for k in ("renewed", "failed", "retried", "charged", "errors") if isinstance(data.get(k), int))
    return "ok", 200, nums


def main():
    file_env = parse_env_file(os.environ.get("HEALTH_ENV_FILE", "/opt/health/.env"))
    secret = (os.environ.get(SECRET_KEY) or file_env.get(SECRET_KEY) or "").strip()
    port = (os.environ.get("PORT") or file_env.get("PORT") or "8093").strip()
    url = os.environ.get("HEALTH_TICK_URL") or f"http://127.0.0.1:{port}/cron/tick"
    try:
        timeout = max(1, min(900, int(os.environ.get("HEALTH_TICK_TIMEOUT") or 120)))
    except ValueError:
        timeout = 120
    u = urllib.parse.urlsplit(url)
    try:
        u.port
        bad = u.scheme != "http" or not is_loopback(u.hostname)
    except ValueError:
        bad = True
    lock_path = os.environ.get("HEALTH_TICK_LOCK", "/tmp/health-tick.lock")      # noqa: S108
    try:
        lock = open(lock_path, "a+")
        fcntl.flock(lock.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        print(f"{now_iso()} health-tick result=skipped summary=\"previous tick still running\"")
        return 0
    except OSError:
        pass
    if not secret:
        result, status, summary = "fail-config", None, "HEALTH_CRON_SECRET not set in the env file or environment"
    elif bad:
        result, status, summary = "fail-config", None, "refused: the tick URL must be http on a loopback address"
    else:
        result, status, summary = post_tick(url, secret, timeout)
    line = f'{now_iso()} health-tick result={result} status={status if status is not None else "-"} summary="{summary}"'
    print(line.replace(secret, "[redacted]") if secret else line)
    return 0 if result in ("ok", "skipped") else 1


if __name__ == "__main__":
    sys.exit(main())
