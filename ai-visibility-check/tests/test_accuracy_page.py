"""R1 accuracy audit, part 3: /accuracy.html, the form, the checkout link, the ownership checkbox, the A.14 box, the clean and
mostly-missing copy. Flag on in the test environment only; offline (the no-network guard of AccBase); fictional data only."""
from server_base import go_dest  # noqa: E402
import html
import json
import os
import re
import sys
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "site"))
sys.path.insert(0, os.path.join(HERE, "..", "scripts"))
from test_accuracy_intake import AccBase, LINK, facts_body, http  # noqa: E402
import accuracy_copy as C  # noqa: E402
import build_accuracy_sample as sample  # noqa: E402
from aivis.accuracy import report, texts  # noqa: E402
from aivis.accuracy import score as S  # noqa: E402
from aivis.accuracy.facts import DAYS, validate_facts  # noqa: E402
from aivis.accuracy.scripted import ScriptedAccuracyProvider  # noqa: E402

SITE = os.path.join(HERE, "..", "site")


def text_of(page):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", page))).strip()


class PageBase(AccBase):
    def setUp(self):
        super().setUp()
        os.environ["AIVIS_ACCURACY_LINK"] = LINK

    def page(self):
        code, head, body = http("GET", "/accuracy.html")
        self.assertEqual(code, 200)
        return body.decode("utf-8")


class Content(PageBase):
    def test_the_page_carries_every_required_text_verbatim(self):
        t = text_of(self.page())
        for want in (texts.ACCURACY_NAME, texts.PAGE_PROMISE, texts.NOT_INCLUDED_LINE, texts.WHAT_THIS_IS_NEUTRAL,
                     C.EVIDENCE_LINE, C.EXPECT_LINE, texts.SALES_NOTHING_DIFFERENT, C.COMPARISON_LINE, C.PHONE_LINE,
                     texts.GEMINI_NOTE, texts.CONSENT_TEXT):
            self.assertIn(html.unescape(want), t)
        self.assertIn("usually within hours", t)
        self.assertIn("within 5 business days", t)
        self.assertIn("full refund", t)

    def test_no_token_is_left_unfilled(self):
        page = self.page()
        self.assertNotIn("{{ACC_", page)
        self.assertNotIn("{{BUSINESS_ADDRESS}}", page)
        self.assertNotIn("{{SUPPORT_EMAIL}}", page)

    def test_the_sample_link_points_at_the_sample(self):
        self.assertIn('href="/sample-accuracy.html"', self.page())

    def test_the_evidence_line_names_its_source_date_and_size(self):
        for w in ("Insites", "27 July 2026", "10,000", "Peekl", "13 October 2026", "40 independent", "Your result may differ."):
            self.assertIn(w, C.EVIDENCE_LINE)

    def test_the_a4_never_write_list_is_absent(self):
        low = text_of(self.page()).lower()
        for w in ("ai is wrong about your business", "most owners", "no other tool", "soci", "within minutes"):
            self.assertNotIn(w, low)

    def test_no_email_delivery_promise_on_the_page(self):
        t = text_of(self.page())
        for s in re.split(r"(?<=[.!?])\s+", t):
            if re.search(r"\bemail\b", s, re.I):
                self.assertFalse(re.search(r"deliver|arrive|ready|report (?:is|will|appears)|send you|sent", s, re.I), s)
        self.assertIn("private page", t)
        self.assertIn("status page", t)

    def test_the_page_is_not_indexed_by_discovery(self):
        for p in ("/sitemap.xml", "/llms.txt"):
            self.assertNotIn("accuracy", http("GET", p)[2].decode().lower())


