"""Public pages /privacy, /terms, /support: the committed templates (legal/*.html, sha256 in tests) with {{SUPPORT_EMAIL}} filled
from env HEALTH_SUPPORT_EMAIL (the address is never in the repo; unset = None and the route answers 503). They carry their own inline style, so they get their own CSP (no scripts, no frames, no forms)."""
import os

HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "legal")
PAGES = {"privacy": "privacy.html", "terms": "terms.html", "support": "support.html"}
CSP = "default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'"


def support_email():
    v = os.environ.get("HEALTH_SUPPORT_EMAIL", "").strip()
    return v if "@" in v and not any(c in v for c in '"\'<> \n\r') else ""


def template(name):
    """-> the raw template bytes (placeholder included), or None."""
    f = PAGES.get(name)
    if not f:
        return None
    with open(os.path.join(HERE, f), "rb") as fh:
        return fh.read()


def page(name):
    """-> bytes of the page with the support address, or None (unknown page or no address set)."""
    raw, email = template(name), support_email()
    return raw.replace(b"{{SUPPORT_EMAIL}}", email.encode()) if raw is not None and email else None
