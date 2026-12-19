"""CR-avc-free-tool-ai-crawler-check-2026-12-19: the RFC 9309 parser (robots_rules.py) and the robots-only fetch
(safe_fetch.fetch_robots). $0, no network, no real socket: the stub resolver/connector of test_website_fetch_ssrf."""
import os, sys, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
sys.path.insert(0, HERE)

from aivis import robots_rules as rr, safe_fetch, signals          # noqa: E402
from test_website_fetch_ssrf import PUBLIC, Net, redirect, resp     # noqa: E402


def verdict(text, bot, truncated=False):
    return rr.evaluate(rr.parse(text, truncated), bot, "/")


class Parser(unittest.TestCase):
    def test_crawler_list_is_signals_ai_bots(self):
        self.assertIs(rr.AI_BOTS, signals.AI_BOTS)
        self.assertEqual([v.bot for v in rr.check_root("")], list(signals.AI_BOTS))

    def test_empty_file_allows_everyone(self):
        for v in rr.check_root(""):
            self.assertEqual((v.allowed, v.rule, v.group), (True, None, "none"))

    def test_blocked_by_name_shows_the_rule(self):
        v = verdict("User-agent: GPTBot\nDisallow: /\n", "GPTBot")
        self.assertEqual((v.allowed, v.rule, v.group), (False, ("disallow", "/"), "named"))
        self.assertTrue(verdict("User-agent: GPTBot\nDisallow: /\n", "ClaudeBot").allowed)

    def test_name_match_is_case_insensitive_and_takes_the_product_token(self):
        self.assertFalse(verdict("user-AGENT: gptbot/1.1\ndisallow: /", "GPTBot").allowed)

    def test_blocked_via_star(self):
        v = verdict("User-agent: *\nDisallow: /\n", "ClaudeBot")
        self.assertEqual((v.allowed, v.group), (False, "any"))

    def test_a_named_group_replaces_the_star_group(self):
        v = verdict("User-agent: *\nDisallow: /\n\nUser-agent: GPTBot\nAllow: /\n", "GPTBot")
        self.assertEqual((v.allowed, v.group), (True, "named"))
        v = verdict("User-agent: *\nDisallow: /\n\nUser-agent: GPTBot\nDisallow: /private\n", "GPTBot")
        self.assertEqual((v.allowed, v.rule), (True, None))         # the named group has no rule for /

    def test_allow_overrides_on_a_tie_and_longest_match_wins(self):
        self.assertTrue(verdict("User-agent: *\nDisallow: /\nAllow: /\n", "GPTBot").allowed)
        self.assertTrue(verdict("User-agent: *\nDisallow: /\nAllow: /$\n", "GPTBot").allowed)        # longer
        self.assertFalse(verdict("User-agent: *\nAllow: /\nDisallow: /*\n", "GPTBot").allowed)       # longer
        self.assertEqual(verdict("User-agent: *\nAllow: /\nDisallow: /*\n", "GPTBot").rule, ("disallow", "/*"))

    def test_wildcard_and_dollar(self):
        self.assertFalse(verdict("User-agent: *\nDisallow: *\n", "GPTBot").allowed)
        self.assertFalse(verdict("User-agent: *\nDisallow: /$\n", "GPTBot").allowed)
        self.assertTrue(verdict("User-agent: *\nDisallow: /*.php$\n", "GPTBot").allowed)
        self.assertTrue(verdict("User-agent: *\nDisallow: /a$\n", "GPTBot").allowed)
        self.assertTrue(rr.evaluate(rr.parse("User-agent: *\nDisallow: /*.php$"), "x", "/a.php?x").allowed)
        self.assertFalse(rr.evaluate(rr.parse("User-agent: *\nDisallow: /*.php$"), "x", "/a.php").allowed)

    def test_empty_disallow_allows(self):
        self.assertTrue(verdict("User-agent: GPTBot\nDisallow:\n", "GPTBot").allowed)

    def test_comments_bom_crlf_and_crawl_delay(self):
        text = "\ufeff# hello\r\nUser-agent: ClaudeBot # the Anthropic crawler\r\nCrawl-delay: 10\r\nDisallow: / # all\r\n"
        self.assertFalse(verdict(text, "ClaudeBot").allowed)
        self.assertFalse(verdict(text.encode("utf-8"), "ClaudeBot").allowed)       # bytes with a UTF-8 BOM
        self.assertTrue(verdict("# User-agent: *\n# Disallow: /\n", "GPTBot").allowed)

    def test_grouped_agents_share_rules(self):
        text = "User-agent: GPTBot\nUser-agent: PerplexityBot\nDisallow: /\nUser-agent: ClaudeBot\nAllow: /\n"
        got = {v.bot: v.allowed for v in rr.check_root(text)}
        self.assertEqual((got["GPTBot"], got["PerplexityBot"], got["ClaudeBot"], got["Google-Extended"]),
                         (False, False, True, True))

    def test_rules_before_any_user_agent_are_ignored(self):
        self.assertTrue(verdict("Disallow: /\nUser-agent: GPTBot\nAllow: /x\n", "GPTBot").allowed)

    def test_merged_groups_for_one_name(self):
        self.assertFalse(verdict("User-agent: GPTBot\nAllow: /x\n\nUser-agent: GPTBot\nDisallow: /\n", "GPTBot").allowed)

    def test_a_cut_last_line_is_dropped_whole(self):
        self.assertTrue(verdict("User-agent: *\nDisallow: /", "GPTBot", truncated=True).allowed)
        self.assertFalse(verdict("User-agent: *\nDisallow: /\n", "GPTBot", truncated=True).allowed)
        self.assertFalse(verdict("User-agent: *\nDisallow: /", "GPTBot", truncated=False).allowed)


