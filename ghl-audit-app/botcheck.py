"""Bot check for the public form, no third party. A hidden field a human never fills, and a signed timestamp: a submit
faster than a person can type is refused. Rejected submits are never scanned, counted or costed."""
import hashlib, hmac, secrets, time

import config

_KEY = secrets.token_bytes(32)      # used when AUDIT_FORM_SECRET is unset; forms issued before a restart then need a reload
MIN_SECONDS = 4


def _key():
    s = config.get()["FORM_SECRET"]
    return s.encode() if s else _KEY


MAX_SECONDS = 24 * 3600


def _sig(ts, installer=""):
    return hmac.new(_key(), f"{installer}|{ts}".encode(), hashlib.sha256).hexdigest()[:32]


def issue(now=None, installer=""):
    """A token for one installer's form: issue time plus a signature over the installer id and the time."""
    ts = int(now if now is not None else time.time())
    return f"{ts}.{_sig(ts, installer)}"


def honeypot_filled(form):
    return bool((form.get("fax") or "").strip())


def token_ok(form, now=None, installer=""):
    """True for a token issued for this installer's form, at least MIN_SECONDS and at most MAX_SECONDS ago."""
    try:
        ts, sig = (form.get("ft") or "").split(".", 1)
        if not hmac.compare_digest(sig.encode(), _sig(int(ts), installer).encode()):
            return False
        return MIN_SECONDS <= (now if now is not None else time.time()) - int(ts) <= MAX_SECONDS
    except ValueError:
        return False


def looks_human(form, now=None, installer=""):
    return not honeypot_filled(form) and token_ok(form, now, installer)
