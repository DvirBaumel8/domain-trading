"""One address cannot shut the others out (`limits.py`, `app.Handler.body`)."""
import os, pathlib, socket, sys, tempfile, threading, time, unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import app
import config
import limits
from tests.test_insight import PHONE


class Limits(unittest.TestCase):
    def test_a_share_for_each_address_and_time(self):
        now = [0]
        it = limits.Limits(lambda: now[0])
        self.assertEqual([it.ok("x", "192.0.2.1", (2, 60)) for _ in range(3)], [True, True, False])
        self.assertTrue(it.ok("y", "192.0.2.1", (2, 60)) and it.ok("x", "192.0.2.2", (2, 60)))
        now[0] = 61
        self.assertTrue(it.ok("x", "192.0.2.1", (2, 60)))

    def test_a_home_is_one_ipv6_network(self):
        it = limits.Limits()
        self.assertEqual([it.ok("x", a, (1, 60)) for a in ("2001:db8:1:2::1", "2001:db8:1:2:ffff::9", "2001:db8:1:3::1")], [True, False, True])

    def test_places_come_free_again(self):
        it = limits.Limits()
        with it.one_of("a") as a, it.one_of("a") as b, it.one_of("a") as c:
            self.assertEqual((a, b, c), (True, True, False))
        with it.one_of("a") as again:
            self.assertTrue(again)
        self.assertEqual(it._open, {})


class Drip(unittest.TestCase):
    def test_a_sender_that_drips_is_cut_off(self):
        handler = type("H", (app.Handler,), {"svc": app.build(config.Config({"LETTERS_DB": ":memory:"})), "limits": limits.Limits()})
        was, app.PATIENCE = app.PATIENCE, 0.3
        server = app.Server(("127.0.0.1", 0), handler)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            c = socket.create_connection(server.server_address, timeout=5)
            c.sendall(f"POST /upload HTTP/1.1\r\nHost: x\r\nUser-Agent: {PHONE}\r\nContent-Type: multipart/form-data; boundary=b\r\nContent-Length: 9000000\r\n\r\n".encode())
            start = time.time()
            with self.assertRaises(OSError):
                while time.time() - start < 4:
                    c.sendall(b"x"); time.sleep(0.05)
            c.close()
        finally:
            app.PATIENCE = was
            server.shutdown(); server.server_close()

    def test_health_tells_how_full_and_how_slow_and_nothing_else(self):
        with tempfile.TemporaryDirectory() as d:
            cfg = config.Config({"LETTERS_DB": f"{d}/l.sqlite3"})
            pathlib.Path(cfg.db).write_bytes(b"x" * 2_500_000)
            room = app.room(cfg)
        self.assertEqual((room["orders_mb"], room["visits_mb"]), (2.5, 0))
        self.assertTrue(all(isinstance(v, (int, float)) for v in room.values()))
        self.assertGreater(room["disk_free_gb"], 0)

    def test_a_new_version_waits_for_the_customer_in_the_middle(self):
        class Slow(app.BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def do_GET(self):
                time.sleep(0.6)
                self.send_response(200); self.end_headers(); self.wfile.write(b"done")
        server = app.Server(("127.0.0.1", 0), Slow)

        def serve():
            server.serve_forever()
            server.server_close()
        t = threading.Thread(target=serve)
        t.start()
        c = socket.create_connection(server.server_address, timeout=5)
        c.sendall(b"GET / HTTP/1.0\r\n\r\n")
        time.sleep(0.2)
        server.stop_gently()
        t.join(5)
        self.assertFalse(t.is_alive())
        self.assertIn(b"done", c.makefile("rb").read())
        c.close()


if __name__ == "__main__":
    unittest.main()
