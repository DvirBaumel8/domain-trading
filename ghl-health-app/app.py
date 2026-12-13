"""Stdlib HTTP server. python3 app.py [--host H] [--port P]
Routes: GET /health; GET / (302 /support); GET /privacy, /terms, /support (public pages); GET /page (Custom Page shell),
GET /page/static/<file>, POST /page/view, POST /page/domain (body {context, domain}); GET /oauth/callback; POST /webhooks/ghl
(INSTALL, PLAN_CHANGE, UNINSTALL; Ed25519 signature); POST /cron/tick and GET /cron/status (header X-Cron-Secret).
Errors: {"error": {code, message, details}}."""
import argparse, hmac, http.server, json, os, sys, time, urllib.parse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import config, install, legal, page, scheduler, store as st      # noqa: E402

MAX_BODY = 16384
CSP = "default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'; frame-ancestors https:"
STATE = {"store": None, "installs": None}


def get_store():
    if STATE["store"] is None:
        STATE["store"] = st.Store()
    return STATE["store"]


def get_installs():
    if STATE["installs"] is None:
        STATE["installs"] = install.Installs(get_store())
    return STATE["installs"]


class Html:
    """body bytes, status, optional redirect, content type and CSP override."""
    def __init__(self, body, status=200, location=None, ctype="text/html; charset=utf-8", csp=None):
        self.body = body if isinstance(body, bytes) else body.encode()
        self.status, self.location, self.ctype, self.csp = status, location, ctype, csp


def wrap(status, payload):
    if isinstance(payload, install.RedirectTo):
        return status, Html("", status, location=str(payload))
    if isinstance(payload, install.HtmlOut):
        return status, Html(str(payload), status)
    return status, payload


def err(code, message):
    return {"error": {"code": code, "message": message, "details": {}}}


def health():
    c = config.get()
    return {"ok": True, "version": config.VERSION, **config.switches(c),
            "oauth_configured": bool(c["CLIENT_ID"]),           # true/false only, never the id itself
            "warnings": []}


def _json(body):
    try:
        b = json.loads(body or b"{}")
        return b if isinstance(b, dict) else {}
    except ValueError:
        return {}


def route(method, path, query, headers, body, ip=None):
    parts = [p for p in path.split("/") if p]
    if (method, parts) == ("GET", ["health"]):
        return 200, health()
    if (method, parts) == ("GET", []):
        return 302, Html("", 302, location="/support", csp=legal.CSP)
    if method == "GET" and len(parts) == 1 and parts[0] in legal.PAGES:
        body = legal.page(parts[0])
        if body is None:
            return 503, Html("support address not configured", 503, ctype="text/plain; charset=utf-8", csp=legal.CSP)
        return 200, Html(body, csp=legal.CSP)
    if (method, parts) == ("GET", ["page"]):
        return 200, Html(page.shell(), csp=page.CSP)
    if method == "GET" and len(parts) == 3 and parts[:2] == ["page", "static"]:
        f = page.static(parts[2])
        return (200, Html(f[0], ctype=f[1], csp=page.CSP)) if f else (404, err("not_found", "No such file"))
    if method == "POST" and parts in (["page", "view"], ["page", "domain"]):
        b = _json(body)
        s, h = page.view(b.get("context")) if parts[1] == "view" else page.save_domain(b.get("context"), b.get("domain"))
        return s, Html(h, s, csp=page.CSP)
    if (method, parts) == ("GET", ["oauth", "callback"]):
        return wrap(*get_installs().callback(query))
    if (method, parts) == ("POST", ["webhooks", "ghl"]):
        return wrap(*get_installs().webhook(headers, body))
    if parts[:1] == ["cron"] and (method, parts[1:]) in (("POST", ["tick"]), ("GET", ["status"])):
        secret = config.get()["CRON_SECRET"]
        if not secret:
            return 503, err("not_configured", "The scheduler is not configured")
        if not hmac.compare_digest((headers.get("X-Cron-Secret") or "").encode(), secret.encode()):
            return 401, err("unauthorized", "Unauthorized")
        if parts[1] == "status":
            return 200, scheduler.status(get_store())
        return 200, scheduler.tick(get_store(), get_installs(), time.time())
    return 404, err("not_found", "No such route")


class H(http.server.BaseHTTPRequestHandler):
    server_version = "domain-site-health"

    def log_message(self, *a):
        pass

    def _go(self):
        url = urllib.parse.urlsplit(self.path)
        try:
            n = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            n = 0
        if n > MAX_BODY:
            status, payload = 413, err("body_too_large", "Body too large")
        else:
            body = self.rfile.read(n) if n > 0 else b""
            try:
                status, payload = route(self.command, url.path, urllib.parse.parse_qs(url.query), self.headers, body)
            except Exception:       # noqa: BLE001
                status, payload = 500, err("internal_error", "Internal error")
        csp = CSP
        if isinstance(payload, Html):
            raw, ctype, csp = payload.body, payload.ctype, payload.csp or CSP
        else:
            raw, ctype = json.dumps(payload).encode(), "application/json"
        self.send_response(status)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Security-Policy", csp)
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        if isinstance(payload, Html) and payload.location:
            self.send_header("Location", payload.location)
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    do_GET = do_POST = _go


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--host", default="0.0.0.0")  # noqa: S104
    ap.add_argument("--port", type=int, default=config.get()["PORT"])
    a = ap.parse_args()
    http.server.ThreadingHTTPServer((a.host, a.port), H).serve_forever()


if __name__ == "__main__":
    main()
