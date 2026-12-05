"""R2-SSRF: the buyer-website fetch is vetted (CR-avc-website-fetch-ssrf-2026-12-04). $0, no network, no real socket:
a stub resolver, a stub connector and a stub TLS wrapper only."""
import contextlib, io, logging, os, sys, tempfile, unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
sys.path.insert(0, HERE)

import test_cost_c1 as c1
from aivis import __main__ as cli, jobs, report_parts as rp, safe_fetch, signals, sources
from aivis.order import Order, run_order
from aivis.providers import BudgetGuard

PUBLIC = "93.184.216.34"
PAGE = b"<html><head><title>Acme</title></head><body>SECRETBODY Austin 512-555-0100</body></html>"


def resp(status=200, headers=None, body=b""):
    h = "".join(f"{k}: {v}\r\n" for k, v in (headers or {}).items())
    return f"HTTP/1.1 {status} X\r\n{h}\r\n".encode() + body


def redirect(loc, status=302, extra=None):
    return resp(status, {"Location": loc, **(extra or {})})


class Sock:
    def __init__(self, net, ip, port):
        self.net, self.ip, self.port, self.buf, self.closed = net, ip, port, b"", False

    def settimeout(self, t):
        pass

    def sendall(self, data):
        text = data.decode("ascii")
        self.net.requests.append(text)
        head = text.split("\r\n")
        path = head[0].split(" ")[1]
        host = [x for x in head if x.lower().startswith("host:")][0].split(":", 1)[1].strip()
        self.net.conns.append((self.ip, self.port, host, path))
        out = self.net.routes.get((host, path), resp(404))
        self.buf = out(self) if callable(out) else out

    def recv(self, n):
        chunk, self.buf = self.buf[:n], self.buf[n:]
        self.net.consumed[self.net.conns[-1][3]] = self.net.consumed.get(self.net.conns[-1][3], 0) + len(chunk)
        if self.net.on_recv:
            self.net.on_recv()
        return chunk

    def close(self):
        self.closed = True


class Net:
    """Everything a fetch can touch: resolver answers, routes by (host, path), recorded connects and requests."""
    def __init__(self, hosts=None, routes=None):
        self.hosts = hosts if hosts is not None else {}
        self.routes = routes if routes is not None else {}
        self.resolved, self.connects, self.conns, self.requests, self.consumed = [], [], [], [], {}
        self.tls, self.on_recv = [], None
        self.now = [0.0]

    def resolver(self, host, port):
        self.resolved.append((host, port))
        ans = self.hosts[host]
        if ans and isinstance(ans[0], list):          # a different answer on each call
            return ans[min(len(self.resolved_for(host)) - 1, len(ans) - 1)]
        return ans

    def resolved_for(self, host):
        return [h for h in self.resolved if h[0] == host]

    def connector(self, ip, port, timeout):
        self.connects.append((ip, port))
        return Sock(self, ip, port)

    def wrapper(self, sock, hostname):
        self.tls.append(hostname)
        return sock

    def fetch(self, url, **kw):
        return signals.fetch_and_analyze(url, "Austin", resolver=self.resolver, connector=self.connector,
                                         tls_wrapper=self.wrapper, clock=lambda: self.now[0], **kw)


def refused_for(test, answers, code="blocked:address"):
    net = Net({"site.example": list(answers)}, {("site.example", "/"): resp(200, body=PAGE)})
    sig = net.fetch("https://site.example/")
    test.assertEqual(sig.error, code, answers)
    test.assertFalse(sig.fetched)
    test.assertEqual(net.connects, [], answers)
    return sig


def allowed(test, answers):
    net = Net({"site.example": list(answers)}, {("site.example", "/"): resp(200, body=PAGE)})
    sig = net.fetch("https://site.example/")
    test.assertTrue(sig.fetched, (answers, sig.error))
    test.assertEqual(net.connects[0][0], answers[0])


