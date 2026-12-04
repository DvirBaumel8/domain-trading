#!/usr/bin/env python3
"""One scheduler run = one POST /cron/tick to the local app (stdlib only).

Started every 5 minutes by ghl-tick.timer (or cron). The app does due work only and every run has a unique claim,
so a repeat or an overlap never double-runs. This script never prints, logs or stores the cron secret.

Env: GHL_ENV_FILE (/opt/ghl/.env), GHL_TICK_URL, GHL_TICK_ALLOW_REMOTE, GHL_TICK_TIMEOUT (900, max 3600),
GHL_TICK_LOCK (/run/ghl-tick/lock), GHL_TICK_STATE (/var/lib/ghl-tick/state.json), GHL_TICK_ALERT_AFTER (3),
GHL_TICK_ALERT_CMD (off), GHL_TICK_LOG_FILE (off). Exit: 0 ok, ok-disabled or skipped; 1 failure; 2 failure at or
above the alert threshold.
"""
import datetime
import fcntl
import http.client
import ipaddress
import json
import logging
import os
import shlex
import socket
import subprocess
import sys
import time
import urllib.parse

SECRET_KEY = "GHL_CRON_SECRET"
CONNECT_TIMEOUT = 10
DEFAULT_TIMEOUT = 900
MAX_TIMEOUT = 3600
LOG = logging.getLogger("ghl-tick")


def _now_iso():
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def parse_env_file(path):
    """KEY=VALUE lines; comments, blank lines and an optional `export ` are skipped; matching quotes are stripped.
    The file is read, never sourced."""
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
        elif " #" in val:
            val = val.split(" #", 1)[0].rstrip()
        if key:
            out[key] = val
    return out


class Redactor:
    def __init__(self, secret):
        self.secret = secret or ""

    def __call__(self, text):
        text = str(text)
        return text.replace(self.secret, "[redacted]") if self.secret else text


def _is_loopback(host):
    if not host:
        return False
    if host.lower() == "localhost":
        return True
    try:
        return ipaddress.ip_address(host).is_loopback
    except ValueError:
        return False


def _int_env(name, default, lo, hi):
    try:
        v = int(float(os.environ.get(name, "") or default))
    except ValueError:
        v = default
    return max(lo, min(hi, v))


def _open_writable(primary, fallback, mode):
    """Open primary (creating its folder if allowed), else fallback; return (file, path) or (None, None)."""
    for path in (primary, fallback):
        try:
            d = os.path.dirname(path)
            if d:
                os.makedirs(d, exist_ok=True)
            fd = os.open(path, os.O_RDWR | os.O_CREAT, 0o600)
            return os.fdopen(fd, mode), path
        except OSError:
            continue
    return None, None


def _state_path(primary):
    for path in (primary, "/tmp/ghl-tick-state.json"):
        try:
            d = os.path.dirname(path) or "."
            os.makedirs(d, exist_ok=True)
            if os.access(d, os.W_OK):
                return path
        except OSError:
            continue
    return None


def load_state(path):
    try:
        with open(path, encoding="utf-8") as f:
            s = json.load(f)
        return {"failures": int(s.get("failures", 0)), "last_ok": s.get("last_ok")}
    except (OSError, ValueError, TypeError, AttributeError):
        return {"failures": 0, "last_ok": None}


def save_state(path, state):
    if not path:
        return
    tmp = path + ".tmp"
    try:
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(state, f)
        os.replace(tmp, path)
    except OSError:
        pass


def _clean_child_env():
    return {k: v for k, v in os.environ.items() if k != SECRET_KEY}


def run_alert(cmd, message, redact):
    if not cmd:
        return
    try:
        args = shlex.split(cmd) + [redact(message)]
        subprocess.run(args, timeout=10, env=_clean_child_env(), stdin=subprocess.DEVNULL,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False)
    except (OSError, ValueError, subprocess.SubprocessError) as e:
        LOG.warning(redact(f"{_now_iso()} ghl-tick alert hook failed: {type(e).__name__}"))


def _summary_from(data):
    """Built from parsed JSON fields only, never from the raw body or headers."""
    if not isinstance(data, dict):
        return ""
    if isinstance(data.get("error"), dict):
        code = data["error"].get("code")
        return f"error={code}" if isinstance(code, str) else ""
    if "enabled" not in data:
        return ""
    if data["enabled"] is not True:
        return "enabled=false"
    def n(key):
        v = data.get(key)
        return len(v) if isinstance(v, list) else 0
    parts = [f"enabled=true started={n('started')} skipped_trial={n('skipped_trial')} skipped_free={n('skipped_free')}"]
    for r in data.get("started") or []:
        if isinstance(r, dict):
            parts.append(f"{r.get('location_id')}:{r.get('key')}:{r.get('status')}:{r.get('cost_usd')}")
    return " ".join(parts)


