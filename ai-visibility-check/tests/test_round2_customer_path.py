"""CR-avc-round2-customer-path-2026-12-04, sections A-E. Fake vendor APIs, a local mail sink (a plain function), no
network, no real mail, no Polar call."""
import json
import os
import unittest
from unittest import mock

import test_delivery as td  # noqa: E402
from aivis import jobs  # noqa: E402

server, delivery, products = td.server, td.delivery, td.server.products
AUTORUN_OFF_SENTENCE = "Your report will be ready within 2 business days. We'll publish it on this page."
HELD = jobs.JobBlank("held for review: 15 of 15 planned answers came back empty (all of them)")


class Base(td.ServerCase):
    setUp, tearDown, order, get = (td.DeliveryTests.setUp, td.DeliveryTests.tearDown,
                                   td.DeliveryTests.order, td.DeliveryTests.get)
    n_orders = 0

    def paid_order(self):
        Base.n_orders += 1
        oid, token = server.new_order(dict(td.ORDER), dict(td.ORDER, consent=True))
        body = json.dumps({"type": "order.paid", "data": {"product_id": td.BASE_PID, "billing_reason": "purchase",
                           "net_amount": 14900, "id": f"pol_{Base.n_orders}", "metadata": {"order_id": oid},
                           "customer": {"email": td.EMAIL}}}).encode()
        code, res = server.handle_polar(td.sign(body, "evt-" + oid), body)
        self.assertEqual((code, res["status"]), (200, "paid"))
        return oid, token

    def status_of(self, path):
        c = td.http.client.HTTPConnection("127.0.0.1", self.port); c.request("GET", path)
        r = c.getresponse(); r.read()
        return r.status

    def store(self):
        return server.Store()

    def page(self, token):
        return delivery.status_page(self.store(), token)

    def held_order(self):
        os.environ["AIVIS_AUTORUN"] = "1"
        with mock.patch("aivis.jobs.build_report", side_effect=HELD):
            return self.paid_order()

    def final_failed_order(self):
        os.environ["AIVIS_AUTORUN"] = "1"
        with mock.patch("aivis.jobs.build_report", side_effect=jobs.JobFailed("vendor down", retryable=False)):
            return self.paid_order()

    def ready_order(self):
        os.environ["AIVIS_AUTORUN"] = "1"
        oid, token = self.paid_order()
        self.assertEqual(self.order(oid)["status"], "ready")
        return oid, token

    def queued_order(self):
        return self.paid_order()                  # autorun off

    def task(self, oid):
        return self.store().get(f"refund_tasks/{oid}.json")[0]

    def refund_event(self, oid, ref=None, eid=None):
        ref = ref or self.order(oid)["paid_ref"]
        body = json.dumps({"type": "order.refunded", "data": {"id": ref, "product_id": td.BASE_PID}}).encode()
        return server.handle_polar(td.sign(body, eid or "evt-refund-" + oid), body)