class SsrfBlockedRanges(unittest.TestCase):
    def test_loopback_127_0_0_1(self): refused_for(self, ["127.0.0.1"])
    def test_loopback_whole_127_8(self):
        for a in ("127.0.0.2", "127.1.2.3", "127.255.255.255"):
            refused_for(self, [a])
    def test_private_10_0_0_0_8(self):
        for a in ("10.0.0.5", "10.255.255.255"):
            refused_for(self, [a])
    def test_private_172_16_0_0_12(self):
        for a in ("172.16.0.1", "172.31.255.255"):
            refused_for(self, [a])
    def test_private_192_168_0_0_16(self): refused_for(self, ["192.168.1.1"])
    def test_link_local_169_254_0_0_16(self):
        for a in ("169.254.0.1", "169.254.1.1"):
            refused_for(self, [a])
    def test_cloud_metadata_169_254_169_254(self): refused_for(self, ["169.254.169.254"])      # AWS, Google, Azure, Oracle
    def test_oracle_legacy_metadata_192_0_0_192(self): refused_for(self, ["192.0.0.192"])
    def test_cgnat_100_64_0_0_10(self):
        for a in ("100.64.0.1", "100.127.255.255"):
            refused_for(self, [a])
        for a in ("100.63.255.255", "100.128.0.1"):
            allowed(self, [a])
    def test_unspecified_0_0_0_0(self): refused_for(self, ["0.0.0.0"])
    def test_whole_0_0_0_0_8(self):
        for a in ("0.1.2.3", "0.255.255.255"):
            refused_for(self, [a])
    def test_multicast_224_0_0_0_4(self):
        for a in ("224.0.0.1", "239.255.255.255"):
            refused_for(self, [a])
    def test_reserved_240_0_0_0_4_and_broadcast(self):
        for a in ("240.0.0.1", "255.255.255.254", "255.255.255.255"):
            refused_for(self, [a])
    def test_ipv6_loopback(self): refused_for(self, ["::1"])
    def test_ipv6_unspecified(self): refused_for(self, ["::"])
    def test_ipv6_unique_local_fc00_7(self):
        for a in ("fc00::1", "fd12:3456::1"):
            refused_for(self, [a])
    def test_ipv6_link_local_fe80_10(self):
        for a in ("fe80::1", "febf::1"):
            refused_for(self, [a])
    def test_ipv6_multicast_ff00_8(self): refused_for(self, ["ff02::1"])
    def test_ipv4_mapped_ipv6_private_loopback_metadata_cgnat(self):
        for a in ("::ffff:10.0.0.1", "::ffff:127.0.0.1", "::ffff:169.254.169.254", "::ffff:100.64.0.1"):
            refused_for(self, [a])
    def test_nat64_and_6to4_embedded_private_ipv4(self):
        for a in ("64:ff9b::10.0.0.1", "64:ff9b::7f00:1", "64:ff9b::a9fe:a9fe", "2002:a00:1::1", "2002:7f00:1::", "::10.0.0.1"):
            refused_for(self, [a])
    def test_public_addresses_are_allowed(self):
        for a in ("93.184.216.34", "2606:4700:4700::1111", "11.0.0.1", "172.32.0.1", "::ffff:93.184.216.34"):
            allowed(self, [a])
    def test_any_blocked_address_among_several_refuses_the_host(self):
        refused_for(self, [PUBLIC, "10.0.0.5"])
        refused_for(self, ["10.0.0.5", PUBLIC])


