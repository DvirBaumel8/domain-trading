import importlib.util, os, unittest

import crm as crm_mod, netguard

PUB, PRIV = "93.184.216.34", "10.0.0.5"


def answer(*ips):
    return lambda host, port, **k: [(0, 0, 0, "", (ip, port)) for ip in ips]


class FakeSock:
    def __init__(self, reply=b"HTTP/1.1 200 OK\r\n\r\n"):
        self.reply, self.sent, self.closed = reply, b"", False

    def settimeout(self, t): pass
    def sendall(self, b): self.sent += b
    def recv(self, n):
        r, self.reply = self.reply, b""
        return r
    def close(self): self.closed = True


class Rig:
    """Injected connector and TLS wrapper: records every connect, never opens a socket."""
    def __init__(self, reply=b"HTTP/1.1 200 OK\r\n\r\n"):
        self.connects, self.tls_hosts, self.socks, self.reply = [], [], [], reply

    def connector(self, ip, port, timeout):
        self.connects.append((ip, port))
        s = FakeSock(self.reply)
        self.socks.append(s)
        return s

    def tls(self, sock, host):
        self.tls_hosts.append(host)
        return sock

    def crm(self, resolver):
        return crm_mod.CRM(lambda i: None, webhook_resolver=resolver, connector=self.connector, tls_wrapper=self.tls)


class TestSafePost(unittest.TestCase):
    def test_redirect_to_internal_is_not_followed(self):
        rig = Rig(b"HTTP/1.1 302 Found\r\nLocation: http://127.0.0.1:8080/internal\r\n\r\n")
        with self.assertRaises(crm_mod.CRMError) as cm:
            rig.crm(answer(PUB)).send_webhook("https://hooks.example/lead", {"a": 1})
        self.assertEqual(str(cm.exception), "webhook_http_302")
        self.assertEqual(rig.connects, [(PUB, 443)])            # one connection, nothing to 127.0.0.1

    def test_every_3xx_fails(self):
        for code in (301, 303, 307, 308):
            rig = Rig(f"HTTP/1.1 {code} X\r\nLocation: https://hooks.example/x\r\n\r\n".encode())
            with self.assertRaises(crm_mod.CRMError):
                rig.crm(answer(PUB)).send_webhook("https://hooks.example/lead", {})
            self.assertEqual(len(rig.connects), 1)

    def test_success_connects_to_vetted_ip_keeps_name(self):
        rig = Rig()
        rig.crm(answer(PUB)).send_webhook("https://hooks.example/lead?x=1", {"a": 1})
        self.assertEqual(rig.connects, [(PUB, 443)]); self.assertEqual(rig.tls_hosts, ["hooks.example"])
        sent = rig.socks[0].sent
        self.assertTrue(sent.startswith(b"POST /lead?x=1 HTTP/1.1\r\nHost: hooks.example\r\n"))

    def test_name_resolving_to_private_is_blocked(self):
        for ip in (PRIV, "127.0.0.1", "169.254.169.254", "192.0.0.192"):
            rig = Rig()
            with self.assertRaises(crm_mod.CRMError) as cm:
                rig.crm(answer(ip)).send_webhook("https://hooks.example/lead", {})
            self.assertEqual(str(cm.exception), "webhook_blocked"); self.assertEqual(rig.connects, [])

    def test_one_private_answer_refuses_the_host(self):
        rig = Rig()
        with self.assertRaises(crm_mod.CRMError):
            rig.crm(answer(PUB, PRIV)).send_webhook("https://hooks.example/lead", {})
        self.assertEqual(rig.connects, [])

    def test_rebinding_public_then_private_connects_only_to_first(self):
        calls = []

        def resolver(host, port, **k):
            calls.append(host)
            return [(0, 0, 0, "", (PUB if len(calls) == 1 else PRIV, port))]
        rig = Rig()
        rig.crm(resolver).send_webhook("https://hooks.example/lead", {})
        self.assertEqual(len(calls), 1)                          # resolved once
        self.assertEqual(rig.connects, [(PUB, 443)])

    def test_ipv4_mapped_private_ipv6_is_blocked(self):
        for ip in ("::ffff:10.0.0.5", "::ffff:127.0.0.1", "64:ff9b::a00:5", "2002:a00:5::1", "::1", "fe80::1"):
            rig = Rig()
            with self.assertRaises(crm_mod.CRMError, msg=ip):
                rig.crm(answer(ip)).send_webhook("https://hooks.example/lead", {})
            self.assertEqual(rig.connects, [])
        rig = Rig()
        rig.crm(answer("::ffff:93.184.216.34")).send_webhook("https://hooks.example/lead", {})   # mapped public stays allowed
        self.assertEqual(len(rig.connects), 1)

    def test_url_rules(self):
        for url in ("http://hooks.example/x", "https://u:p@hooks.example/x", "https://hooks.example:8443/x", "https://127.0.0.1/x",
                    "https://2130706433/x", "https://0x7f.1/x", "https://[::1]/x", "https://localhost/x", "ftp://hooks.example/x", "https://a b.example/"):
            rig = Rig()
            with self.assertRaises(crm_mod.CRMError, msg=url):
                rig.crm(answer(PUB)).send_webhook(url, {})
            self.assertEqual(rig.connects, [], url)

    def test_connect_error_tries_next_vetted_ip_only(self):
        rig, seen = Rig(), []

        def connector(ip, port, timeout):
            seen.append(ip)
            if len(seen) == 1:
                raise OSError("down")
            return rig.connector(ip, port, timeout)
        c = crm_mod.CRM(lambda i: None, webhook_resolver=answer(PUB, "93.184.216.35"), connector=connector, tls_wrapper=rig.tls)
        c.send_webhook("https://hooks.example/x", {})
        self.assertEqual(seen, [PUB, "93.184.216.35"])

    def test_api_transport_does_not_follow_redirects_or_use_proxy(self):
        import urllib.request
        self.assertEqual(crm_mod._NoRedirect().redirect_request(None, None, 302, "", {}, "http://127.0.0.1/"), None)
        self.assertFalse(any(isinstance(h, urllib.request.ProxyHandler) for h in crm_mod._OPENER.handlers))   # empty ProxyHandler adds no proxy_open, and the default one is replaced


