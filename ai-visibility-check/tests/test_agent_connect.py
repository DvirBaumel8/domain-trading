"""The connection to AI assistants (site/agent_connect.py, switch AVC_AGENT_CONNECT). Offline; no AI call exists on these paths."""
import json, os, re, sys, unittest, urllib.parse
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pay_base as pb  # noqa: E402
import agent_connect, products, ratelimit, server  # noqa: E402

HOST = {"Host": "check.example.com", "X-Forwarded-Proto": "https"}
ORIGIN = "https://check.example.com"
GOOD = {"business": "Example Family Dental", "city": "austin texas", "niche": "dentist", "website": "https://www.example.com"}
PATHS = ("/.well-known/poppy.json", "/agent/tasks", "/order", "/mcp", "/assets/agent.js", "/assets/order.js")


class Base(pb.PayBase):
    def setUp(self):
        super().setUp()
        p = mock.patch.dict(os.environ, {"AVC_AGENT_CONNECT": "1"})
        p.start(); self.patches.append(p)

    def rpc(self, method, params=None, headers=None, **extra):
        body = {"jsonrpc": "2.0", "id": 7, "method": method, **({} if params is None else {"params": params}), **extra}
        return self.jcall("POST", "/mcp", body, {**HOST, **(headers or {})})

    def tool(self, name, args=None):
        st, j = self.rpc("tools/call", {"name": name, "arguments": args or {}})
        self.assertEqual(st, 200)
        self.assertEqual(json.loads(j["result"]["content"][0]["text"]), j["result"]["structuredContent"])
        return j["result"]


class Off(pb.PayBase):
    def test_off_every_path_is_a_404_and_no_page_changes(self):
        for v in ("", "0", "true"):
            with mock.patch.dict(os.environ, {"AVC_AGENT_CONNECT": v}):
                for p in PATHS:
                    self.assertEqual(self.call("GET", p, headers=HOST)[0], 404, p)
                self.assertEqual(self.call("POST", "/mcp", {}, HOST)[0], 404)
                self.assertNotIn(b"agent.js", self.call("GET", "/", headers=HOST)[1])
                self.assertNotIn(b"mcp", self.call("GET", "/llms.txt", headers=HOST)[1].lower())


class Published(Base):
    def test_poppy_file_follows_the_1_0_rules_we_use(self):
        st, d = self.jcall("GET", "/.well-known/poppy.json", headers=HOST)
        self.assertEqual((st, d["protocol_version"], d["organization"]["domain"]), (200, "1.0", "check.example.com"))
        self.assertTrue({"agent", "apis", "web"} & set(d))
        self.assertNotIn("auth", d)
        self.assertEqual([(a["type"], a["url"]) for a in d["apis"]], [("mcp", ORIGIN + "/mcp")])
        for u in re.findall(r'"(\w+://[^"]+)"', json.dumps(d)):
            self.assertTrue(u.startswith(ORIGIN + "/"), u)
        for p in ("/.well-known/oauth-protected-resource", "/.well-known/oauth-authorization-server"):
            self.assertEqual(self.call("GET", p, headers=HOST)[0], 404)        # no sign-in
        st, t = self.jcall("GET", "/agent/tasks", headers=HOST)
        self.assertEqual(st, 200)
        for x in t["excluded_tasks"]:
            for ref in x.get("alternative", {}).get("references", []):
                self.assertEqual(self.call("GET", ref["url"][len(ORIGIN):], headers=HOST)[0], 200, ref["url"])

    def test_not_published_without_https(self):
        self.assertEqual(self.call("GET", "/.well-known/poppy.json", headers={**HOST, "X-Forwarded-Proto": "http"})[0], 404)

    def test_pages_and_llms(self):
        self.assertEqual(self.call("GET", "/", headers=HOST)[1].count(b"/assets/agent.js"), 1)
        self.assertIn((ORIGIN + "/mcp").encode(), self.call("GET", "/llms.txt", headers=HOST)[1])


