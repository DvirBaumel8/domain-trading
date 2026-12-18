"""CR-avc-predeploy-cleanup and CR-avc-go-interstitial (13 Dec 2026): /go/ is disallowed in robots.txt, every /go/ link
carries rel="nofollow noopener", the operator view shows git_sha and public /health does not. CR-avc-redesign-analytics-v1
A4 (M20, M21): the checkout-link guardrail on every rendered buy page and the on-sale pins. Offline."""
import json, os, re, shutil, tempfile, unittest
from unittest import mock
import track_base as tb
import cities, discovery, products, server, track
from test_accuracy_intake import http as mem_http

class RobotsAndLinks(tb.TrackCase):
    def test_robots_disallows_go_and_keeps_the_rest(self):
        t = discovery.robots_txt("https://example.org")
        for d in ("go", "free", "data", "api", "r", "status"):
            self.assertIn(f"Disallow: /{d}/\n", t + "\n")

    def test_every_go_link_on_a_served_page_is_nofollow(self):
        for path in ("/", "/more.html", "/for/plumbers", "/?ref=abc"):
            body = self.raw("GET", path)[1].decode()
            links = re.findall(r'<a [^>]*href="/go/[^"]*"[^>]*>', body)
            self.assertTrue(links, path)
            for a in links:
                self.assertIn('rel="nofollow noopener"', a, (path, a))


class GitSha(tb.TrackCase):
    def test_resolve_reads_env_hex_only(self):
        for k in ("GIT_SHA", "AVC_GIT_SHA"):
            os.environ.pop(k, None)
        os.environ["GIT_SHA"] = "ABC1234"
        self.assertEqual(server.resolve_git_sha(), "abc1234")
        os.environ["GIT_SHA"] = "not-a-sha"; os.environ["AVC_GIT_SHA"] = "0123456789abcdef"
        self.assertEqual(server.resolve_git_sha(), "0123456789abcdef")
        os.environ.pop("GIT_SHA"); os.environ["AVC_GIT_SHA"] = "abc; rm -rf /"
        self.assertEqual(server.resolve_git_sha(), "unknown")            # no .git-sha file in the repo

    def test_only_the_operator_view_shows_it(self):
        self.addCleanup(setattr, server, "GIT_SHA", server.GIT_SHA)
        server.GIT_SHA = "abc1234"
        for p in ("/health", "/healthz"):
            st, body, _ = self.raw("GET", p)
            self.assertEqual((st, json.loads(body)), (200, {"ok": True}))
        self.assertEqual(server.health()["git_sha"], "abc1234")
        st, body, _ = self.raw("GET", "/health/full", headers={"X-Forwarded-For": "203.0.113.9"})
        self.assertEqual(st, 404)


# ---- CR-avc-redesign-analytics-v1 A4 (INC-2026-12-13-01, M20, M21): checkout-link guardrail on the rendered pages.
# Rendered through the in-memory handler only (no socket, no request to /go/ or Polar).

CTA = re.compile(rb'<a [^>]*data-pay="[^"]*"[^>]*>')
GO_CTA = re.compile(rb'<a class="btn" data-pay="payLinkCheck" href="/go/payLinkCheck" rel="nofollow noopener">')
ON_SALE_PIN = [{"key": "payLinkCheck", "product_id": "5a9d5f7a-72a6-4ea4-8ae7-e9d4ac498fde", "type": "base",
                "name": "AI Visibility Check", "price_usd": 149,
                "link": "https://buy.polar.sh/polar_cl_y4lp8S18BldD0ZyWWdevI07SSgM4eXEwJ6zOI4Fw8mv", "page": "/"}]
