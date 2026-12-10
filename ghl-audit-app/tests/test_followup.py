"""Follow-up to #259: not-installed errors, bot check, name field, spend-cap accrual. Stubs only."""
import os, time

import texts
from tests.base import Base, CostScanner, FakeCRM, app, botcheck, service, st


class NotInstalled(Base):
    def setUp(self):
        super().setUp()
        app.STATE["crm"] = self.crm = FakeCRM(token=None)
        self.store.put_installer(id="inst1", brand="B", questions=[])     # no webhook

    def assert_clean(self):
        self.assertEqual([c for c in self.crm.calls if c[0] in ("charge", "event", "note", "upsert", "webhook")], [])
        self.assertEqual(self.store.db.execute("SELECT COUNT(*) FROM scans").fetchone()[0], 0)

    def test_form_not_installed(self):
        status, page = self.post_form()
        self.assertEqual(status, 503)
        html = page.body.decode()
        self.assertIn(texts.MSG["not_installed"], html)
        self.assertNotIn("could not save", html); self.assertNotIn("could not finish", html)
        self.assertNotIn("/r/", html); self.assertNotIn("Score", html)
        self.assert_clean()

    def test_action_not_installed(self):
        status, body = self.action()
        self.assertEqual(status, 503)
        self.assertEqual(body["error"]["code"], "not_installed")
        self.assertEqual(body["error"]["message"], texts.MSG["not_installed"])
        self.assert_clean()

    def test_webhook_only_form_still_works(self):
        self.store.put_installer(id="inst1", brand="B", questions=[], webhook_url="https://hooks.example/lead")
        self.assertEqual(self.post_form()[0], 200)
        self.assertEqual(len(self.crm.names("webhook")), 1)

    def test_installed_delivery_failure_keeps_generic_message(self):
        app.STATE["crm"] = self.crm = FakeCRM(fail=("note", "upsert"))
        status, page = self.post_form()
        self.assertEqual(status, 502); self.assertIn(texts.MSG["delivery"], page.body.decode())


class BotCheck(Base):
    def count(self):
        return self.store.db.execute("SELECT COUNT(*) FROM scans").fetchone()[0]

    def test_honeypot_rejected(self):
        status, page = self.post_form(fax="x")
        self.assertEqual(status, 400); self.assertIn(texts.MSG["bot"], page.body.decode())
        self.assertEqual(self.count(), 0); self.assertEqual(self.crm.calls, [])

    def test_too_fast_rejected(self):
        status, _ = self.post_form(ft=botcheck.issue(time.time()))
        self.assertEqual(status, 400); self.assertEqual(self.count(), 0); self.assertEqual(self.crm.calls, [])

    def test_missing_or_forged_token_rejected(self):
        for ft in ("", "1.abc", f"{int(time.time()) - 99}.{'0' * 32}"):
            self.assertEqual(self.post_form(ft=ft)[0], 400)
        self.assertEqual(self.count(), 0)

    def test_form_page_carries_token_and_name_field(self):
        html = app.route("GET", "/f/inst1", {}, {}, b"", None)[1].body.decode()
        self.assertIn('name="ft"', html); self.assertIn('name="name"', html); self.assertIn("(optional)", html)

    def test_bot_rejection_reshows_form_with_values_and_fresh_token(self):
        for ft in (botcheck.issue(time.time(), "inst1"), botcheck.issue(time.time() - 60, "other"),
                   botcheck.issue(time.time() - 90000, "inst1"), ""):
            status, page = self.post_form(ft=ft, name="Ann", website="https://x.example")
            html = page.body.decode()
            self.assertEqual(status, 400)
            self.assertIn(texts.MSG["retry"], html); self.assertIn('name="ft"', html)
            for v in ("Bright Smile Dental", "Raleigh", "dentist", "lead@example.com", "Ann", "https://x.example"):
                self.assertIn(f'value="{v}"', html)
        self.assertEqual(self.count(), 0); self.assertEqual(self.crm.calls, [])

    def test_token_bound_to_installer_and_expires(self):
        now = time.time()
        ok = lambda ft, inst="inst1", at=now: botcheck.token_ok({"ft": ft}, at, inst)  # noqa: E731
        t = botcheck.issue(now - 60, "inst1")
        self.assertTrue(ok(t)); self.assertFalse(ok(t, "inst2"))
        self.assertTrue(ok(t, at=now + 23 * 3600)); self.assertFalse(ok(t, at=now + 25 * 3600))

    def test_honeypot_keeps_plain_refusal(self):
        html = self.post_form(fax="x")[1].body.decode()
        self.assertIn(texts.MSG["bot"], html); self.assertNotIn(texts.MSG["retry"], html); self.assertNotIn('name="ft"', html)

    def test_human_passes_and_rejection_does_not_use_limits(self):
        for _ in range(10):
            self.post_form(fax="x")
        self.assertEqual(self.post_form()[0], 200)


class NameField(Base):
    def test_name_flows_to_contact_and_event(self):
        self.assertEqual(self.post_form(name="Pat Lee")[0], 200)
        self.assertEqual(self.crm.names("webhook")[0][2]["name"], "Pat Lee")
        self.assertEqual(self.crm.names("event")[0][1]["name"], "Pat Lee")

    def test_name_reaches_upsert_body(self):
        sent = []
        real = FakeCRM(); real.upsert_contact = lambda iid, loc, lead: sent.append(lead) or "c1"
        app.STATE["crm"] = real
        self.post_form(name="Pat Lee")
        self.assertEqual(sent[0]["name"], "Pat Lee")

    def test_name_optional(self):
        self.assertEqual(self.post_form()[0], 200)


class SpendCapStoredAnswers(Base):
    def test_cap_reached_on_stored_answers(self):
        os.environ.update({"AUDIT_GLOBAL_SPEND_CAP_USD": "0.10", "AUDIT_COST_PER_SCAN_USD": "0.05"})
        run = lambda i: service.run_scan(self.store, self.crm, "inst1", "form", {"business": "Bright Smile Dental", "email": f"s{i}@x.co"}, ip=f"9.9.9.{i}", scanner=CostScanner(0.05))
        self.assertTrue(run(1)["ok"]); self.assertTrue(run(2)["ok"])
        self.assertEqual(self.store.spend_micro(st.month_of(st.now())), 100000)
        third = run(3)
        self.assertFalse(third["ok"]); self.assertEqual(third["code"], "global_cap")
        self.assertEqual(third["message"], texts.MSG["global_cap"])
        status, page = self.post_form(email="s4@x.co")
        self.assertEqual(status, 429); self.assertIn("paused", page.body.decode())
        self.assertEqual(len(self.crm.names("event")), 2)
