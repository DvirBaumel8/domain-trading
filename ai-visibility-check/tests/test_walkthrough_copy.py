"""CR-avc-walkthrough-fixes-2026-12-14 (items 2 to 5, Amendment 1): the public copy a buyer reads is true and names only what is
on sale. Every page is served through server.H in memory (site/onsale.py's helper: no socket, no network, no Polar URL fetched),
from a cleared environment, in the two states of the on-sale guard: every switch unset (only the $149 check is on sale) and
AIVIS_AGENCY=1 with test-only pack ids and links (the four Agency Report Packs too). The weekly QA copy-consistency grep runs
this file (.claude/agents/qa.md)."""
import contextlib
import html
import os
import re
import tempfile
import unittest
from unittest import mock

import agency_web
import discovery
import onsale
import products
import server
import track

STATES = dict(onsale.SELF_CHECK_STATES)       # "unset" and "agency"
# The sample stays the 4 Dec build until a paid-method sample can be built (item 1, A1.3); its footer names the NPI trades.
SAMPLE_REGISTER = ("checked against official registers where one exists (dentists, orthodontists, chiropractors), "
                   "e.g. the US NPI registry")
REGISTER_CLAIMS = re.compile(r"(?i)where we can|where one exists|where a register exists|every name is checked|"
                             r"official registers?|register-checked|NPI")
# The sample is a dentist report: its own register facts are true for that trade; only the broad claims are banned there.
SAMPLE_CLAIMS = re.compile(r"(?i)where we can|where a register exists|every name is checked")


@contextlib.contextmanager
def state(name, **extra):
    with tempfile.TemporaryDirectory() as tmp, \
            mock.patch.dict(os.environ, {"AVC_RUN_DIR": tmp, **STATES[name], **extra}, clear=True), \
            mock.patch.object(server, "LOCAL_ORDERS", os.path.join(tmp, "orders")), \
            mock.patch.object(track, "data_dir", lambda: tmp):
        yield


def get(path):
    st, _, body = onsale.http(server, "GET", path)
    return st, body.decode("utf-8")


def text(page):
    """The words a reader sees (scripts, styles and tags dropped, entities decoded, spaces collapsed)."""
    page = re.sub(r"(?is)<(script|style)[^>]*>.*?</\1>", " ", page)
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", page))).strip()


def not_on_sale_names():
    """Every product name the code knows whose product is not in the on-sale registry right now."""
    types = {e["type"] for e in products.on_sale()}
    out = set()
    for p in products.PRODUCTS.values():
        if p["type"] not in types:
            out.update({p["name"], p.get("site_name", p["name"])})
    for t, names in (("maps", ("Maps",)), ("listings", ("Listings",)), ("content", ("Content Pack", "Content and")),
                     ("bundle", ("Bundle", "add-on")), ("agency_bundle", (products.AGENCY_PACK_NAME, "agenc")),
                     ("monthly", ("monthly", "a month")), ("accuracy", (products.ACCURACY_NAME, "$39"))):
        if t not in types:
            out.update(names)
    return sorted(out)


class Refunds(unittest.TestCase):
    """Item 3 (A1.1, A1.2): /refunds.html as served names only products in the registry, in both switch states."""

    def check(self, name):
        with state(name):
            st, page = get("/refunds.html")
            self.assertEqual(st, 200)
            t = text(page)
            for n in not_on_sale_names():
                self.assertNotIn(n.lower(), t.lower(), (name, n))
            self.assertIn("AI Visibility Check ($149 one-time)", t)
            return t

    def test_switch_unset_only_the_149_check(self):
        t = self.check("unset")
        self.assertNotIn("Agency Report Pack", t)
        self.assertNotIn("pack", t.lower())

    def test_switch_on_the_four_packs_with_their_sizes(self):
        t = self.check("agency")
        with state("agency"):
            sentence = text(agency_web.refunds_sentence())
        self.assertEqual(t.count(sentence), 1)
        for n, price in products.AGENCY_BUNDLE_PRICES_USD.items():
            self.assertIn(f"the {n}-report pack for ${price:,}", t)
        for words in ("5 business days", "full refund of that pack",
                      "we do not refund a pack solely because an AI assistant still does not name a client business"):
            self.assertIn(words, sentence)
        self.assertLess(t.index(sentence), t.index("If we don't deliver"))

    def test_switch_on_a_pack_off_sale_is_not_named(self):
        with state("agency"):
            os.environ.pop("AIVIS_AGENCY_LINK_10")
            t = text(get("/refunds.html")[1])
        self.assertNotIn("10-report pack", t)
        self.assertIn("the 25-report pack for $1,075", t)

    def test_switch_on_with_no_pack_on_sale_no_pack_sentence(self):
        with state("unset", AIVIS_AGENCY="1"):
            self.assertEqual(agency_web.refunds_sentence(), "")
            self.assertNotIn("Agency Report Pack", text(get("/refunds.html")[1]))

    def test_the_file_names_no_add_on(self):
        with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "site", "refunds.html"), encoding="utf-8") as f:
            raw = f.read()
        for n in ("Maps", "Listings", "Content", "Bundle", "bundle", "add-on"):
            self.assertNotIn(n, raw)

    def test_agency_terms_defer_to_the_refund_policy(self):
        with state("agency"):
            st, page = get("/agency-terms.html")
        self.assertEqual(st, 200)
        self.assertIn('the <a href="refunds.html">refund policy</a> and the <a href="privacy.html">privacy notice</a> apply to '
                      "every purchase", page)
        self.assertEqual(len(re.findall(r"(?i)refund", text(page))), 3)    # the nav and footer links and the pointer: no own terms