class SsrfUrlRules(unittest.TestCase):
    def go(self, url, hosts=None):
        net = Net(hosts or {"site.example": [PUBLIC]}, {("site.example", "/"): resp(200, body=PAGE)})
        return net.fetch(url), net

    def test_scheme_file_ftp_gopher_data_refused(self):
        for u in ("file:///etc/passwd", "ftp://site.example/", "gopher://site.example/", "data:text/html,hi",
                  "javascript:alert(1)", "ws://site.example/"):
            sig, net = self.go(u)
            self.assertEqual((sig.error, sig.fetched, net.connects, net.resolved), ("blocked:scheme", False, [], []), u)

    def test_port_8080_22_6379_refused(self):
        for p in (8080, 22, 6379):
            for s in ("http", "https"):
                sig, net = self.go(f"{s}://site.example:{p}/")
                self.assertEqual((sig.error, net.connects), ("blocked:port", []), (s, p))

    def test_port_80_and_443_allowed_explicit_and_implied(self):
        for u, port in (("http://site.example/", 80), ("http://site.example:80/", 80),
                        ("https://site.example/", 443), ("https://site.example:443/", 443)):
            sig, net = self.go(u)
            self.assertTrue(sig.fetched, u)
            self.assertEqual(net.connects[0], (PUBLIC, port))

    def test_userinfo_user_at_host_refused(self):
        sig, net = self.go("https://user@site.example/")
        self.assertEqual((sig.error, net.connects, net.resolved), ("blocked:userinfo", [], []))

    def test_userinfo_user_colon_pass_at_host_refused(self):
        sig, net = self.go("https://user:pass@site.example/")
        self.assertEqual((sig.error, net.connects, net.resolved), ("blocked:userinfo", [], []))

    def test_empty_userinfo_at_host_refused(self):
        sig, net = self.go("https://@site.example/")
        self.assertEqual((sig.error, net.connects), ("blocked:userinfo", []))

    def test_userinfo_in_a_redirect_location_refused(self):
        net = Net({"site.example": [PUBLIC]}, {("site.example", "/"): redirect("https://user:pw@site.example/x")})
        sig = net.fetch("https://site.example/")
        self.assertEqual(sig.error, "blocked:userinfo")
        self.assertEqual(len(net.connects), 1)
        net = Net({"site.example": [PUBLIC]}, {("site.example", "/"): redirect("https://@site.example/x")})
        self.assertEqual(net.fetch("https://site.example/").error, "blocked:userinfo")

    def test_ip_literal_hosts_refused_in_every_spelling(self):
        for h in ("127.0.0.1", "[::1]", "2130706433", "0x7f.1", "017700000001", "[::ffff:10.0.0.1]", "0177.0.0.1", "127.1"):
            sig, net = self.go(f"https://{h}/")
            self.assertEqual((sig.error, net.connects, net.resolved), ("blocked:host", [], []), h)

    def test_idn_host_is_converted_before_resolving(self):
        net = Net({"xn--bcher-kva.example": [PUBLIC]}, {("xn--bcher-kva.example", "/"): resp(200, body=PAGE)})
        sig = net.fetch("https://bücher.example/")
        self.assertTrue(sig.fetched)
        self.assertEqual(net.resolved[0][0], "xn--bcher-kva.example")
        self.assertEqual(net.conns[0][2], "xn--bcher-kva.example")


class SsrfPinning(unittest.TestCase):
    def two_hop(self):
        return Net({"site.example": [PUBLIC]}, {("site.example", "/"): redirect("/a"),
                                                ("site.example", "/a"): resp(200, body=PAGE),
                                                ("site.example", "/robots.txt"): resp(200, body=b"User-agent: *\nDisallow: /")})

    def test_resolver_is_called_once_per_host_per_session(self):
        net = self.two_hop()
        self.assertTrue(net.fetch("https://site.example/").fetched)
        self.assertEqual(net.resolved, [("site.example", 443)])
        self.assertGreaterEqual(len(net.connects), 3)

    def test_connector_gets_the_vetted_ip_never_the_hostname(self):
        net = self.two_hop()
        net.fetch("https://site.example/")
        self.assertTrue(net.connects and all(c == (PUBLIC, 443) for c in net.connects))

    def test_dns_rebind_second_answer_is_never_used(self):
        net = Net({"site.example": [[PUBLIC], ["10.0.0.5"]]}, self.two_hop().routes)
        sig = net.fetch("https://site.example/")
        self.assertTrue(sig.fetched)
        self.assertEqual(len(net.resolved), 1)
        self.assertTrue(net.connects and all(c[0] == PUBLIC for c in net.connects))
        self.assertEqual(sig.blocked_bots[:1], ["GPTBot"])          # robots.txt was read through the pinned IP

    def test_tls_uses_the_original_hostname_for_sni_and_host_header(self):
        net = self.two_hop()
        net.fetch("https://site.example/")
        self.assertEqual(set(net.tls), {"site.example"})
        self.assertTrue(all(c[2] == "site.example" for c in net.conns))
        self.assertTrue(all("Host: site.example\r\n" in r for r in net.requests))

    def test_default_tls_is_a_verifying_context_with_server_hostname(self):
        wrapped = []
        ctx = mock.Mock()
        ctx.wrap_socket.side_effect = lambda s, server_hostname: wrapped.append(server_hostname) or s
        with mock.patch.object(safe_fetch.ssl, "create_default_context", return_value=ctx) as m:
            safe_fetch._default_tls(object(), "site.example")
        m.assert_called_once_with()
        self.assertEqual(wrapped, ["site.example"])

    def test_tls_failure_is_a_quiet_refusal(self):
        net = self.two_hop()
        def boom(sock, host):
            raise safe_fetch.ssl.SSLCertVerificationError("bad cert")
        sig = signals.fetch_and_analyze("https://site.example/", resolver=net.resolver, connector=net.connector, tls_wrapper=boom)
        self.assertEqual((sig.error, sig.fetched), ("error:tls", False))

    def test_robots_txt_reuses_the_pinned_ip(self):
        net = self.two_hop()
        net.fetch("https://site.example/")
        rob = [c for c in net.conns if c[3] == "/robots.txt"]
        self.assertEqual([(c[0], c[2]) for c in rob], [(PUBLIC, "site.example")])
        self.assertEqual(len(net.resolved), 1)

    def test_proxy_environment_variables_are_ignored(self):
        net = self.two_hop()
        env = {k: "http://127.0.0.1:3128" for k in ("HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY", "http_proxy", "https_proxy", "all_proxy")}
        env["NO_PROXY"] = ""
        with mock.patch.dict(os.environ, env):
            self.assertTrue(net.fetch("https://site.example/").fetched)
        self.assertTrue(all(c == (PUBLIC, 443) for c in net.connects))