PRODUCTS_PIN = {"5a9d5f7a-72a6-4ea4-8ae7-e9d4ac498fde": ("base", 149), "5ee66135-2547-4885-81e3-f24bed392e29": ("maps", 149),
                "f6bd53b9-59db-4f91-ac76-078ec720fa0c": ("listings_check", 99),
                "f6e7aa8b-3886-4280-a584-b771c47f49ab": ("listings", 249),
                "10ba0ce6-36ac-4bcf-ab98-8d15bdf22e49": ("content", 249), "46231531-e36e-4149-aa6c-2d8c59edba87": ("bundle", 397)}
PAY_KEYS_PIN = {"payLinkCheck": "base", "payLinkMaps": "maps", "payLinkListingsCheck": "listings_check",
                "payLinkListings": "listings", "payLinkContent": "content", "payLinkBundle": "bundle"}


class CheckoutGuardrail(unittest.TestCase):
    """AVC_TRACK=1, every other switch unset: home, /more.html, every /for/<trade> and the city pages."""

    def setUp(self):
        env = {k: v for k, v in os.environ.items() if not k.startswith(("AVC_", "AIVIS_"))}
        env["AVC_TRACK"] = "1"
        p = mock.patch.dict(os.environ, env, clear=True); p.start(); self.addCleanup(p.stop)
        self.tmp = tempfile.mkdtemp(); self.addCleanup(shutil.rmtree, self.tmp, True)
        p = mock.patch.object(track, "data_dir", lambda: self.tmp); p.start(); self.addCleanup(p.stop)
        track.reset(); self.addCleanup(track.reset)
        for target in ("server.http_call", "urllib.request.urlopen"):
            p = mock.patch(target, side_effect=AssertionError("network")); p.start(); self.addCleanup(p.stop)

    def pages(self):
        out = ["/", "/more.html", *discovery.trade_paths(), *cities.public_paths()]
        self.assertGreaterEqual(len(discovery.trade_paths()), 10)
        self.assertIn("/city", out)
        return out

    def test_every_buy_cta_is_the_same_site_go_link(self):
        for path in self.pages():
            code, _, body = mem_http("GET", path)
            self.assertEqual(code, 200, path)
            self.assertNotIn(b"buy.polar.sh", body, path)
            self.assertNotIn(b"polar.sh/", body, path)
            ctas = CTA.findall(body)
            if path != "/city":                      # the city index lists cities; every other page sells the check
                self.assertTrue(ctas, path)
            for a in ctas:
                self.assertRegex(a, GO_CTA, (path, a))
            self.assertNotRegex(body, rb'data-pay="[A-Za-z0-9]{1,40}"(?! href=)', path)     # M20: data-pay right before href
            for a in re.findall(rb'<a [^>]*href="/go/[^"]*"[^>]*>', body):
                self.assertIn(b'rel="nofollow noopener"', a, (path, a))
            self.assertNotRegex(body, rb'<button[^>]*data-pay=', path)                   # a plain <a>, never a JS button

    def test_config_js_has_no_polar_link(self):
        code, _, body = mem_http("GET", "/assets/config.js")
        self.assertEqual(code, 200)
        self.assertNotIn(b"polar.sh", body)
        self.assertIn(b'"payLinkCheck": "/go/payLinkCheck"', body)

    def test_on_sale_and_polar_mapping_are_unchanged(self):        # M21
        self.assertEqual(products.on_sale(), ON_SALE_PIN)
        self.assertEqual(products.go_links(), {"payLinkCheck": ON_SALE_PIN[0]["link"]})
        self.assertEqual({k: (v["type"], v["price_usd"]) for k, v in products.PRODUCTS.items()}, PRODUCTS_PIN)
        self.assertEqual(products.PAY_KEYS, PAY_KEYS_PIN)
        self.assertEqual(products.PAY_LINKS["payLinkCheck"], ON_SALE_PIN[0]["link"])
        self.assertEqual(products.BASE_PRODUCT_ID, ON_SALE_PIN[0]["product_id"])
        self.assertEqual(products.paid_info(ON_SALE_PIN[0]["product_id"])["type"], "base")
