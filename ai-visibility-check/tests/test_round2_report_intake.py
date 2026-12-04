"""CR-avc-round2-report-quality-2026-12-04 (part 2), site side: business name length at intake (section 8) and no
re-measure promise on any public page (section 9). $0, no network."""
import glob, json, os, re, sys, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import test_server as ts          # sets up the temp orders folder and the no-network guard

server = ts.server
SITE = os.path.join(os.path.dirname(HERE), "site")
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "engine"))

from aivis.order import NAME_LENGTH_MSG, Order, OrderError   # noqa: E402


def order(name, **kw):
    return Order(**{**dict(order_id="NL-1", business_name=name, city="Austin, TX", niche="plumber", plan="check"), **kw})


class NameLength(unittest.TestCase):
    def test_empty_name_message_is_unchanged(self):
        for name in ("", "   "):
            with self.assertRaisesRegex(OrderError, r"^business_name is required$"):
                order(name).validate()

    def test_one_character_name_is_rejected(self):
        with self.assertRaisesRegex(OrderError, r"^business_name must be 2 to 120 characters$"):
            order("A").validate()
        self.assertEqual(NAME_LENGTH_MSG, "business_name must be 2 to 120 characters")

    def test_120_accepted_and_121_rejected(self):
        order("x" * 120).validate()
        with self.assertRaises(OrderError) as cm:
            order("x" * 121).validate()
        self.assertEqual(str(cm.exception), NAME_LENGTH_MSG)

    def test_a_valid_two_character_and_forty_character_name(self):
        order("AB").validate()
        order("Northwind Plumbing and Heating Services Co"[:40]).validate()

    def test_bad_city_and_bad_website_messages_stay(self):
        with self.assertRaisesRegex(OrderError, "US only"):
            order("Acme Plumbing", city="London, UK").validate()
        with self.assertRaises(OrderError) as cm:
            order("Acme Plumbing", website="not a url").validate()
        self.assertIn("website", str(cm.exception))


class NameLengthAtIntake(ts.Base):
    def test_the_handler_returns_the_message_to_the_form(self):
        for name, ok in (("A", False), ("AB", True), ("x" * 120, True), ("x" * 121, False)):
            st, body = self.post("/api/intake", {**ts.ORDER, "business": name})
            self.assertEqual(st, 200 if ok else 400, name[:10])
            if not ok:
                self.assertEqual(json.loads(body)["error"], NAME_LENGTH_MSG)
        st, body = self.post("/api/intake", {**ts.ORDER, "business": ""})
        self.assertEqual(st, 400)
        self.assertIn("business name", json.loads(body)["error"])
        st, body = self.post("/api/intake", {**ts.ORDER, "city": "London, UK"})            # the other messages stay
        self.assertEqual(st, 400)
        self.assertIn("US businesses only", json.loads(body)["error"])


class NoRemeasurePromise(ts.Base):
    BAD = re.compile(r"we re-measure|re-measure with the same questions", re.I)

    def test_no_public_page_promises_a_re_measure(self):
        import discovery
        pages = {f: open(f, encoding="utf-8").read() for f in glob.glob(os.path.join(SITE, "*.html"))}
        pages["discovery.FAQ"] = json.dumps(discovery.FAQ)
        pages["discovery.faq_full_html"] = discovery.faq_full_html()
        pages["discovery.faq_ld"] = json.dumps(discovery.faq_ld())
        pages["discovery.home_jsonld"] = discovery.home_jsonld()
        for slug in [p.rsplit("/", 1)[-1] for p in discovery.trade_paths()][:3]:
            pages["trade:" + slug] = discovery.trade_page(slug)
        for path in ("/", "/faq.html", "/for/dentists", "/llms.txt"):                       # and as the server serves them
            st, body = self.req("GET", path)
            if st == 200:
                pages["GET " + path] = body.decode("utf-8", "replace")
        self.assertGreater(len(pages), 10)
        for name, text in pages.items():
            text = text.decode("utf-8", "replace") if isinstance(text, bytes) else (text or "")
            self.assertIsNone(self.BAD.search(text), name)


if __name__ == "__main__":
    unittest.main()
