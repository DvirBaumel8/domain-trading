"""A client that opens a connection and stalls (slowloris) is dropped after the handler's socket timeout."""
import os, socket, sys, time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import test_server as ts  # noqa: E402

server = ts.server


class SlowClient(ts.Base):
    def test_handler_has_a_socket_timeout(self):
        self.assertEqual(server.H.timeout, 15)

    def test_a_stalled_request_is_closed(self):
        old = server.H.timeout
        server.H.timeout = 0.4
        try:
            s = socket.create_connection(("127.0.0.1", self.port), timeout=5)
            s.sendall(b"POST /api/check HTTP/1.1\r\nHost: x\r\nContent-Length: 50\r\n\r\n{")     # body never completes
            t = time.time()
            try:
                data = s.recv(1024)
            except socket.timeout:
                self.fail("the server kept a stalled connection open")
            self.assertLess(time.time() - t, 3)
            self.assertIn(data, (b"",) if not data.startswith(b"HTTP") else (data,))
            s.close()
        finally:
            server.H.timeout = old
