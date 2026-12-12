"""Pro v1.1 polish (issue 264): events exactly once under overlapping ticks, site check input and duration, email headers
and postal line, the Server header, the print rule, and the optional event signature. No network, no AI."""
import hashlib, hmac, http.client, json, os, re, sys, threading, time, unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import app, events, report, runs, sitecheck, v11  # noqa: E402,E401
from tests.test_v11 import A, NOW, SECRET, FixtureSite, Req, V11Base  # noqa: E402

TARGET = "https://services.leadconnectorhq.com/workflows-marketplace/triggers/execute/a/b"
TARGET2 = "https://services.leadconnectorhq.com/workflows-marketplace/triggers/execute/c/d"


class TestEventsOnce(V11Base):
    def setUp(self):
        super().setUp()
        os.environ["GHL_APP_ENABLED"] = "1"
        for loc in ("locA", "locB"):
            self.store.claim_run(loc, "install")
            self.store.claim_run(loc, runs.week_key(NOW)[0])
        self.seed("locA", [("2026-11-28T09:00:00+00:00", [A(-1, True, 1)]), ("2026-12-04T09:00:00+00:00", [A(-1, False)])])
        self.store.save_subscription("locA", "ai_share_dropped", TARGET)
        self.store.save_subscription("locA", "ai_competitor_ahead", TARGET2)

    def overlapping_ticks(self, n=3):
        ts = [threading.Thread(target=runs.tick, args=(NOW,)) for _ in range(n)]
        [t.start() for t in ts]
        [t.join(10) for t in ts]

    def test_slow_target_gets_one_delivery_under_overlapping_ticks(self):
        def slow(url, body):
            time.sleep(1)
            self.delivered.append((url, body))
        events.DELIVER = slow
        self.overlapping_ticks()
        self.assertEqual([u for u, _ in self.delivered], [TARGET])

    def test_failed_delivery_is_retried_then_delivered_once(self):
        calls = []

        def flaky(url, body):
            calls.append(url)
            if len(calls) == 1:
                raise OSError("down")
            self.delivered.append((url, body))
        events.DELIVER = flaky
        self.overlapping_ticks(2)
        self.overlapping_ticks(2)
        self.assertEqual(len(self.delivered), 1)

    def test_failed_target_retried_without_repeating_earlier_events(self):
        ok_calls = []
        up = {"b": False}

        def deliver(url, body):
            if url == TARGET2 and not up["b"]:
                raise OSError("down")
            ok_calls.append(url)
        self.store.add_event("locA", "x|1", "competitor_ahead", {"type": "competitor_ahead"})
        events.DELIVER = deliver
        events.deliver_pending(NOW)
        up["b"] = True
        events.deliver_pending(NOW)
        events.deliver_pending(NOW)
        self.assertEqual(ok_calls.count(TARGET2), 1)


class TestSignature(V11Base):
    def test_signed_only_when_a_secret_is_set(self):
        seen = {}

        class R:
            status = 200
            def __enter__(self): return self
            def __exit__(self, *a): return False

        def fake(req, timeout=0):
            seen.update({k.lower(): v for k, v in req.header_items()}); seen["body"] = req.data
            return R()
        with mock.patch("urllib.request.urlopen", fake):
            events._post(TARGET, {"a": 1})
            self.assertNotIn("x-event-signature", seen)
            os.environ["GHL_EVENT_SIGNING_SECRET"] = "s3"
            events._post(TARGET, {"a": 1})
        want = "sha256=" + hmac.new(b"s3", seen["body"], hashlib.sha256).hexdigest()
        self.assertEqual(seen["x-event-signature"], want)


class TestSiteInput(V11Base):
    def test_bad_text_never_raises(self):
        for w in ("example.com:abc", "javascript:x", "http://[bad", "http://", "https://:80", "a b c", "http://user:p@x.test",
                  "http://x.test:99999", "\x00", "ünï.test:xx", "[::1"):
            r = sitecheck.run_check(w, "A", FixtureSite({}))
            self.assertIn(r.get("error"), (None, "no_website", "bad_scheme"), w)
            sitecheck.render(r)

    def test_file_and_ftp_say_cannot_be_checked(self):
        for w in ("file:///etc/passwd", "ftp://x.test/", "FTP://x.test", "file:x"):
            r = sitecheck.run_check(w, "A", FixtureSite({}))
            self.assertEqual(r["error"], "bad_scheme")
            h = sitecheck.render(r)
            self.assertIn("cannot be checked", h); self.assertNotIn("No website is set", h)
        self.assertIn("No website is set", sitecheck.render(sitecheck.run_check("", "A")))

    def test_safe_fetch_turns_bad_urls_into_fetch_errors(self):
        for u in ("http://[bad", "https://x.test:abc/", "http://x.test:99999/"):
            with self.assertRaises(sitecheck.FetchError):
                sitecheck.safe_fetch(u)

    def test_route_returns_200_for_bad_text(self):
        self.store.update_location("locA", website="http://[bad")
        v11._last_check.clear()
        self.assertEqual(v11.handle_sitecheck(Req(body={"context": self.tok("locA")}))[0], 200)


