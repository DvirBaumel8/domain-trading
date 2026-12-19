"""Static legal pages from an app's folder with {{SUPPORT_EMAIL}} filled in: from `email` when given (the public company
address below), else from an env var (503 when unset or not an address). Stdlib only."""
import os

CSP = "default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'"
PAGES = ("privacy", "terms", "support")
SUPPORT_EMAIL = "support@answertrackerai.com"     # the public contact of the GHL apps (Dvir, 19 Dec 2026, CR-pass2 H9)


def serve(parts, directory, email_env, pages=PAGES, home="/support", email=None):
    """-> (status, body bytes, headers) for [] (302 to `home`) or [one of `pages`] read from directory/<page>.html."""
    if not parts:
        return 302, b"", {"Location": home, "Cache-Control": "public, max-age=300"}
    email = (email if email is not None else os.environ.get(email_env, "")).strip()
    if not email or "@" not in email or any(c in email for c in '"\'<>& \n\r'):
        return 503, b"support address not configured", {"Content-Type": "text/plain; charset=utf-8", "Cache-Control": "no-store"}
    if parts[0] not in pages:
        return 404, b"not found", {"Content-Type": "text/plain; charset=utf-8", "Cache-Control": "no-store"}
    with open(os.path.join(directory, parts[0] + ".html"), "rb") as f:
        body = f.read().replace(b"{{SUPPORT_EMAIL}}", email.encode())
    return 200, body, {"Content-Type": "text/html; charset=utf-8", "Cache-Control": "public, max-age=300",
                       "X-Content-Type-Options": "nosniff", "Content-Security-Policy": CSP}
