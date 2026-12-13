"""The Custom Page's signed user context: CryptoJS `Salted__` AES-256-CBC (OpenSSL EVP_BytesToKey, MD5) under the Shared Secret.
Identity comes only from here: never from a query parameter, never from the request body's own ids."""
import base64, hashlib, json

import config


def _evp(secret, salt):
    d, prev = b"", b""
    while len(d) < 48:
        prev = hashlib.md5(prev + secret + salt).digest()      # noqa: S324 - the platform's format, not our choice
        d += prev
    return d[:32], d[32:48]


def encrypt_context(obj, secret, salt=b"saltsalt"):
    """CryptoJS-compatible encrypt (tests and local tooling only)."""
    from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
    raw = json.dumps(obj).encode()
    pad = 16 - len(raw) % 16
    key, iv = _evp(secret.encode(), salt)
    enc = Cipher(algorithms.AES(key), modes.CBC(iv)).encryptor()
    return base64.b64encode(b"Salted__" + salt + enc.update(raw + bytes([pad]) * pad) + enc.finalize()).decode()


def decrypt_context(token, secret):
    """The context dict, or None for anything missing, malformed or forged."""
    try:
        if not token or not secret or not isinstance(token, str):
            return None
        from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
        raw = base64.b64decode(token, validate=True)
        if raw[:8] != b"Salted__" or len(raw) < 32 or (len(raw) - 16) % 16:
            return None
        key, iv = _evp(secret.encode(), raw[8:16])
        dec = Cipher(algorithms.AES(key), modes.CBC(iv)).decryptor()
        plain = dec.update(raw[16:]) + dec.finalize()
        n = plain[-1]
        if not 1 <= n <= 16 or plain[-n:] != bytes([n]) * n:
            return None
        ctx = json.loads(plain[:-n].decode())
        return ctx if isinstance(ctx, dict) else None
    except Exception:       # noqa: BLE001
        return None


def location_of(token):
    """The business account id from the signed context only; None when the context is bad or names no account."""
    ctx = decrypt_context(token, config.get()["SHARED_SECRET"])
    loc = ctx and ctx.get("activeLocation")
    return loc if isinstance(loc, str) and 0 < len(loc) <= 64 else None