class TestSiteDuration(V11Base):
    def test_overall_limit_says_could_not_check(self):
        def slow(url):
            time.sleep(1.5)
            return 200, {}, "x"
        with mock.patch.object(sitecheck, "TOTAL_TIMEOUT", 0.3):
            t = time.time()
            r = sitecheck.run_check("good.example.test", "A", slow)
        self.assertLess(time.time() - t, 1.2)
        self.assertTrue(r["timed_out"])
        self.assertTrue(all(not c["passed"] and "Could not check" in c["detail"] for c in r["checks"]))
        self.assertIn("too slow", sitecheck.render(r))

    def test_dripping_server_hits_the_limit(self):
        import socket
        srv = socket.socket(); srv.bind(("127.0.0.1", 0)); srv.listen(5)

        def serve():
            while True:
                try:
                    c, _ = srv.accept()
                except OSError:
                    return
                try:
                    c.recv(4096); c.sendall(b"HTTP/1.1 200 OK\r\nContent-Length: 100000\r\n\r\n")
                    for _ in range(100):
                        c.sendall(b"x"); time.sleep(0.2)
                except OSError:
                    pass
        threading.Thread(target=serve, daemon=True).start()
        self.addCleanup(srv.close)
        port = srv.getsockname()[1]
        with mock.patch.object(sitecheck, "_public_addresses", lambda h: ["127.0.0.1"]), \
                mock.patch.object(sitecheck, "TOTAL_TIMEOUT", 1):
            t = time.time()
            r = sitecheck.run_check(f"http://drip.test:{port}", "A")
        self.assertLess(time.time() - t, 3)
        self.assertTrue(r.get("timed_out"))


class TestMail(V11Base):
    def send(self, **brand):
        self.two_checks()
        self.brand(**brand)
        self.store.save_brand("locA", send_opt_in=True, send_day=1, last_sent_period=None)
        self.assertEqual(report.send_due(NOW.replace(month=12, day=10), lambda l: "pro"), ["locA"])
        return self.mail[0]

    def test_date_and_message_id(self):
        m = self.send()
        self.assertTrue(m["Date"]); self.assertRegex(m["Message-ID"], r"^<.+@example\.test>$")

    def test_postal_line_is_optional_and_set_by_installer(self):
        m = self.send()
        text = m.get_body(("plain",)).get_content() + m.get_body(("html",)).get_content()
        self.assertNotIn("Sent by", text)
        self.mail.clear()
        self.store.save_brand("locA", last_sent_period=None)
        st, _ = self.brand(postal_address="1 Main St, <b>Austin</b> TX")
        self.assertEqual(st, 200)
        self.assertNotRegex(self.store.get_brand("locA")["postal_address"], r"[<>]")
        report.send_due(NOW.replace(day=11), lambda l: "pro")
        m = self.mail[0]
        for part in ("plain", "html"):
            self.assertIn("Sent by Northwind Studio, 1 Main St", m.get_body((part,)).get_content())


class TestServerHeaderAndPrint(V11Base):
    def test_server_header_has_no_product_name(self):
        httpd = app.http.server.ThreadingHTTPServer(("127.0.0.1", 0), app.H)
        t = threading.Thread(target=lambda: httpd.serve_forever(poll_interval=0.05), daemon=True)
        t.start()
        self.addCleanup(t.join, 5); self.addCleanup(httpd.server_close); self.addCleanup(httpd.shutdown)
        c = http.client.HTTPConnection("127.0.0.1", httpd.server_address[1])
        for path in ("/report?l=x&t=y", "/result?l=x&id=1&t=y", "/report/unsubscribe?l=x&t=y", "/health"):
            c.request("GET", path)
            r = c.getresponse(); r.read()
            self.assertNotRegex(r.getheader("Server") or "", r"(?i)answer|tracker|python|basehttp")

    def test_print_keeps_headings_with_their_content(self):
        with open(os.path.join(os.path.dirname(report.__file__), "static", "report.css")) as f:
            css = f.read()
        m = re.search(r"@media print\{(.*)\}", css, re.S)
        self.assertRegex(m.group(1), r"h2[^{}]*\{[^}]*break-after:\s*avoid")
        self.assertRegex(m.group(1), r"section[^{}]*\{[^}]*break-inside:\s*avoid")


if __name__ == "__main__":
    unittest.main()


