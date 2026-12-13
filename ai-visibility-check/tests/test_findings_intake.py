"""CR-AVC-FINDING acceptance 1, 2, 8: flag off, intake and ids, auth. Offline."""
import os, re, shutil, tempfile
from unittest import mock
import findings_base as fb
from findings_base import lead, TOKEN
import server, findings

TAG = re.compile(r"email-[a-z2-7]{10}")
ROUTES = (("POST", "/api/leads", {"leads": [lead()]}), ("GET", "/api/findings", None), ("GET", "/api/suppressed", None),
          ("POST", "/api/leads/abcdefghij/suppress", {"reason": "manual"}), ("DELETE", "/api/leads/abcdefghij", None),
          ("GET", "/f/" + "a" * 22, None), ("GET", "/u/" + "a" * 22, None), ("POST", "/u/" + "a" * 22, b"List-Unsubscribe=One-Click"))


class FlagOff(fb.FindingsCase):
    def test_every_route_404_nothing_runs(self):
        for flag in (None, "0", "true", "yes"):
            os.environ.pop("AVC_FINDINGS", None)
            if flag is not None:
                os.environ["AVC_FINDINGS"] = flag
            for m, p, b in ROUTES:
                self.assertEqual(self.call(m, p, b)[0], 404, (flag, m, p))
        self.assertEqual(self.work(), "off")
        with mock.patch.object(findings.threading, "Thread") as th:
            self.assertFalse(findings.start_worker(server.Store, server.fetch_roster_pair))
            th.assert_not_called()
        self.assertEqual(self.opener.reqs, [])
        self.assertFalse(findings.lane_open())

    def test_health_booleans(self):
        os.environ.pop("AVC_FINDINGS")
        h = self.jcall("GET", "/health/full")[1]
        self.assertIs(h["findings"], False)
        self.assertIs(h["findings_lane_open"], False)
        os.environ["AVC_FINDINGS"] = "1"
        h = self.jcall("GET", "/health/full")[1]
        self.assertIs(h["findings"], True)
        self.assertIs(h["findings_lane_open"], True)


class Auth(fb.FindingsCase):
    def test_missing_short_or_wrong_token_is_404_on_every_operator_route(self):
        for tok in (None, "", "x" * 10, "w" * 32, TOKEN[:-1] + "!"):
            for m, p, b in ROUTES[:5]:
                self.assertEqual(self.call(m, p, b, token=tok)[0], 404, (tok, m, p))
        os.environ["AVC_FINDINGS_TOKEN"] = "short"          # a short configured token never matches, even itself
        self.assertEqual(self.call("GET", "/api/findings", token="short")[0], 404)
        os.environ.pop("AVC_FINDINGS_TOKEN")
        self.assertEqual(self.call("GET", "/api/findings", token="")[0], 404)

    def test_unknown_page_tokens_are_404(self):
        for p in ("/f/" + "a" * 22, "/u/" + "a" * 22, "/f/short", "/u/", "/f/%3Cx%3E"):
            self.assertEqual(self.call("GET", p, token=None)[0], 404, p)
        self.assertEqual(self.call("POST", "/u/" + "a" * 22, b"List-Unsubscribe=One-Click", token=None)[0], 404)

    def test_right_token_works(self):
        self.assertEqual(self.jcall("GET", "/api/findings")[0], 200)
        self.assertEqual(self.jcall("GET", "/api/suppressed")[1], {"lead_ids": []})


class Intake(fb.FindingsCase):
    def test_fifty_leads_get_tagged_ids_stable_and_distinct(self):
        leads = [lead(i) for i in range(50)]
        st, first = self.jcall("POST", "/api/leads", {"leads": leads})
        self.assertEqual(st, 200)
        self.assertEqual(len(first), 50)
        for r in first:
            self.assertRegex(r["ref"], TAG.pattern)
            self.assertEqual(r["ref"], "email-" + r["lead_id"])
            self.assertEqual(r["status"], "queued")
        self.assertEqual(len({r["lead_id"] for r in first}), 50)
        self.assertEqual(self.jcall("POST", "/api/leads", {"leads": leads})[1], first)

    def test_id_is_not_derived_from_the_input(self):
        a = self.intake([lead(1)])[0]["lead_id"]
        b = self.intake([lead(1, website="https://other.example.com")])[0]["lead_id"]
        self.assertEqual(a, b)
        self.assertEqual(self.intake([lead(1, business="  zeta  PLUMBING b0 ")])[0]["lead_id"], a)   # normalised key
        other = tempfile.mkdtemp()
        try:
            with mock.patch.object(server, "LOCAL_ORDERS", other):
                findings.reset()
                self.assertNotEqual(findings.intake(server.Store(), [lead(1)], server.clean)[0]["lead_id"], a)
        finally:
            shutil.rmtree(other, ignore_errors=True)
            findings.reset()

    def test_bad_leads_are_rejected_one_by_one(self):
        res = self.intake([lead(0), {"business": "X", "city": "Toronto, ON", "niche": "plumber"},
                           {"business": "A Plumbing", "city": "Austin, TX", "niche": "nope"},
                           lead(1, external_id="x" * 41), lead(2, external_id="a@b.com"), "not a lead",
                           lead(3, business="Mail me@x.com Plumbing")])
        self.assertEqual([r.get("status") for r in res], ["queued"] + ["rejected"] * 6)
        self.assertTrue(all(r["reason"] for r in res[1:]))

    def test_body_limits(self):
        self.assertEqual(self.call("POST", "/api/leads", {"leads": [lead(i) for i in range(51)]})[0], 400)
        self.assertEqual(self.call("POST", "/api/leads", {"leads": []})[0], 400)
        self.assertEqual(self.call("POST", "/api/leads", b"{" + b" " * 17000 + b"}")[0], 400)
        self.assertEqual(self.call("POST", "/api/leads", b"not json")[0], 400)

    def test_category_alias_and_unknown_fields_ignored(self):
        r = self.intake([{"business": "Omega Pipes", "city": "austin tx", "category": "plumber", "phone": "555", "x": 1}])[0]
        self.assertEqual(r["status"], "queued")