class Home(unittest.TestCase):
    """Item 2: the free-check vs paid-report caveat once on /."""

    def test_the_caveat_once(self):
        for name in STATES:
            with state(name):
                page = get("/")[1]
            self.assertEqual(len(re.findall(r"(?i)one AI model", page)), 1, name)
            self.assertEqual(text(page).count("so this is a preview, not the paid report."), 1, name)
            self.assertNotIn("Is the free quick check the same as the paid report?", page)
        q = "Is the free quick check the same as the paid report?"
        self.assertIn(q, [x for x, _ in discovery.FAQ])
        with state("unset"):
            self.assertIn(q, get("/faq.html")[1])


class Reserve(unittest.TestCase):
    """Item 4: more.html points to the free /reserve list; /reserve stays public and in the sitemap."""

    def test_more_links_reserve_and_nothing_says_coming_soon(self):
        with state("unset"):
            more = get("/more.html")[1]
            self.assertIn('Monthly plans are not open yet; reserve a founding spot free on <a href="/reserve">the reserve page</a>.', more)
            self.assertNotIn("coming soon", more.lower())
            self.assertNotIn("coming soon", get("/llms.txt")[1].lower())
            self.assertEqual(get("/reserve")[0], 200)
            self.assertIn("/reserve", discovery.PUBLIC_PAGES)
            self.assertRegex(get("/sitemap.xml")[1], r"<loc>[^<]*/reserve</loc>")


class Register(unittest.TestCase):
    """Item 5: one register sentence; no page says "where we can" or implies a register check for a trade with none."""

    def pages(self):
        out = {}
        with state("unset"):
            for p in ["/", "/more.html", "/faq.html", "/terms.html", "/refunds.html", "/privacy.html", "/reserve",
                      "/sample-report.html"] + [f"/for/{s}" for s, _ in discovery.trades()]:
                out[p] = get(p)
        with state("agency"):
            for p in ("/agency.html", "/agency-terms.html", "/", "/terms.html"):
                out["agency:" + p] = get(p)
        return out

    def test_one_sentence_and_no_other_register_claim(self):
        must = {"/", "/more.html", "/terms.html", "agency:/agency.html", "agency:/", "agency:/terms.html"}
        must |= {f"/for/{s}" for s, _ in discovery.trades()}
        for p, (st, page) in self.pages().items():
            self.assertEqual(st, 200, p)
            t = text(page)
            if p in must:
                self.assertEqual(t.count(discovery.REGISTER_SENTENCE), 1, p)
            rest = t.replace(discovery.REGISTER_SENTENCE, "")
            if p == "/sample-report.html":
                self.assertIn(SAMPLE_REGISTER, rest)
                self.assertEqual(SAMPLE_CLAIMS.findall(rest.replace(SAMPLE_REGISTER, "")), [], p)
                continue
            self.assertEqual(REGISTER_CLAIMS.findall(rest), [], p)

    def test_trade_pages_without_a_register_promise_no_register_list_item(self):
        with state("unset"):
            for s, niche in discovery.trades():
                page = get(f"/for/{s}")[1]
                self.assertEqual("Names that match no registered business" in page, bool(niche.npi_taxonomy), s)


if __name__ == "__main__":
    unittest.main()