class SsrfRedirects(unittest.TestCase):
    def test_redirect_to_a_host_that_resolves_private_is_refused(self):
        net = Net({"site.example": [PUBLIC], "inner.example": ["10.0.0.5"]},
                  {("site.example", "/"): redirect("https://inner.example/")})
        sig = net.fetch("https://site.example/")
        self.assertEqual((sig.error, sig.fetched), ("blocked:address", False))
        self.assertEqual(net.connects, [(PUBLIC, 443)])

    def test_redirect_to_the_metadata_ip_literal_is_refused(self):
        for loc in ("http://169.254.169.254/latest/meta-data/", "http://[::ffff:169.254.169.254]/", "http://2852039166/"):
            net = Net({"site.example": [PUBLIC]}, {("site.example", "/"): redirect(loc)})
            sig = net.fetch("https://site.example/")
            self.assertEqual(sig.error, "blocked:host", loc)
            self.assertEqual(len(net.connects), 1)

    def test_redirect_to_a_non_80_443_port_is_refused(self):
        net = Net({"site.example": [PUBLIC]}, {("site.example", "/"): redirect("https://site.example:6379/")})
        self.assertEqual(net.fetch("https://site.example/").error, "blocked:port")
        self.assertEqual(len(net.connects), 1)

    def test_redirect_to_ftp_or_file_is_refused(self):
        for loc in ("ftp://site.example/x", "file:///etc/passwd"):
            net = Net({"site.example": [PUBLIC]}, {("site.example", "/"): redirect(loc)})
            self.assertEqual(net.fetch("https://site.example/").error, "blocked:scheme")
            self.assertEqual(len(net.connects), 1)

    def chain(self, n):
        routes = {("site.example", "/" if i == 0 else f"/h{i}"): redirect(f"/h{i + 1}", status=(301, 302, 303, 307, 308)[i % 5])
                  for i in range(n)}
        routes[("site.example", f"/h{n}")] = resp(200, body=PAGE)
        return Net({"site.example": [PUBLIC]}, routes)

    def test_three_redirects_are_followed(self):
        net = self.chain(3)
        sig = net.fetch("https://site.example/")
        self.assertTrue(sig.fetched, sig.error)
        self.assertEqual([c[3] for c in net.conns][:4], ["/", "/h1", "/h2", "/h3"])

    def test_a_fourth_redirect_is_refused_with_redirect_limit(self):
        net = self.chain(4)
        sig = net.fetch("https://site.example/")
        self.assertEqual((sig.error, sig.fetched), ("blocked:redirect_limit", False))
        self.assertEqual(len(net.conns), 4)

    def test_relative_location_is_resolved_and_rechecked(self):
        net = Net({"site.example": [PUBLIC]}, {("site.example", "/a/b"): redirect("../c?x=1"),
                                               ("site.example", "/c?x=1"): resp(200, body=PAGE)})
        self.assertTrue(net.fetch("https://site.example/a/b").fetched)
        self.assertEqual(net.conns[1][3], "/c?x=1")
        net = Net({"site.example": [PUBLIC]}, {("site.example", "/"): redirect("//127.0.0.1/x")})     # scheme-relative literal
        self.assertEqual(net.fetch("https://site.example/").error, "blocked:host")

    def test_every_hop_is_resolved_and_vetted_again(self):
        net = Net({"a.example": [PUBLIC], "b.example": [PUBLIC], "c.example": ["192.168.0.9"]},
                  {("a.example", "/"): redirect("https://b.example/"), ("b.example", "/"): redirect("https://c.example/")})
        sig = net.fetch("https://a.example/")
        self.assertEqual(sig.error, "blocked:address")
        self.assertEqual([h for h, _ in net.resolved], ["a.example", "b.example", "c.example"])
        self.assertEqual(len(net.connects), 2)


