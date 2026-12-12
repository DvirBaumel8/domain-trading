"""CR-AVC-FREEMIUM part A, acceptance 1 to 4 and 7: the flag, the teaser, the unlock route. Offline."""
import json
import freemium
import freemium_base as fb
from freemium_base import GOOD, NAMES, REST, SOURCE, SUGGESTION
import server


class Teaser(fb.FreemiumCase):
    def test_flag_on_teaser_has_top_three_and_no_gated_part(self):
        job, post, poll = self.run_check()
        self.assertEqual(poll["status"], "done")
        self.assertEqual([n["name"] for n in poll["names"]["names"]], NAMES[:3])
        self.assertTrue(poll["gate"])
        self.assertRegex(poll["asked_on"], r"^\d{1,2} [A-Z][a-z]{2} \d{4}$")
        self.assertEqual(poll["suggestions"], [SUGGESTION])          # the Suggestions frame is not hidden
        body = json.dumps(poll)
        for hidden in REST + [SOURCE, "citations"]:
            self.assertNotIn(hidden, body)
        again = self.jcall("GET", "/api/check/" + job)[1]            # and a second poll
        self.assertEqual([n["name"] for n in again["names"]["names"]], NAMES[:3])
        for hidden in REST + [SOURCE]:
            self.assertNotIn(hidden, json.dumps(again))
        self.assertEqual(fb.Provider.calls, 1)                       # one question, one provider call: the gate adds none

    def test_flag_off_poll_is_as_before(self):
        os_flag = fb.os.environ.pop("AVC_FREEMIUM_UI")
        self.assertEqual(os_flag, "1")
        job, post, poll = self.run_check()
        self.assertEqual(len(poll["names"]["names"]), 5)
        self.assertEqual(poll["citations"][0]["url"], SOURCE)
        self.assertNotIn("gate", poll)
        again = self.jcall("GET", "/api/check/" + job)[1]
        self.assertNotIn("names", again)                             # shown once, as on main
        self.assertEqual(self.jcall("GET", "/health/full")[1]["freemium_ui"], False)

    def test_instant_result_gets_the_same_teaser_and_an_id(self):
        server.FREE_RUN = False
        job, post, _ = self.run_check({"niche": "dentist", "city": "Austin, TX", "business": "Zed Dental"})
        if post["status"] != "instant":
            self.skipTest("no market file for this city")
        self.assertTrue(post["gate"] and post["id"])
        self.assertLessEqual(len(post["names"]["names"]), 3)
        st, body, _ = self.unlock(post["id"])
        self.assertEqual(st, 200)
        self.assertEqual(body["status"], "unlocked")
        self.assertEqual(body["citations"], [])


class Unlock(fb.FreemiumCase):
    def test_flag_off_unlock_is_404_and_script_is_unchanged(self):
        job, _, _ = self.run_check()
        fb.os.environ.pop("AVC_FREEMIUM_UI")
        st, body, _ = self.unlock(job)
        self.assertEqual(st, 404)
        self.assertNotIn("names", body)
        with open(fb.os.path.join(fb.os.path.dirname(fb.HERE), "site", "assets", "app.js"), "rb") as fh:
            self.assertEqual(self.call("GET", "/assets/app.js")[1], fh.read())
        fb.os.environ["AVC_FREEMIUM_UI"] = "0"
        self.assertEqual(self.unlock(job)[0], 404)                   # exactly "1" turns it on

    def test_valid_unlock_returns_the_gated_part(self):
        job, _, _ = self.run_check()
        st, body, hd = self.unlock(job)
        self.assertEqual(st, 200)
        self.assertEqual([n["name"] for n in body["names"]], REST)
        self.assertEqual(body["citations"][0]["url"], SOURCE)
        self.assertEqual(hd["Cache-Control"], "no-store")
        self.assertEqual(self.unlock(job)[0], 200)                   # the same visitor can unlock again

    def test_bad_input_is_400_without_gated_content(self):
        job, _, _ = self.run_check()
        for body in ({**GOOD, "email": ""}, {**GOOD, "email": "nope"}, {**GOOD, "email": "a@b"}, {**GOOD, "consent": False},
                     {**GOOD, "consent": "true"}, {"email": GOOD["email"]}):
            st, out, _ = self.unlock(job, body)
            self.assertEqual(st, 400, body)
            self.assertEqual(list(out), ["error"])
            self.assertNotIn(SOURCE, json.dumps(out))
        self.assertEqual(self.unlock(job, b"[1]")[0], 400)
        self.assertEqual(self.unlock(job, b"x" * (server.MAX_BODY + 1))[0], 400)

    def test_honeypot_answers_200_with_nothing(self):
        job, _, _ = self.run_check()
        st, out, _ = self.unlock(job, {**GOOD, "website": "http://spam.example"})
        self.assertEqual((st, out), (200, {"status": "unlocked", "names": [], "citations": [], "suggestions": []}))
        for name in REST:
            self.assertNotIn(name, json.dumps(out))
        self.assertNotIn("visitor@example.com", self.tree_text())

    def test_expired_and_unknown_jobs(self):
        job, _, _ = self.run_check()
        self.now += server.JOB_KEEP_SECONDS + 5
        server.prune_jobs()
        st, out, _ = self.unlock(job)
        self.assertEqual((st, out["error"]), (404, "This check expired. Run it again."))
        st, out, _ = self.unlock("00000000-0000-4000-8000-000000000000")
        self.assertEqual((st, out["error"]), (404, "This check expired. Run it again."))

    def test_a_job_id_reads_only_its_own_gated_part(self):
        a, _, _ = self.run_check()
        b, _, _ = self.run_check({"business": "Other Plumbing"}, headers={"X-Forwarded-For": "203.0.113.9"})
        self.assertNotEqual(a, b)
        freemium.HELD[a]["rest"] = [{"name": "ONLY-A"}]
        self.assertEqual(self.unlock(a)[1]["names"], [{"name": "ONLY-A"}])
        self.assertEqual([n["name"] for n in self.unlock(b)[1]["names"]], REST)

    def test_partial_has_no_gate(self):
        class Empty(fb.Provider):
            def ask(self, prompt, city="", run=0):
                a = super().ask(prompt, city, run)
                a.text = "I cannot name any businesses."
                return a
        fb.order.build_free_provider = lambda: Empty()
        job, _, poll = self.run_check()
        self.assertIn(poll["status"], ("partial", "done"))
        if poll["status"] == "partial":
            self.assertNotIn("gate", poll)
            self.assertNotIn(job, freemium.HELD)


class Pages(fb.FreemiumCase):
    def test_privacy_item_and_script_only_with_the_flag(self):
        on = self.call("GET", "/privacy.html")[1]
        self.assertIn(b"Email gate:", on)
        self.assertIn(b"We do not send anything automatically.", on)
        self.assertIn(b"freemium", self.call("GET", "/assets/app.js")[1].lower())
        self.assertEqual(self.call("GET", "/freemium-app.js")[0], 404)
        self.assertEqual(self.jcall("GET", "/health/full")[1]["freemium_ui"], True)
        fb.os.environ.pop("AVC_FREEMIUM_UI")
        off = self.call("GET", "/privacy.html")[1]
        self.assertNotIn(b"Email gate:", off)
        self.assertEqual(on.replace(freemium.PRIVACY_ITEM, b""), off)
        self.assertNotIn(b"consent", self.call("GET", "/assets/app.js")[1].lower())
