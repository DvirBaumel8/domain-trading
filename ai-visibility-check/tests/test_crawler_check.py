"""CR-avc-free-tool-ai-crawler-check-2026-12-19: /tools/ai-crawler-check behind AVC_TOOLS_CRAWLER_CHECK (off).
Acceptance 1-9. $0, no network: every request goes through the in-memory handler (no socket), and the robots.txt fetch
uses a stub resolver and connector (crawler_check.NET). No AI call anywhere."""
import contextlib, io, os, re, shutil, sys, tempfile, unittest, urllib.parse
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "site"))
sys.path.insert(0, os.path.join(HERE, "..", "engine"))
import crawler_check as cc, discovery, ratelimit, server, track    # noqa: E402
import test_attrib as ta                                               # noqa: E402
from test_accuracy_intake import GUARDED, http as mem_http             # noqa: E402
from test_funnel import FunnelCase                                     # noqa: E402
from aivis import safe_fetch                                           # noqa: E402

PUBLIC = "93.184.216.34"
SWITCH = "AVC_TOOLS_CRAWLER_CHECK"
FORM = {"Content-Type": "application/x-www-form-urlencoded"}
CTA = re.compile(rb'<a [^>]*data-pay="[^"]*"[^>]*>')
GO_CTA = re.compile(rb'<a class="btn" data-pay="payLinkCheck" href="/go/payLinkCheck" rel="nofollow noopener">')


def resp(status=200, body=b"", headers=None):
    h = "".join(f"{k}: {v}\r\n" for k, v in (headers or {}).items())
    return f"HTTP/1.1 {status} X\r\n{h}\r\n".encode() + body


class FakeNet:
    """Stub DNS answers and (host, path) routes; records every resolve and connect. No socket."""
    def __init__(self, hosts=None, routes=None):
        self.hosts, self.routes = dict(hosts or {}), dict(routes or {})
        self.resolved, self.connects, self.paths, self.now = [], [], [], [0.0]
        self.uas = []

    def resolver(self, host, port):
        self.resolved.append(host)
        ans = self.hosts[host]
        return ans.pop(0) if ans and isinstance(ans[0], list) else ans

    def connector(self, ip, port, timeout):
        self.connects.append((ip, port))
        net = self

        class Sock:
            buf = b""

            def settimeout(self, t):
                pass

            def sendall(self, data):
                head = data.decode("ascii").split("\r\n")
                path = head[0].split(" ")[1]
                host = [x for x in head if x.lower().startswith("host:")][0].split(":", 1)[1].strip()
                net.paths.append((host, path))
                net.uas.append([x for x in head if x.lower().startswith("user-agent:")][0].split(":", 1)[1].strip())
                self.buf = net.routes.get((host, path), resp(404))

            def recv(self, n):
                chunk, self.buf = self.buf[:n], self.buf[n:]
                return chunk

            def close(self):
                pass
        return Sock()

    def kw(self):
        return {"resolver": self.resolver, "connector": self.connector, "tls_wrapper": lambda s, h: s,
                "clock": lambda: self.now[0]}


class Base(unittest.TestCase):
    switch = "1"

    def setUp(self):
        env = {k: v for k, v in os.environ.items() if not k.startswith(("AVC_", "AIVIS_"))}
        if self.switch is not None:
            env[SWITCH] = self.switch
        env["AVC_FREE_CHECK"] = "1"     # the free tool is closed by default since 26 Dec 2026 (test_paid_only.py)
        p = mock.patch.dict(os.environ, env, clear=True); p.start(); self.addCleanup(p.stop)
        for target in GUARDED + ("server.http_call",):
            p = mock.patch(target, side_effect=AssertionError("network")); p.start(); self.addCleanup(p.stop)
        self.net = FakeNet({"site.example": [PUBLIC]})
        p = mock.patch.object(cc, "NET", self.net.kw()); p.start(); self.addCleanup(p.stop)
        self.t = [1000.0]
        p = mock.patch.object(cc, "mono", lambda: self.t[0]); p.start(); self.addCleanup(p.stop)
        cc.reset(); ratelimit.reset_limits()
        self.addCleanup(cc.reset); self.addCleanup(ratelimit.reset_limits)

    def get(self, path, headers=None):
        return mem_http("GET", path, headers=headers)

    def post(self, domain, ip="203.0.113.7"):
        body = urllib.parse.urlencode({"domain": domain}).encode()
        return mem_http("POST", cc.CHECK_PATH, body, {**FORM, "X-Forwarded-For": ip})

    def robots(self, body, status=200, host="site.example"):
        self.net.routes[(host, "/robots.txt")] = resp(status, body)

    def text(self, body):
        return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", body.decode()))


