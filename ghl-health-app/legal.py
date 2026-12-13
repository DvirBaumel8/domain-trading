"""Public pages /privacy, /terms, /support: the committed templates (legal/*.html, sha256 in tests) with {{SUPPORT_EMAIL}} filled
from env HEALTH_SUPPORT_EMAIL by ghl_common.legal (the address is never in the repo; unset = 503). Stdlib only."""
import os

import _libpath  # noqa: F401
from ghl_common import legal as _legal

DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "legal")
PAGES = _legal.PAGES
CSP = _legal.CSP


def serve(parts):
    """-> (status, body bytes, headers) for [] (302 /support) or [one of PAGES]."""
    return _legal.serve(parts, DIR, "HEALTH_SUPPORT_EMAIL", PAGES)


def template(name):
    """-> the raw template bytes (placeholder included), or None."""
    if name not in PAGES:
        return None
    with open(os.path.join(DIR, name + ".html"), "rb") as fh:
        return fh.read()


def page(name):
    """-> bytes of the page with the support address, or None (unknown page or no address set)."""
    status, body, _ = serve([name])
    return body if status == 200 else None
