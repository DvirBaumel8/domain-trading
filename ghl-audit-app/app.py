"""Stdlib HTTP server. python3 app.py [--host H] [--port P]
Routes: GET /health, GET /f/<installer> (form), POST /f/<installer>/scan, POST /action/run (workflow action),
POST /trigger/subscribe (HighLevel trigger subscription: CREATED/UPDATED/DELETED),
GET /r/<scan>?k=<token> (report), GET /usage/<installer>?k=<token> (scans used versus the cap),
GET /privacy, /terms, /support (static legal pages), GET / (302 to /support),
POST /cron/tick and GET /cron/status (header X-Cron-Secret; the scheduler),
GET /api/ops/version (Authorization: Bearer <AUDIT_CRON_SECRET>; the deployed git SHA; else 404).
Errors: {"error": {code, message, details}}."""
import argparse, hmac, http.server, json, os, sys, time, urllib.parse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import botcheck, config, install, legal, scheduler, service, store as st, texts       # noqa: E402
from crm import CRM, trigger_target_ok                                # noqa: E402

MAX_BODY = 16384
CSP = "default-src 'none'; style-src 'unsafe-inline'; img-src https:; form-action 'self'; frame-ancestors https:"
STATE = {"store": None, "crm": None, "installs": None}


def get_store():
    if STATE["store"] is None:
        STATE["store"] = st.Store()
    return STATE["store"]


def get_installs():
    if STATE["installs"] is None:
        STATE["installs"] = install.Installs(get_store())
    return STATE["installs"]


def get_crm():
    if STATE["crm"] is None:
        STATE["crm"] = CRM(lambda installer_id: get_installs().token(installer_id))    # the token of that location only; None = not_installed
    return STATE["crm"]


class Html:
    def __init__(self, body, status=200, location=None, headers=None):
        self.body, self.status, self.location, self.headers = body if isinstance(body, bytes) else body.encode(), status, location, headers or {}


def wrap(status, payload):
    """install.py answers with plain dicts, HtmlOut or RedirectTo."""
    if isinstance(payload, install.RedirectTo):
        return status, Html("", status, location=str(payload))
    if isinstance(payload, install.HtmlOut):
        return status, Html(str(payload), status)
    return status, payload


def err(code, message):
    return {"error": {"code": code, "message": message, "details": {}}}


def client_ip(handler):
    if config.get()["TRUST_PROXY"]:
        fwd = [p.strip() for p in (handler.headers.get("X-Forwarded-For") or "").split(",") if p.strip()]
        if fwd:
            return fwd[-1]          # the entry our own proxy appended; earlier ones are client-supplied
    return handler.client_address[0]


def _text(v, n=500):
    return v.strip()[:n] if isinstance(v, str) else ""


def subscribe(store, headers, body):
    """HighLevel calls this when an installer adds, edits or removes our trigger in a workflow. Stores or removes the
    targetUrl we later POST to. Same shared-secret check as the action."""
    secret = config.get()["TRIGGER_SECRET"]
    if not secret:
        return 503, err("not_configured", "Trigger subscription is not configured")
    if not hmac.compare_digest((headers.get("X-Audit-Trigger-Secret") or "").encode(), secret.encode()):
        return 401, err("unauthorized", texts.MSG["unauthorized"])
    try:
        data = json.loads(body or b"{}")
        td, ex = data.get("triggerData") or {}, data.get("extras") or {}
        if not (isinstance(data, dict) and isinstance(td, dict) and isinstance(ex, dict)):
            raise ValueError
    except (ValueError, AttributeError):
        return 400, err("invalid", texts.MSG["invalid"])
    event = _text(data.get("event") or data.get("type") or data.get("eventType"), 20).upper()
    loc, wf, tid = _text(ex.get("locationId"), 200), _text(ex.get("workflowId"), 200), _text(td.get("id"), 200)
    if event not in ("CREATED", "UPDATED", "DELETED") or not loc or not wf:
        return 422, err("invalid", texts.MSG["invalid"])
    if event == "DELETED":
        store.delete_target(loc, wf, tid)
        return 200, {"ok": True}
    url = _text(td.get("targetUrl"), 1000)
    if not trigger_target_ok(url):
        return 422, err("invalid_target", "The target URL must be https on services.leadconnectorhq.com")
    store.put_target(loc, wf, tid, url, _text(td.get("key"), 200) or None)
    return 200, {"ok": True}