class Form(PageBase):
    def inputs(self):
        return re.findall(r"<(?:input|select)\b[^>]*\bname=\"([a-z0-9_]+)\"", self.page())

    def test_the_fields_match_validate_facts(self):
        names = set(self.inputs())
        want = {"business_name", "city", "niche", "street", "zip", "phone", "website", "email", "consent",
                "service1", "service2", "service3"}
        want |= {f"{k}_{d}" for d in DAYS for k in ("closed", "open", "close")}
        self.assertEqual(names, want)

    def test_seven_hour_rows_each_with_a_closed_box(self):
        page = self.page()
        for d in DAYS:
            self.assertIn(f'name="closed_{d}"', page)
        self.assertEqual(page.count(">Closed<"), 1)          # the table header
        self.assertEqual(len(re.findall(r"> Closed</label>", page)), 7)
        for name in ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"):
            self.assertIn(f"<th scope=\"row\">{name}</th>", page)

    def test_the_form_posts_to_the_intake_route_and_the_script_sends_consent_true(self):
        page = self.page()
        self.assertIn('action="/api/intake-accuracy"', page)
        self.assertIn('method="post"', page)
        js = open(os.path.join(SITE, "assets", "accuracy.js"), encoding="utf-8").read()
        self.assertIn('"/api/intake-accuracy"', js)
        self.assertIn("consent: true", js)
        for k in ("business_name", "city", "niche", "street", "zip", "phone", "hours", "website", "services", "email"):
            self.assertRegex(js, rf"\b{k}:")

    def test_what_the_script_would_post_is_accepted_by_the_server(self):
        body = facts_body(hours=["09:00-17:00"] * 5 + ["10:00-14:00", "closed"], services=["teeth cleaning"])
        code, _, raw = self.post(body)
        self.assertEqual(code, 200, raw)

    def test_the_server_message_for_a_non_us_place_is_what_the_page_would_show(self):
        code, _, raw = self.post(facts_body(city="Toronto, ON"))
        self.assertEqual(code, 400)
        self.assertIn("error", json.loads(raw))
        js = open(os.path.join(SITE, "assets", "accuracy.js"), encoding="utf-8").read()
        self.assertIn("res.j.error", js)

    def test_the_script_is_served_with_the_flag_on(self):
        code, head, body = http("GET", "/assets/accuracy.js")
        self.assertEqual(code, 200)
        self.assertIn("javascript", head.lower())


class Ownership(PageBase):
    def test_the_label_equals_a10_exactly_and_the_box_is_required_by_the_server(self):
        page = self.page()
        m = re.search(r'<label class="consent">(<input[^>]*>)(.*?)</label>', page, re.S)
        self.assertIsNotNone(m)
        self.assertEqual(html.unescape(m.group(2)).strip(), texts.CONSENT_TEXT)
        self.assertRegex(m.group(1), r"\brequired\b")
        self.assertIn('type="checkbox"', m.group(1))
        self.assertEqual(texts.CONSENT_TEXT, "I own this business or am authorised to ask for this check. These are the facts I "
                         "want checked. I understand the report compares AI answers with what I typed, not with Google, and "
                         "that this check covers one US location.")
        self.assertNotIn("novalidate", page)

    def test_the_intake_route_refuses_a_post_without_it(self):
        for over in ({"consent": False}, {"consent": None}, {"consent": "no"}):
            code, _, raw = self.post(facts_body(**over))
            self.assertEqual(code, 400, over)
        d = facts_body()
        del d["consent"]
        self.assertEqual(self.post(d)[0], 400)
        self.assertEqual(self.orders(), [])

    def test_the_script_does_not_send_without_the_box(self):
        js = open(os.path.join(SITE, "assets", "accuracy.js"), encoding="utf-8").read()
        self.assertIn('!form.elements["consent"].checked', js)