class SwitchOff(Base):
    """Acceptance 1: off (unset, or anything but exactly 1) = the normal 404; sitemap and llms.txt unchanged."""
    switch = None

    def test_off_is_the_plain_404_and_discovery_is_unchanged(self):
        unknown = self.get("/no-such-page")
        sitemap, llms = discovery.sitemap_xml("https://x.example"), discovery.llms_txt("https://x.example")
        for v in (None, "0", "true", "yes", " 1"):
            os.environ.pop(SWITCH, None)
            if v is not None:
                os.environ[SWITCH] = v
            for path in (cc.PATH, cc.CHECK_PATH, cc.PATH + "/"):
                code, _, body = self.get(path)
                self.assertEqual((code, body), (404, unknown[2]), (v, path))
            code, _, body = self.post("site.example")
            self.assertEqual((code, body), (404, unknown[2]), v)
            self.assertEqual(discovery.sitemap_xml("https://x.example"), sitemap)
            self.assertEqual(discovery.llms_txt("https://x.example"), llms)
            self.assertNotIn("/tools/", sitemap + llms)
            self.assertFalse(server.beacon_path_ok(cc.PATH))
        self.assertEqual((self.net.resolved, self.net.connects), ([], []))


class SwitchOn(Base):
    """Acceptance 2, 6 and 7: the page, its tags, discovery, the copy and the CTA."""

    def test_page_tags_and_discovery(self):
        code, head, body = self.get(cc.PATH)
        self.assertEqual(code, 200)
        self.assertIn("text/html", head)
        self.assertNotIn("noindex", head + body.decode())
        url = "https://check.answertrackerai.com/tools/ai-crawler-check"
        for tag in (f'<link rel="canonical" href="{url}">', f'<meta property="og:url" content="{url}">',
                    '<meta property="og:type" content="website">', '<meta property="og:title" content=',
                    '<meta property="og:description" content=', '<meta name="description" content=',
                    '<meta name="viewport" content="width=device-width,initial-scale=1">',
                    '<link rel="stylesheet" href="/assets/style.css">'):
            self.assertIn(tag, body.decode())
        self.assertIn("<loc>https://x.example/tools/ai-crawler-check</loc>", discovery.sitemap_xml("https://x.example"))
        self.assertIn("(https://x.example/tools/ai-crawler-check)", discovery.llms_txt("https://x.example"))
        self.assertNotIn("/tools/ai-crawler-check/check", discovery.sitemap_xml() + discovery.llms_txt())
        robots = discovery.robots_txt("https://x.example")
        self.assertNotRegex(robots, r"Disallow: /(t|to|tools)\b")
        self.assertTrue(server.beacon_path_ok(cc.PATH) and server.beacon_path_ok(cc.CHECK_PATH))
        self.assertFalse(server.beacon_path_ok(cc.PATH + "/x"))
        code, _, served = self.get("/sitemap.xml")
        self.assertIn(b"/tools/ai-crawler-check</loc>", served)

    def test_get_of_the_result_path_is_a_noindex_form(self):
        code, head, body = self.get(cc.CHECK_PATH)
        self.assertEqual(code, 200)
        self.assertIn("X-Robots-Tag: noindex", head)
        self.assertNotIn(b"track.js", body)

    def test_copy_says_robots_txt_only_and_never_promises(self):
        self.robots(b"User-agent: GPTBot\nDisallow: /\n")
        for _, _, body in (self.get(cc.PATH), self.post("site.example")):
            t = self.text(body).lower()
            for need in ("this checks robots.txt only", "voluntary rule", "one piece of the picture",
                         "does not tell you whether ai assistants mention or recommend your business",
                         "firewall or cdn", "not legal, security or seo advice"):
                self.assertIn(need, t)
            for never in ("will mention", "won't mention", "wont mention", "will not mention", "score", "%",
                          "guarantee", "will recommend"):
                self.assertNotIn(never, t)

    def test_cta_carries_the_utm_tags_and_keeps_the_guardrail(self):
        code, _, body = self.get(cc.PATH)
        self.assertIn(b'<a class="btn ghost" href="/?utm_source=ai-crawler-check&amp;utm_medium=tool#check">', body)
        self.assertIn(b'href="/sample-report.html?utm_source=ai-crawler-check&amp;utm_medium=tool"', body)
        self.assertNotRegex(body, rb'data-pay="[A-Za-z0-9]{1,40}"(?! href=)')
        self.assertNotRegex(body, rb"<button[^>]*data-pay=")

    def test_checkout_guardrail_with_tracking_on(self):
        os.environ["AVC_TRACK"] = "1"
        tmp = tempfile.mkdtemp(); self.addCleanup(shutil.rmtree, tmp, True)
        with mock.patch.object(track, "data_dir", lambda: tmp):
            track.reset(); self.addCleanup(track.reset)
            self.robots(b"User-agent: *\nAllow: /\n")
            for code, _, body in (self.get(cc.PATH), self.post("site.example")):
                self.assertEqual(code, 200)
                self.assertNotIn(b"polar.sh", body)
                ctas = CTA.findall(body)
                self.assertTrue(ctas)
                for a in ctas:
                    self.assertRegex(a, GO_CTA)
                self.assertNotRegex(body, rb'data-pay="[A-Za-z0-9]{1,40}"(?! href=)')
                self.assertIn(b"/assets/track.js", body)                  # the view and the check are counted pages


