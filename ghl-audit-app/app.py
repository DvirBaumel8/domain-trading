"""Stdlib HTTP server. python3 app.py [--host H] [--port P]
Routes: GET /health, GET /f/<installer> (form), POST /f/<installer>/scan, POST /action/run (workflow action),
GET /r/<scan>?k=<token> (report), GET /usage/<installer>?k=<token> (scans used versus the cap).
Errors: {"error": {code, message, details}}."""
import argparse, hmac, http.server, json, os, sys, urllib.parse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import config, service, store as st, texts       # noqa: E402
from crm import CRM                                  # noqa: E402

MAX_BODY = 16384
CSP = "default-src 'none'; style-src 'unsafe-inline'; img-src https:; form-action 'self'; frame-ancestors https:"
STATE = {"store": None, "crm": None}


def get_store():
    if STATE["store"] is None:
        STATE["store"] = st.Store()
    return STATE["store"]


def get_crm():
    if STATE["crm"] is None:
        STATE["crm"] = CRM(lambda installer_id: None)   # token provider arrives with the install flow (not in this build)
    return STATE["crm"]


class Html:
    def __init__(self, body, status=200):
        self.body, self.status = body.encode(), status


def err(code, message):
    return {"error": {"code": code, "message": message, "details": {}}}


def client_ip(handler):
    if config.get()["TRUST_PROXY"]:
        fwd = [p.strip() for p in (handler.headers.get("X-Forwarded-For") or "").split(",") if p.strip()]
        if fwd:
            return fwd[-1]          # the entry our own proxy appended; earlier ones are client-supplied
    return handler.client_address[0]


def route(method, path, query, headers, body, ip):
    store, crm = get_store(), get_crm()
    parts = [p for p in path.split("/") if p]
    if (method, parts) == ("GET", ["health"]):
        c = config.get()
        return 200, {"ok": True, "version": config.VERSION, "live_ai": c["LIVE_AI"], "live_billing": c["LIVE_BILLING"]}
    if len(parts) >= 2 and parts[0] == "f":
        inst = store.installer(parts[1])
        if not inst:
            return 404, err("unknown_form", texts.MSG["unknown_form"])
        if method == "GET" and len(parts) == 2:
            return 200, Html(texts.form_page(inst))
        if method == "POST" and parts[2:] == ["scan"]:
            form = {k: v[0] for k, v in urllib.parse.parse_qs(body.decode("utf-8", "replace")).items()}
            out = service.run_scan(store, crm, inst["id"], "form", {k: form.get(k, "") for k in ("business", "website", "city", "category", "email", "name")}, ip=ip)
            if out["ok"]:
                return 200, Html(texts.result_page(inst, out["business"], out["score"], out["per_question"], out["report_url"]))
            return out["status"], Html(texts.error_page(inst, out["message"]), out["status"])
    if (method, parts) == ("POST", ["action", "run"]):
        secret = config.get()["ACTION_SECRET"]
        if not secret:
            return 503, err("not_configured", "Workflow action is not configured")
        if not hmac.compare_digest((headers.get("X-Audit-Action-Secret") or "").encode(), secret.encode()):
            return 401, err("unauthorized", texts.MSG["unauthorized"])
        try:
            data = json.loads(body or b"{}")
            if not isinstance(data, dict):
                raise ValueError
        except ValueError:
            return 400, err("invalid", texts.MSG["invalid"])
        fields = {k: data.get(k) for k in ("contact_id", "business", "website", "city", "category")}
        out = service.run_scan(store, crm, str(data.get("installer_id") or ""), "action", fields)
        if out["ok"]:
            return 200, {"ok": True, "scan_id": out["scan_id"], "score": out["score"], "report_url": out["report_url"]}
        return out["status"], err(out["code"], out["message"])
    if method == "GET" and len(parts) == 2 and parts[0] == "r":
        s = store.scan(parts[1])
        k = (query.get("k") or [""])[0]
        if not s or s["status"] != "done" or not hmac.compare_digest(k.encode(), (s["report_token"] or "").encode()):
            return 404, err("not_found", "Report not found")
        r = json.loads(s["result"])
        return 200, Html(texts.result_page(store.installer(s["installer_id"]), r["business"], s["score"], r["per"]))
    if method == "GET" and len(parts) == 2 and parts[0] == "usage":
        inst = store.installer(parts[1])
        k = (query.get("k") or [""])[0]
        if not inst or not inst["usage_token_hash"] or not hmac.compare_digest(st.h(k, "usage"), inst["usage_token_hash"]):
            return 404, err("not_found", "Not found")
        return 200, {"installer": inst["id"], **service.usage(store, inst["id"])}
    return 404, err("not_found", "No such route")


class H(http.server.BaseHTTPRequestHandler):
    server_version = "prospect-audit"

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
                status, payload = route(self.command, url.path, urllib.parse.parse_qs(url.query), self.headers, body, client_ip(self))
            except Exception:
                status, payload = 500, err("internal_error", "Internal error")
        if isinstance(payload, Html):
            raw, ctype = payload.body, "text/html; charset=utf-8"
        else:
            raw, ctype = json.dumps(payload).encode(), "application/json"
        self.send_response(status)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Security-Policy", CSP)
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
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
