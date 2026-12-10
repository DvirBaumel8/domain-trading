"""Domain normalisation: lowercase, IDNA, no scheme, path, port or credentials. `www.` is kept only if it was entered."""
import re
from urllib.parse import urlsplit

_LABEL = re.compile(r"^[a-z0-9-]{1,63}$")


def normalize(value):
    """-> the normalised domain, or None when the text is not a plausible public domain name."""
    if not isinstance(value, str):
        return None
    v = value.strip()
    if not v or len(v) > 300 or re.search(r"[\s\\\x00-\x1f\x7f]", v):
        return None
    try:
        u = urlsplit(v if "//" in v else "//" + v)
        if "@" in u.netloc:
            return None
        host = (u.hostname or "").rstrip(".").lower()
        host = host.encode("idna").decode("ascii")
    except (ValueError, UnicodeError):
        return None
    labels = host.split(".")
    if len(host) > 253 or len(labels) < 2 or not all(_LABEL.match(x) and not x.startswith("-") and not x.endswith("-") for x in labels):
        return None
    if re.fullmatch(r"[0-9]+", labels[-1]):
        return None
    return host