class Results(Base):
    """Acceptance 3 end to end: the result page per crawler."""

    def verdicts(self, body):
        rows = re.findall(r"<tr><td>([A-Za-z-]+)<br>.*?<b>(Allowed|Blocked)</b></td><td><code>(.*?)</code>", body.decode())
        return {r[0]: (r[1], r[2]) for r in rows}

    def test_blocked_by_name_and_via_star_show_the_rule(self):
        self.robots(b"User-agent: GPTBot\nDisallow: /\n\nUser-agent: *\nDisallow: /\nAllow: /$\n")
        code, head, body = self.post("https://site.example/some/page")
        self.assertEqual(code, 200)
        v = self.verdicts(body)
        self.assertEqual(v["GPTBot"], ("Blocked", "User-agent: GPTBot \u2192 Disallow: /"))
        self.assertEqual(v["ClaudeBot"], ("Allowed", "User-agent: * \u2192 Allow: /$"))
        self.assertEqual(len(v), 6)
        self.assertIn("X-Robots-Tag: noindex, nofollow", head)
        self.assertIn("Cache-Control: no-store", head)
        self.assertIn("Referrer-Policy: no-referrer", head)
        self.assertIn(b'<meta name="robots" content="noindex, nofollow">', body)
        self.assertEqual(self.net.paths, [("site.example", "/robots.txt")])

    def test_no_file_404_and_410_is_allowed(self):
        for status in (404, 410):
            cc.reset()
            self.robots(b"", status)
            body = self.post("site.example")[2]
            self.assertIn(f"has no robots.txt (the site answered {status})", self.text(body))
            self.assertEqual({x[0] for x in self.verdicts(body).values()}, {"Allowed"})

    def test_unreachable_5xx_and_other_errors_say_could_not_read_never_allowed(self):
        for status in (500, 503, 403):
            cc.reset()
            self.robots(b"", status)
            body = self.post("site.example")[2]
            self.assertIn("We could not read robots.txt for site.example", self.text(body))
            self.assertIn(f"status {status}", self.text(body))
            self.assertEqual(self.verdicts(body), {})
            self.assertNotIn("Allowed", body.decode())
        cc.reset()
        self.net.hosts["down.example"] = []                                 # no DNS answer
        body = self.post("down.example")[2]
        self.assertIn("could not read", self.text(body))
        self.assertNotIn("Allowed", body.decode())

    def test_html_instead_of_robots_is_not_read_as_rules(self):
        self.robots(b"<!doctype html><html><body>Disallow: /</body></html>")
        body = self.post("site.example")[2]
        self.assertIn("returned a web page, not a robots.txt file", self.text(body))

    def test_empty_file_bom_and_comments(self):
        self.robots(b"")
        self.assertIn("The file is empty.", self.text(self.post("site.example")[2]))
        cc.reset()
        self.robots("\ufeff# hi\nUser-agent: ClaudeBot # x\nCrawl-delay: 5\nDisallow: / # all\n".encode())
        self.assertEqual(self.verdicts(self.post("site.example")[2])["ClaudeBot"][0], "Blocked")

    def test_output_is_escaped_and_rules_are_shown_as_text(self):
        self.robots(b"User-agent: GPTBot\nDisallow: /<script>alert(1)</script>*\nDisallow: *\n")
        body = self.post("site.example")[2]
        self.assertNotIn(b"<script>alert", body)
        code, _, body = self.post("<b>x</b>.example")
        self.assertEqual(code, 400)
        self.assertNotIn(b"<b>x</b>", body)

    def test_cache_cuts_repeat_fetches_for_ten_minutes(self):
        self.robots(b"User-agent: *\nDisallow: /\n")
        self.post("site.example"); self.post("SITE.example"); self.post("https://site.example/x")
        self.assertEqual(len(self.net.paths), 1)
        self.t[0] += cc.CACHE_SECONDS + 1
        self.post("site.example")
        self.assertEqual(len(self.net.paths), 2)


