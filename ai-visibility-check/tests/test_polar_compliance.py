"""CR-avc-polar-compliance-and-cleanup-2026-12-12, acceptance tests 1-5: offline, loopback only, $0."""
import http.client, json, os, re, sys, tempfile, unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.join(HERE, "..", "site")
sys.path.insert(0, HERE)
sys.path.insert(0, SITE)
sys.path.insert(0, os.path.join(HERE, "..", "engine"))
os.environ.setdefault("ORDERS_LOCAL_DIR", os.path.join(tempfile.mkdtemp(), "orders"))
from server_base import ServerCase  # noqa: E402
import server, products, discovery  # noqa: E402
with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "engine", "tests", "fixtures", "sample-pins.json"),
          encoding="utf-8") as _f:
    PINS = json.load(_f)       # the public sample's numbers (scripts/build_sample.py)

ADDON_KEYS = ("payLinkMaps", "payLinkListingsCheck", "payLinkListings", "payLinkContent", "payLinkBundle")
CONFIRMED_NOTE = ("Matched in the official register under the name AI used. A name not matched is often a trade name, "
                  "another legal name or another town, so it may still be a real business.")
PUBLIC_PAGES = ("/", "/index.html", "/more.html", "/faq.html", "/privacy.html", "/refunds.html",
                "/sample-report.html", "/terms.html", "/thanks.html", "/llms.txt", "/sitemap.xml")


def site_file(name):
    with open(os.path.join(SITE, name), "rb") as f:
        return f.read()


