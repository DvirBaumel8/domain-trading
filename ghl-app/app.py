"""GoHighLevel Marketplace app: stdlib HTTP server. python3 app.py [--host H] [--port P]

Routes come from the modules in MODULES (each has register(routes)); add routes there, not here.
Handlers take a Req and return (status, dict). Errors: {"error": {code, message, details}}; an unknown GET from a browser
(Accept: text/html) gets a small HTML 404 instead, except under /api/."""
import argparse, hmac, http.server, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import _libpath                                 # noqa: E402,F401
import config                                   # noqa: E402
import oauth, store, runs, page, legal, ops, landing      # noqa: E402,E401

MODULES = (oauth, store, runs, page, legal, ops, landing)
from ghl_common.http import Handler, MAX_BODY, Req, error as err   # noqa: E402,F401
from ghl_common import public                   # noqa: E402


def health(req):
    """Public: {"ok", "version"}. The feature list (which settings are configured, never a value) only with
    Authorization: Bearer <GHL_CRON_SECRET>, the operator bearer of /api/ops/version (CR-pass1-sweep G6)."""
    out = {"ok": True, "version": config.VERSION}
    secret = config.get()["GHL_CRON_SECRET"]
    got = ((req.headers.get("Authorization") if req is not None and req.headers else None) or "")
    if secret and hmac.compare_digest(got.encode(), ("Bearer " + secret).encode()):
        out["features"] = config.all_status()
    return 200, out


def not_found(req):
    if req.method == "GET" and not req.path.startswith("/api/") and public.wants_html(req.headers):
        status, body, headers = public.not_found(legal.APP_NAME)
        h = page.Html(body, headers.pop("Content-Type"))
        h.headers.update(headers)
        return status, h
    return 404, err("not_found", "No such route")


def build_routes():
    routes = {("GET", "/health"): health}
    for mod in MODULES:
        mod.register(routes)
    return routes


ROUTES = build_routes()


class H(Handler):
    def handle_request(self, req):
        handler = ROUTES.get((req.method, req.path))
        if handler is None:
            if any(p == req.path for _, p in ROUTES):
                return 405, err("method_not_allowed", "No such route")
            return not_found(req)
        return handler(req)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--host", default="0.0.0.0")  # noqa: S104 (container-friendly)
    ap.add_argument("--port", type=int, default=config.get()["PORT"])
    a = ap.parse_args()
    http.server.ThreadingHTTPServer((a.host, a.port), H).serve_forever()


if __name__ == "__main__":
    main()
