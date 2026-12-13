import http.server, json, os, tempfile, threading, unittest

from ghl_common import tick
from ghl_common.tests.base import NoNetwork


class Helpers(unittest.TestCase):
    def test_env_file(self):
        p = os.path.join(tempfile.mkdtemp(), "env")
        with open(p, "w") as f:
            f.write("# c\n\nA=1\nexport B='two words'\nC=\"q\"\nD=x # note\nE=a#b\nbad line\n=novalue\n")
        self.assertEqual(tick.parse_env_file(p), {"A": "1", "B": "two words", "C": "q", "D": "x", "E": "a#b"})
        self.assertEqual(tick.parse_env_file(p + ".missing"), {})

    def test_loopback_and_url_problem(self):
        for h in ("127.0.0.1", "localhost", "::1"):
            self.assertTrue(tick.is_loopback(h))
        for h in ("10.0.0.1", "example.com", "", None):
            self.assertFalse(tick.is_loopback(h))
        self.assertIsNone(tick.url_problem("http://127.0.0.1:8080/cron/tick"))
        self.assertIsNotNone(tick.url_problem("http://example.com/cron/tick"))
        self.assertIsNotNone(tick.url_problem("https://127.0.0.1/cron/tick"))
        self.assertIsNone(tick.url_problem("https://example.com/cron/tick", allow_remote=True))
        self.assertEqual(tick.url_problem("http://127.0.0.1:99999/x"), "bad tick URL")
        self.assertEqual(tick.url_problem("ftp://127.0.0.1/x", allow_remote=True), "bad tick URL")

    def test_int_env(self):
        os.environ["T_N"] = "5000"
        try:
            self.assertEqual(tick.int_env("T_N", 3, 1, 900), 900)
            os.environ["T_N"] = "junk"
            self.assertEqual(tick.int_env("T_N", 3, 1, 900), 3)
        finally:
            del os.environ["T_N"]

    def test_lock(self):
        p = os.path.join(tempfile.mkdtemp(), "sub", "lock")
        first, held = tick.try_lock(p)
        self.assertTrue(held)
        second, held2 = tick.try_lock(p)
        self.assertFalse(held2)
        second.close(); first.close()
        self.assertEqual(tick.try_lock("/proc/none/x"), (None, True))


class Post(NoNetwork):
    def serve(self, status, body, delay=0):
        seen = self.seen = []

        class H(http.server.BaseHTTPRequestHandler):
            def do_POST(self):
                seen.append((self.path, self.headers.get("X-Cron-Secret")))
                if delay:
                    import time; time.sleep(delay)
                raw = body if isinstance(body, bytes) else json.dumps(body).encode()
                self.send_response(status); self.send_header("Content-Length", str(len(raw))); self.end_headers(); self.wfile.write(raw)

            def log_message(self, *a):
                pass
        srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H)
        threading.Thread(target=srv.serve_forever, kwargs={"poll_interval": 0.01}, daemon=True).start()
        self.addCleanup(lambda: (srv.shutdown(), srv.server_close()))
        return f"http://127.0.0.1:{srv.server_port}/cron/tick?x=1"

    def test_posts_header_and_hands_parsed_json_to_interpret(self):
        url = self.serve(200, {"ran": True})
        out = tick.post_tick(url, "S3", 5, lambda status, data: ("ok", status, str(data)))
        self.assertEqual(out, ("ok", 200, "{'ran': True}"))
        self.assertEqual(self.seen, [("/cron/tick?x=1", "S3")])

    def test_non_json_body_is_none(self):
        url = self.serve(502, b"<html>")
        self.assertEqual(tick.post_tick(url, "S", 5, lambda s, d: (s, d, "")), (502, None, ""))

    def test_connection_refused_and_timeout(self):
        res = tick.post_tick("http://127.0.0.1:1/x", "S", 2, lambda *a: ("unreachable",) * 3)
        self.assertEqual(res[0], "fail-conn")
        url = self.serve(200, {}, delay=1.5)
        res = tick.post_tick(url, "S", 1, lambda *a: ("unreachable",) * 3)
        self.assertEqual(res[:2], ("fail-timeout", None))
        self.assertNotIn("S", res[2].replace("no answer within 1s", ""))
