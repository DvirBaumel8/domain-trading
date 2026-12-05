import json

from tests.base import Base, TARGET, app

T2 = "https://services.leadconnectorhq.com/workflows-marketplace/triggers/execute/app1/trig2"


class TestTrigger(Base):
    def setUp(self):
        super().setUp()
        self.store.db.execute("DELETE FROM trigger_targets"); self.store.db.commit()    # these tests subscribe for themselves

    def sub(self, event="CREATED", wf="wf1", tid="trig1", url=TARGET, secret="t3cret", loc="inst1"):
        data = {"event": event, "triggerData": {"id": tid, "key": "audit_report_ready", "targetUrl": url, "filters": []},
                "extras": {"locationId": loc, "workflowId": wf, "companyId": "co1"}}
        h = {} if secret is None else {"X-Audit-Trigger-Secret": secret}
        return app.route("POST", "/trigger/subscribe", {}, h, json.dumps(data).encode(), None)

    def test_subscribe_then_scan_fires_once_with_payload(self):
        self.assertEqual(self.sub()[0], 200)
        self.assertEqual(self.post_form()[0], 200)
        ev = self.crm.names("event")
        self.assertEqual(len(ev), 1); self.assertEqual(ev[0][2], TARGET)
        p = ev[0][1]
        self.assertEqual((p["event"], p["score"], p["business"], p["email"], p["website"]), ("report_ready", 100, "Bright Smile Dental", "lead@example.com", ""))
        self.assertTrue(p["report_url"].startswith("https://audit.example/r/")); self.assertTrue(p["scan_id"])

    def test_two_workflows_two_posts_one_scan(self):
        self.sub(); self.sub(wf="wf2", tid="trig2", url=T2)
        self.post_form()
        self.assertEqual(sorted(c[2] for c in self.crm.names("event")), sorted([TARGET, T2]))
        self.assertEqual(self.store.db.execute("SELECT COUNT(*) FROM scans").fetchone()[0], 1)
        self.assertEqual(len(self.crm.names("charge")), 1)

    def test_update_replaces_and_delete_stops(self):
        self.sub(); self.sub(event="UPDATED", url=T2)
        self.assertEqual(self.store.targets("inst1"), [T2])
        self.assertEqual(self.sub(event="DELETED")[0], 200)
        self.post_form()
        self.assertEqual(self.crm.names("event"), [])

    def test_other_installers_targets_not_fired(self):
        self.sub(loc="other")
        self.post_form()
        self.assertEqual(self.crm.names("event"), [])

    def test_non_highlevel_target_rejected(self):
        for url in ("http://services.leadconnectorhq.com/x", "https://evil.example/x", "https://services.leadconnectorhq.com.evil.example/x",
                    "https://u@services.leadconnectorhq.com/x", "https://127.0.0.1/x", "https://services.leadconnectorhq.com:8443/x", ""):
            self.assertEqual(self.sub(url=url)[0], 422, url)
        self.assertEqual(self.store.targets("inst1"), [])

    def test_secret(self):
        self.assertEqual(self.sub(secret="wrong")[0], 401)
        self.assertEqual(self.sub(secret=None)[0], 401)
        self.assertEqual(self.store.targets("inst1"), [])
        import os
        os.environ.pop("AUDIT_TRIGGER_SECRET")
        self.assertEqual(self.sub()[0], 503)

    def test_bad_payload(self):
        h = {"X-Audit-Trigger-Secret": "t3cret"}
        self.assertEqual(app.route("POST", "/trigger/subscribe", {}, h, b"nope", None)[0], 400)
        self.assertEqual(app.route("POST", "/trigger/subscribe", {}, h, b"[]", None)[0], 400)
        self.assertEqual(self.sub(event="WHAT")[0], 422)
        self.assertEqual(self.sub(wf="")[0], 422)

    def test_failed_blocked_capped_scans_fire_nothing(self):
        self.sub()
        self.post_form(business="")                                    # invalid
        self.crm.fail = {"note", "webhook"}; self.post_form(); self.crm.fail = set()    # undelivered
        self.assertEqual(self.crm.names("event"), [])
        os_ = __import__("os"); os_.environ["AUDIT_VISITOR_DAILY"] = "1"
        self.post_form(email="a@example.com"); n = len(self.crm.names("event"))
        self.assertEqual(self.post_form(email="a@example.com")[0], 429)         # rate limited
        self.assertEqual(len(self.crm.names("event")), n)
        os_.environ["AUDIT_DEFAULT_DAY_CAP"] = "1"
        self.assertEqual(self.post_form(email="b@example.com", ip="9.9.9.9")[0], 429)   # capped
        self.assertEqual(len(self.crm.names("event")), n)

    def test_one_target_failing_does_not_block_others_or_the_charge(self):
        self.sub(); self.sub(wf="wf2", tid="trig2", url=T2)
        real = self.crm.fire_report_ready
        sent = []

        def fire(iid, url, payload):
            sent.append(url)
            if url == TARGET:
                raise app.service.CRMError("down")
            real(iid, url, payload)
        self.crm.fire_report_ready = fire
        self.assertEqual(self.post_form()[0], 200)
        self.assertEqual(sorted(sent), sorted([TARGET, T2])); self.assertEqual([c[2] for c in self.crm.names("event")], [T2])
        self.assertEqual(self.store.db.execute("SELECT status, charge_status FROM scans").fetchone()[:], ("done", "posted"))
        self.assertEqual(len(self.crm.names("charge")), 1)
