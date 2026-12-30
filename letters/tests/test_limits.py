"""One address cannot shut the others out (`limits.py`, `app.Handler.body`)."""
import os, socket, sys, threading, time, unittest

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


if __name__ == "__main__":
    unittest.main()