class ProductBoxes(PageBase):
    def test_the_neutral_text_is_shown_and_the_named_one_is_nowhere(self):
        page = self.page()
        self.assertIn(html.escape(texts.WHAT_THIS_IS_NEUTRAL, quote=True), page)
        for variant in (texts.WHAT_THIS_IS_NAMED, "$149 AI Visibility Check", "$99 Listings Consistency Check", "(that is the"):
            self.assertNotIn(variant, page)
            self.assertNotIn(html.escape(variant, quote=True), page)
        for p in ("/sample-accuracy.html", "/refunds.html", "/terms.html", "/privacy.html"):
            body = http("GET", p)[2].decode()
            self.assertNotIn(texts.WHAT_THIS_IS_NAMED, body)
            self.assertNotIn("that is the $149", body)

    def test_the_named_variant_is_unused_by_the_code(self):
        for name in ("accuracy_copy.py", "server.py", "delivery.py"):
            self.assertNotIn("WHAT_THIS_IS_NAMED", open(os.path.join(SITE, name), encoding="utf-8").read())
        src = open(os.path.join(HERE, "..", "engine", "aivis", "accuracy", "report.py"), encoding="utf-8").read()
        self.assertNotIn("WHAT_THIS_IS_NAMED", src)


class Checkout(PageBase):
    def test_with_a_valid_product_and_link_the_checkout_goes_through_the_go_path_only(self):
        page = self.page()
        self.assertIn('href="/go/payLinkAccuracy"', page)
        self.assertNotIn("buy.polar.sh", page)
        self.assertNotIn("This service is not available yet.", page)
        self.assertNotIn(" disabled", re.search(r'<fieldset[^>]*>', page).group(0))
        code, head, body = http("GET", "/go/payLinkAccuracy")
        self.assertEqual(code, 200)
        self.assertNotIn("Location:", head)
        self.assertEqual(go_dest(body), LINK)

    def test_the_checkout_block_is_hidden_until_the_details_are_saved(self):
        self.assertIn('<div id="pay" class="card" hidden>', self.page())

    def _unavailable(self):
        page = self.page()
        self.assertIn("This service is not available yet.", page)
        self.assertRegex(re.search(r'<fieldset[^>]*>', page).group(0), r"\bdisabled\b")
        self.assertNotIn("/go/payLinkAccuracy", page)
        self.assertNotIn('id="pay"', page)
        low = text_of(page).lower()
        for w in ("pre-order", "coming soon", "waitlist"):
            self.assertNotIn(w, low)
        # not on sale (no product id, or no link): not in the on-sale registry, so its /go/ key is a 404 (CR-avc-agency-page-only-on-sale item 2)
        self.assertEqual(http("GET", "/go/payLinkAccuracy")[0], 404)

    def test_no_product_id_means_not_available(self):
        os.environ.pop("AIVIS_ACCURACY_PRODUCT")
        self._unavailable()

    def test_no_link_means_not_available_and_the_go_path_is_404(self):
        os.environ.pop("AIVIS_ACCURACY_LINK")
        self._unavailable()
        self.assertEqual(http("GET", "/go/payLinkAccuracy")[0], http("GET", "/go/payLinkNoSuchKey")[0])

    def test_a_link_that_is_not_a_polar_checkout_is_not_served(self):
        for bad in ("http://buy.polar.sh/polar_cl_x", "https://evil.example.com/polar_cl_x", "https://buy.polar.sh/other", ""):
            os.environ["AIVIS_ACCURACY_LINK"] = bad
            self.assertEqual(http("GET", "/go/payLinkAccuracy")[0], 404, bad)
            self.assertIn("This service is not available yet.", self.page())

    def test_a_link_with_the_flag_off_is_not_served(self):
        os.environ["AVC_ACCURACY"] = "0"
        self.assertEqual(http("GET", "/go/payLinkAccuracy")[0], 404)

    def test_products_reader(self):
        import products
        self.assertEqual(products.accuracy_pay_links(), {"payLinkAccuracy": LINK})
        os.environ["AVC_ACCURACY"] = "0"
        self.assertEqual(products.accuracy_pay_links(), {})
        self.assertNotIn("payLinkAccuracy", products.visible_pay_links())