class StatusPages(Base):
    def test_awaiting_payment(self):
        oid, token = server.new_order(dict(td.ORDER), dict(td.ORDER, consent=True))
        page = self.page(token)
        self.assertIn("Waiting for your payment", page)
        self.assertNotIn("Open your report", page)

    def test_queued_autorun_off_says_2_business_days_exact_sentence(self):
        _, token = self.queued_order()
        self.assertIn(f"<p>{AUTORUN_OFF_SENTENCE}</p>", self.page(token))

    def test_queued_autorun_on(self):
        _, token = self.queued_order()
        os.environ["AIVIS_AUTORUN"] = "1"
        self.assertIn("Refresh this page in a few minutes.", self.page(token))

    def test_running(self):
        oid, token = self.queued_order()
        os.environ["AIVIS_AUTORUN"] = "1"
        delivery.set_status(self.store(), oid, "running", lambda m: None, "attempt 1")
        page = self.page(token)
        self.assertIn("Your report is being prepared", page)
        self.assertNotIn("/r/", page)

    def test_ready(self):
        _, token = self.ready_order()
        page = self.page(token)
        self.assertIn("Your report is ready", page)
        self.assertIn(f'href="/r/{token}"', page)
        self.assertNotIn("partial report", page)

    def test_ready_partial_says_partial_and_n_of_m(self):
        oid, token = self.ready_order()
        note = delivery._partial_note({"answers": 30, "expected": 62})
        delivery.set_status(self.store(), oid, "ready", lambda m: None, partial=True, partial_note=note)
        page = self.page(token)
        self.assertIn("This is a partial report.", page)
        self.assertIn("30 of 62 answers", page)

    def test_failed_retrying(self):
        oid, token = self.queued_order()
        delivery.set_status(self.store(), oid, "failed", lambda m: None, "vendor down; retrying")
        page = self.page(token)
        self.assertIn("Your report is taking longer than expected", page)
        self.assertIn("We are trying again. This page updates when it is ready.", page)
        self.assertIn(delivery.SUPPORT_EMAIL, page)
        self.assertNotIn("full refund", page)

    def test_failed_final(self):
        _, token = self.final_failed_order()
        page = self.page(token)
        self.assertIn("We could not build your report automatically", page)
        self.assertIn(delivery.SUPPORT_EMAIL, page)
        self.assertIn("full refund", page)
        self.assertNotIn("trying again", page)

    def test_failed_held_for_review(self):
        _, token = self.held_order()
        page = self.page(token)
        self.assertIn("Your report is being checked by a person", page)
        self.assertIn("came back empty", page)
        self.assertIn("2 business days of your payment and details", page)
        self.assertIn("5 business days of your payment and completed details", page)
        self.assertIn('href="/refunds.html"', page)
        self.assertIn(delivery.SUPPORT_EMAIL, page)

    def test_refunded(self):
        oid, token = self.ready_order()
        self.refund_event(oid)
        page = self.page(token)
        self.assertIn("This order was refunded", page)
        self.assertNotIn("Open your report", page)

    def test_we_are_on_it_appears_on_no_failed_page(self):
        _, held = self.held_order()
        _, final = self.final_failed_order()
        oid, retry = self.queued_order()
        delivery.set_status(self.store(), oid, "failed", lambda m: None, "x; retrying")
        for token in (held, final, retry):
            self.assertNotIn("We are on it", self.page(token))
            self.assertNotIn("We are on it", self.get("/status/" + token)[1])

    def test_held_page_never_claims_an_automatic_retry(self):
        _, token = self.held_order()
        page = self.page(token).lower()
        for word in ("retry", "trying again", "try again", "automatic"):
            self.assertNotIn(word, page)


