"""TRACK follow-ups of CR-AVC-FREEMIUM: README tag, ref on /go/ links without JavaScript, held agency bundle counted once,
suppression kept after delete and purge. Offline."""
from server_base import go_dest  # noqa: E402
import json, os, re, shutil, tempfile
import track_base as tb
import findings_base as fb
import agency_base as ab
from agency_base import BUNDLE5
import findings, products, server, track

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


class HeldBundle(ab.AgencyBase):
    def setUp(self):
        super().setUp()
        self.ttmp = tempfile.mkdtemp()
        self.saved_track = (track.data_dir, track.clock)
        track.data_dir = lambda: self.ttmp
        track.reset()
        os.environ["AVC_TRACK"] = "1"

    def tearDown(self):
        os.environ.pop("AVC_TRACK", None)
        track.data_dir, track.clock = self.saved_track
        track.reset()
        shutil.rmtree(self.ttmp, ignore_errors=True)
        super().tearDown()

    def paid(self):
        return sum(r["paid_order"] for r in track.merged("2000-01-01", "2100-01-01").values())

    def test_held_bundle_counts_one_paid_order_and_a_replay_counts_nothing(self):
        code, res = self.pay(BUNDLE5, "pol_h1", amount=24499)
        self.assertEqual(res["status"], "held")
        self.assertEqual(self.paid(), 1)
        self.pay(BUNDLE5, "pol_h1", amount=24499, mid="evt-again")           # a second delivery, a new webhook id
        self.pay(BUNDLE5, "pol_h1", amount=24499)                            # the same webhook again
        data = json.loads(self.paid_body(BUNDLE5, "pol_h1", amount=24499))["data"]
        for eid in ("z1", "z2"):                                             # past the webhook-level dedupe: the marker alone
            self.assertEqual(server.process_paid(self.store(), data, eid)["status"], "held")
        self.assertEqual(self.paid(), 1)
        self.assertEqual(self.bundles(), [])                    # no bundle for a held payment
        self.assertIsNotNone(self.store().get("paid_marks/pol_h1.json")[0])

    def test_two_held_orders_count_two_and_a_created_bundle_still_counts_once(self):
        self.pay(BUNDLE5, "pol_h2", amount=24499)
        self.pay(BUNDLE5, "pol_h3", amount=100)
        self.assertEqual(self.paid(), 2)
        self.assertEqual(self.pay(BUNDLE5, "pol_ok")[1]["status"], "bundle")
        self.assertEqual(self.paid(), 3)
        self.assertEqual(self.pay(BUNDLE5, "pol_ok", mid="evt-2")[1]["status"], "duplicate")
        self.assertEqual(self.paid(), 3)
        self.assertEqual(len(self.bundles()), 1)

    def test_flag_off_counts_nothing_but_still_marks(self):
        os.environ.pop("AVC_TRACK")
        self.pay(BUNDLE5, "pol_h4", amount=24499)
        self.assertEqual(self.paid(), 0)


class SuppressionKept(fb.FindingsCase):
    def suppressed_ids(self):
        return self.jcall("GET", "/api/suppressed")[1]["lead_ids"]

    def readded(self):
        return self.intake([fb.lead(0)])[0]

    def test_unsubscribed_lead_stays_suppressed_after_delete(self):
        rec = self.make_ready(0)
        self.call("POST", f"/u/{rec['token']}", b"", token=None)
        self.assertEqual(self.jcall("DELETE", f"/api/leads/{rec['lead_id']}")[0], 200)
        self.assertEqual(self.suppressed_ids(), [])
        new = self.readded()
        self.assertNotEqual(new["lead_id"], rec["lead_id"])
        self.assertEqual(self.suppressed_ids(), [new["lead_id"]])
        self.assertEqual(self.jcall("GET", "/api/findings?include=named")[1], [])

    def test_suppressed_lead_stays_suppressed_after_the_twelve_month_purge(self):
        rec = self.make_ready(0)
        findings.suppress(self.store, rec["lead_id"], "bounced")
        self.now += 366 * 86400
        self.assertEqual(findings.purge(self.store), 1)
        new = self.readded()
        self.assertEqual(self.suppressed_ids(), [new["lead_id"]])
        self.assertEqual(findings.record_for(self.store, new["lead_id"])["suppressed_reason"], "bounced")
        self.now += 366 * 86400                                   # the mark survives a second purge too
        findings.purge(self.store)
        again = self.readded()
        self.assertEqual(self.suppressed_ids(), [again["lead_id"]])

    def test_a_lead_that_was_not_suppressed_comes_back_clean(self):
        rec = self.make_ready(0)
        self.jcall("DELETE", f"/api/leads/{rec['lead_id']}")
        self.assertEqual(self.suppressed_ids(), [])
        self.readded()
        self.assertEqual(self.suppressed_ids(), [])

    def test_the_mark_holds_no_name_address_or_token(self):
        rec = self.make_ready(0)
        findings.suppress(self.store, rec["lead_id"], "manual")
        self.jcall("DELETE", f"/api/leads/{rec['lead_id']}")
        (path,) = self.store.list_prefix("findings/supp/")
        text = open(os.path.join(server.LOCAL_ORDERS, path), encoding="utf-8").read()
        for s in (rec["business"], rec["city"], rec["token"], rec["lead_id"]):
            self.assertNotIn(s, text)
