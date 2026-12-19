import http.server, json, threading, urllib.error, urllib.request

from ghl_common import http as gh
from ghl_common.tests.base import NoNetwork


class Page:
    body, content_type, headers, location = b"<p>hi</p>", "text/html; charset=utf-8", {"X-A": "1"}, None


class TextPage:
    body, headers, location = b"User-agent: *", {"Content-Type": "text/plain; charset=utf-8"}, None


class H(gh.Handler):
    max_body = 10
    default_headers = {"X-Default": "d", "X-A": "default"}

    def handle_request(self, req):
        if req.path == "/boom":
            raise RuntimeError("secret detail")
        if req.path == "/page":
            return 200, Page()
        if req.path == "/text":
            return 200, TextPage()
        if req.path == "/go":
            return 302, {"location": "/there"}
        return 200, {"method": req.method, "q": req.query, "n": len(req.body), "ip": req.client_ip}


class Server(NoNetwork):
    def setUp(self):
        super().setUp()
        self.srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H)
        threading.Thread(target=self.srv.serve_forever, kwargs={"poll_interval": 0.01}, daemon=True).start()
        self.base = f"http://127.0.0.1:{self.srv.server_port}"

    def tearDown(self):
        self.srv.shutdown(); self.srv.server_close()
        super().tearDown()

    def get(self, path, data=None, method=None):
        opener = urllib.request.build_opener(type("N", (urllib.request.HTTPRedirectHandler,), {"redirect_request": lambda *a, **k: None}))
        try:
            r = opener.open(urllib.request.Request(self.base + path, data=data, method=method), timeout=5)
        except urllib.error.HTTPError as e:
            r = e
        return r.status if hasattr(r, "status") else r.code, dict(r.headers), r.read()

    def test_json_page_redirect_and_headers(self):
        s, h, b = self.get("/x?a=1", data=b"abc")
        self.assertEqual((s, json.loads(b)["q"], json.loads(b)["n"]), (200, {"a": ["1"]}, 3))
        self.assertEqual(h["X-Default"], "d")
        self.assertEqual(h["Server"], "httpd")
        s, h, b = self.get("/page")
        self.assertEqual((s, b, h["X-A"], h["Content-Type"]), (200, b"<p>hi</p>", "1", "text/html; charset=utf-8"))
        s, h, _ = self.get("/go")
        self.assertEqual((s, h["Location"]), (302, "/there"))

    def test_page_content_type_header_sent_once(self):
        import http.client
        c = http.client.HTTPConnection("127.0.0.1", self.srv.server_port)
        c.request("GET", "/text")
        r = c.getresponse()
        r.read()
        types = [v for k, v in r.getheaders() if k.lower() == "content-type"]
        c.close()
        self.assertEqual(types, ["text/plain; charset=utf-8"])

    def test_errors_use_the_envelope_and_never_leak(self):
        s, _, b = self.get("/boom")
        self.assertEqual((s, json.loads(b)["error"]["code"]), (500, "internal_error"))
        self.assertNotIn(b"secret", b)
        s, _, b = self.get("/x", data=b"x" * 11, method="POST")
        self.assertEqual((s, json.loads(b)["error"]["code"]), (413, "body_too_large"))

    def test_basics(self):
        self.assertEqual(H.timeout, 15)
        self.assertEqual(gh.error("c", "m"), {"error": {"code": "c", "message": "m", "details": {}}})
        self.assertEqual(gh.error("c", "m", {"k": 1})["error"]["details"], {"k": 1})