class RefundTask(Base):
    def test_held_blank_run_opens_one_task_and_one_alert_with_due_date(self):
        events = []
        with mock.patch.object(delivery, "EVENT", lambda **kw: events.append(kw)):
            oid, _ = self.held_order()
        o = self.order(oid)
        t = self.task(oid)
        start = max(delivery._paid_moment(o), delivery.datetime.datetime.fromisoformat(o["created_at"]))
        due = products.add_business_days(start, 5).isoformat()
        self.assertEqual((t["order_id"], t["state"], t["reason"], t["due_by"]), (oid, "open", "held_for_review", due))
        self.assertTrue(t["opened_at"])
        self.assertTrue(o["refund_task_open"]); self.assertEqual(o["refund_due_by"], due)
        self.assertEqual(len([m for m in self.sent if "failed" in m["text"]]), 1)
        self.assertEqual([e for e in events if e["kind"] == "failed"], [dict(kind="failed", oid=oid, status="failed",
                                                                              ptype="base", detail=due)])
        title, body = server.alert_text("failed", oid, "failed", "base", detail=due)
        self.assertIn(f"Refund task: open, due by {due}", body)
        self.assertNotIn("Refund task", server.alert_text("failed", oid, "failed", "base")[1])

    def test_due_date_counts_from_the_later_of_payment_and_intake(self):
        cases = (("2026-12-07T10:00:00", "2026-12-10T10:00:00", "2026-12-17"),     # intake after payment
                 ("2026-12-10T10:00:00", "2026-12-07T10:00:00", "2026-12-17"),     # payment after intake
                 ("2026-12-07T10:00:00", None, "2026-12-14"),                      # created_at missing
                 ("2026-12-07T10:00:00", "not a time", "2026-12-14"))              # created_at unparseable
        for paid, created, want in cases:
            oid, _ = self.queued_order()
            o = self.order(oid)
            o["paid_at"] = paid
            if created is None:
                o.pop("created_at", None)
            else:
                o["created_at"] = created
            self.store().put(f"orders/{oid}.json", o, overwrite=True)
            self.assertEqual(delivery.open_refund_task(self.store(), oid, "failed"), want, (paid, created))
            self.assertEqual(self.task(oid)["due_by"], want)
            self.assertEqual(self.order(oid)["refund_due_by"], want)

    def test_refund_copy_says_payment_and_completed_details(self):
        phrase = "within 5 business days of your payment and completed details"
        for make in (self.held_order, self.final_failed_order):
            _, token = make()
            self.assertIn(phrase, self.page(token))
        oid, token = self.held_order()
        o = self.order(oid); o["refund_task_open"] = False
        self.store().put(f"orders/{oid}.json", o, overwrite=True)
        self.assertNotIn("completed details", self.page(token).split("2 business days")[1])

    def test_second_call_is_a_no_op(self):
        oid, _ = self.held_order()
        before, n = self.task(oid), len(self.sent)
        self.assertEqual(delivery.open_refund_task(self.store(), oid, "failed"), before["due_by"])
        self.assertEqual(self.task(oid), before)
        self.assertEqual(len(self.sent), n)

    def test_final_failure_opens_a_task(self):
        oid, _ = self.final_failed_order()
        self.assertEqual(self.task(oid)["reason"], "failed")
        self.assertTrue(self.order(oid)["refund_task_open"])

    def test_retrying_failure_opens_none(self):
        oid, _ = self.queued_order()
        delivery.set_status(self.store(), oid, "failed", lambda m: None, "x; retrying")
        self.assertIsNone(self.task(oid))
        self.assertFalse(self.order(oid).get("refund_task_open"))

    def test_cost_hold_opens_none(self):
        oid, _ = self.queued_order()
        delivery.hold_order(self.store(), oid, lambda m: None, "projected $20 over the line")
        self.assertIsNone(self.task(oid))
        os.environ["AIVIS_AUTORUN"] = "1"; os.environ["AIVIS_ORDER_CAP_USD"] = "1"
        oid2, _ = self.paid_order()
        self.assertTrue(self.order(oid2)["status_note"].startswith("held"))
        self.assertIsNone(self.task(oid2))

    def test_ready_closes_the_task(self):
        oid, token = self.held_order()
        self.assertEqual(self.task(oid)["state"], "open")
        delivery.set_status(self.store(), oid, "ready", lambda m: None)       # an operator publishes it
        self.assertEqual(self.task(oid)["state"], "closed")
        self.assertFalse(self.order(oid)["refund_task_open"])
        self.assertNotIn("full refund", self.page(token))

    def test_refund_sentence_only_when_the_task_is_open(self):
        oid, token = self.held_order()
        self.assertIn("full refund", self.page(token))
        o = self.order(oid); o["refund_task_open"] = False
        self.store().put(f"orders/{oid}.json", o, overwrite=True)
        page = self.page(token)
        self.assertNotIn("full refund", page)
        self.assertIn(delivery.SUPPORT_EMAIL, page)
        self.assertIn('href="/refunds.html"', page)

    def test_no_polar_call_is_made(self):
        hosts = []
        real = __import__("urllib.request").request.urlopen
        def spy(req, *a, **kw):
            hosts.append(req.full_url if hasattr(req, "full_url") else str(req))
            return real(req, *a, **kw)
        with mock.patch("urllib.request.urlopen", spy), mock.patch.object(server.polar_adapter, "verify",
                                                                           wraps=server.polar_adapter.verify):
            oid, _ = self.held_order()
        self.assertTrue(self.task(oid))
        self.assertFalse([h for h in hosts if "polar" in h.lower()])