class Ssrf(Base):
    """Acceptance 4: refused, and no connection made."""

    def refused(self, domain, hosts=None):
        cc.reset(); ratelimit.reset_limits()
        self.net.hosts.update(hosts or {})
        before = list(self.net.connects)
        code, _, body = self.post(domain)
        self.assertEqual(self.net.connects, before, domain)
        self.assertNotIn(b"Allowed", body, domain)
        return code, self.text(body)

    def test_typed_addresses_are_refused_before_any_lookup(self):
        for domain in ("localhost", "127.0.0.1", "[::1]", "http://[::1]/", "10.0.0.1", "172.16.0.1", "192.168.1.1",
                       "169.254.169.254", "192.0.0.192", "100.64.0.1", "[::ffff:127.0.0.1]", "2130706433", "0x7f000001",
                       "017700000001", "127.1", "ftp://site.example", "file:///etc/passwd", "gopher://site.example",
                       "javascript:alert(1)", "user:pass@site.example", "https://user:pass@site.example/",
                       "https://@site.example", "site.example:8080", "https://site.example:22", "http://site.example:443",
                       "", "   ", "a" * 400 + ".example", "site example.com", "site.example\\x", "check.answertrackerai.com",
                       "answertrackerai.com", "https://audit.answertrackerai.com/x"):
            with self.subTest(domain=domain):
                code, text = self.refused(domain)
                self.assertEqual(code, 400)
                self.assertEqual(self.net.resolved, [])

    def test_names_that_resolve_private_are_refused(self):
        for ip in ("127.0.0.1", "10.2.3.4", "172.16.5.4", "192.168.0.10", "169.254.169.254", "192.0.0.192", "100.64.1.1",
                   "::1", "::ffff:10.0.0.1", "::ffff:169.254.169.254", "fd00::1"):
            with self.subTest(ip=ip):
                code, text = self.refused("inner.example", {"inner.example": [ip]})
                self.assertEqual(code, 200)
                self.assertIn("We did not fetch robots.txt for inner.example", text)
                self.assertIn("private or reserved network address", text)

    def test_one_private_answer_among_public_ones_refuses_the_host(self):
        code, text = self.refused("mixed.example", {"mixed.example": [PUBLIC, "10.0.0.1"]})
        self.assertIn("private or reserved", text)

    def test_redirect_to_a_private_ip_is_refused(self):
        self.net.hosts["inner.example"] = ["10.0.0.7"]
        self.robots(b"", 302)
        self.net.routes[("site.example", "/robots.txt")] = resp(302, headers={"Location": "https://inner.example/robots.txt"})
        body = self.post("site.example")[2]
        self.assertEqual(self.net.connects, [(PUBLIC, 443)])                 # the first hop only
        self.assertIn("private or reserved", self.text(body))
        cc.reset()
        self.net.routes[("site.example", "/robots.txt")] = resp(302, headers={"Location": "http://169.254.169.254/latest"})
        body = self.post("site.example")[2]
        self.assertEqual(self.net.connects, [(PUBLIC, 443)] * 2)
        self.assertIn("We did not fetch", self.text(body))

    def test_dns_answer_that_changes_to_private_is_refused(self):
        self.net.hosts["flip.example"] = [[PUBLIC], ["127.0.0.1"]]
        self.net.routes[("flip.example", "/robots.txt")] = resp(200, b"User-agent: *\nAllow: /\n")
        self.assertIn(b"Allowed", self.post("flip.example")[2])
        self.t[0] += cc.CACHE_SECONDS + 1                                    # past the cache: a new lookup
        n = len(self.net.connects)
        body = self.post("flip.example")[2]
        self.assertEqual(len(self.net.connects), n)
        self.assertIn("private or reserved", self.text(body))

    def test_own_host_from_the_request_is_refused(self):
        body = urllib.parse.urlencode({"domain": "preview.example"}).encode()
        code, _, out = mem_http("POST", cc.CHECK_PATH, body, {**FORM, "Host": "preview.example"})
        self.assertEqual(code, 400)
        self.assertIn("checks other sites, not this one", self.text(out))
        self.assertEqual(self.net.resolved, [])