class SsrfBudget(unittest.TestCase):
    def test_total_timeout_is_10_seconds_across_hops_and_robots(self):
        net = Net({"site.example": [PUBLIC]}, {("site.example", "/"): redirect("/a"), ("site.example", "/a"): redirect("/b"),
                                               ("site.example", "/b"): resp(200, body=PAGE)})
        def tick():
            net.now[0] += 4.0                        # each read costs 4 fake seconds: the 3rd request is past 10
        net.on_recv = tick
        sig = net.fetch("https://site.example/")
        self.assertEqual((sig.error, sig.fetched), ("error:timeout", False))
        net = Net({"site.example": [PUBLIC]}, {("site.example", "/"): resp(200, body=PAGE)})
        self.assertTrue(net.fetch("https://site.example/").fetched)
        self.assertEqual(signals.fetch_and_analyze.__defaults__[1], 10.0)

    def test_a_hung_resolver_does_not_outlive_the_deadline(self):
        import threading, time
        gate = threading.Event()
        self.addCleanup(gate.set)
        t0 = time.monotonic()
        sig = signals.fetch_and_analyze("https://site.example/", timeout=0.3, resolver=lambda h, p: gate.wait(30) and [PUBLIC],
                                        connector=lambda *a: self.fail("connected"))
        self.assertLess(time.monotonic() - t0, 3.0)
        self.assertEqual((sig.error, sig.fetched), ("error:timeout", False))

    def test_size_cap_2_mb_reads_at_most_2000000_bytes_and_still_analyzes(self):
        big = PAGE + b"x" * 5_000_000
        net = Net({"site.example": [PUBLIC]}, {("site.example", "/"): resp(200, body=big)})
        sig = net.fetch("https://site.example/")
        self.assertTrue(sig.fetched)
        head = len(resp(200))
        self.assertLessEqual(net.consumed["/"], head + 2_000_000)
        self.assertEqual(sig.title, "Acme")

    def test_robots_cap_200000(self):
        net = Net({"site.example": [PUBLIC]}, {("site.example", "/"): resp(200, body=PAGE),
                                               ("site.example", "/robots.txt"): resp(200, body=b"#" * 900_000)})
        self.assertTrue(net.fetch("https://site.example/").fetched)
        self.assertLessEqual(net.consumed["/robots.txt"], len(resp(200)) + 200_000)

    def test_no_cookie_or_authorization_header_is_sent_and_set_cookie_is_ignored(self):
        net = Net({"site.example": [PUBLIC]}, {("site.example", "/"): redirect("/a", extra={"Set-Cookie": "sid=abc; Path=/"}),
                                               ("site.example", "/a"): resp(200, {"Set-Cookie": "t=1"}, PAGE)})
        net.fetch("https://site.example/")
        self.assertGreaterEqual(len(net.requests), 3)
        for r in net.requests:
            low = r.lower()
            self.assertNotIn("cookie", low)
            self.assertNotIn("authorization", low)

    def test_only_the_fixed_header_set_is_sent(self):
        net = Net({"site.example": [PUBLIC]}, {("site.example", "/"): resp(200, body=PAGE)})
        net.fetch("https://site.example/")
        for r in net.requests:
            lines = r.split("\r\n")
            self.assertTrue(lines[0].startswith("GET ") and lines[0].endswith(" HTTP/1.1"))
            names = [x.split(":")[0] for x in lines[1:] if x]
            self.assertEqual(names, ["Host", "User-Agent", "Accept", "Accept-Encoding", "Connection"])
            self.assertIn("Accept-Encoding: identity", r)
            self.assertIn("Connection: close", r)

    def test_logging_is_the_reason_code_only(self):
        net = Net({"evil.example": ["10.0.0.5"], "site.example": [PUBLIC]},
                  {("site.example", "/p?token=abc"): redirect("https://evil.example/q?k=SECRETQ", extra={"X-Leak": "HDRLEAK"})})
        logbuf = io.StringIO()
        h = logging.StreamHandler(logbuf)
        logging.getLogger().addHandler(h)
        self.addCleanup(logging.getLogger().removeHandler, h)
        o = Order(order_id="L-1", business_name="Austin Dental Spa", city="Austin, TX", niche="dentist", plan="check",
                  paid=True, website="https://site.example/p?token=abc#frag")
        out, err = io.StringIO(), io.StringIO()
        with mock.patch.object(safe_fetch, "_default_resolver", net.resolver), \
                mock.patch.object(safe_fetch, "_default_connector", net.connector), \
                mock.patch.object(safe_fetch, "_default_tls", net.wrapper), \
                contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            _, log = run_order(o, mode="mock", roster=["Austin Dental Clinic", "Lone Star Smiles"], out_dir=tempfile.mkdtemp())
        self.assertEqual(log["site_error"], "blocked:address")
        text = out.getvalue() + err.getvalue() + logbuf.getvalue() + repr(log["site_error"])
        self.assertIn("blocked:address", text)
        for bad in ("10.0.0.5", PUBLIC, "token", "SECRETQ", "HDRLEAK", "frag", "SECRETBODY"):
            self.assertNotIn(bad, text)

    def test_every_failure_is_a_fixed_code_and_never_raises(self):
        net = Net({"site.example": [PUBLIC]})
        for bad_resolver, code in ((lambda h, p: [], "error:dns"), (lambda h, p: 1 / 0, "error:dns")):
            self.assertEqual(signals.fetch_and_analyze("https://site.example/", resolver=bad_resolver).error, code)
        def refuse(ip, port, t):
            raise ConnectionRefusedError("no")
        self.assertEqual(signals.fetch_and_analyze("https://site.example/", resolver=net.resolver, connector=refuse).error, "error:connect")
        net.routes[("site.example", "/")] = resp(500)
        self.assertEqual(net.fetch("https://site.example/").error, "error:http")
        net.routes[("site.example", "/")] = resp(302)
        self.assertEqual(net.fetch("https://site.example/").error, "error:http")
        with mock.patch.object(signals, "analyze", side_effect=RuntimeError("x")):
            net.routes[("site.example", "/")] = resp(200, body=PAGE)
            self.assertEqual(net.fetch("https://site.example/").error, "error:unexpected")
        self.assertEqual(signals.fetch_and_analyze("https://site.example/", resolver=net.resolver,
                                                   connector=lambda *a: (_ for _ in ()).throw(TimeoutError())).error, "error:timeout")

    def test_chunked_body_is_decoded(self):
        body = b"%x\r\n%s\r\n0\r\n\r\n" % (len(PAGE), PAGE)
        net = Net({"site.example": [PUBLIC]}, {("site.example", "/"): resp(200, {"Transfer-Encoding": "chunked"}, body)})
        self.assertEqual(net.fetch("https://site.example/").title, "Acme")


