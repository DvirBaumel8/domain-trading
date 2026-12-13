"""HighLevel webhook verification (Ed25519 with an RSA fallback) and replay protection.

Replay protection is a timestamp window (stale or future-dated payloads are refused; FUTURE_SKEW seconds of clock drift are
allowed) plus a one-time claim of the webhook id, or of the hash of the signed body when there is no id. The claim goes through
an injected store: `claim(key) -> bool` (False = already seen) and `unclaim(key)` (so a failed handler lets HighLevel retry)."""
import base64, datetime, hashlib, hmac, re

ED25519_HEADER = "X-GHL-Signature"
RSA_HEADER = "X-WH-Signature"
FUTURE_SKEW = 60                # seconds a webhook timestamp may be ahead of our clock

# HighLevel's published Ed25519 webhook keys (SPKI DER, base64).
PUBLISHED_ED25519_KEYS = (
    "MCowBQYDK2VwAyEAzhX2Zu2n99HuGVhwjXS13e9gkypdaI/p6YN8XLpFLOY=",
    "MCowBQYDK2VwAyEAi2HR1srL4o18O8BRa7gVJY7G7bupbN3H9AwJrHCDiOg=",
)
_PEM = r"-----BEGIN PUBLIC KEY-----.*?-----END PUBLIC KEY-----"


def load_ed25519_keys(raw="", published=PUBLISHED_ED25519_KEYS):
    """Usable Ed25519 public key objects from `raw` (PEM blocks and/or bare base64 SPKI, comma separated); the published keys
    when `raw` is blank. Invalid entries are skipped. [] when `cryptography` is missing."""
    try:
        from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
        from cryptography.hazmat.primitives.serialization import load_der_public_key, load_pem_public_key
    except ImportError:
        return []
    raw = raw or ""
    if raw.strip():
        entries = re.findall(_PEM, raw, re.S)
        entries += [e.strip() for e in re.sub(_PEM, "", raw, flags=re.S).split(",") if e.strip()]
    else:
        entries = list(published)
    keys = []
    for e in entries:
        try:
            k = load_pem_public_key(e.encode()) if e.startswith("-----BEGIN") else load_der_public_key(base64.b64decode("".join(e.split()), validate=True))
        except Exception:
            continue
        if isinstance(k, Ed25519PublicKey):
            keys.append(k)
    return keys


def verify_ed25519(body, signature_b64, keys):
    """Ed25519 over the raw body (X-GHL-Signature) against any of the public key objects."""
    try:
        sig = base64.b64decode(signature_b64 or "", validate=True)
    except Exception:
        return False
    for key in keys:
        try:
            key.verify(sig, body)
            return True
        except Exception:
            continue
    return False


# ---- legacy RSA (pure stdlib) ----

def _der(buf, pos):
    tag = buf[pos]
    n = buf[pos + 1]
    pos += 2
    if n & 0x80:
        k = n & 0x7F
        n = int.from_bytes(buf[pos:pos + k], "big")
        pos += k
    return tag, buf[pos:pos + n], pos + n


def _seq_items(content):
    items, pos = [], 0
    while pos < len(content):
        tag, body, pos = _der(content, pos)
        items.append((tag, body))
    return items


def _parse_public_key(pem):
    pem = pem.replace("\\n", "\n")
    b64 = "".join(l for l in pem.splitlines() if l and not l.startswith("-----"))
    _, top, _ = _der(base64.b64decode(b64), 0)
    items = _seq_items(top)
    if items[0][0] == 0x30:                      # SubjectPublicKeyInfo: algorithm, BIT STRING
        _, inner, _ = _der(items[1][1][1:], 0)   # skip unused-bits byte
        items = _seq_items(inner)
    return int.from_bytes(items[0][1], "big"), int.from_bytes(items[1][1], "big")


_SHA256_PREFIX = bytes.fromhex("3031300d060960864801650304020105000420")


def verify_rsa(body, signature_b64, public_key_pem):
    """RSA PKCS#1 v1.5 + SHA-256 over the raw body (HighLevel's legacy X-WH-Signature)."""
    try:
        n, e = _parse_public_key(public_key_pem)
        sig = base64.b64decode(signature_b64, validate=True)
        k = (n.bit_length() + 7) // 8
        if len(sig) != k:
            return False
        em = pow(int.from_bytes(sig, "big"), e, n).to_bytes(k, "big")
        t = _SHA256_PREFIX + hashlib.sha256(body).digest()
        expected = b"\x00\x01" + b"\xff" * (k - len(t) - 3) + b"\x00" + t
        return hmac.compare_digest(em, expected)
    except Exception:
        return False


def header(headers, name):
    """Case-insensitive header lookup; '' for missing, empty or the literal N/A."""
    try:
        items = headers.items()
    except AttributeError:
        return ""
    want = name.lower()
    for k, v in items:
        if str(k).lower() == want:
            v = (v or "").strip()
            return "" if v.upper() == "N/A" else v
    return ""


def verify(headers, body, ed25519_keys, rsa_public_key=""):
    """True when the request carries a valid signature. An Ed25519 header wins and a bad one never falls through to RSA;
    RSA is tried only when there is no Ed25519 header and a key is configured."""
    ed_sig = header(headers, ED25519_HEADER)
    if ed_sig:
        return verify_ed25519(body, ed_sig, ed25519_keys)
    rsa_sig = header(headers, RSA_HEADER)
    return bool(rsa_sig and rsa_public_key and verify_rsa(body, rsa_sig, rsa_public_key))


# ---- replay protection ----

def event_time(value):
    """Epoch seconds from a payload timestamp (ISO 8601 string, or epoch seconds or milliseconds, number or digit string); None when absent or unreadable."""
    if isinstance(value, bool) or value is None:
        return None
    try:
        if isinstance(value, str):
            v = value.strip()
            if not v:
                return None
            try:
                value = float(v)
            except ValueError:
                d = datetime.datetime.fromisoformat(v.replace("Z", "+00:00").replace("z", "+00:00"))
                if d.tzinfo is None:
                    d = d.replace(tzinfo=datetime.timezone.utc)
                return d.timestamp()
        value = float(value)
        if value != value or value in (float("inf"), float("-inf")) or value <= 0:
            return None
        return value / 1000.0 if value >= 1e11 else value
    except (ValueError, TypeError, OverflowError, OSError):
        return None


class Replay:
    """Result of screen(): status is "ok", "stale" or "duplicate"; key is the claimed key (ok/duplicate); fresh = the payload
    had a readable in-window timestamp; has_id = it carried a webhookId."""
    def __init__(self, status, key=None, fresh=False, has_id=False):
        self.status, self.key, self.fresh, self.has_id = status, key, fresh, has_id


def screen(payload, body, now, max_age, claim):
    """Timestamp window, then a one-time claim of the webhookId (else the hash of the signed body)."""
    sent = event_time(payload.get("timestamp"))
    fresh = False
    if sent is not None:
        age = now - sent
        if age > max_age or age < -FUTURE_SKEW:
            return Replay("stale")
        fresh = True
    wid = payload.get("webhookId")
    has_id = isinstance(wid, str) and bool(wid)
    key = wid[:200] if has_id else "wh:" + hashlib.sha256(body or b"").hexdigest()
    if not claim(key):
        return Replay("duplicate", key, fresh, has_id)
    return Replay("ok", key, fresh, has_id)
