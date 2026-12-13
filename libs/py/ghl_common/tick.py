"""Scheduler tick core shared by each app's deploy/scheduler/tick.py: env-file parser, loopback check, and one POST /cron/tick.

The app's wrapper supplies its own env names, defaults, result interpretation and (optionally) state and alerts. The cron
secret is only ever sent as the X-Cron-Secret header; nothing here prints or logs it. Stdlib only."""
import datetime, fcntl, http.client, ipaddress, json, os, socket, time, urllib.parse

CONNECT_TIMEOUT = 10


def now_iso():
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def parse_env_file(path):
    """KEY=VALUE lines; comments, blank lines and an optional `export ` are skipped; matching quotes are stripped, and an unquoted
    value loses a trailing ` # comment`. The file is read, never sourced."""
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


def is_loopback(host):
    if not host:
        return False
    if host.lower() == "localhost":
        return True
    try:
        return ipaddress.ip_address(host).is_loopback
    except ValueError:
        return False


def int_env(name, default, lo, hi):
    try:
        v = int(float(os.environ.get(name, "") or default))
    except ValueError:
        v = default
    return max(lo, min(hi, v))


def url_problem(url, allow_remote=False):
    """None when the tick URL may be used, else a short reason. Without allow_remote only http on a loopback host is allowed."""
    u = urllib.parse.urlsplit(url)
    try:
        u.port
    except ValueError:
        return "bad tick URL"
    if u.scheme not in ("http", "https") or not u.hostname:
        return "bad tick URL"
    if not allow_remote and (u.scheme != "http" or not is_loopback(u.hostname)):
        return "refused: the tick URL must be http on a loopback address"
    return None


def try_lock(primary, fallback=None):
    """Take an exclusive non-blocking lock: (file, True) held, (file or None, False) when another run holds it. The file object
    must stay referenced for the life of the process. An unwritable path falls back, then runs without a lock (None, True)."""
    for path in (primary, fallback):
        if not path:
            continue
        try:
            d = os.path.dirname(path)
            if d:
                os.makedirs(d, exist_ok=True)
            f = os.fdopen(os.open(path, os.O_RDWR | os.O_CREAT, 0o600), "r+")
        except OSError:
            continue
        try:
            fcntl.flock(f.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            return f, False
        return f, True
    return None, True


def post_tick(url, secret, total_timeout, interpret):
    """POST the url with the X-Cron-Secret header. A transport failure gives (fail-timeout|fail-conn, None, reason); otherwise
    `interpret(status, data)` (data = parsed JSON or None) gives (result, status, summary)."""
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
    try:
        data = json.loads(body.decode("utf-8"))
    except (UnicodeDecodeError, ValueError):
        data = None
    return interpret(resp.status, data)
