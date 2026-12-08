"""CR-AVC-FINDING acceptance 3: the decision and the sentence, with fake OpenAI replies. Offline."""
import findings_base as fb
from findings_base import NAMES4
import findings

LINE = ("When we asked AI for the best plumbers in Austin, TX on 8 Dec, Zeta Plumbing A0 was not named. "
        "It named Alpha Plumbing, Beta Pipes and Delta Water Works instead.")


class Decide(fb.FindingsCase):
    def test_absent_target_is_ready_with_the_exact_sentence(self):
        rec = self.make_ready(0)
        self.assertEqual((rec["status"], rec["type"], rec["reason"], rec["provider"]), ("ready", "not_named", "", "openai"))
        self.assertEqual(findings.line(rec), LINE)
        self.assertEqual(rec["competitors"], NAMES4)
        self.assertEqual(rec["citations"], [{"url": "https://example.org/a", "title": "Page A"}])
        st, rows = self.jcall("GET", "/api/findings")
        self.assertEqual([r["line"] for r in rows], [LINE])
        r = rows[0]
        self.assertEqual(set(r), {"lead_id", "ref", "status", "line", "link", "found_at"})
        self.assertRegex(r["link"], r"^https?://[^/]+/f/[A-Za-z0-9_-]{22}\?ref=email-" + r["lead_id"] + "$")

    def test_named_is_stored_but_not_returned_by_default(self):
        rec = self.make_ready(0, names=["Zeta Plumbing A0", "Alpha Plumbing", "Beta Pipes", "Gamma Drains"])
        self.assertEqual((rec["status"], rec["type"]), ("named", "named"))
        self.assertEqual(self.jcall("GET", "/api/findings")[1], [])
        rows = self.jcall("GET", "/api/findings?include=named")[1]
        self.assertEqual([r["status"] for r in rows], ["named"])

    def test_too_few_names(self):
        rec = self.make_ready(0, names=["Alpha Plumbing", "Beta Pipes"])
        self.assertEqual((rec["status"], rec["reason"]), ("no_finding", "too_few_names"))
        self.assertEqual(self.jcall("GET", "/api/findings?include=named")[1], [])

    def test_directory_like_names_are_dropped(self):
        junk = ["Best Plumbers in Austin", "Austin Plumbing Directory", "List of plumbers", "plumbers near me", "yelp.com", "X"]
        rec = self.make_ready(0, names=junk + NAMES4[:3])
        self.assertEqual((rec["status"], rec["competitors"]), ("ready", NAMES4[:3]))
        rec = self.make_ready(1, names=junk + NAMES4[:2])
        self.assertEqual((rec["status"], rec["reason"]), ("no_finding", "too_few_names"))

    def test_ambiguous_match(self):
        rec = self.make_ready(0, business="Zeta Plumbing", names=["Zeta Plumbers", "Alpha Plumbing", "Beta Pipes", "Gamma Drains"])
        self.assertEqual((rec["status"], rec["reason"]), ("no_finding", "ambiguous_match"))
        self.assertEqual(self.jcall("GET", "/api/findings")[1], [])

    def test_provider_failure(self):
        self.opener.fail = True
        res = self.intake([fb.lead(0)])[0]
        self.assertEqual(self.work(), "processed")
        rec = findings.record_for(self.store, res["lead_id"])
        self.assertEqual((rec["status"], rec["reason"]), ("no_finding", "provider_failed"))
        self.assertEqual(self.jcall("GET", "/api/findings?include=named")[1], [])

    def test_only_http_citations_and_at_most_five_names_and_cites(self):
        self.opener.urls = [(f"https://e.org/{i}", f"T{i}") for i in range(8)] + [("javascript:alert(1)", "x")]
        rec = self.make_ready(0, names=NAMES4 + ["Eps Co", "Zed Co", "Eta Co"])
        self.assertEqual(len(rec["competitors"]), 5)
        self.assertEqual(len(rec["citations"]), 5)
        self.assertTrue(all(c["url"].startswith("https://") for c in rec["citations"]))

    def test_line_escapes_every_value(self):
        rec = self.make_ready(0, names=["Ace & Sons Plumbing", "<script>x</script> Pipes", "Gamma Drains", "Delta Water Works"])
        ln = findings.line(rec)
        self.assertNotIn("<script>", ln)
        self.assertIn("&lt;script&gt;x&lt;/script&gt; Pipes", ln)
        self.assertIn("Ace &amp; Sons Plumbing", ln)

    def test_filters_and_since(self):
        self.make_ready(0)
        self.now += 3600
        self.make_ready(1)
        rows = self.jcall("GET", "/api/findings")[1]
        self.assertEqual(len(rows), 2)
        self.assertEqual(len(self.jcall("GET", "/api/findings?limit=1")[1]), 1)
        self.assertEqual(len(self.jcall("GET", "/api/findings?since=" + rows[1]["found_at"])[1]), 1)
        for bad in ("limit=0", "limit=201", "limit=x", "since=yesterday", "status=named"):
            self.assertEqual(self.call("GET", "/api/findings?" + bad)[0], 400, bad)
