import socket, unittest, urllib.request


class NoNetwork(unittest.TestCase):
    """Any outbound socket connect (except to loopback) or urlopen raises AssertionError("network in test")."""
    def setUp(self):
        super().setUp()
        self._net = (socket.socket.connect, urllib.request.urlopen)
        real = socket.socket.connect

        def guarded(sock, addr, *a, **k):
            if isinstance(addr, tuple) and addr[0] in ("127.0.0.1", "::1", "localhost"):
                return real(sock, addr, *a, **k)
            raise AssertionError("network in test")

        def boom(*a, **k):
            raise AssertionError("network in test")
        socket.socket.connect, urllib.request.urlopen = guarded, boom

    def tearDown(self):
        socket.socket.connect, urllib.request.urlopen = self._net
        super().tearDown()
