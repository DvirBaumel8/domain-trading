"""Public pages: /privacy, /terms, /support from static/, with {{SUPPORT_EMAIL}} filled from AUDIT_SUPPORT_EMAIL (503 when unset:
the address is never in the public repo), and / -> 302 /support. Stdlib only."""
import os

import _libpath  # noqa: F401
from ghl_common import legal as _legal

DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static")
PAGES = _legal.PAGES
CSP = _legal.CSP


def serve(parts):
    """-> (status, body bytes, headers) for [] or [one of PAGES]."""
    return _legal.serve(parts, DIR, "AUDIT_SUPPORT_EMAIL", PAGES)
