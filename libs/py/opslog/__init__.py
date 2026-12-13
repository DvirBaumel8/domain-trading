"""opslog: one structured log line for every Python product. Stdlib only. Edit only here.

    import opslog
    opslog.configure("ghl-app")                      # once, at import of the product's entry module
    opslog.log("vendor_call_failed", "warning", status=403, path="/oauth/token")
    opslog.alert("charge_unposted", "Scan 12 not charged", sender=post_to_webhook, scan_id=12)

Each call writes ONE JSON line to stderr: {"ts" (ISO 8601 UTC), "product", "event" (stable snake_case code), "level", ...fields}.
Levels: debug, info, warning, error, alert. Redaction (always on): a field whose name contains key, token, secret, password,
authorization or email is replaced by "[redacted]"; in any value, a bearer token becomes "Bearer [redacted]" and an email address
"[email]". opslog never sends anything: `alert` logs at level "alert" and calls the sender the product hands it (its own webhook or
outbox code), if any. `logger=` routes the line through a named stdlib logger, so a product keeps its logger name."""
import datetime, json, logging, os, re, sys

LEVELS = {"debug": logging.DEBUG, "info": logging.INFO, "warning": logging.WARNING, "error": logging.ERROR, "alert": logging.CRITICAL}
SENSITIVE_NAMES = ("key", "token", "secret", "password", "authorization", "email")
MASK = "[redacted]"
MAX_VALUE = 500
_BEARER = re.compile(r"(?i)\bbearer\s+[A-Za-z0-9._~+/=-]+")
_EMAIL = re.compile(r"[^\s@\"'<>]+@[^\s@\"'<>]+\.[^\s@\"'<>]+")
_CODE = re.compile(r"[^a-z0-9]+")
_RESERVED = ("ts", "product", "event", "level")
_product = os.environ.get("OPSLOG_PRODUCT", "").strip() or "unknown"


def configure(product):
    """Names the product in every line (call once)."""
    global _product
    _product = str(product).strip() or "unknown"


def _clean_value(v, depth=0):
    if isinstance(v, str):
        v = _EMAIL.sub("[email]", _BEARER.sub("Bearer " + MASK, v))
        return v if len(v) <= MAX_VALUE else v[:MAX_VALUE] + "..."
    if isinstance(v, (bool, int, float)) or v is None:
        return v
    if depth < 3 and isinstance(v, dict):
        return redact(v, depth + 1)
    if depth < 3 and isinstance(v, (list, tuple, set)):
        return [_clean_value(x, depth + 1) for x in v]
    return _clean_value(str(v), depth + 1)


def redact(fields, depth=0):
    """A copy of `fields` with sensitive names masked and sensitive-looking values scrubbed."""
    out = {}
    for k, v in fields.items():
        name = str(k)
        out[name] = MASK if any(s in name.lower() for s in SENSITIVE_NAMES) else _clean_value(v, depth)
    return out


def code(event):
    """A stable snake_case event code."""
    return _CODE.sub("_", str(event).strip().lower()).strip("_") or "unknown"


def line(event, level="info", /, **fields):
    """The JSON line (no newline) `log` writes."""
    level = level if level in LEVELS else "info"
    safe = {(("f_" + k) if k in _RESERVED else k): v for k, v in redact(fields).items()}
    rec = {"ts": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z"),
           "product": _product, "event": code(event), "level": level, **safe}
    return json.dumps(rec, ensure_ascii=True, default=str)


class _Stderr:
    """Writes to whatever sys.stderr is at the time of the call (redirects and tests keep working)."""
    def write(self, s):
        sys.stderr.write(s)

    def flush(self):
        try:
            sys.stderr.flush()
        except Exception:      # noqa: BLE001
            pass


def _logger(name):
    lg = logging.getLogger(name)
    if not any(getattr(h, "_opslog", False) for h in lg.handlers):
        h = logging.StreamHandler(_Stderr())
        h.setFormatter(logging.Formatter("%(message)s"))
        h._opslog = True
        lg.addHandler(h)
        if lg.level == logging.NOTSET:
            lg.setLevel(logging.INFO)
    return lg


def log(event, level="info", /, logger=None, **fields):
    """Writes one JSON line to stderr. Never raises."""
    try:
        lvl = level if level in LEVELS else "info"
        _logger(logger or "opslog").log(LEVELS[lvl], line(event, lvl, **fields))
    except Exception:      # noqa: BLE001
        pass


def alert(event, text, /, sender=None, logger=None, **fields):
    """Logs at level "alert". `sender`, when given, is the product's own delivery function: sender(text) -> its result. A sender that
    raises is logged by exception type and gives False; opslog itself never sends."""
    log(event, "alert", logger=logger, text=text, **fields)
    if sender is None:
        return None
    try:
        return sender(text)
    except Exception as e:      # noqa: BLE001
        log("alert_send_failed", "error", logger=logger, alert_event=code(event), error=type(e).__name__)
        return False
