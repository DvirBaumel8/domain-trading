"""TRACK follow-ups of CR-AVC-FREEMIUM: README tag and ref on /go/ links without JavaScript. Offline."""
from server_base import go_dest  # noqa: E402
import os, re
import track_base as tb
import products, server

SITE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "site")
README = os.path.join(os.path.dirname(SITE), "README.md")


def pay_hrefs(body):
    return re.findall(rb'data-pay="([A-Za-z0-9]+)" href="([^"]*)"', body)


class Readme(tb.TrackCase):
    def test_email_tag_alphabet_is_a_z_0_9(self):
        text = open(README, encoding="utf-8").read()
        line = next(x for x in text.splitlines() if x.startswith("- **Source = the ref**"))
        self.assertIn("`email-` + exactly 10 chars of `a-z0-9`", line)
        self.assertNotIn("a-z2-7", line)


class RefOnBuyLinks(tb.TrackCase):
    def hrefs(self, path, **kw):
        st, body, hd = self.raw("GET", path, **kw)
        self.assertEqual(st, 200)
        return dict(pay_hrefs(body)), hd

    def test_ref_is_on_every_rewritten_buy_link(self):
        h, hd = self.hrefs("/?ref=x")
        self.assertIn(b"payLinkCheck", h)
        for key, href in h.items():
            if href.startswith(b"/go/"):
                self.assertEqual(href, b"/go/" + key + b"?ref=x")
        self.assertEqual(h[b"payLinkCheck"], b"/go/payLinkCheck?ref=x")
        self.assertEqual(hd["Cache-Control"], "no-store")        # a body with one visitor's ref is never cached

    def test_ref_is_normalised_and_invalid_is_not_copied(self):
        self.assertEqual(self.hrefs("/?ref=X-Pin")[0][b"payLinkCheck"], b"/go/payLinkCheck?ref=x-pin")
        for bad in ("a%22%3E%3Cscript%3E", "https://evil.example", "a" * 40, "a%20b", ""):
            h, hd = self.hrefs("/?ref=" + bad)
            self.assertEqual(h[b"payLinkCheck"], b"/go/payLinkCheck", bad)
            self.assertNotIn("no-store", hd.get("Cache-Control", ""), bad)
        st, body, _ = self.raw("GET", "/?ref=ph&next=//evil.example")
        self.assertNotIn(b"evil", body)

    def test_the_go_link_with_the_ref_reaches_polar_with_reference_id(self):
        st, body, hd = self.raw("GET", "/go/payLinkCheck?ref=x")
        self.assertEqual((st, go_dest(body), hd.get("Location")), (200, products.PAY_LINKS["payLinkCheck"] + "?reference_id=x", None))

    def test_one_visitors_ref_never_reaches_the_next(self):
        self.hrefs("/?ref=visitor-one")
        h, _ = self.hrefs("/")
        self.assertEqual(h[b"payLinkCheck"], b"/go/payLinkCheck")

    def test_cached_pages_never_carry_a_ref(self):
        st, body, hd = self.raw("GET", "/for/plumbers")      # CR-AVC-COPY-LEFTOVERS R2: with a ref the page is no-store instead
        self.assertEqual(hd.get("Cache-Control"), "public, max-age=3600")
        self.assertNotIn(b"?ref=", body)

    def test_flag_off_pages_are_byte_identical(self):
        os.environ.pop("AVC_TRACK")
        with_ref = self.raw("GET", "/?ref=x")[1]
        plain = self.raw("GET", "/")[1]
        self.assertEqual(with_ref, plain)
        self.assertNotIn(b"/go/", plain)
        self.assertNotIn("no-store", self.raw("GET", "/?ref=x")[2].get("Cache-Control", ""))

    def test_render_page_without_a_ref_is_unchanged(self):
        raw = open(os.path.join(SITE, "index.html"), "rb").read()
        self.assertEqual(server.render_page(raw), server.render_page(raw, ref=""))
        self.assertEqual(server.track_page(raw), server.track_page(raw, ""))
        self.assertEqual(server.track_page(raw, "bad ref"), server.track_page(raw))
