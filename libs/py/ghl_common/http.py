"""HTTP server base: a request object, the {"error":{code,message,details}} envelope and a BaseHTTPRequestHandler base.

Subclass Handler and set `routes` (a callable (Req) -> (status, payload)) or override `handle(req)`. Payloads are JSON-able dicts,
or any object with `.body` (bytes) and optional `.content_type`, `.headers`, `.location` (a page). Stdlib only."""
import http.server, json, urllib.parse

MAX_BODY = 65536


def error(code, message, details=None):
    return {"error": {"code": code, "message": message, "details": details or {}}}


class Req:
    def __init__(self, method, path, query, headers, body, client_ip=None):
        self.method, self.path, self.query, self.headers, self.body, self.client_ip = method, path, query, headers, body, client_ip


class Handler(http.server.BaseHTTPRequestHandler):
    timeout = 15                        # a stalled client (slowloris) frees its thread
    server_version = "httpd"            # shown to clients in the Server header: no product name
    max_body = MAX_BODY
    default_headers = {}                # sent with every response; a page's own headers win

    def version_string(self):
        return self.server_version

    def log_message(self, *a):
        pass

    def handle_request(self, req):
        """Override: -> (status, payload)."""
        return 404, error("not_found", "No such route")

    def send_payload(self, status, payload):
        extra = {}
        if hasattr(payload, "body"):            # a page: raw body, own type and headers
            raw, ctype = payload.body, getattr(payload, "content_type", "text/html; charset=utf-8")
            extra = dict(getattr(payload, "headers", None) or {})
            if getattr(payload, "location", None):
                extra["Location"] = str(payload.location)
        else:
            raw, ctype = json.dumps(payload).encode(), "application/json"
            if status in (301, 302, 303, 307) and isinstance(payload, dict) and payload.get("location"):
                extra["Location"] = str(payload["location"])
        extra = {**self.default_headers, **extra}
        for k in [k for k in extra if k.lower() == "content-type"]:     # a page's own Content-Type header wins, sent once
            ctype = extra.pop(k)
        self.send_response(status)
        self.send_header("Content-Type", ctype)
        for k, v in extra.items():
            self.send_header(k, v)
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(raw)

    def read_body(self):
        """-> bytes, or None when over max_body (a 413 has been sent)."""
        try:
            n = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            n = 0
        if n > self.max_body:
            self.send_payload(413, error("body_too_large", "Body too large"))
            return None
        return self.rfile.read(n) if n > 0 else b""

    def dispatch(self):
        url = urllib.parse.urlsplit(self.path)
        body = self.read_body()
        if body is None:
            return
        method = "GET" if self.command == "HEAD" else self.command
        req = Req(method, url.path, urllib.parse.parse_qs(url.query), self.headers, body, self.client_address[0])
        try:
            status, payload = self.handle_request(req)
        except Exception:                       # never leak internals or secrets
            status, payload = 500, error("internal_error", "Internal error")
        self.send_payload(status, payload)

    do_GET = do_POST = do_HEAD = dispatch
