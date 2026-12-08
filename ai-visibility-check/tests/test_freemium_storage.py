"""CR-AVC-FREEMIUM part A, acceptance 5 and 6: what is stored, and the one check_done_email. Offline."""
import freemium
import freemium_base as fb
from freemium_base import GOOD, NAMES, SOURCE, SUGGESTION
import track


class Storage(fb.FreemiumCase):
    def done_email(self):
        return sum(r["check_done_email"] for r in track.merged("2000-01-01", "2100-01-01").values())

    def test_lead_gets_email_consent_and_time_only(self):
        job, _, _ = self.run_check({"ref": "ph"})
        before = self.leads()
        self.assertEqual(len(before), 1)
        self.unlock(job)
        (lead,) = self.leads()
        self.assertEqual(lead["email"], "visitor@example.com")
        self.assertIs(lead["consent"], True)
        self.assertRegex(lead["consent_at"], r"^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ$")
        self.assertEqual(lead["job"], job)
        self.assertEqual({k: v for k, v in lead.items() if k not in ("email", "consent", "consent_at")},
                         {k: v for k, v in before[0].items() if k not in ("email", "consent", "consent_at")})
        text = self.tree_text()
        for gone in NAMES + [SOURCE, SUGGESTION, "Secret Source"]:
            self.assertNotIn(gone, text)

    def test_nothing_gated_on_disk_even_after_unlock(self):
        job, _, _ = self.run_check()
        self.unlock(job)
        text = self.tree_text()
        for n in NAMES:
            self.assertNotIn(n, text)
        self.assertNotIn(SOURCE, text)

    def test_no_lead_file_writes_a_new_record_with_the_same_fields(self):
        job, _, _ = self.run_check()
        freemium.HELD[job]["lead"] = "leads/missing.json"
        self.unlock(job)
        rows = [r for r in self.leads() if r.get("result") == "unlock"]
        self.assertEqual(len(rows), 1)
        self.assertEqual((rows[0]["email"], rows[0]["consent"], rows[0]["business"]), ("visitor@example.com", True, "Zed Plumbing"))
        self.assertNotIn("names", rows[0])

    def test_check_done_email_counted_once_per_job(self):
        job, _, _ = self.run_check()
        fb.os.environ["AVC_TRACK"] = "1"
        self.assertEqual(self.done_email(), 0)
        self.unlock(job); self.unlock(job, {**GOOD, "email": "second@example.com"})
        self.assertEqual(self.done_email(), 1)
        self.unlock(job, {**GOOD, "website": "x"})                   # honeypot: nothing counted
        self.assertEqual(self.done_email(), 1)

    def test_not_counted_again_when_the_form_had_an_email(self):
        fb.os.environ["AVC_TRACK"] = "1"
        job, _, _ = self.run_check({"email": "typed@example.com"})
        self.assertEqual(self.done_email(), 1)                       # counted when the check finished
        self.unlock(job)
        self.assertEqual(self.done_email(), 1)

    def test_honeypot_and_bad_input_store_nothing(self):
        job, _, _ = self.run_check()
        self.unlock(job, {**GOOD, "website": "x"}); self.unlock(job, {**GOOD, "consent": False})
        self.assertEqual(self.leads()[0]["email"], "")
        self.assertNotIn("visitor@example.com", self.tree_text())

