"""CR-AVC-FINDING acceptance 6: unsubscribe and suppression. Offline."""
import findings_base as fb
from findings_base import lead
import findings


class Unsub(fb.FindingsCase):
    def listed(self):
        return [r["lead_id"] for r in self.jcall("GET", "/api/findings?include=named")[1]]

    def test_get_changes_nothing_post_unsubscribes(self):
        rec = self.make_ready(0)
        u = f"/u/{rec['token']}"
        st, body, _ = self.call("GET", u, token=None)
        self.assertEqual(st, 200)
        self.assertIn(b"<form", body)
        self.assertIn(b'method="post"', body)
        self.assertFalse(rec["unsubscribed_at"])
        self.assertEqual(self.listed(), [rec["lead_id"]])
        self.assertEqual(self.jcall("GET", "/api/suppressed")[1], {"lead_ids": []})
        st, body, _ = self.call("POST", u, b"", token=None)
        self.assertEqual(st, 200)
        self.assertIn(b"You are unsubscribed", body)
        self.assertTrue(rec["unsubscribed_at"])
        self.assertEqual(self.listed(), [])
        self.assertEqual(self.jcall("GET", "/api/suppressed")[1], {"lead_ids": [rec["lead_id"]]})

    def test_one_click_body(self):
        rec = self.make_ready(0)
        st, _, _ = self.call("POST", f"/u/{rec['token']}", b"List-Unsubscribe=One-Click", token=None,
                             headers={"Content-Type": "application/x-www-form-urlencoded"})
        self.assertEqual(st, 200)
        self.assertEqual(self.listed(), [])

    def test_page_shows_only_the_note_afterwards(self):
        rec = self.make_ready(0)
        self.call("POST", f"/u/{rec['token']}", b"x=1", token=None)
        for path in (f"/f/{rec['token']}?ref=email-{rec['lead_id']}", f"/u/{rec['token']}"):
            body = self.call("GET", path, token=None)[1].decode()
            self.assertIn("You are unsubscribed", body)
            self.assertNotIn("Alpha Plumbing", body)
            self.assertNotIn("<form", body)
            self.assertNotIn("$149", body)

    def test_suppress_bounced_and_replied(self):
        a, b, c = (self.make_ready(i) for i in range(3))
        self.assertEqual(self.jcall("POST", f"/api/leads/{a['lead_id']}/suppress", {"reason": "bounced"})[0], 200)
        self.assertEqual(self.jcall("POST", f"/api/leads/{b['lead_id']}/suppress", {"reason": "replied"})[0], 200)
        self.assertEqual(self.listed(), [c["lead_id"]])
        self.assertEqual(self.jcall("GET", "/api/suppressed")[1], {"lead_ids": sorted([a["lead_id"], b["lead_id"]])})
        self.assertEqual(a["suppressed_reason"], "bounced")
        self.assertIn("You are unsubscribed", self.call("GET", f"/f/{a['token']}", token=None)[1].decode())

    def test_suppress_input_checks(self):
        rec = self.make_ready(0)
        p = f"/api/leads/{rec['lead_id']}/suppress"
        for body in ({"reason": "angry"}, {}, b"junk", {"reason": 5}):
            self.assertEqual(self.call("POST", p, body)[0], 400)
        self.assertEqual(self.call("POST", "/api/leads/zzzzzzzzzz/suppress", {"reason": "manual"})[0], 404)
        self.assertEqual(self.call("POST", "/api/leads/BAD/suppress", {"reason": "manual"})[0], 404)

    def test_suppressed_lead_is_not_returned_even_if_it_is_re_sent(self):
        rec = self.make_ready(0)
        findings.suppress(self.store, rec["lead_id"], "manual")
        again = self.intake([lead(0)])[0]
        self.assertEqual(again["lead_id"], rec["lead_id"])
        self.assertEqual(self.listed(), [])

    def test_operator_delete_and_retention(self):
        rec = self.make_ready(0)
        self.assertEqual(self.jcall("DELETE", f"/api/leads/{rec['lead_id']}")[0], 200)
        self.assertEqual(self.call("GET", f"/f/{rec['token']}", token=None)[0], 404)
        self.assertEqual(self.call("DELETE", f"/api/leads/{rec['lead_id']}")[0], 404)
        self.assertEqual(self.listed(), [])
        old, new = self.make_ready(1), None
        self.now += 366 * 86400
        new = self.make_ready(2)
        self.assertEqual(findings.purge(self.store), 1)
        self.assertIsNone(findings.record_for(self.store, old["lead_id"]))
        self.assertIsNotNone(findings.record_for(self.store, new["lead_id"]))
