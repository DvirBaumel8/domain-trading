"""CR-AVC-TRACK: GET /go/<key>, the same-site checkout page. Acceptance 4 (and 1 for /go with the flag off).
Since CR-avc-go-interstitial (13 Dec 2026, INC-2026-12-13-01) it is a 200 page with one plain link, never a redirect."""
import os, urllib.parse
import track_base as tb
from server_base import go_dest
import products, track

POLAR = products.PAY_LINKS["payLinkCheck"]


class Go(tb.TrackCase):
    def go(self, path, **kw):
        st, body, hd = self.raw(kw.pop("method", "GET"), path, **kw)
        self.assertNotIn("Location", hd, path)          # never a redirect, for any client
        return st, go_dest(body) if st == 200 else None, hd

    def test_redirects_with_the_ref_and_counts_one_click(self):
        st, loc, hd = self.go("/go/payLinkCheck?ref=email-k3m9x2q7ab")
        self.assertEqual((st, loc), (200, POLAR + "?reference_id=email-k3m9x2q7ab"))
        self.assertEqual(hd["Cache-Control"], "no-store")
        self.assertEqual(hd["X-Robots-Tag"], "noindex, nofollow")
        self.assertTrue(hd["Content-Type"].startswith("text/html"))
        self.assertEqual(self.count("checkout_click", "email-k3m9x2q7ab"), 1)
        self.assertEqual(self.count("checkout_click"), 1)

    def test_ref_is_normalised_and_reference_id_from_app_js_is_read(self):
        self.assertEqual(self.go("/go/payLinkCheck?ref=X-Pin")[1], POLAR + "?reference_id=x-pin")
        self.assertEqual(self.go("/go/payLinkCheck?reference_id=ph")[1], POLAR + "?reference_id=ph")
        self.assertEqual(self.go("/go/payLinkCheck?ref=ph&ref=x")[1], POLAR + "?reference_id=ph")      # the first ref
        self.assertEqual(self.go("/go/payLinkCheck")[1], POLAR)                                          # no ref: plain link
        self.assertEqual(self.count("checkout_click", "direct"), 1)
        self.assertEqual(self.count("checkout_click", "ph"), 2)

    def test_invented_tag_still_passes_and_counts_as_other(self):
        self.assertEqual(self.go("/go/payLinkCheck?ref=zzz")[1], POLAR + "?reference_id=zzz")
        self.assertEqual(self.count("checkout_click", "other"), 1)

    def test_query_cannot_change_the_destination(self):
        for q in ("ref=https://evil.example", "next=//evil.example", "ref=//evil.example&next=//evil.example", "url=https://evil.example",
                  "ref=a%0d%0aLocation:%20https://evil.example", "ref=ph%26to%3Devil", "redirect=//evil.example&ref=ph"):
            st, loc, hd = self.go("/go/payLinkCheck?" + q)
            self.assertEqual(st, 200, q)
            u = urllib.parse.urlsplit(loc)
            self.assertEqual((u.scheme, u.hostname, u.path), ("https", "buy.polar.sh", urllib.parse.urlsplit(POLAR).path), q)
            self.assertNotIn("evil", urllib.parse.urlsplit(loc).hostname)
            self.assertNotIn("\n", loc)
            for k, v in urllib.parse.parse_qsl(u.query):
                self.assertEqual(k, "reference_id"); self.assertRegex(v, r"^[a-z0-9._-]{1,32}$")

    def test_unknown_and_malformed_keys_are_404(self):
        for p in ("/go/unknown", "/go/", "/go", "/go/payLinkCheck/x", "/go/payLinkCheck%00", "/go/PAYLINKCHECK",
                  "/go/" + "a" * 41):
            self.assertEqual(self.go(p)[0], 404, p)
        self.assertEqual(self.count("checkout_click"), 0)

    def test_hidden_keys_are_404(self):
        for value in (None, "on", "off"):               # add-ons are never sold (Polar compliance CR), whatever the env
            if value is None:
                os.environ.pop("ADDONS_CHECKOUT", None)
            else:
                os.environ["ADDONS_CHECKOUT"] = value
            for key in products.ADDON_PAY_KEYS:
                self.assertEqual(self.go("/go/" + key)[0], 404, (value, key))
        self.assertEqual(self.go("/go/payLinkCheck")[0], 200)
        self.assertEqual(self.go("/go/payLinkAgency5")[0], 404)                      # agency off
        os.environ["AIVIS_AGENCY"] = "1"
        self.assertEqual(self.go("/go/payLinkAgency5")[0], 404)                      # no link set
        os.environ["AIVIS_AGENCY_LINK_5"] = "https://buy.polar.sh/polar_cl_agencyfive"
        self.assertEqual(self.go("/go/payLinkAgency5?ref=x")[1:2], ("https://buy.polar.sh/polar_cl_agencyfive?reference_id=x",))
        os.environ["AIVIS_AGENCY_LINK_5"] = "https://evil.example/polar_cl_x"           # not a Polar link: never shown
        self.assertEqual(self.go("/go/payLinkAgency5")[0], 404)

    def test_query_in_the_stored_url_uses_an_ampersand(self):
        self.addCleanup(setattr, products, "PAY_LINKS", dict(products.PAY_LINKS))
        products.PAY_LINKS = {**products.PAY_LINKS, "payLinkCheck": POLAR + "?discount=1"}
        self.assertEqual(self.go("/go/payLinkCheck?ref=ph")[1], POLAR + "?discount=1&reference_id=ph")

    def test_head_bots_and_flag_off_get_the_page_without_counting(self):
        st, body, hd = self.raw("HEAD", "/go/payLinkCheck?ref=ph")
        self.assertEqual((st, body), (200, b"")); self.assertNotIn("Location", hd)
        self.assertEqual(self.go("/go/payLinkCheck?ref=ph", headers={"User-Agent": "Slackbot-LinkExpanding 1.0"})[:2],
                         (200, POLAR + "?reference_id=ph"))
        self.assertEqual(self.go("/go/payLinkCheck", headers={"User-Agent": ""})[0], 200)
        self.assertEqual(self.count("checkout_click"), 0)
        del os.environ["AVC_TRACK"]
        self.assertEqual(self.go("/go/payLinkCheck")[:2], (200, POLAR))
        self.assertEqual(self.count("checkout_click"), 0)
        track.flush()
        self.assertFalse(os.path.exists(os.path.join(self.tmp, "track.sqlite3")))
        self.assertEqual(self.go("/go/unknown")[0], 404)

    def test_buttons_without_javascript_point_at_go(self):
        t = self.raw("GET", "/")[1].decode()
        self.assertIn('href="/go/payLinkCheck"', t)
        self.assertEqual(self.go("/go/payLinkCheck")[1], POLAR)


class NeverARedirect(tb.TrackCase):
    """INC-2026-12-13-01: a crawler, link checker, `curl -L` or `requests` that follows redirects can never reach Polar
    through /go/, because no /go/ answer carries a Location header, a refresh or a script."""
    UAS = ("curl/8.0", "python-requests/2.31", "Googlebot/2.1 (+http://www.google.com/bot.html)", "Slackbot-LinkExpanding 1.0",
           "", tb.BROWSER)

    def test_no_location_refresh_or_script_for_any_client_or_method(self):
        for flag in ("1", None):
            if flag is None:
                os.environ.pop("AVC_TRACK", None)
            for ua in self.UAS:
                for method in ("GET", "HEAD"):
                    for path in ("/go/payLinkCheck", "/go/payLinkCheck?ref=ph", "/go/unknown"):
                        st, body, hd = self.raw(method, path, headers={"User-Agent": ua})
                        self.assertIn(st, (200, 404), (ua, method, path))
                        self.assertNotIn("Location", hd, (ua, method, path))
                        low = body.lower()
                        self.assertNotIn(b"http-equiv", low); self.assertNotIn(b"<script", low)
        self.assertEqual(self.count("checkout_click"), 2)       # only the browser GETs of a known key, flag on
