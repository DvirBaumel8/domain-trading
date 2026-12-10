"""Public pages: /privacy, /terms, /support from static/ (byte for byte), and / -> 302 /support. Stdlib only."""
import os

DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static")
PAGES = ("privacy", "terms", "support")
CSP = "default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'"


def serve(parts):
    """-> (status, body bytes, headers) for [] or [one of PAGES]."""
    if not parts:
        return 302, b"", {"Location": "/support", "Cache-Control": "public, max-age=300"}
    with open(os.path.join(DIR, parts[0] + ".html"), "rb") as f:
        body = f.read()
    return 200, body, {"Content-Type": "text/html; charset=utf-8", "Cache-Control": "public, max-age=300",
                       "X-Content-Type-Options": "nosniff", "Content-Security-Policy": CSP}