class Live(ServerCase):
    def setUp(self):
        p = mock.patch.dict(os.environ)
        p.start()
        self.addCleanup(p.stop)
        for k in ("AVC_MONTHLY", "AIVIS_MONTHLY_EFFECTIVE", "ADDONS_CHECKOUT", "AVC_TRACK", "AIVIS_REDIRECT_TO",
                  "AIVIS_GEMINI_MODE", "AVC_ACCURACY"):
            os.environ.pop(k, None)

    def get(self, path, headers=None):
        c = http.client.HTTPConnection("127.0.0.1", self.port, timeout=10)
        c.request("GET", path, headers=headers or {})
        r = c.getresponse()
        body = r.read()
        c.close()
        return r.status, body, dict(r.getheaders())

    def text(self, path):
        st, body, _ = self.get(path)
        self.assertEqual(st, 200, path)
        return body.decode("utf-8")

    # 1
    def test_1_terms_file_and_served_page_have_no_fix_pack_sentence(self):
        raw = site_file("terms.html")
        self.assertNotIn(b"done-for-you", raw)
        self.assertNotIn(b"fix pack", raw)
        for value in (None, "0", "1"):
            if value is None:
                os.environ.pop("AVC_MONTHLY", None)
            else:
                os.environ["AVC_MONTHLY"] = value
            t = self.text("/terms.html")
            self.assertNotIn("done-for-you", t, value)
            self.assertNotIn("fix pack", t, value)

    def test_1_monthly_on_with_a_valid_stamp_keeps_the_denial(self):
        import monthly_copy
        os.environ.update({"AVC_MONTHLY": "1", "AIVIS_MONTHLY_EFFECTIVE": "2026-12-20"})
        t = self.text("/terms.html")
        self.assertIn("does not include a fix pack", t)
        self.assertEqual(t.count(monthly_copy.terms_service_sentence()), 1)
        self.assertNotIn("done-for-you fix pack", t)

    def test_1_the_serve_time_guard_still_strips_the_old_sentence(self):
        import monthly_copy
        old = site_file("terms.html").replace(monthly_copy.TERMS_SERVICE_ANCHOR,
                                              monthly_copy.TERMS_SERVICE_ANCHOR[:-4] + monthly_copy.TERMS_FIXPACK + b"</p>")
        self.assertIn(b"done-for-you fix pack", old)
        for env in ({}, {"AVC_MONTHLY": "1"}, {"AVC_MONTHLY": "1", "AIVIS_MONTHLY_EFFECTIVE": "2026-12-20"}):
            with mock.patch.dict(os.environ, env):
                self.assertNotIn(b"done-for-you fix pack", server.render_page(old), env)

    # 2
    def test_2_no_addon_checkout_on_any_page_whatever_the_switch(self):
        for value in (None, "on", "1", "true", "off", ""):
            if value is None:
                os.environ.pop("ADDONS_CHECKOUT", None)
            else:
                os.environ["ADDONS_CHECKOUT"] = value
            self.assertFalse(products.addons_checkout_on(), value)
            more = self.text("/more.html")
            self.assertIn('data-pay="payLinkCheck"', more)
            cfg = self.text("/assets/config.js")
            self.assertIn("payLinkCheck", cfg)
            for k in ADDON_KEYS:
                self.assertNotIn(f'data-pay="{k}"', more, (value, k))
                self.assertNotIn("/go/" + k, more, (value, k))
                self.assertNotIn(k, cfg, (value, k))
                self.assertNotIn(products.PAY_LINKS[k].rsplit("/", 1)[1], cfg, (value, k))
                st, _, h = self.get("/go/" + k)
                self.assertEqual(st, 404, (value, k))
                self.assertNotIn("buy.polar.sh", h.get("Location", ""))
            for p in PUBLIC_PAGES:
                body = self.text(p)
                for k in ADDON_KEYS:
                    self.assertNotIn(products.PAY_LINKS[k].rsplit("/", 1)[1], body, (value, p, k))
                    self.assertNotIn(f'data-pay="{k}"', body, (value, p, k))
            ld = re.search(r'<script type="application/ld\+json">(.*?)</script>', more, re.S)
            graph = json.loads(ld.group(1))["@graph"]
            addon_names = {products.site_name(products.TYPES[t]) for t in ("maps", "listings_check", "listings", "content",
                                                                            "bundle")}
            seen = {n["name"] for n in graph if n.get("@type") == "Product"}
            self.assertFalse(addon_names & seen, value)          # not sold, so not on the page (CR 13 Dec 2026)
            for node in graph:
                if node.get("name") in addon_names and node.get("@type") == "Product":
                    self.assertNotIn("offers", node, (value, node["name"]))
            self.assertIn("offers", next(n for n in graph if n.get("name") == "AI Visibility Check" and n.get("@type") == "Product"))

    def test_2_addon_offers_are_gone_from_the_product_list(self):
        self.assertFalse(discovery.addon_offers_enabled())
        self.assertEqual(tuple(discovery.offer_types()), ("base",))

    def test_2_product_rows_and_prices_stay(self):
        self.assertEqual({p["type"]: p["price_usd"] for p in products.PRODUCTS.values()},
                         {"base": 149, "maps": 149, "listings_check": 99, "listings": 249, "content": 249, "bundle": 397})

    # 3
    def test_3_memory_mode_sample_and_captions_do_not_claim_gemini_searches_today(self):
        os.environ["AIVIS_GEMINI_MODE"] = "memory"
        home, sample, faq = self.text("/"), self.text("/sample-report.html"), self.text("/faq.html")
        caps = re.findall(r"Real sample report \(run of 18 Dec 2026[^<]*", home)
        self.assertEqual(len(caps), 1)      # once on the home page (CR-avc-copy-gaps A6)
        for c in caps:
            self.assertIn("today's paid reports ask Gemini from the model's own knowledge, without web search", c)
        head = re.search(r"<b>This is a sample report\.</b>(.*?)</div>", sample, re.S).group(1)
        self.assertIn("Real run on 18 Dec 2026", head)
        self.assertIn("On that run ChatGPT and Claude used live web search and Gemini answered without it", head)
        self.assertIn("Gemini from the model&#x27;s own knowledge, without web search", head)
        self.assertIn("from the model's own knowledge, without web search", faq.replace("&#x27;", "'"))
        reg = PINS["register"]
        for s in (f"{reg['confirmed']} of {reg['named']}", f"{PINS['target_hits']}/{PINS['answers_counted']}"):
            self.assertIn(s, sample)

    # 4
    def test_4_sample_has_the_register_line_next_to_the_kpi(self):
        sample = self.text("/sample-report.html")
        kpi = sample.index("practices AI named that we confirmed exist")
        self.assertEqual(sample.count(CONFIRMED_NOTE), 1)
        self.assertLess(kpi, sample.index(CONFIRMED_NOTE))
        self.assertLess(sample.index(CONFIRMED_NOTE), sample.index("Engines:"))
        self.assertIn(f"<b>{PINS['register']['confirmed']} of {PINS['register']['named']}</b>", sample)

    # 5
    def test_5_public_health_is_ok_only_whatever_the_flags(self):
        for env in ({}, {"AVC_MONTHLY": "1", "AVC_TRACK": "1", "AIVIS_ALLOW_PAID": "1", "AVC_ACCURACY": "1"}):
            with mock.patch.dict(os.environ, env):
                for p in ("/health", "/healthz"):
                    st, body, _ = self.get(p)
                    self.assertEqual(st, 200, p)
                    self.assertEqual(json.loads(body), {"ok": True}, (p, env))
                    st, body, _ = self.get(p, {"X-Forwarded-For": "203.0.113.9"})
                    self.assertEqual((st, json.loads(body)), (200, {"ok": True}))

    def test_5_operator_view_from_loopback_has_the_full_key_set(self):
        st, body, h = self.get("/health/full")
        self.assertEqual(st, 200)
        self.assertEqual(json.loads(body), json.loads(json.dumps(server.health())))
        self.assertGreater(set(json.loads(body)), {"ok", "autorun", "allow_paid", "cap_usd", "hold_at", "monthly"})
        self.assertIn("no-store", h.get("Cache-Control", ""))

    def test_5_operator_view_refuses_proxied_or_remote_requests(self):
        for hdr in server.PROXY_HEADERS:
            st, body, _ = self.get("/health/full", {hdr: "127.0.0.1"})
            self.assertEqual(st, 404, hdr)
            self.assertNotIn(b"allow_paid", body)
        for peer in ("203.0.113.9", "10.0.0.2", "172.17.0.1", "", "nonsense"):
            self.assertFalse(server.operator_local({}, peer), peer)
        for peer in ("127.0.0.1", "::1"):
            self.assertTrue(server.operator_local({}, peer), peer)


if __name__ == "__main__":
    unittest.main()