def ops_version(headers):
    """Operator check of the deployed commit: Bearer AUDIT_CRON_SECRET. Anything else (or no secret set) is the plain 404."""
    secret = config.get()["CRON_SECRET"]
    got = (headers.get("Authorization") or "")
    if not secret or not hmac.compare_digest(got.encode(), ("Bearer " + secret).encode()):
        return 404, err("not_found", "No such route")
    return 200, {"app": config.APP_NAME, "version": config.VERSION, "sha": config.git_sha()}


def route(method, path, query, headers, body, ip):
    store, crm = get_store(), get_crm()
    parts = [p for p in path.split("/") if p]
    if (method, parts) == ("GET", ["health"]):
        c = config.get()
        spend = store.spend_micro(st.month_of(st.now())) / 1e6
        paused = bool(c["AI_PAUSE"] or (c["KILL_FILE"] and os.path.exists(c["KILL_FILE"])))
        return 200, {"ok": True, "version": config.VERSION, "live_ai": c["LIVE_AI"], "live_billing": c["LIVE_BILLING"],
                     "ai_paused": paused, "ai_ready": bool(c["GEMINI_KEY"] or c["ANTHROPIC_KEY"]),        # true/false only, never the key
                     "cost_per_scan_usd": c["COST_PER_SCAN_USD"], "spend_cap_usd": c["GLOBAL_SPEND_CAP_USD"], "spend_month_usd": spend,
                     "warnings": (["billing_on_ai_off"] if c["LIVE_BILLING"] and not c["LIVE_AI"] else []) + ([] if get_installs().cipher_ok else ["token_key_missing"])}
    if method == "GET" and (parts == [] or (len(parts) == 1 and parts[0] in legal.PAGES)):
        status, body, headers = legal.serve(parts)
        return status, Html(body, status, location=headers.pop("Location", None), headers=headers)
    if (method, parts) == ("GET", ["oauth", "callback"]):
        return wrap(*get_installs().callback(query))
    if (method, parts) == ("POST", ["webhooks", "ghl"]):
        return wrap(*get_installs().webhook(headers, body))
    if method == "GET" and len(parts) == 2 and parts[0] == "setup":
        return wrap(*get_installs().setup(parts[1], query))
    if len(parts) >= 2 and parts[0] == "f":
        inst = store.installer(parts[1])
        if not inst:
            return 404, err("unknown_form", texts.MSG["unknown_form"])
        if method == "GET" and len(parts) == 2:
            if store.install_status(inst["id"]) in ("needs_reconnect", "uninstalled"):
                return 503, Html(texts.error_page(inst, texts.MSG["not_installed"]), 503)
            return 200, Html(texts.form_page(inst, token=botcheck.issue(installer=inst["id"]), sample=not config.get()["LIVE_AI"]))
        if method == "POST" and parts[2:] == ["scan"]:
            form = {k: v[0] for k, v in urllib.parse.parse_qs(body.decode("utf-8", "replace")).items()}
            if botcheck.honeypot_filled(form):
                return 400, Html(texts.error_page(inst, texts.MSG["bot"]), 400)
            if not botcheck.token_ok(form, installer=inst["id"]):   # too fast, old or foreign token: show the form again, nothing runs
                return 400, Html(texts.form_page(inst, message=texts.MSG["retry"], token=botcheck.issue(installer=inst["id"]), values=form, sample=not config.get()["LIVE_AI"]), 400)
            if form.get("consent") != "yes":             # the visitor did not agree to share details: nothing runs, nothing is stored
                return 400, Html(texts.form_page(inst, message=texts.MSG["consent"], token=botcheck.issue(installer=inst["id"]), values=form, sample=not config.get()["LIVE_AI"]), 400)
            out = service.run_scan(store, crm, inst["id"], "form", {k: form.get(k, "") for k in ("business", "website", "city", "category", "email", "name")}, ip=ip)
            if out["ok"]:
                return 200, Html(texts.result_page(inst, out["business"], out["score"], out["per_question"], out["report_url"], live=out["live"]))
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
            ex = data.get("extras")
            if "extras" in data:                    # HighLevel's real envelope: data{...}, extras{locationId, contactId}
                inner = data.get("data", {})
                if not isinstance(ex, dict) or not isinstance(inner, dict):
                    raise ValueError
        except ValueError:
            return 400, err("invalid", texts.MSG["invalid"])
        if "extras" in data:
            loc, cid = ex.get("locationId"), ex.get("contactId")
            if not (isinstance(loc, str) and loc.strip() and len(loc) <= 200 and isinstance(cid, str) and cid.strip() and len(cid) <= 200):
                return 422, err("invalid", texts.MSG["invalid"])
            fields = {k: (inner.get(k) if isinstance(inner.get(k), str) else "") for k in ("business", "website", "city", "category")}
            fields["contact_id"], installer_id = cid.strip(), loc.strip()
        else:
            fields = {k: data.get(k) for k in ("contact_id", "business", "website", "city", "category")}
            installer_id = str(data.get("installer_id") or "")
        out = service.run_scan(store, crm, installer_id, "action", fields)
        if out["ok"]:
            return 200, {"ok": True, "scan_id": out["scan_id"], "score": out["score"], "report_url": out["report_url"]}
        return out["status"], err(out["code"], out["message"])
    if parts[:1] == ["cron"] and (method, parts[1:]) in (("POST", ["tick"]), ("GET", ["status"])):
        secret = config.get()["CRON_SECRET"]
        if not secret:
            return 503, err("not_configured", "The scheduler is not configured")
        if not hmac.compare_digest((headers.get("X-Cron-Secret") or "").encode(), secret.encode()):
            return 401, err("unauthorized", texts.MSG["unauthorized"])
        if parts[1] == "status":
            return 200, scheduler.status(store)
        return 200, scheduler.tick(store, get_installs(), crm, time.time())
    if (method, parts) == ("GET", ["api", "ops", "version"]):
        return ops_version(headers)
    if (method, parts) == ("POST", ["trigger", "subscribe"]):
        return subscribe(store, headers, body)
    if method == "GET" and len(parts) == 2 and parts[0] == "r":
        s = store.scan(parts[1])
        k = (query.get("k") or [""])[0]
        if not s or s["status"] != "done" or not hmac.compare_digest(k.encode(), (s["report_token"] or "").encode()):
            return 404, err("not_found", "Report not found")
        r = json.loads(s["result"])
        return 200, Html(texts.result_page(store.installer(s["installer_id"]), r["business"], s["score"], r["per"], live=bool(r.get("live"))))
    if method == "GET" and len(parts) == 2 and parts[0] == "usage":
        inst = store.installer(parts[1])
        k = (query.get("k") or [""])[0]
        if not inst or not inst["usage_token_hash"] or not hmac.compare_digest(st.h(k, "usage"), inst["usage_token_hash"]):
            return 404, err("not_found", "Not found")
        return 200, {"installer": inst["id"], **service.usage(store, inst["id"])}
    return 404, err("not_found", "No such route")


class H(http.server.BaseHTTPRequestHandler):
    server_version = "prospect-audit"
    timeout = 15                    # a stalled client (slowloris) frees its thread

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
        hdrs = {"Content-Security-Policy": CSP, "X-Content-Type-Options": "nosniff", "Referrer-Policy": "no-referrer",
                **(payload.headers if isinstance(payload, Html) else {})}
        for k, v in hdrs.items():
            self.send_header(k, v)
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
