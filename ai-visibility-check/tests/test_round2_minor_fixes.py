"""AVC round 2 minor fixes (issue 243): page copy, refund link, percent vs counts, intake casing and IDN,
thanks text vs the buyer-email flag, sample summary, heading and print CSS. $0, no network."""
import os, re, sys, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "engine"))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "scripts"))
import test_server as ts          # sets up the temp orders folder and the no-network guard
import agency
import discovery
from aivis import report_pro, report_parts
from aivis.order import Order, OrderError, normalize_website

server = ts.server
SITE = os.path.join(os.path.dirname(HERE), "site")


def golden_result(case_id="raleigh-dental"):
    import golden
    from aivis.audit import result_from_saved
    from aivis.niches import get_niche
    case = [c for c in golden.load_cases() if c["id"] == case_id][0]
    fx, answers, roster = golden.load_answers(case)
    res = result_from_saved(get_niche(case["niche"]), fx["city"], case["target"], answers, roster)
    res.score.competitors = sorted(res.score.competitors, key=lambda c: (-c[1], c[0]))
    return res


class PageCopy(unittest.TestCase):
    def test_no_one_page_claim(self):
        pages = [open(os.path.join(SITE, n), encoding="utf-8").read() for n in ("index.html", "faq.html", "more.html")]
        pages.append(discovery.trade_page("dentists", "").decode() if isinstance(discovery.trade_page("dentists", ""), bytes)
                     else discovery.trade_page("dentists", ""))
        pages.append(" ".join(a for _, a in discovery.HOME_FAQ))
        for p in pages:
            self.assertNotRegex(p, r"(?i)one[- ]page|1[- ]page")
        self.assertIn("2 to 4 pages", " ".join(a for _, a in discovery.HOME_FAQ))


class RefundLink(unittest.TestCase):
    def test_html_and_pdf_link_the_refund_policy(self):
        res = golden_result()
        self.assertIn("href='/refunds.html'", report_pro.render(res, date="2026-12-04"))
        import io
        from pypdf import PdfReader
        from aivis import report_pdf
        pdf = report_pdf.build(res, "2026-12-04", "AI Visibility Check")
        text = " ".join(p.extract_text() for p in PdfReader(io.BytesIO(pdf)).pages)
        self.assertIn("Refund policy", text)

    def test_default_html_and_pdf_keep_one_refund_link_and_line(self):
        import io
        from pypdf import PdfReader
        from aivis import report_pdf
        res = golden_result()
        self.assertEqual(report_pro.render(res, date="2026-12-04").count("href='/refunds.html'"), 1)
        pdf = report_pdf.build(res, "2026-12-04", "AI Visibility Check")
        text = " ".join(p.extract_text() for p in PdfReader(io.BytesIO(pdf)).pages)
        self.assertEqual(" ".join(text.split()).count(" ".join(report_parts.REFUND_LINE.split())), 1)

    def test_agency_html_links_the_refund_policy(self):
        res = golden_result()
        html = report_pro.render(res, date="2026-12-04", prepared_for="Acme Agency client")
        self.assertIn("href='/refunds.html'", html)
        self.assertIn("Refund policy", html)

    def test_agency_pdf_carries_the_refund_line(self):
        import io
        from pypdf import PdfReader
        from aivis import report_pdf
        pdf = report_pdf.build(golden_result(), "2026-12-04", "AI Visibility Check", prepared_for="Acme Agency client")
        text = " ".join(p.extract_text() for p in PdfReader(io.BytesIO(pdf)).pages)
        self.assertIn(" ".join(report_parts.REFUND_LINE.split()), " ".join(text.split()))


class PercentMatchesCounts(unittest.TestCase):
    def test_fix_line_share_uses_the_x_of_y_denominator(self):
        res = golden_result()
        hits = sum(p.target_hits for p in res.score.providers)
        total = res.score.total_answers
        self.assertEqual((hits, total), (2, 13))
        pct = round(100 * hits / total)
        self.assertEqual(pct, 15)
        self.assertIn(f"{hits} of the {total} answers", report_parts.summary(res, "X"))
        ev = [f.evidence for f in res.findings if "named in" in f.evidence and "% of answers" in f.evidence]
        self.assertTrue(ev)
        for e in ev:
            self.assertIn(f"named in {pct}% of answers", e)
        for path in (os.path.join(SITE, "sample-report.html"),):
            html = open(path, encoding="utf-8").read()
            self.assertIn("2 of the 13 answers", html)
            self.assertIn("named in 15% of answers", html)
            self.assertNotIn("named in 18% of answers", html)


