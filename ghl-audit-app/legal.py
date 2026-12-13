"""Public pages: /privacy, /terms, /support from static/, with {{SUPPORT_EMAIL}} filled from AUDIT_SUPPORT_EMAIL (503 when unset:
the address is never in the public repo), and / -> 302 /support. Stdlib only."""
import os

DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static")
PAGES = ("privacy", "terms", "support")
CSP = "default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'"


def serve(parts):
    """-> (status, body bytes, headers) for [] or [one of PAGES]."""
    if not parts:
        return 302, b"", {"Location": "/support", "Cache-Control": "public, max-age=300"}
    email = os.environ.get("AUDIT_SUPPORT_EMAIL", "").strip()
    if not email or "@" not in email:
        return 503, b"support address not configured", {"Content-Type": "text/plain; charset=utf-8", "Cache-Control": "no-store"}
    with open(os.path.join(DIR, parts[0] + ".html"), "rb") as f:
        body = f.read().replace(b"{{SUPPORT_EMAIL}}", email.encode())
    return 200, body, {"Content-Type": "text/html; charset=utf-8", "Cache-Control": "public, max-age=300",
                       "X-Content-Type-Options": "nosniff", "Content-Security-Policy": CSP}