class Limits(Base):
    """Acceptance 5: size cap, timeout, redirects, per-address and global limits."""

    def test_size_cap_cuts_safely(self):
        big = b"User-agent: *\nAllow: /\n" + b"# " * safe_fetch.ROBOTS_CAP + b"\nUser-agent: GPTBot\nDisallow: /\n"
        self.robots(big)
        code, _, body = self.post("site.example")
        self.assertEqual(code, 200)
        self.assertIn("larger than 200 KB; we read only the first part", self.text(body))
        self.assertNotIn(b"Blocked", body)

    def test_timeout_ends_cleanly(self):
        def slow(ip, port, timeout):
            self.net.now[0] += 11
            raise TimeoutError()
        with mock.patch.object(cc, "NET", {**self.net.kw(), "connector": slow}):
            code, _, body = self.post("site.example")
        self.assertEqual(code, 200)
        self.assertIn("could not read", self.text(body))
        self.assertIn("took too long", self.text(body))

    def test_more_than_three_redirects_refused(self):
        r = self.net.routes
        r[("site.example", "/robots.txt")] = resp(301, headers={"Location": "/a"})
        r[("site.example", "/a")] = resp(301, headers={"Location": "/b"})
        r[("site.example", "/b")] = resp(301, headers={"Location": "/c"})
        r[("site.example", "/c")] = resp(301, headers={"Location": "/d"})
        r[("site.example", "/d")] = resp(200, b"User-agent: *\nAllow: /\n")
        body = self.post("site.example")[2]
        self.assertIn("redirected more than 3 times", self.text(body))
        self.assertNotIn(b"Allowed", body)
        self.assertNotIn(("site.example", "/d"), self.net.paths)

    def test_per_address_limit_is_429_after_ten(self):
        self.robots(b"")
        for i in range(cc.PER_IP):
            self.assertEqual(self.post("site.example")[0], 200, i)
        code, head, body = self.post("site.example")
        self.assertEqual(code, 429)
        self.assertIn("Too many checks from your connection", self.text(body))
        self.assertIn("X-Robots-Tag: noindex", head)
        self.assertEqual(self.post("site.example", ip="198.51.100.20")[0], 200)     # another address is not limited
        with mock.patch.object(ratelimit, "mono", lambda: 10 ** 10):
            self.assertEqual(self.post("site.example")[0], 200)                    # 10 minutes later: allowed again

    def test_global_fetch_cap_per_minute(self):
        hosts = {f"h{i}.example": [PUBLIC] for i in range(cc.GLOBAL_PER_MINUTE + 1)}
        self.net.hosts.update(hosts)
        codes = [self.post(h, ip=f"198.51.100.{i % 200 + 1}")[0] for i, h in enumerate(hosts)]
        self.assertEqual(codes[:-1], [200] * cc.GLOBAL_PER_MINUTE)
        self.assertEqual(codes[-1], 429)
        self.assertEqual(len(self.net.paths), cc.GLOBAL_PER_MINUTE)
        self.assertEqual(self.post("h0.example", ip="198.51.100.250")[0], 200)     # a cached answer costs no fetch

    def test_oversize_body_is_a_400(self):
        body = b"domain=" + b"a" * (cc.MAX_BODY + 10)
        code, _, _ = mem_http("POST", cc.CHECK_PATH, body, FORM)
        self.assertEqual(code, 400)
        self.assertEqual(self.net.resolved, [])