class Mcp(Base):
    def test_handshake(self):
        for v in agent_connect.VERSIONS:
            self.assertEqual(self.rpc("initialize", {"protocolVersion": v})[1]["result"]["protocolVersion"], v)
        self.assertEqual(self.rpc("initialize", {"protocolVersion": "2099-01-01"})[1]["result"]["protocolVersion"], agent_connect.VERSIONS[0])
        st, out, _ = self.call("POST", "/mcp", {"jsonrpc": "2.0", "method": "notifications/initialized"}, HOST)
        self.assertEqual((st, out), (202, b""))
        self.assertEqual(self.rpc("ping")[1]["result"], {})
        self.assertEqual(self.call("GET", "/mcp", headers=HOST)[0], 405)

    def test_only_two_tools_and_both_only_read(self):
        ts = self.rpc("tools/list")[1]["result"]["tools"]
        self.assertEqual([t["name"] for t in ts], ["get_report_info", "prepare_order"])
        self.assertTrue(all(t["annotations"]["readOnlyHint"] for t in ts))

    def test_bad_messages(self):
        self.assertEqual(self.rpc("server/discover")[1]["error"]["code"], -32601)
        self.assertEqual(self.rpc("tools/call", {"name": "pay"})[1]["error"]["code"], -32602)
        self.assertEqual(self.rpc("tools/call", {"name": "prepare_order", "arguments": ["x"]})[1]["error"]["code"], -32602)
        self.assertEqual(self.rpc("tools/list", ["x"])[1]["error"]["code"], -32602)
        self.assertEqual(self.rpc("ping", headers={"MCP-Protocol-Version": "1999-01-01"})[0], 400)
        for raw in (b"{", b"[]", b"3", b"null", b'{"jsonrpc":"1.0","id":1,"method":"ping"}', b"\xff", b"[" * 9000,
                    b'{"jsonrpc":"2.0","id":{},"method":"ping"}'):
            self.assertEqual(self.call("POST", "/mcp", raw, HOST, raw=True)[0], 400, raw[:20])
        self.assertEqual(self.call("POST", "/mcp", b" " * (agent_connect.MAX_BODY + 1), HOST, raw=True)[0], 400)

    def test_report_info_states_the_sites_own_facts(self):
        d = self.tool("get_report_info")["structuredContent"]
        self.assertEqual(d["price_usd"], products.TYPES["base"]["price_usd"])
        self.assertEqual(set(d["business_types"]), set(server.NICHES))
        thanks = self.call("GET", "/thanks.html", headers=HOST)[1].decode()
        refunds = self.call("GET", "/refunds.html", headers=HOST)[1].decode()
        self.assertIn("within 2 business days after payment and completed intake", thanks)
        self.assertIn("5 business days", refunds)

    def test_prepare_order_fills_the_page_and_stores_nothing(self):
        before = [self.store_files()]
        d = self.tool("prepare_order", GOOD)["structuredContent"]
        self.assertEqual((d["ready"], d["details"]["city"], d["details"]["niche"]), (True, "Austin, TX", "Dentist"))
        st, page, h = self.call("GET", d["order_url"][len(ORIGIN):], headers=HOST)
        self.assertEqual((st, h["Cache-Control"], h["Referrer-Policy"]), (200, "no-store", "no-referrer"))
        for w in ('value="Example Family Dental"', 'value="Austin, TX"', '<option value="dentist" selected>', "$149"):
            self.assertIn(w, page.decode())
        self.assertNotIn(b"[[", page)
        self.assertEqual([self.store_files()], before)

    def store_files(self):
        return sorted(os.path.join(a, f) for a, _, fs in os.walk(server.LOCAL_ORDERS) for f in fs)

    def test_prepare_order_says_what_is_wrong_in_plain_words(self):
        for bad in ({**GOOD, "city": "Toronto, ON"}, {**GOOD, "niche": "bakery"}, {**GOOD, "business": ""}, {**GOOD, "business": ["x"]}, {}):
            r = self.tool("prepare_order", bad)
            self.assertTrue(r["isError"])
            self.assertTrue(r["structuredContent"]["problem"])

    def test_order_page_escapes_everything(self):
        q = urllib.parse.urlencode({"business": '"><script>x</script>', "city": "[[PRICE]]", "website": "{{SUPPORT_EMAIL}}", "niche": "<b>"})
        page = self.call("GET", "/order?" + q, headers=HOST)[1].decode()
        self.assertNotIn("<script>x", page)
        self.assertIn('value="[[PRICE]]"', page)
        self.assertIn("&#123;&#123;SUPPORT_EMAIL", page)
        self.assertIn('<option value="">Choose one</option>', page)

    def test_rate_limit(self):
        with mock.patch.object(agent_connect, "PER_IP_PER_MINUTE", 2):
            self.assertEqual([self.rpc("ping")[0] for _ in range(3)], [200, 200, 429])
        ratelimit.reset_limits()

    def test_the_log_line_holds_no_detail_of_the_call(self):
        with mock.patch.object(agent_connect.opslog, "log") as log:
            self.tool("prepare_order", GOOD)
        self.assertNotIn("Example", repr(log.call_args_list))


class Paid(Base):
    BASE = products.BASE_PRODUCT_ID

    def order(self):
        st, j = self.jcall("POST", "/api/intake", {**GOOD, "email": "owner@example.com"}, HOST)
        self.assertEqual(st, 200)
        return j["order_id"]

    def test_checkout_link_carries_the_order(self):
        oid = self.order()
        page = self.call("GET", "/go/payLinkCheck?reference_id=" + oid, headers=HOST)[1].decode()
        self.assertIn("reference_id=" + oid.lower(), page)

    def test_a_payment_with_another_email_starts_the_right_order(self):
        for state in ("1", ""):             # an order in flight is still matched after the switch goes off
            with mock.patch.dict(os.environ, {"AVC_AGENT_CONNECT": state}):
                self.fake_engine()
                oid = self.order()
                r = self.pay(self.BASE, "POLAR-AG" + (state or "0"), amount=14900, email="card@example.com",
                             extra={"metadata": {"reference_id": oid.lower()}})
                self.assertEqual(r[0], 200)
                server.EVENTS.join() if hasattr(server, "EVENTS") else None
                rec = self.wait_order(oid)
                self.assertTrue(rec.get("paid"), rec)

    def wait_order(self, oid):
        import time
        for _ in range(100):
            o = server.Store().get(f"orders/{oid}.json")[0]
            if o.get("paid"):
                return o
            time.sleep(0.05)
        return o

    def test_only_a_whole_order_id_counts(self):
        for ref in ("", "ord-", "ord-261227-zzzzzz", "ord-261227-abcdef0", "campaign", "x-ord-261227-abcdef"):
            self.assertEqual(agent_connect.paid_order_id(ref), "", ref)
        self.assertEqual(agent_connect.paid_order_id("ord-261227-abcdef"), "ORD-261227-abcdef")


if __name__ == "__main__":
    unittest.main()
