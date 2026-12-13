"""GoHighLevel Marketplace app: stdlib HTTP server. python3 app.py [--host H] [--port P]

Routes come from the modules in MODULES (each has register(routes)); add routes there, not here.
Handlers take a Req and return (status, dict). Errors: {"error": {code, message, details}}."""
import argparse, http.server, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import _libpath                                 # noqa: E402,F401
import config                                   # noqa: E402
import oauth, store, runs, page, legal, ops      # noqa: E402,E401

MODULES = (oauth, store, runs, page, legal, ops)
from ghl_common.http import Handler, MAX_BODY, Req, error as err   # noqa: E402,F401


def health(req):
    return 200, {"ok": True, "version": config.VERSION, "features": config.all_status()}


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
            known = any(p == req.path for _, p in ROUTES)
            return (405 if known else 404), err("method_not_allowed" if known else "not_found", "No such route")
        return handler(req)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--host", default="0.0.0.0")  # noqa: S104 (container-friendly)
    ap.add_argument("--port", type=int, default=config.get()["PORT"])
    a = ap.parse_args()
    http.server.ThreadingHTTPServer((a.host, a.port), H).serve_forever()


if __name__ == "__main__":
    main()