class BuyerEmail(Base):
    def sink(self, result=True):
        calls = []
        def mailer(**kw):
            calls.append(kw)
            if isinstance(result, Exception):
                raise result
            return result
        return mailer, calls

    def run_with(self, flag, mailer, address=True):
        os.environ["AIVIS_AUTORUN"] = "1"
        os.environ.pop("AIVIS_BUYER_EMAIL", None)
        if flag:
            os.environ["AIVIS_BUYER_EMAIL"] = flag
        saved = td.ORDER["email"]
        try:
            if not address:
                td.ORDER["email"] = ""
            with mock.patch.object(delivery, "MAILER", mailer):
                oid, token = self.paid_order()
        finally:
            td.ORDER["email"] = saved
        return oid, token

    def alerts(self):
        return [m for m in self.sent if "ready email not sent" in m["text"]]

    def failed_case(self, result, address=True):
        mailer, calls = self.sink(result)
        oid, token = self.run_with("1", mailer, address)
        o = self.order(oid)
        self.assertEqual(o["status"], "ready")
        self.assertFalse(o.get("buyer_emailed"))
        self.assertEqual(len(self.alerts()), 1)
        self.assertTrue(o["buyer_email_alerted"])
        with mock.patch.object(delivery, "MAILER", mailer):             # a repeat call never alerts again
            self.assertFalse(delivery.send_buyer_email(self.store(), oid, lambda m: self.sent.append({"text": m})))
        self.assertEqual(len(self.alerts()), 1)
        return oid, token

    def test_flag_off_sends_nothing_and_alerts_nothing(self):
        mailer, calls = self.sink()
        oid, _ = self.run_with(None, mailer)
        self.assertEqual(calls, [])
        self.assertEqual(self.alerts(), [])
        self.assertFalse(self.order(oid).get("buyer_email_alerted"))

    def test_flag_on_sink_success_sends_one_with_link_and_pdf(self):
        mailer, calls = self.sink()
        oid, token = self.run_with("1", mailer)
        self.assertEqual(len(calls), 1)
        self.assertIn(f"/r/{token}", calls[0]["text"])
        (name, data, ctype), = calls[0]["attachments"]
        self.assertTrue(data.startswith(b"%PDF"))
        self.assertTrue(self.order(oid)["buyer_emailed"])
        self.assertEqual(self.alerts(), [])

    def test_flag_on_second_call_sends_nothing(self):
        mailer, calls = self.sink()
        oid, _ = self.run_with("1", mailer)
        with mock.patch.object(delivery, "MAILER", mailer):
            self.assertFalse(delivery.send_buyer_email(self.store(), oid))
        self.assertEqual(len(calls), 1)

    def test_flag_on_default_mailer_alerts_once(self):
        os.environ["AIVIS_AUTORUN"] = "1"; os.environ["AIVIS_BUYER_EMAIL"] = "1"
        oid, _ = self.paid_order()
        self.assertFalse(self.order(oid).get("buyer_emailed"))
        self.assertEqual(len(self.alerts()), 1)

    def test_flag_on_mailer_returns_false_alerts_once_and_leaves_buyer_emailed_unset(self):
        self.failed_case(False)

    def test_flag_on_mailer_raises_alerts_once(self):
        self.failed_case(RuntimeError("smtp down for buyer.secret@example.com"))

    def test_flag_on_no_buyer_address_alerts_once(self):
        mailer, calls = self.sink()
        self.failed_case(True, address=False)

    def test_alert_text_has_no_address_link_or_secret(self):
        oid, token = self.failed_case(RuntimeError("boom"))
        text = json.dumps(self.alerts()) + json.dumps(server.alert_text("email_failed", oid, "ready", "base"))
        for secret in (td.EMAIL, token, "/r/", "AIVIS_PUBLIC_BASE_URL", td.KEYS["OPENAI_API_KEY"]):
            self.assertNotIn(secret, text)
        self.assertEqual(server.alert_text("email_failed", oid, "ready", "base")[0],
                         f"[AVC] ready email not sent {oid} (base)")

    def test_report_page_still_serves_after_a_failed_send(self):
        oid, token = self.failed_case(False)
        self.assertEqual(self.get("/r/" + token)[0], 200)
        self.assertEqual(self.status_of(f"/r/{token}.pdf"), 200)


