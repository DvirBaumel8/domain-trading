"""Issue 273: after the site check answers "too slow", nothing of it is left running (connection closed, thread ended)."""
import os, socket, sys, threading, time, unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import sitecheck  # noqa: E402


class DripServer:
    def __init__(self, interval):
        self.interval = interval
        self.srv = socket.socket()
        self.srv.bind(("127.0.0.1", 0))
        self.srv.listen(20)
        self.port = self.srv.getsockname()[1]
        self.stop = False
        threading.Thread(target=self.accept, daemon=True).start()

    def accept(self):
        while not self.stop:
            try:
                c, _ = self.srv.accept()
            except OSError:
                return
            threading.Thread(target=self.serve, args=(c,), daemon=True).start()

    def serve(self, c):
        try:
            c.recv(4096)
            c.sendall(b"HTTP/1.1 200 OK\r\nContent-Length: 1000000\r\n\r\n")
            while not self.stop:
                c.sendall(b"x")
                time.sleep(self.interval)
        except OSError:
            pass
        finally:
            c.close()


class TestCancel(unittest.TestCase):
    def test_no_thread_left_after_too_slow(self):
        srv = DripServer(0.2)
        self.addCleanup(lambda: (setattr(srv, "stop", True), srv.srv.close()))
        with mock.patch.object(sitecheck, "TOTAL_TIMEOUT", 1), \
                mock.patch.object(sitecheck, "_public_addresses", lambda h: ["127.0.0.1"]):
            for _ in range(3):
                r = sitecheck.run_check(f"http://localhost:{srv.port}")
                self.assertTrue(r["timed_out"])
        time.sleep(1)
        left = [t for t in threading.enumerate() if t.name == "sitecheck-worker"]
        self.assertEqual(left, [])


if __name__ == "__main__":
    unittest.main()