def post_tick(url, secret, total_timeout):
    """Return (result, status, summary)."""
    u = urllib.parse.urlsplit(url)
    deadline = time.monotonic() + total_timeout
    conn_cls = http.client.HTTPSConnection if u.scheme == "https" else http.client.HTTPConnection
    conn = conn_cls(u.hostname, u.port, timeout=min(CONNECT_TIMEOUT, total_timeout))
    path = (u.path or "/") + (("?" + u.query) if u.query else "")
    try:
        try:
            conn.connect()
        except socket.timeout:
            return "fail-timeout", None, "connect timeout"
        except OSError as e:
            return "fail-conn", None, type(e).__name__
        sock = conn.sock
        sock.settimeout(max(0.01, deadline - time.monotonic()))
        try:
            conn.putrequest("POST", path)
            conn.putheader("X-Cron-Secret", secret)
            conn.putheader("Content-Length", "0")
            conn.endheaders()
            sock.settimeout(max(0.01, deadline - time.monotonic()))
            resp = conn.getresponse()            # the socket timeout covers what is left of the total
            body = resp.read(1 << 20)
            if time.monotonic() > deadline:
                raise socket.timeout()
        except socket.timeout:
            return "fail-timeout", None, f"no answer within {total_timeout}s"
        except ValueError:
            return "fail-conn", None, "invalid header value"
        except (OSError, http.client.HTTPException) as e:
            return "fail-conn", None, type(e).__name__
    finally:
        conn.close()
    status = resp.status
    try:
        data = json.loads(body.decode("utf-8"))
    except (UnicodeDecodeError, ValueError):
        data = None
    summary = _summary_from(data)
    if status == 401:
        return "fail-auth", status, summary or "unauthorized"
    if status != 200:
        return "fail-http", status, summary
    if not isinstance(data, dict) or not isinstance(data.get("enabled"), bool):
        return "fail-body", status, "body is not the tick summary"
    return ("ok" if data["enabled"] else "ok-disabled"), status, summary


def _line(result, status, ms, summary):
    s = (summary or "").replace('"', "'").replace("\n", " ")[:120]
    return f'{_now_iso()} ghl-tick result={result} status={status if status is not None else "-"} ms={ms} summary="{s}"'


def _emit(level, text, redact, log_file):
    text = redact(text)
    LOG.log(level, text)
    if log_file:
        try:
            with open(log_file, "a", encoding="utf-8") as f:
                f.write(text + "\n")
        except OSError:
            pass


def main():
    logging.basicConfig(stream=sys.stderr, level=logging.INFO, format="%(message)s")
    started = time.monotonic()
    file_env = parse_env_file(os.environ.get("GHL_ENV_FILE", "/opt/ghl/.env"))
    secret = (os.environ.get(SECRET_KEY) or file_env.get(SECRET_KEY) or "").strip()
    redact = Redactor(secret)
    log_file = os.environ.get("GHL_TICK_LOG_FILE", "")
    threshold = _int_env("GHL_TICK_ALERT_AFTER", 3, 1, 1000)
    total_timeout = _int_env("GHL_TICK_TIMEOUT", DEFAULT_TIMEOUT, 1, MAX_TIMEOUT)

    def ms():
        return int((time.monotonic() - started) * 1000)

    lock, _ = _open_writable(os.environ.get("GHL_TICK_LOCK", "/run/ghl-tick/lock"), "/tmp/ghl-tick.lock", "r+")
    if lock is not None:
        try:
            fcntl.flock(lock.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            _emit(logging.INFO, _line("skipped", None, ms(), "skipped: previous tick still running"), redact, log_file)
            return 0

    port = (os.environ.get("PORT") or file_env.get("PORT") or "8080").strip()
    url = os.environ.get("GHL_TICK_URL") or f"http://127.0.0.1:{port}/cron/tick"
    u = urllib.parse.urlsplit(url)
    allow_remote = os.environ.get("GHL_TICK_ALLOW_REMOTE", "") == "1"
    try:
        u.port
        bad_port = False
    except ValueError:
        bad_port = True
    if not secret:
        result, status, summary = "fail-config", None, "GHL_CRON_SECRET not set in the env file or environment"
    elif bad_port or u.scheme not in ("http", "https") or not u.hostname:
        result, status, summary = "fail-config", None, "bad tick URL"
    elif not allow_remote and (u.scheme != "http" or not _is_loopback(u.hostname)):
        result, status, summary = "fail-config", None, "refused: non-loopback URL needs GHL_TICK_ALLOW_REMOTE=1"
    else:
        result, status, summary = post_tick(url, secret, total_timeout)

    state_path = _state_path(os.environ.get("GHL_TICK_STATE", "/var/lib/ghl-tick/state.json"))
    state = load_state(state_path) if state_path else {"failures": 0, "last_ok": None}
    alert_cmd = os.environ.get("GHL_TICK_ALERT_CMD", "")
    if result in ("ok", "ok-disabled"):
        before = state["failures"]
        save_state(state_path, {"failures": 0, "last_ok": _now_iso()})
        _emit(logging.INFO, _line(result, status, ms(), summary), redact, log_file)
        if before >= threshold:
            run_alert(alert_cmd, f"ghl-tick recovered after {before} consecutive failures", redact)
        return 0
    state["failures"] += 1
    save_state(state_path, state)
    _emit(logging.WARNING, _line(result, status, ms(), summary), redact, log_file)
    if state["failures"] >= threshold:
        msg = f"ALERT: {state['failures']} consecutive tick failures, last ok {state['last_ok'] or 'never'}"
        _emit(logging.ERROR, f"{_now_iso()} ghl-tick {msg}", redact, log_file)
        if state["failures"] == threshold:
            run_alert(alert_cmd, f"ghl-tick {msg}", redact)
        return 2
    return 1


if __name__ == "__main__":
    sys.exit(main())