class CleanCopy(PageBase):
    def _ev(self, answers):
        g = json.load(open(os.path.join(HERE, "..", "engine", "tests", "fixtures", "accuracy", "golden", "cln-01.json")))
        scripts = {e: dict(g["answers"][e]) for e in ("openai", "claude", "gemini")}
        for (e, q), v in answers.items():
            scripts[e][q] = v
        provs = {e: ScriptedAccuracyProvider(e, scripts[e], g["citations"].get(e)) for e in scripts}
        return S.evaluate(validate_facts(g["facts"]), g["order_id"], provs, g["asked_at"])

    def test_the_page_shows_the_a12_sales_sentence(self):
        self.assertIn("Some owners find nothing different. Then you get a dated record: what each assistant said, in its own "
                      "words, and the pages it cited. That is all the report claims.", text_of(self.page()))

    def test_the_sample_shows_the_a12_headline(self):
        body = http("GET", "/sample-accuracy.html")[2].decode()
        ev = sample.evaluation()
        self.assertIn(html.escape(texts.headline(ev.counts, sample.ASKED_AT)[0], quote=False), body)
        self.assertIn("could not be checked, across", text_of(body))

    def test_d_zero_renders_the_exact_a12_text(self):
        ev = self._ev({})
        self.assertEqual(ev.counts["D"], 0)
        d = dict(ev.counts, date="12 Dec 2026", NT=ev.counts["N"] + ev.counts["T"])
        want = ("No assistant gave an answer that differs from what you typed. {R} of {C} checks were Right; {N} were not stated "
                "and {T} could not be checked. This is a dated record of what the assistants said on {date}, not a promise about "
                "later answers.").format(**d)
        self.assertIn(want, text_of(report.render(ev)))
        self.assertEqual(texts.headline(ev.counts, ev.asked_at)[1], want)

    def test_d_zero_and_more_than_a_third_missing_renders_the_not_clean_text(self):
        none_ = "FACTS\nbusiness: Maple Leaf Dental\ncity: Austin\nphone: none\naddress: none\n"
        ev = self._ev({(e, "q1"): none_ for e in ("openai", "claude")} | {(e, "q2"): "FACTS\nbusiness: Maple Leaf Dental\ncity: Austin\n"
                                                                              for e in ("openai", "claude")})
        c = ev.counts
        self.assertEqual(c["D"], 0)
        self.assertGreater(3 * (c["N"] + c["T"]), c["C"])
        want = (f"No answer differed from what you typed, but {c['N'] + c['T']} of {c['C']} checks could not be confirmed (not "
                "stated or could not be checked). That is not a clean result.")
        self.assertIn(want, text_of(report.render(ev)))
        self.assertNotIn("No assistant gave an answer that differs", text_of(report.render(ev)))


class RoutesWithFlagOn(PageBase):
    def test_the_sample_paths_are_served(self):
        self.assertEqual(http("GET", "/sample-accuracy.html")[0], 200)
        code, head, body = http("GET", "/sample-accuracy.pdf")
        self.assertEqual(code, 200)
        self.assertTrue(body.startswith(b"%PDF"))

    def test_the_accuracy_files_are_public_only_with_the_flag(self):
        import server
        self.assertEqual(server.ACCURACY_FILES, {"accuracy.html", "sample-accuracy.html", "sample-accuracy.pdf"})
        self.assertTrue(server.ACCURACY_FILES <= server.PUBLIC_FILES)
        for n in server.ACCURACY_FILES:
            self.assertIsNotNone(server.public_file("/" + n))
        os.environ["AVC_ACCURACY"] = "0"
        for n in server.ACCURACY_FILES:
            self.assertIsNone(server.public_file("/" + n))
            self.assertFalse(server.beacon_path_ok("/" + n))

    def test_a_post_to_the_page_path_is_not_a_route(self):
        self.assertNotEqual(http("POST", "/accuracy.html", b"{}", {"Content-Type": "application/json"})[0], 200)

    def test_no_network_is_reached(self):
        with mock.patch("urllib.request.urlopen", side_effect=AssertionError("network")):
            self.page()


if __name__ == "__main__":
    unittest.main()
