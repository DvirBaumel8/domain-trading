"""Public pages /privacy, /terms, /support: the committed assets, served byte for byte (legal/*.html, sha256 in tests).
They carry their own inline style, so they get their own CSP (no scripts, no frames, no forms)."""
import os

HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "legal")
PAGES = {"privacy": "privacy.html", "terms": "terms.html", "support": "support.html"}
CSP = "default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'"


def page(name):
    """-> bytes of the page, or None."""
    f = PAGES.get(name)
    if not f:
        return None
    with open(os.path.join(HERE, f), "rb") as fh:
        return fh.read()
