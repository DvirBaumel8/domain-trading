"""CR-AVC-GEMINI-MEMORY section 5: site copy. Grounded (default) = every byte as before; memory = the CR's wording."""
import hashlib, json, os, re, sys, tempfile, unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "site"))
os.environ.setdefault("ORDERS_LOCAL_DIR", os.path.join(tempfile.mkdtemp(), "orders"))
import server, discovery  # noqa: E402

SITE = os.path.join(HERE, "..", "site")
OLD_ANSWER = ("The paid report checks ChatGPT, Gemini and Claude with their web-search features turned on. The free quick check "
              "is AI output from one AI model with web search, asked once for the businesses it would name, so treat it as a first look.")
NEW_START = ("The paid report checks ChatGPT, Gemini and Claude. ChatGPT and Claude answer with their web-search features turned on. "
             "Gemini answers from the model's own knowledge, without web search, and the report labels it that way. ")
OLD_REFUND = "we will not substitute a free-model or memory-only result and call it the paid report."
NEW_REFUND = ("If we cannot run the paid AI assistants named in your order (ChatGPT, Gemini and Claude, or the subset you chose), "
              "we will not substitute a free-model result, or a memory-only result for an assistant your report shows as web-search, "
              "and call it the paid report. In your report Gemini is shown as model-memory (no web search); that is how Gemini is "
              "delivered, not a substitute. We will either complete the paid run within those 5 business days or refund you in full.")


def refunds():
    with open(os.path.join(SITE, "refunds.html"), "rb") as f:
        return f.read()


def faq_renderings():
    return {"home": discovery.faq_section_html(), "home_ld": discovery.home_jsonld(""),
            "faq_page": discovery.faq_full_html(), "faq_ld": discovery.faq_page_jsonld(""), "items": discovery.faq_items_html()}


class Copy(unittest.TestCase):
    def setUp(self):
        p = mock.patch.dict(os.environ)
        p.start()
        self.addCleanup(p.stop)
        os.environ.pop("AIVIS_GEMINI_MODE", None)

    def test_copy_grounded_is_byte_identical(self):
        raw = refunds()
        for value in (None, "", "grounded", "bogus"):          # a bad value never breaks a page: it reads as grounded
            if value is not None:
                os.environ["AIVIS_GEMINI_MODE"] = value
            self.assertEqual(server.render_page(raw, counted=False),
                             raw.replace(b"{{SUPPORT_EMAIL}}", server._html.escape(server.SUPPORT_EMAIL).encode())
                                .replace(b"{{BUSINESS_ADDRESS}}", server._html.escape(server.BUSINESS_ADDRESS).encode())
                             if b"{{" in raw else raw)
            self.assertIn(OLD_REFUND.encode(), server.render_page(raw, counted=False))
            self.assertEqual(discovery.faq_view(), discovery.FAQ)
            r = faq_renderings()
            self.assertIn(OLD_ANSWER, discovery._html.unescape(r["faq_page"]).replace("&#x27;", "'"))
            self.assertNotIn("Gemini answers from", json.dumps(r))
        os.environ.pop("AIVIS_GEMINI_MODE", None)
        digest = hashlib.sha256(json.dumps(faq_renderings(), sort_keys=True).encode()).hexdigest()
        os.environ["AIVIS_GEMINI_MODE"] = "grounded"
        self.assertEqual(hashlib.sha256(json.dumps(faq_renderings(), sort_keys=True).encode()).hexdigest(), digest)

    def test_copy_memory_mode_wording(self):
        os.environ["AIVIS_GEMINI_MODE"] = "memory"
        page = server.render_page(refunds(), counted=False).decode()
        self.assertIn(NEW_REFUND, re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", page)))
        self.assertNotIn(OLD_REFUND, page)
        r = faq_renderings()
        for key in ("home", "faq_page", "items"):
            self.assertIn(NEW_START[:60], r[key], key)
            self.assertNotIn("Gemini and Claude with their web-search features turned on", r[key], key)
        ld = json.loads(re.search(r">(\{.*\})<", r["faq_ld"], re.S).group(1))
        answers = [x["acceptedAnswer"]["text"] for x in ld["@graph"][0]["mainEntity"]]
        self.assertIn(NEW_START + OLD_ANSWER.split("turned on. ", 1)[1], answers)
        self.assertFalse(any("Gemini and Claude with their web-search" in a for a in answers))
        self.assertIn("without web search", r["home_ld"])
        self.assertNotIn("Gemini and Claude with their web-search", r["home_ld"])


if __name__ == "__main__":
    unittest.main()