def fetch(net, url="https://site.example", **kw):
    return safe_fetch.fetch_robots(url, resolver=net.resolver, connector=net.connector, tls_wrapper=net.wrapper,
                                   clock=lambda: net.now[0], **kw)


class RobotsOnlyFetch(unittest.TestCase):
    def test_only_robots_txt_is_requested(self):
        net = Net({"site.example": [PUBLIC]}, {("site.example", "/robots.txt"): resp(200, body=b"User-agent: *\n")})
        self.assertEqual(fetch(net, "https://site.example/some/page?q=1"), (200, b"User-agent: *\n"))
        self.assertEqual([c[3] for c in net.conns], ["/robots.txt"])
        self.assertEqual(net.connects, [(PUBLIC, 443)])

    def test_404_gives_the_status_and_no_body(self):
        net = Net({"site.example": [PUBLIC]})
        self.assertEqual(fetch(net), (404, b""))

    def test_http_only_when_typed(self):
        net = Net({"site.example": [PUBLIC]}, {("site.example", "/robots.txt"): resp(200, body=b"x")})
        fetch(net, "http://site.example")
        self.assertEqual((net.connects, net.tls), ([(PUBLIC, 80)], []))

    def test_blocked_inputs_make_no_connection(self):
        cases = {"ftp://site.example": "blocked:scheme", "file:///etc/passwd": "blocked:scheme",
                 "https://user:pw@site.example": "blocked:userinfo", "https://site.example:8443": "blocked:port",
                 "http://site.example:22": "blocked:port", "https://127.0.0.1": "blocked:host",
                 "https://[::1]": "blocked:host", "https://2130706433": "blocked:host", "https://0x7f000001": "blocked:host",
                 "https://169.254.169.254": "blocked:host", "https://localhost": "blocked:host"}
        for url, code in cases.items():
            net = Net({})
            with self.subTest(url=url):
                with self.assertRaises(safe_fetch.FetchError) as cm:
                    fetch(net, url)
                self.assertEqual(cm.exception.code, code)
                self.assertEqual((net.resolved, net.connects), ([], []))

    def test_private_answers_are_refused_before_any_connect(self):
        for ip in ("127.0.0.1", "10.1.2.3", "172.16.0.1", "192.168.0.1", "169.254.169.254", "192.0.0.192",
                   "100.64.0.1", "::1", "::ffff:10.0.0.1", "::ffff:169.254.169.254"):
            net = Net({"site.example": [ip]})
            with self.subTest(ip=ip):
                with self.assertRaises(safe_fetch.FetchError) as cm:
                    fetch(net)
                self.assertEqual((cm.exception.code, net.connects), ("blocked:address", []))

    def test_redirect_to_a_private_host_or_literal_is_refused(self):
        net = Net({"site.example": [PUBLIC], "inner.example": ["10.0.0.7"]},
                  {("site.example", "/robots.txt"): redirect("https://inner.example/robots.txt")})
        with self.assertRaises(safe_fetch.FetchError) as cm:
            fetch(net)
        self.assertEqual((cm.exception.code, net.connects), ("blocked:address", [(PUBLIC, 443)]))
        net = Net({"site.example": [PUBLIC]}, {("site.example", "/robots.txt"): redirect("http://169.254.169.254/x")})
        with self.assertRaises(safe_fetch.FetchError) as cm:
            fetch(net)
        self.assertEqual((cm.exception.code, net.connects), ("blocked:host", [(PUBLIC, 443)]))

    def test_redirects_three_followed_fourth_refused(self):
        routes = {("site.example", "/robots.txt"): redirect("/r1"), ("site.example", "/r1"): redirect("/r2"),
                  ("site.example", "/r2"): redirect("/r3"), ("site.example", "/r3"): resp(200, body=b"ok")}
        self.assertEqual(fetch(Net({"site.example": [PUBLIC]}, dict(routes))), (200, b"ok"))
        routes[("site.example", "/r3")] = redirect("/r4")
        routes[("site.example", "/r4")] = resp(200, body=b"ok")
        with self.assertRaises(safe_fetch.FetchError) as cm:
            fetch(Net({"site.example": [PUBLIC]}, routes))
        self.assertEqual(cm.exception.code, "blocked:redirect_limit")

    def test_size_cap_cuts_safely(self):
        body = b"User-agent: *\nAllow: /\n" + b"#" * (safe_fetch.ROBOTS_CAP * 2)
        net = Net({"site.example": [PUBLIC]}, {("site.example", "/robots.txt"): resp(200, body=body)})
        status, got = fetch(net)
        self.assertEqual((status, len(got)), (200, safe_fetch.ROBOTS_CAP))
        self.assertLessEqual(net.consumed["/robots.txt"], safe_fetch.ROBOTS_CAP + 65_536)

    def test_timeout_ends_cleanly(self):
        net = Net({"site.example": [PUBLIC]}, {("site.example", "/robots.txt"): resp(200, body=b"x" * 150_000)})

        def tick():
            net.now[0] += 4.0
        net.on_recv = tick
        with self.assertRaises(safe_fetch.FetchError) as cm:
            fetch(net)
        self.assertEqual(cm.exception.code, "error:timeout")

    def test_dns_answer_changing_to_private_is_refused_on_the_next_check(self):
        net = Net({"site.example": [[PUBLIC], ["10.0.0.1"]]},
                  {("site.example", "/robots.txt"): resp(200, body=b"User-agent: *\n")})
        self.assertEqual(fetch(net)[0], 200)
        with self.assertRaises(safe_fetch.FetchError) as cm:
            fetch(net)
        self.assertEqual(cm.exception.code, "blocked:address")
        self.assertEqual(net.connects, [(PUBLIC, 443)])


if __name__ == "__main__":
    unittest.main()