def _order_site(net, website, mode_fn=None):
    o = Order(order_id="W-1", business_name="Austin Dental Spa", city="Austin, TX", niche="dentist", plan="check",
              paid=True, website=website)
    with mock.patch.object(safe_fetch, "_default_resolver", net.resolver), \
            mock.patch.object(safe_fetch, "_default_connector", net.connector), \
            mock.patch.object(safe_fetch, "_default_tls", net.wrapper):
        return run_order(o, mode="mock", roster=["Austin Dental Clinic", "Lone Star Smiles"], out_dir=tempfile.mkdtemp())


class SsrfOrderStillDelivers(unittest.TestCase):
    def test_order_delivers_when_the_fetch_is_refused(self):
        net = Net({"evil.example": ["127.0.0.1"]})
        res, log = _order_site(net, "https://evil.example")
        self.assertEqual((log["site_error"], res.website_line, net.connects), ("blocked:address", rp.WEBSITE_NOT_READ, []))
        self.assertFalse(any("homepage" in f.reason.lower() for f in res.findings))
        o = {**vars(c1._order("W-2", engines=c1.ENGINES)), "website": "https://evil.example"}
        with mock.patch.object(safe_fetch, "_default_resolver", net.resolver), \
                mock.patch.object(safe_fetch, "_default_connector", net.connector), c1.env(AIVIS_ORDER_CAP_USD=18):
            files = jobs.build_report(o, 18.0, roster_fn=lambda t, c, s: [], providers=c1.raleigh(BudgetGuard(18)))
        self.assertIn(rp.WEBSITE_NOT_READ, files["report.html"])
        self.assertEqual(net.connects, [])

    def test_order_delivers_when_the_fetch_raises(self):
        with mock.patch.object(signals, "fetch_and_analyze", side_effect=RuntimeError("boom")):
            o = Order(order_id="W-3", business_name="Austin Dental Spa", city="Austin, TX", niche="dentist", plan="check",
                      paid=True, website="https://site.example")
            res, log = run_order(o, mode="mock", roster=["Austin Dental Clinic"], out_dir=tempfile.mkdtemp())
        self.assertEqual((log["site_error"], res.website_line), ("error:unexpected", rp.WEBSITE_NOT_READ))
        self.assertFalse(log.get("error"))

    def test_a_successful_public_fetch_still_gives_site_findings_and_no_not_read_line(self):
        page = (b'<html><title>Acme</title><script type="application/ld+json">{"@type":"Dentist"}</script>'
                b"Austin 512-555-0100</html>")
        net = Net({"site.example": [PUBLIC]}, {("site.example", "/"): resp(200, body=page)})
        sig = net.fetch("https://site.example/")
        self.assertTrue(sig.fetched and sig.has_local_schema and sig.mentions_city and sig.has_phone_text and sig.https)
        res, log = _order_site(net, "https://site.example/")
        self.assertNotIn("site_error", log)
        self.assertEqual(res.website_line, "")
        self.assertEqual(net.connects[0], (PUBLIC, 443))

    def test_cli_audit_website_goes_through_the_same_function(self):
        self.assertIs(cli.fetch_and_analyze, signals.fetch_and_analyze)
        net = Net({"evil.example": ["10.0.0.5"]})
        seen = []
        def stop(*a, **k):
            seen.append(a[-1])
            raise SystemExit(0)
        with mock.patch.object(safe_fetch, "_default_resolver", net.resolver), \
                mock.patch.object(safe_fetch, "_default_connector", net.connector), \
                mock.patch.object(cli, "run_audit", stop), self.assertRaises(SystemExit):
            cli.main(["audit", "--niche", "dentist", "--city", "Austin, TX", "--target", "Acme", "--website",
                      "https://evil.example", "--out", tempfile.mkdtemp()])
        self.assertEqual((seen[0].fetched, seen[0].error, net.connects), (False, "blocked:address", []))

    def test_signals_module_no_longer_uses_urlopen(self):
        src = open(os.path.join(HERE, "..", "aivis", "signals.py"), encoding="utf-8").read()
        self.assertNotIn("urlopen", src)
        self.assertNotIn("urllib.request", src)
        sf = open(os.path.join(HERE, "..", "aivis", "safe_fetch.py"), encoding="utf-8").read()
        self.assertNotIn("urlopen", sf)
        self.assertNotRegex(sf, r"environ|getproxies|build_opener")


class SsrfOtherFetchSitesUnchanged(unittest.TestCase):
    def test_default_opener_still_refuses_any_host_but_vertexaisearch(self):
        with mock.patch("http.client.HTTPSConnection", side_effect=AssertionError("connected")):
            for u in ("https://example.com/x", "http://vertexaisearch.cloud.google.com/x", "https://127.0.0.1/",
                      "https://vertexaisearch.cloud.google.com.evil.example/x", "ftp://vertexaisearch.cloud.google.com/"):
                self.assertEqual(sources.default_opener(u), "", u)


if __name__ == "__main__":
    unittest.main()
