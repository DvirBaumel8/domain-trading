"""CR-avc-round1-quality-2026-12-04 sections A (held delivery) and G (buyer email flag, PDF button).
Fake vendor APIs, a mocked mailer, no network, no real address, no real mail."""
import os
import unittest
from unittest import mock

import test_delivery as td  # noqa: E402
from aivis import jobs  # noqa: E402

server, delivery = td.server, td.delivery
FAKE_BUYER = td.EMAIL        # buyer.secret@example.com: a clearly fake address


class Round1Delivery(td.ServerCase):
    setUp, tearDown, paid_order, order, get = (td.DeliveryTests.setUp, td.DeliveryTests.tearDown,
                                               td.DeliveryTests.paid_order, td.DeliveryTests.order, td.DeliveryTests.get)

    def ready(self, flag=None):
        os.environ["AIVIS_AUTORUN"] = "1"
        os.environ.pop("AIVIS_BUYER_EMAIL", None)
        if flag is not None:
            os.environ["AIVIS_BUYER_EMAIL"] = flag
        mailer = mock.Mock(return_value=True)
        with mock.patch.object(delivery, "MAILER", mailer):
            oid, token = self.paid_order()
        self.assertEqual(self.order(oid)["status"], "ready")
        return oid, token, mailer

    # ---- G
    def test_flag_unset_sends_zero_emails(self):
        _, _, mailer = self.ready()
        mailer.assert_not_called()

    def test_any_other_value_is_off(self):
        for v in ("0", "true", "yes", "on", " 1", "1 ", ""):
            with self.subTest(v=v):
                self.setUp()
                _, _, mailer = self.ready(v)
                mailer.assert_not_called()
                self.tearDown()

    def test_flag_on_sends_exactly_one_email_with_link_and_pdf(self):
        oid, token, mailer = self.ready("1")
        self.assertEqual(mailer.call_count, 1)
        kw = mailer.call_args.kwargs
        self.assertEqual(kw["to"], FAKE_BUYER)
        self.assertIn(f"/r/{token}", kw["text"])
        (name, data, ctype), = kw["attachments"]
        self.assertTrue(data.startswith(b"%PDF"))
        self.assertEqual(ctype, "application/pdf")
        self.assertTrue(self.order(oid)["buyer_emailed"])
        with mock.patch.object(delivery, "MAILER", mailer):          # a second pass never sends again
            self.assertFalse(delivery.send_buyer_email(server.Store(), oid))
        self.assertEqual(mailer.call_count, 1)

    def test_default_mailer_sends_nothing_even_with_the_flag_on(self):
        os.environ["AIVIS_AUTORUN"] = "1"; os.environ["AIVIS_BUYER_EMAIL"] = "1"
        self.assertEqual(delivery.MAILER(to="x", subject="s", text="t", attachments=[]), False)
        oid, _ = self.paid_order()
        self.assertEqual(self.order(oid)["status"], "ready")
        self.assertFalse(self.order(oid).get("buyer_emailed"))

    def test_pdf_button_works_in_both_flag_states(self):
        for flag in (None, "1"):
            with self.subTest(flag=flag):
                self.setUp()
                _, token, _ = self.ready(flag)
                st, page, _ = self.get("/r/" + token)
                self.assertEqual(st, 200)
                self.assertIn(f"href='/r/{token}.pdf'", page)
                c = td.http.client.HTTPConnection("127.0.0.1", self.port); c.request("GET", f"/r/{token}.pdf")
                r = c.getresponse(); body = r.read()
                self.assertEqual(r.status, 200)
                self.assertTrue(body.startswith(b"%PDF"))
                self.assertEqual(r.getheader("Content-Type"), "application/pdf")
                self.tearDown()

    def test_pdf_url_is_private(self):
        self.assertEqual(self.get("/r/" + "A" * 43 + ".pdf")[0], 404)

    # ---- A: an all-blank or mostly blank paid run is held, not delivered
    def test_blank_run_is_held_alerted_and_not_ready(self):
        os.environ["AIVIS_AUTORUN"] = "1"
        with mock.patch("aivis.jobs.build_report", side_effect=jobs.JobBlank("held for review: 15 of 15 planned answers came back empty (all of them)")):
            oid, token = self.paid_order()
        o = self.order(oid)
        self.assertNotEqual(o["status"], "ready")
        self.assertEqual(o["status"], "failed")
        self.assertTrue(o["held_for_review"])
        self.assertTrue(any("held for review" in m["text"] for m in self.sent))
        self.assertEqual(self.get("/r/" + token)[0], 404)
        st, page, _ = self.get("/status/" + token)
        self.assertNotIn("Open your report", page)
        self.assertIn("Your report is being checked by a person", page)     # round 2: the held copy (was "taking longer")
        self.assertEqual(int(o.get("attempts") or 0), 1)       # never retried by itself
        t = server.Store().get(f"refund_tasks/{oid}.json")[0]
        self.assertEqual((t["state"], t["reason"]), ("open", "held_for_review"))


if __name__ == "__main__":
    unittest.main()
