"""Static legal pages from an app's folder with {{SUPPORT_EMAIL}} filled from an env var (503 when unset: the address is never in
the public repo). Stdlib only."""
import os

CSP = "default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'"
PAGES = ("privacy", "terms", "support")


def serve(parts, directory, email_env, pages=PAGES, home="/support"):
    """-> (status, body bytes, headers) for [] (302 to `home`) or [one of `pages`] read from directory/<page>.html."""
    if not parts:
        return 302, b"", {"Location": home, "Cache-Control": "public, max-age=300"}
    email = os.environ.get(email_env, "").strip()
    if not email or "@" not in email or any(c in email for c in '"\'<>& \n\r'):
        return 503, b"support address not configured", {"Content-Type": "text/plain; charset=utf-8", "Cache-Control": "no-store"}
    if parts[0] not in pages:
        return 404, b"not found", {"Content-Type": "text/plain; charset=utf-8", "Cache-Control": "no-store"}
    with open(os.path.join(directory, parts[0] + ".html"), "rb") as f:
        body = f.read().replace(b"{{SUPPORT_EMAIL}}", email.encode())
    return 200, body, {"Content-Type": "text/html; charset=utf-8", "Cache-Control": "public, max-age=300",
                       "X-Content-Type-Options": "nosniff", "Content-Security-Policy": CSP}
