"""CR-AVC-TRACK: GET /go/<key>, the same-site checkout redirect. Acceptance 4 (and 1 for /go with the flag off)."""
import os, urllib.parse
import track_base as tb
import products, track

POLAR = products.PAY_LINKS["payLinkCheck"]


class Go(tb.TrackCase):
    def go(self, path, **kw):
        st, body, hd = self.raw(kw.pop("method", "GET"), path, **kw)
        return st, hd.get("Location"), hd

    def test_redirects_with_the_ref_and_counts_one_click(self):
        st, loc, hd = self.go("/go/payLinkCheck?ref=email-k3m9x2q7ab")
        self.assertEqual((st, loc), (302, POLAR + "?reference_id=email-k3m9x2q7ab"))
        self.assertEqual(hd["Cache-Control"], "no-store")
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
            self.assertEqual(st, 302, q)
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
        self.assertEqual(self.go("/go/payLinkCheck")[0], 302)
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

    def test_head_bots_and_flag_off_redirect_without_counting(self):
        self.assertEqual(self.go("/go/payLinkCheck?ref=ph", method="HEAD")[:2], (302, POLAR + "?reference_id=ph"))
        self.assertEqual(self.go("/go/payLinkCheck?ref=ph", headers={"User-Agent": "Slackbot-LinkExpanding 1.0"})[:2],
                         (302, POLAR + "?reference_id=ph"))
        self.assertEqual(self.go("/go/payLinkCheck", headers={"User-Agent": ""})[0], 302)
        self.assertEqual(self.count("checkout_click"), 0)
        del os.environ["AVC_TRACK"]
        self.assertEqual(self.go("/go/payLinkCheck")[:2], (302, POLAR))
        self.assertEqual(self.count("checkout_click"), 0)
        track.flush()
        self.assertFalse(os.path.exists(os.path.join(self.tmp, "track.sqlite3")))
        self.assertEqual(self.go("/go/unknown")[0], 404)

    def test_buttons_without_javascript_point_at_go(self):
        t = self.raw("GET", "/")[1].decode()
        self.assertIn('href="/go/payLinkCheck"', t)
        self.assertEqual(self.go("/go/payLinkCheck")[1], POLAR)