SAMPLES = ["8.8.8.8", "93.184.216.34", "10.0.0.1", "127.0.0.1", "169.254.169.254", "169.254.0.1", "192.0.0.192", "192.0.0.1", "100.64.0.1",
           "172.16.0.1", "192.168.1.1", "198.18.0.1", "224.0.0.1", "0.0.0.0", "255.255.255.255", "::1", "::", "fe80::1", "fc00::1",
           "2001:db8::1", "2606:4700::1111", "::ffff:10.0.0.5", "::ffff:8.8.8.8", "64:ff9b::a00:5", "64:ff9b::808:808",
           "2002:a00:5::1", "2002:808:808::1", "::a00:5", "garbage", "fe80::1%eth0"]


class TestDrift(unittest.TestCase):
    def test_matches_safe_fetch(self):
        path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "ai-visibility-check", "engine", "aivis", "safe_fetch.py")
        if not os.path.exists(path):
            self.skipTest("safe_fetch.py not present")
        spec = importlib.util.spec_from_file_location("safe_fetch_src", path)
        src = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(src)
        self.assertEqual(sorted(map(str, netguard._BLOCKED_NETS)), sorted(map(str, src._BLOCKED_NETS)), "block lists drifted")
        self.assertEqual(str(netguard._NAT64), str(src._NAT64)); self.assertEqual(str(netguard._6TO4), str(src._6TO4))
        for a in SAMPLES:
            self.assertEqual(netguard.is_blocked_address(a), src.is_blocked_address(a), a)
