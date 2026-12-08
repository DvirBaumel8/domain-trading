"""CR-AVC-FINDING acceptance 7, 11: the lead page and its counting. Offline."""
import html as _html
import re
import findings_base as fb
from findings_base import lead
import findings, track
from site_config import BUSINESS_ADDRESS


class Pages(fb.FindingsCase):
    def page(self, rec, query=None, ua=fb.BROWSER):
        q = f"?ref=email-{rec['lead_id']}" if query is None else query
        return self.call("GET", f"/f/{rec['token']}{q}", token=None, headers={"User-Agent": ua})

    def test_page_content(self):
        rec = self.make_ready(0)
        st, body, h = self.page(rec)
        text = body.decode()
        self.assertEqual(st, 200)
        self.assertIn("noindex", text)
        self.assertIn("noindex", h["X-Robots-Tag"])
        self.assertIn(findings.line(rec), text)
        for n in rec["competitors"]:
            self.assertIn(n, text)
        self.assertIn('href="https://example.org/a" rel="noopener noreferrer"', text)
        self.assertIn("one AI model, one web search, one question, on 8 Dec; AI output, not verified; answers vary between runs".lower(), text.lower())
        self.assertIn('href="/?ref=email-' + rec["lead_id"] + '"', text)
        self.assertIn(_html.escape(BUSINESS_ADDRESS), text)
        self.assertIn(f'href="/u/{rec["token"]}"', text)
        self.assertIn("$149", text)

    def test_html_is_escaped_and_only_http_links_render(self):
        self.opener.urls = [("https://e.org/x?a=1&b=<2>", "<img src=x onerror=alert(1)>"), ("javascript:alert(1)", "bad"),
                            ("data:text/html,hi", "bad2")]
        rec = self.make_ready(0, business="Zeta <script>alert(1)</script> Plumbing",
                              names=["<script>x</script> Pipes", "Ace & Sons Plumbing", "Gamma Drains", "Delta Water Works"])
        text = self.page(rec)[1].decode()
        self.assertNotIn("<script>", text)
        self.assertNotIn("<img", text)
        self.assertNotIn("javascript:", text)
        self.assertNotIn("data:text", text)
        self.assertIn("&lt;script&gt;", text)
        self.assertEqual(len(re.findall(r'rel="noopener noreferrer"', text)), 1)

    def test_pay_link_goes_through_go_when_tracking_is_on(self):
        rec = self.make_ready(0)
        import os
        os.environ["AVC_TRACK"] = "1"
        self.assertIn(f"/go/payLinkCheck?ref=email-{rec['lead_id']}", self.page(rec)[1].decode())

    def test_non_ready_leads_have_no_page(self):
        res = self.intake([lead(0)])[0]                       # queued
        rec = findings.record_for(self.store, res["lead_id"])
        self.assertEqual(self.page(rec)[0], 404)
        bad = self.make_ready(1, names=["Alpha Plumbing"])    # no_finding
        self.assertEqual(self.page(bad)[0], 404)

    def test_visit_counts_under_the_email_source(self):
        os_env = __import__("os").environ
        os_env["AVC_TRACK"] = "1"
        rec = self.make_ready(0)
        self.page(rec)
        self.page(rec, ua="Mozilla/5.0 (compatible; Googlebot/2.1)")             # a bot is not counted
        self.page(rec, query="?ref=email-zzzzzzzzzz")                            # a tag that is not this lead's is not counted
        rows = {k[1]: v for k, v in track._MEM.items()}
        self.assertEqual(rows["email-" + rec["lead_id"]]["view"], 1)
        self.assertNotIn("email-zzzzzzzzzz", rows)

    def test_no_counting_with_tracking_off(self):
        rec = self.make_ready(0)
        self.page(rec)
        self.assertEqual(track._MEM, {})