class DeliveryFacts(Base):
    def public(self, name):
        with open(os.path.join(td.HERE, "..", "site", name), encoding="utf-8") as fh:
            return fh.read()

    def test_two_business_days_on_status_and_thanks(self):
        _, token = self.queued_order()
        self.assertIn("2 business days", self.page(token))
        self.assertIn("2 business days", self.public("thanks.html"))

    def test_five_business_days_on_refunds(self):
        self.assertIn("5 business days", self.public("refunds.html"))
        _, token = self.held_order()
        self.assertIn("5 business days", self.page(token))

    def test_terms_link_to_refunds_and_state_no_other_day_count(self):
        terms = self.public("terms.html")
        self.assertIn('href="refunds.html"', terms)
        self.assertIn("Refunds follow the refund policy", terms)
        import re
        self.assertFalse(re.findall(r"\b\d+ (?:business )?days", terms.split("Refunds follow")[1].split("</p>")[0]))

    def test_thanks_says_nothing_is_emailed_while_the_flag_is_off(self):
        os.environ.pop("AIVIS_BUYER_EMAIL", None)
        self.assertFalse(delivery.buyer_email_on())
        self.assertIn("Keep the link to that page; if you lose it, email", self.public("thanks.html"))
        self.assertNotIn("we also email you", self.public("thanks.html"))

    def test_default_flag_off_matches_the_thanks_sentence(self):
        saved = os.environ.pop("AIVIS_BUYER_EMAIL", None)
        try:
            says_nothing = "we also email you" not in self.public("thanks.html")
            self.assertEqual(delivery.buyer_email_on(), not says_nothing)
            self.assertFalse(delivery.buyer_email_on())
        finally:
            if saved is not None:
                os.environ["AIVIS_BUYER_EMAIL"] = saved

    def test_awaiting_payment_page_explains_an_email_mismatch(self):
        _, token = server.new_order(dict(td.ORDER), dict(td.ORDER, consent=True))
        page = self.page(token)
        self.assertIn("If you already paid, check that the email on your payment receipt matches the one you gave in "
                      "your details. If it does not, email", page)
        self.assertIn(delivery.SUPPORT_EMAIL, page)
        self.assertIn("with your order number and we will match them by hand.", page)
        self.assertNotIn("payment was received", page.lower())
        self.assertNotIn("Your report is ready", page)