class Privacy(Base):
    """Acceptance 8: nothing logs or stores the domain with an address; no cookie; no file written."""

    def test_no_log_line_cookie_or_file_with_the_domain(self):
        self.robots(b"User-agent: *\nDisallow: /\n", host="secret-domain.example")
        self.net.hosts["secret-domain.example"] = [PUBLIC]
        out, err = io.StringIO(), io.StringIO()
        tmp = tempfile.mkdtemp(); self.addCleanup(shutil.rmtree, tmp, True)
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err), \
                mock.patch.object(server, "DATA", tmp), mock.patch.object(server, "save_line") as save:
            code, head, body = self.post("secret-domain.example", ip="203.0.113.77")
        self.assertEqual(code, 200)
        logs = out.getvalue() + err.getvalue()
        self.assertNotIn("secret-domain", logs)
        self.assertNotIn("203.0.113.77", logs)
        save.assert_not_called()
        self.assertEqual(os.listdir(tmp), [])
        self.assertNotIn("Set-Cookie", head)
        held = repr(cc._CACHE)
        self.assertIn("secret-domain.example", held)
        self.assertNotIn("203.0.113.77", held)                                # the cache: domain -> result only
        hits = repr(ratelimit._HITS)
        self.assertIn("203.0.113.77", hits)
        self.assertNotIn("secret-domain", hits)                               # the limits: address -> times only


class Counting(FunnelCase):
    """Acceptance 8 (funnel): the tool view and the tool check are beacon page views under their own buckets, with the
    same exclusions as every page (bots and our own traffic are not counted as visitors)."""

    def test_tool_buckets_and_exclusions(self):
        os.environ[SWITCH] = "1"
        self.beacon(p=cc.PATH, ref="x-tool", ip="203.0.113.1")
        self.beacon(p=cc.CHECK_PATH, ref="x-tool", ip="203.0.113.2")
        self.beacon(p=cc.PATH, ua="Googlebot/2.1", ip="203.0.113.3")       # a bot: nothing
        track.flush()
        j = self.j()
        self.assertEqual((j["pages"]["totals"]["tool"], j["pages"]["totals"]["tool_check"]), (1, 1))
        os.environ.pop(SWITCH)
        self.beacon(p=cc.PATH, ip="203.0.113.4")                            # off: not a countable path
        track.flush()
        self.assertEqual(self.j()["pages"]["totals"]["tool"], 1)