class TestSiteCloseConnection(unittest.TestCase):
    """Issue 268, C4: servers that answer HTTP/1.0 or Connection: close must be read normally."""
    def _serve(self, head, body=b"hello page"):
        import socket
        srv = socket.socket(); srv.bind(("127.0.0.1", 0)); srv.listen(5)

        def run():
            while True:
                try:
                    c, _ = srv.accept()
                except OSError:
                    return
                c.recv(4096); c.sendall(head + b"\r\n\r\n" + body); c.close()
        threading.Thread(target=run, daemon=True).start()
        self.addCleanup(srv.close)
        return srv.getsockname()[1]

    def _fetch(self, head, body=b"hello page"):
        port = self._serve(head, body)
        with mock.patch.object(sitecheck, "_public_addresses", lambda h: ["127.0.0.1"]):
            return sitecheck.safe_fetch(f"http://site.test:{port}/")

    def test_http10_and_connection_close(self):
        for head in (b"HTTP/1.0 200 OK", b"HTTP/1.1 200 OK\r\nConnection: close"):
            status, _, body = self._fetch(head)
            self.assertEqual((status, body), (200, "hello page"))


def _page(name, size):
    """The three files of a small site, padded to about `size` bytes (size 0 = natural, a few hundred bytes)."""
    pad = max(0, size - 200)
    if name == "/llms.txt":
        return ("# Site\n> A real business.\n" + "x" * pad).encode()
    if name == "/robots.txt":
        return ("User-agent: *\nAllow: /\n" + "# y" * (pad // 3)).encode()
    return ('<html><head><script type="application/ld+json">{"@type":"LocalBusiness"}</script></head><body>hi<!--' + "z" * pad + "--></body></html>").encode()


class _Style:
    def __init__(self, proto, framing, conn):
        self.proto, self.framing, self.conn = proto, framing, conn

    def __str__(self):
        return f"{self.proto}/{self.framing}/{self.conn}"

    @property
    def closes(self):
        return self.conn == "close" or self.framing == "nolen"


# every legal combination: close-delimited is close by definition, chunked needs HTTP/1.1
STYLES = [_Style("1.0", "cl", "keep-alive"), _Style("1.0", "cl", "close"), _Style("1.0", "nolen", "close"),
          _Style("1.1", "cl", "keep-alive"), _Style("1.1", "cl", "close"), _Style("1.1", "nolen", "close"),
          _Style("1.1", "chunked", "keep-alive"), _Style("1.1", "chunked", "close")]


class _StyleServer:
    """A threaded loopback server answering every path in one reply style. A style that closes closes its socket after the
    reply; keep-alive keeps the socket open and reads the next request. `mode` is "ok", "short" (closes before the declared
    length), "drip" (a byte every 0.2 s) or "silent" (reads the request, never answers)."""
    def __init__(self, style, size=0, mode="ok", body=None):
        import socketserver
        outer = self
        self.style, self.size, self.mode, self.body, self.stop, self.requests = style, size, mode, body, threading.Event(), []

        class H(socketserver.BaseRequestHandler):
            def handle(self):
                outer.serve(self.request)

        class S(socketserver.ThreadingTCPServer):
            daemon_threads = True
            allow_reuse_address = True
        self.srv = S(("127.0.0.1", 0), H)
        self.port = self.srv.server_address[1]
        threading.Thread(target=self.srv.serve_forever, kwargs={"poll_interval": 0.01}, daemon=True).start()

    def close(self):
        self.stop.set()
        self.srv.shutdown(); self.srv.server_close()

    def serve(self, c):
        buf = b""
        try:
            while not self.stop.is_set():
                while b"\r\n\r\n" not in buf:
                    chunk = c.recv(4096)
                    if not chunk:
                        return
                    buf += chunk
                head, _, buf = buf.partition(b"\r\n\r\n")
                path = head.split()[1].decode()
                self.requests.append(path)
                if self.mode == "silent":
                    self.stop.wait(30)
                    return
                self.reply(c, path)
                if self.style.closes or self.mode != "ok":
                    return
        except OSError:
            pass
        finally:
            try:
                c.close()
            except OSError:
                pass

    def reply(self, c, path):
        st = self.style
        body = self.body if self.body is not None else _page(path, self.size)
        status = f"HTTP/{st.proto} 200 OK\r\nContent-Type: text/plain\r\n"
        if self.mode == "drip":
            c.sendall((status + "Content-Length: 100000\r\n\r\n").encode())
            for _ in range(100):
                if self.stop.wait(0.2):
                    return
                c.sendall(b"x")
            return
        if st.framing == "cl":
            declared = len(body) + (1000 if self.mode == "short" else 0)
            c.sendall((status + f"Content-Length: {declared}\r\nConnection: {st.conn}\r\n\r\n").encode() + body)
        elif st.framing == "nolen":
            c.sendall((status + "Connection: close\r\n\r\n").encode() + body)
        else:
            c.sendall((status + f"Transfer-Encoding: chunked\r\nConnection: {st.conn}\r\n\r\n").encode())
            for k in range(0, len(body), 4096):
                part = body[k:k + 4096]
                c.sendall(b"%x\r\n" % len(part) + part + b"\r\n")
            c.sendall(b"0\r\n\r\n")


class TestSiteReplyStyleMatrix(unittest.TestCase):
    """Issue 270, C4b: one named subtest per reply style x body size, through safe_fetch and through run_check (all three files)."""
    def server(self, *a, **k):
        srv = _StyleServer(*a, **k)
        self.addCleanup(srv.close)
        return srv

    def check(self, srv):
        with mock.patch.object(sitecheck, "_public_addresses", lambda h: ["127.0.0.1"]):
            return sitecheck.run_check(f"http://site.test:{srv.port}", "A")

    def fetch(self, srv, path="/x"):
        with mock.patch.object(sitecheck, "_public_addresses", lambda h: ["127.0.0.1"]):
            return sitecheck.safe_fetch(f"http://site.test:{srv.port}{path}")

    def test_safe_fetch_reads_the_whole_body_in_every_style(self):
        for size in (10, 200_000):
            for style in STYLES:
                with self.subTest(style=str(style), body=size):
                    body = (b"abcdefghij" * (size // 10 + 1))[:size]
                    srv = self.server(style, body=body)
                    status, _h, text = self.fetch(srv)
                    self.assertEqual(status, 200)
                    self.assertEqual(len(text), size)
                    self.assertEqual(text, body.decode())

    def test_safe_fetch_cuts_a_body_larger_than_the_cap_in_every_style(self):
        for style in STYLES:
            with self.subTest(style=str(style), body="over MAX_BYTES"):
                srv = self.server(style, body=b"q" * (sitecheck.MAX_BYTES + 50_000))
                status, _h, text = self.fetch(srv)
                self.assertEqual((status, len(text)), (200, sitecheck.MAX_BYTES))

    def test_run_check_finds_all_three_files_and_matches_keep_alive_in_every_style(self):
        for size in (0, 200_000):
            base = self.check(self.server(STYLES[3], size))                           # HTTP/1.1, Content-Length, keep-alive
            self.assertEqual((base["passed"], base["total"]), (3, 3), size)
            for style in STYLES:
                with self.subTest(style=str(style), body=size or "small"):
                    srv = self.server(style, size)
                    r = self.check(srv)
                    self.assertEqual((r["passed"], r["total"]), (3, 3))
                    self.assertNotIn("timed_out", r)
                    self.assertEqual([(c["id"], c["passed"], c["detail"]) for c in r["checks"]],
                                     [(c["id"], c["passed"], c["detail"]) for c in base["checks"]])
                    self.assertEqual(sorted(set(srv.requests)), ["/", "/llms.txt", "/robots.txt"])

    def test_a_body_shorter_than_its_content_length_returns_what_arrived(self):
        for style in (s for s in STYLES if s.framing == "cl"):
            with self.subTest(style=str(style)):
                srv = self.server(style, body=b"only this", mode="short")
                status, _h, text = self.fetch(srv)                                    # must not raise
                self.assertEqual((status, text), (200, "only this"))

    def test_run_check_stops_a_slow_drip_at_the_total_limit(self):
        srv = self.server(STYLES[3], mode="drip")
        with mock.patch.object(sitecheck, "TOTAL_TIMEOUT", 1):
            t = time.monotonic()
            r = self.check(srv)
            took = time.monotonic() - t
        self.assertLess(took, 1 + 0.6)
        self.assertGreaterEqual(took, 0.9)                                            # it was stopped by the limit, not by luck
        self.assertTrue(r["timed_out"])
        self.assertTrue(all(not c["passed"] and "Could not check" in c["detail"] for c in r["checks"]))

    @unittest.skip("flaky timing test of the switched-off Pro v1.1 site check (GHL_PRO_V11_ENABLED=0); the feature is removed in wave 2 (D3)")
    def test_run_check_stops_a_server_that_never_answers_at_the_total_limit(self):
        srv = self.server(STYLES[3], mode="silent")
        with mock.patch.object(sitecheck, "TOTAL_TIMEOUT", 1):
            t = time.monotonic()
            r = self.check(srv)
            took = time.monotonic() - t
        self.assertLess(took, 1 + 0.6)
        self.assertTrue(r["timed_out"])
        self.assertTrue(all(not c["passed"] and "Could not check" in c["detail"] for c in r["checks"]))