class WebsiteIntake(unittest.TestCase):
    def test_scheme_case_is_normalised(self):
        self.assertEqual(normalize_website("HTTPS://Site.example/A"), "https://Site.example/A")
        self.assertEqual(normalize_website("Https://site.example"), "https://site.example")
        self.assertEqual(normalize_website("HTTP://site.example"), "http://site.example")
        self.assertEqual(server.clean({**ts.ORDER, "website": "HTTPS://site.example"})["website"], "https://site.example")

    def test_idn_becomes_punycode_on_both_intake_paths(self):
        want = "https://xn--bcher-kva.example"
        self.assertEqual(normalize_website("bücher.example"), want)
        self.assertEqual(server.clean({**ts.ORDER, "website": "https://bücher.example/straße"})["website"], want + "/straße")
        self.assertEqual(agency.clean_client({"business": "Acme", "city": "Austin, TX", "niche": "dentist",
                                              "website": "Bücher.example"})["website"], want)

    def test_idn_still_obeys_the_ssrf_rules(self):
        for w in ("https://bücher.example:8080", "https://us€r@bücher.example", "https://bücher.local", "https://bücher.internal",
                  "https://ｌｏｃａｌｈｏｓｔ", "https://。", "https://a..b.example"):
            with self.assertRaises(ValueError, msg=w):
                server.clean({**ts.ORDER, "website": w})

    def test_validate_drops_a_blocked_literal_ip_and_keeps_the_order(self):
        base = {"order_id": "ORD-IP1", "business_name": "Acme Dental", "city": "Austin, TX", "niche": "dentist"}
        for w in ("http://127.0.0.1/x", "https://10.0.0.5", "169.254.169.254", "http://2130706433", "http://[::1]/", "http://0x7f.1"):
            self.assertEqual(Order.from_dict({**base, "website": w}).website, "", w)
        with self.assertRaises(OrderError):
            Order.from_dict({**base, "website": "not a url"})
        self.assertEqual(Order.from_dict({**base, "website": "site.example"}).website, "https://site.example")


class ThanksFollowsFlag(unittest.TestCase):
    def thanks(self, flag):
        old = os.environ.pop("AIVIS_BUYER_EMAIL", None)
        try:
            if flag:
                os.environ["AIVIS_BUYER_EMAIL"] = "1"
            raw = open(os.path.join(SITE, "thanks.html"), "rb").read()
            return server.render_page(raw).decode()
        finally:
            os.environ.pop("AIVIS_BUYER_EMAIL", None)
            if old is not None:
                os.environ["AIVIS_BUYER_EMAIL"] = old

    def test_flag_off_keeps_the_nothing_emailed_words(self):
        self.assertNotIn("we also email you", self.thanks(False))
        self.assertIn("Keep the link to that page", self.thanks(False))

    def test_flag_on_does_not_promise_silence(self):
        t = self.thanks(True)
        self.assertNotIn("email nothing", t)
        self.assertIn("When it is ready we also email you the link and the PDF.", t)


class SummaryAndCss(unittest.TestCase):
    def test_summary_names_the_business_once(self):
        label = "A general dental practice in Raleigh, NC"
        self.assertEqual(report_parts.summary(golden_result(), label).count(label), 1)
        html = open(os.path.join(SITE, "sample-report.html"), encoding="utf-8").read()
        para = re.search(r"<p class='q' style='margin-top:14px'>(.*?)</p>", html).group(1)
        self.assertEqual(para.count(label), 1)

    def test_long_names_wrap_and_print_is_readable(self):
        css = report_pro.CSS
        self.assertRegex(css, r"h1\{[^}]*overflow-wrap:anywhere")
        self.assertIn("break-inside:avoid", css)
        self.assertIn("print-color-adjust:exact", css)

    def test_text_and_ribbon_contrast_meets_aa(self):
        def lum(h):
            h = h.lstrip("#")
            h = h if len(h) == 6 else "".join(c * 2 for c in h)
            f = lambda c: c / 12.92 if c <= .03928 else ((c + .055) / 1.055) ** 2.4
            r, g, b = (f(int(h[i:i + 2], 16) / 255) for i in (0, 2, 4))
            return .2126 * r + .7152 * g + .0722 * b

        def ratio(a, b):
            x, y = sorted((lum(a), lum(b)), reverse=True)
            return (x + .05) / (y + .05)
        for fg, bg in (("#6b7280", "#f9fafb"), ("#6b7280", "#ffffff"), ("#78350f", "#fffbeb"), ("#3730a3", "#eef2ff"),
                       ("#065f46", "#ecfdf5")):
            self.assertGreaterEqual(ratio(fg, bg), 4.5, (fg, bg))
        m = re.search(r"\.ribbon\{[^}]*background:(#\w+);color:(#\w+)", report_pro.CSS)
        self.assertGreaterEqual(ratio(m.group(2), m.group(1)), 4.5)


if __name__ == "__main__":
    unittest.main()