class Channel(ta.AttribCase):
    """The tool as a landing page keeps its channel in the attribution rows (CR-dist-1)."""

    def test_landing_on_the_tool_keeps_the_channel(self):
        os.environ[SWITCH] = "1"
        self.ft_beacon("www.google.com|||/tools/ai-crawler-check", p=cc.PATH)
        self.ft_beacon("|newsletter|email|/tools/ai-crawler-check", p=cc.CHECK_PATH)
        self.ft_beacon("www.google.com|||/tools/ai-crawler-check", p=cc.PATH, ua="Googlebot/2.1")
        track.flush()
        rows = self.rows()
        got = {(k[1], k[5]): r["view"] for k, r in rows.items()}
        self.assertEqual(got, {("organic_search", cc.PATH): 1, ("newsletter", cc.PATH): 1})
        self.assertEqual(self.excluded().get(next(k for k in self.excluded() if k[1] == "bot")), 1)


if __name__ == "__main__":
    unittest.main()


class PreOnPolish(Base):
    """CR-risk-predeploy-ghl-legal-date-and-crawler-polish Part 2: honest User-Agent, one method sentence, the retention
    note, and the typed domain never reaches a log line."""

    def test_honest_user_agent(self):
        self.robots(b"User-agent: *\nAllow: /\n")
        self.assertEqual(self.post("site.example")[0], 200)
        self.assertEqual(set(self.net.uas), {safe_fetch.UA_CRAWLER_CHECK})
        for ua in (safe_fetch.UA_CRAWLER_CHECK, safe_fetch.UA_AUDIT):
            self.assertNotIn("prototype", ua.lower())
            self.assertIn("+https://check.answertrackerai.com/", ua)
        self.assertIn("CrawlerCheck", safe_fetch.UA_CRAWLER_CHECK)

    def test_chatgpt_user_line_says_robots_may_not_apply(self):
        # OpenAI's bots page (read by Gavriel, 20 Dec 2026): user-started fetches, robots.txt rules may not apply.
        self.assertIn("robots.txt rules may not apply", cc.ABOUT["ChatGPT-User"])
        self.assertEqual(len(cc.ABOUT), 6)

    def test_copy_and_retention_note(self):
        page = self.text(self.get(cc.PATH)[2])
        self.assertNotIn("several times", page)
        self.assertIn("We keep the result in memory for 10 minutes", page)
        self.assertEqual(cc.CACHE_SECONDS, 600)

    def test_domain_never_logged(self):
        self.robots(b"User-agent: GPTBot\nDisallow: /\n")
        with mock.patch("opslog.log") as log:
            self.post("site.example")
        self.assertNotIn("site.example", repr(log.call_args_list))

    def test_privacy_page_discloses_the_tool_and_the_free_check(self):
        # CR-avc-crawler-check-on-state-qa-and-privacy: one tool sentence, Pass 1 A4, both effective dates.
        with open(os.path.join(HERE, "..", "site", "privacy.html"), encoding="utf-8") as f:
            page = f.read()
        self.assertIn("held only in memory for up to 10 minutes", page)
        self.assertIn("our logs record only the type of an error, never the domain", page)
        self.assertEqual(cc.CACHE_SECONDS, 600)
        self.assertIn("To produce a paid report or a free quick check we send customer-style questions built from your "
                      "type of business and city", page)
        self.assertEqual(page.count("Effective date: 20 December 2026"), 2)
        self.assertNotIn("26 November 2026", page)
