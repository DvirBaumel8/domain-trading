"""Owner-bound sealing of tokens at rest: Fernet (AES-128-CBC + HMAC-SHA256) with a key derived by HKDF from a raw secret.

The plaintext carries the owner (a location or company id), so a ciphertext copied into another owner's row does not open.
Failure kinds are separate on purpose:
  ConfigError  - no key, or `cryptography` is not installed: the deployment is broken, the stored data is not at fault.
  TokenError   - the ciphertext is not readable ("undecryptable": wrong key or damaged) or belongs to another owner
                 ("wrong_owner"); str(error) is that reason. Only this one says anything about the stored row."""
import base64, json


class ConfigError(Exception):
    """No key or no `cryptography` module (str: no_token_key or cryptography_missing)."""


class TokenError(Exception):
    """A ciphertext that cannot be opened: str(e) is "undecryptable" or "wrong_owner"."""


class Cipher:
    def __init__(self, raw_key, info=b"ghl-app token encryption v1"):
        if not raw_key:
            raise ConfigError("no_token_key")
        try:
            from cryptography.fernet import Fernet
            from cryptography.hazmat.primitives import hashes
            from cryptography.hazmat.primitives.kdf.hkdf import HKDF
        except ImportError:
            raise ConfigError("cryptography_missing")
        key = HKDF(algorithm=hashes.SHA256(), length=32, salt=None, info=info).derive(raw_key.encode())
        self.f = Fernet(base64.urlsafe_b64encode(key))

    def seal(self, owner, value):
        return self.f.encrypt(json.dumps({"o": owner, "v": value}).encode()).decode()

    def open(self, owner, blob):
        try:
            d = json.loads(self.f.decrypt(blob.encode()))
        except Exception:
            raise TokenError("undecryptable")
        if not isinstance(d, dict) or d.get("o") != owner:
            raise TokenError("wrong_owner")
        return d["v"]
