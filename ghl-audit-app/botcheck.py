"""Bot check for the public form, no third party. A hidden field a human never fills, and a signed timestamp: a submit
faster than a person can type is refused. Rejected submits are never scanned, counted or costed."""
import hashlib, hmac, secrets, time

import config

_KEY = secrets.token_bytes(32)      # used when AUDIT_FORM_SECRET is unset; forms issued before a restart then need a reload
MIN_SECONDS = 4


def _key():
    s = config.get()["FORM_SECRET"]
    return s.encode() if s else _KEY


def _sig(ts):
    return hmac.new(_key(), str(ts).encode(), hashlib.sha256).hexdigest()[:32]


def issue(now=None):
    ts = int(now if now is not None else time.time())
    return f"{ts}.{_sig(ts)}"


def looks_human(form, now=None):
    if (form.get("fax") or "").strip():
        return False
    try:
        ts, sig = (form.get("ft") or "").split(".", 1)
        if not hmac.compare_digest(sig.encode(), _sig(int(ts)).encode()):
            return False
        return (now if now is not None else time.time()) - int(ts) >= MIN_SECONDS
    except ValueError:
        return False