class Refunded(Base):
    def test_base_order_is_marked_refunded_and_link_stops(self):
        oid, token = self.ready_order()
        self.assertEqual(self.get("/r/" + token)[0], 200)
        code, res = self.refund_event(oid)
        self.assertEqual((code, res["status"]), (200, "refunded"))
        o = self.order(oid)
        self.assertEqual(o["status"], "refunded"); self.assertTrue(o["refunded_at"])
        st, body, hdr = self.get("/r/" + token)
        self.assertEqual(st, 200)
        self.assertIn("This order was refunded", body)
        self.assertIn("noindex", body)
        self.assertNotIn("DrainMaster", body)
        self.assertIn("refunded", self.get("/status/" + token)[1])

    def test_pdf_route_stops_too(self):
        oid, token = self.ready_order()
        self.assertEqual(self.status_of(f"/r/{token}.pdf"), 200)
        self.refund_event(oid)
        self.assertEqual(self.status_of(f"/r/{token}.pdf"), 404)
        self.assertIsNone(delivery.report_pdf(self.store(), token))

    def test_one_alert_and_replay_is_a_no_op(self):
        oid, _ = self.held_order()
        n = len(self.sent)
        self.refund_event(oid)
        self.assertEqual(self.task(oid)["state"], "refunded")
        self.assertEqual(len([m for m in self.sent[n:] if "refunded" in m["text"]]), 1)
        n = len(self.sent); before = self.order(oid)
        self.assertEqual(self.refund_event(oid)[1]["status"], "duplicate")                 # same event id
        self.assertEqual(self.refund_event(oid, eid="evt-other")[1]["status"], "ignored")  # new id, already refunded
        self.assertEqual(len(self.sent), n)
        self.assertEqual(self.order(oid), before)

    def test_refunded_order_is_never_run_or_emailed(self):
        oid, token = self.held_order()
        self.refund_event(oid)
        os.environ["AIVIS_BUYER_EMAIL"] = "1"
        mailer = mock.Mock(return_value=True)
        n = len(self.sent)
        with mock.patch.object(delivery, "MAILER", mailer), mock.patch("aivis.jobs.build_report") as build:
            self.assertFalse(delivery.send_buyer_email(self.store(), oid))
            delivery.run_job(self.store(), oid, lambda m: None)
            delivery.set_status(self.store(), oid, "ready", lambda m: None)
            delivery.resume_orders(self.store(), lambda m: None)
        mailer.assert_not_called(); build.assert_not_called()
        self.assertEqual(self.order(oid)["status"], "refunded")
        self.assertEqual(len(self.sent), n)
        self.assertIsNone(self.store().get(f"reports/{oid}/report.html")[0])

    def test_unknown_ref_is_ignored(self):
        oid, _ = self.ready_order()
        n = len(self.sent)
        code, res = self.refund_event(oid, ref="pol_unknown", eid="evt-unknown")
        self.assertEqual(res["status"], "ignored")
        self.assertEqual(self.order(oid)["status"], "ready")
        self.assertEqual(len(self.sent), n)

    def test_agency_bundle_path_is_unchanged(self):
        oid, _ = self.ready_order()
        o = self.order(oid); o["bundle_id"] = "B1"
        self.store().put(f"orders/{oid}.json", o, overwrite=True)
        with mock.patch.object(server.agency, "handle_refund", return_value={"status": "refunded", "bundle_id": "B"}) as h:
            self.refund_event(oid)
        h.assert_called_once()
        self.assertEqual(self.order(oid)["status"], "ready")


class Health(Base):
    def health(self):
        return server.health()

    def test_cap_usd_and_hold_at_default(self):
        for k in ("AIVIS_ORDER_CAP_USD", "AIVIS_HOLD_RATIO"):
            os.environ.pop(k, None)
        h = self.health()
        self.assertEqual((h["cap_usd"], h["hold_at"]), (18.0, 15.3))
        self.assertTrue(h["ok"])

    def test_cap_reads_the_env_override(self):
        os.environ["AIVIS_ORDER_CAP_USD"] = "10"; os.environ.pop("AIVIS_HOLD_RATIO", None)
        h = self.health()
        self.assertEqual((h["cap_usd"], h["hold_at"]), (10.0, 8.5))

    def test_a_non_numeric_env_value_falls_back_to_the_default_and_leaks_nothing(self):
        os.environ["AIVIS_ORDER_CAP_USD"] = "sk-secret-not-a-number"
        h = self.health()
        self.assertEqual((h["cap_usd"], h["hold_at"]), (18.0, 15.3))
        self.assertNotIn("sk-secret", json.dumps(h))
        self.assertEqual(self.get("/health")[0], 200)
        self.assertNotIn("sk-secret", self.get("/health")[1])
        self.assertEqual(json.loads(self.get("/health")[1]), {"ok": True})           # public: liveness only
        self.assertEqual(json.loads(self.get("/health/full")[1])["cap_usd"], 18.0)   # operator view (loopback)

    def test_no_key_or_customer_data_in_health(self):
        self.paid_order()
        text = json.dumps(self.health())
        for secret in list(td.KEYS.values()) + [td.EMAIL, "test-secret", "alert.invalid"]:
            self.assertNotIn(secret, text)
        self.assertEqual(set(self.health()), {"ok", "git_sha", "autorun", "allow_paid", "alerts", "test_mode", "orders_store", "cap_usd", "hold_at", "tracking", "contact_configured", "findings", "findings_lane_open", "freemium_ui", "monthly", "monthly_ready", "monthly_public"})


if __name__ == "__main__":
    unittest.main()
