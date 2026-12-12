"""AVC $0 test mode (CR-avc-testmode-2026-12-04): the whole customer path with stored answers. No network (sockets limited
to loopback), no paid engine, no AI call, no real address."""
import email
import glob
import http.client
import importlib.util
import json
import os
import socket
import sys
import tempfile
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "site"))
sys.path.insert(0, os.path.join(HERE, "..", "engine"))
sys.path.insert(0, os.path.join(HERE, "..", "scripts"))
os.environ.setdefault("ORDERS_LOCAL_DIR", tempfile.mkdtemp())
import delivery  # noqa: E402
import server  # noqa: E402
import testmode  # noqa: E402
import golden  # noqa: E402
from server_base import ServerCase  # noqa: E402

spec = importlib.util.spec_from_file_location("testmode_order", os.path.join(HERE, "..", "scripts", "testmode_order.py"))
cmd = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cmd)

INBOX = "test-inbox@example.com"
TOKEN = "t" * 32
ENV_KEYS = ("AIVIS_TEST_MODE", "AVC_TEST_INBOX", "AVC_TEST_TOKEN", "AVC_OUTBOX_DIR", "AIVIS_BUYER_EMAIL", "AIVIS_AUTORUN",
            "AIVIS_ALLOW_PAID", "AIVIS_PUBLIC_BASE_URL", "ORDERS_REPO", "ORDERS_GITHUB_TOKEN", "ORDER_ALERT_WEBHOOK_URL",
            "ALERT_GITHUB_TOKEN", "POLAR_WEBHOOK_SECRET", *testmode.SMTP_VARS)


def _loopback_only(self, address, *a, **k):
    host = address[0] if isinstance(address, tuple) else address
    if host not in ("127.0.0.1", "localhost", "::1"):
        raise AssertionError(f"network use in a test: {host}")
    return _real_connect(self, address, *a, **k)


_real_connect = socket.socket.connect


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.saved_env = dict(os.environ)
        for k in ENV_KEYS:
            os.environ.pop(k, None)
        os.environ.update({"AIVIS_TEST_MODE": "1", "AVC_TEST_INBOX": INBOX})
        self.saved = (server.LOCAL_ORDERS, delivery.LOCAL_ORIGIN, delivery.MAILER, delivery.SYNC)
        testmode._alerted.clear()
        p = mock.patch.object(socket.socket, "connect", _loopback_only)
        p.start()
        self.addCleanup(p.stop)

    def tearDown(self):
        server.LOCAL_ORDERS, delivery.LOCAL_ORIGIN, delivery.MAILER, delivery.SYNC = self.saved
        os.environ.clear()
        os.environ.update(self.saved_env)

    def run_cmd(self, case=None, out=None):
        out = out or os.path.join(self.tmp, "out")
        with mock.patch("sys.stdout"), mock.patch("sys.stderr"):
            code = cmd.main(["--out", out] + (["--case", case] if case else []))
        path = os.path.join(out, "result.json")
        return code, (json.load(open(path)) if os.path.exists(path) else None), out

    def order_numbers(self, out, res):
        """The summary numbers of the report as stored for the order (the same function the golden set uses)."""
        from aivis import stored
        from aivis.niches import get_niche
        case = testmode.get_case(res["case"])
        fx, answers, _ = golden.load_answers(case)
        d = json.load(open(os.path.join(out, "store", "reports", res["order_id"], "result.json")))
        return golden.numbers(case, fx, answers, stored.from_dict(d)), get_niche


class WholePathTests(Base):
    def test_1_whole_path_default_case(self):
        code, res, out = self.run_cmd()
        self.assertEqual(code, 0)
        self.assertEqual((res["status"], res["delivery_status"], res["case"]), ("ready", "outbox", "synthetic-dental-often"))
        self.assertEqual(res["engine_calls"], 0)
        self.assertEqual(json.load(open(os.path.join(out, "result.json"))), res)
        self.assertIn("Pemodan Dental", open(res["report_path"], encoding="utf-8").read())
        self.assertTrue(open(res["pdf_path"], "rb").read().startswith(b"%PDF"))
        files = glob.glob(os.path.join(out, "outbox", "*.eml"))
        self.assertEqual(files, [res["outbox_file"]])
        msg = email.message_from_bytes(open(files[0], "rb").read())
        self.assertEqual(msg["To"], INBOX)
        link = res["report_url"]
        parts = msg.get_payload()
        self.assertIn(link, parts[0].get_payload(decode=True).decode("utf-8"))
        self.assertTrue(link.startswith("http://127.0.0.1:") and "/r/" in link)
        self.assertEqual(parts[1].get_filename(), "ai-visibility-report.pdf")

    def test_2_numbers_equal_golden(self):
        code, res, out = self.run_cmd()
        got, _ = self.order_numbers(out, res)
        want = json.load(open(os.path.join(golden.GOLDEN, "expected.json")))[res["case"]]
        for k in ("score", "target_hits", "answers_total", "answers_blank", "answers_counted", "other_businesses",
                  "questions", "engines", "register", "city", "target"):
            self.assertEqual(got[k], want[k], k)

    def test_7_default_case_costs_nothing(self):
        code, res, out = self.run_cmd()
        self.assertEqual((res["status"], res["delivery_status"], res["engine_calls"], res["spent_usd"]),
                         ("ready", "outbox", 0, 0))
        o = json.load(open(os.path.join(out, "store", "orders", res["order_id"] + ".json")))
        self.assertEqual(float(o["spent_usd"]), 0)
        log = json.load(open(os.path.join(out, "store", "reports", res["order_id"], "order-log.json")))
        self.assertEqual((log["spent_usd"], log["new_calls"], log["reused_answers"]), (0, 0, 15))
        self.assertEqual(o["delivery_recipient_sha256"], testmode._sha(INBOX))
        self.assertNotIn(INBOX, json.dumps({k: v for k, v in o.items() if k != "email"}))

    def test_8_raleigh_dental_is_held_and_sends_nothing(self):
        code, res, out = self.run_cmd("raleigh-dental")
        self.assertNotEqual(code, 0)
        self.assertEqual((res["status"], res["delivery_status"], res["outbox_file"]), ("held", "none", ""))
        self.assertEqual(glob.glob(os.path.join(out, "**", "*.eml"), recursive=True), [])
        self.assertEqual(res["report_path"], "")

    def test_9_normal_order_with_test_mode_on_sends_nothing(self):
        server.LOCAL_ORDERS = self.tmp
        mailer = mock.Mock(return_value=True)
        delivery.MAILER = mailer
        store = server.Store()
        oid, token = server.new_order({}, {"business": "Acme", "city": "Austin, TX", "niche": "dentist",
                                           "email": INBOX, "website": "", "consent": True})
        o, _ = store.get(f"orders/{oid}.json")
        o.update(paid=True, status="ready")
        store.put(f"orders/{oid}.json", o, overwrite=True)
        self.assertFalse(delivery.send_buyer_email(store, oid))     # AIVIS_BUYER_EMAIL unset, not a test order
        mailer.assert_not_called()
        self.assertEqual(glob.glob(os.path.join(self.tmp, "**", "*.eml"), recursive=True), [])
        # a normal paid order via the webhook still stops at today's gate (AIVIS_AUTORUN off)
        oid2, _ = server.new_order({}, {"business": "Acme", "city": "Austin, TX", "niche": "dentist", "email": "a@b.example",
                                        "website": "", "consent": True})
        self.pay(store, oid2, "a@b.example")
        o2, _ = store.get(f"orders/{oid2}.json")
        self.assertEqual(o2["status"], "queued")
        self.assertEqual(o2["attempts"] if "attempts" in o2 else 0, 0)             # no run was started
        mailer.assert_not_called()

    def pay(self, store, oid, mail, secret="whsec_dGVzdC1zZWNyZXQtMDEyMzQ1Njc4OWFiY2RlZg==", mid="evt-x1", ref="pol_x1"):
        body = json.dumps({"type": "order.paid", "data": {
            "id": ref, "product_id": testmode.base_product_id(), "billing_reason": "purchase", "net_amount": 14900,
            "metadata": {"order_id": oid}, "customer": {"email": mail}}}).encode()
        os.environ["POLAR_WEBHOOK_SECRET"] = secret
        delivery.SYNC = True
        return server.handle_polar(testmode.sign(secret, body, mid), body), body

    def test_10_paid_providers_are_never_constructed(self):
        from aivis import order
        boom = mock.Mock(side_effect=AssertionError("a paid provider was constructed"))
        with mock.patch.dict(order.REGISTRY, {k: boom for k in list(order.REGISTRY)}), \
                mock.patch.object(order, "build_providers", boom):
            code, res, out = self.run_cmd()
            self.assertEqual((code, res["status"]), (0, "ready"))
            # a normal order with test mode on follows today's gate and builds none either
            server.LOCAL_ORDERS = self.tmp
            store = server.Store()
            oid, _ = server.new_order({}, {"business": "Acme", "city": "Austin, TX", "niche": "dentist",
                                           "email": "a@b.example", "website": "", "consent": True})
            self.pay(store, oid, "a@b.example")
            self.assertEqual(store.get(f"orders/{oid}.json")[0]["status"], "queued")
        boom.assert_not_called()


class MergeInteractionTests(Base):
    def test_held_test_order_opens_no_refund_task(self):
        code, res, out = self.run_cmd("raleigh-dental")
        self.assertNotEqual(code, 0)
        self.assertEqual((res["status"], res["delivery_status"]), ("held", "none"))
        self.assertEqual(glob.glob(os.path.join(out, "**", "refund_tasks*"), recursive=True), [])
        o = json.load(open(glob.glob(os.path.join(out, "store", "orders", "*.json"))[0]))
        self.assertFalse(o.get("refund_task_open"))

    def test_refused_alerts_once_and_flag_off_keeps_old_alert(self):
        server.LOCAL_ORDERS = self.tmp
        store = server.Store()
        alerts = []
        testmode.ALERT = alerts.append
        delivery.MAILER = testmode.mailer
        delivery.MAIL_STATUS = testmode.last_status
        oid, _ = server.new_order({}, {"business": "Acme", "city": "Austin, TX", "niche": "dentist",
                                       "email": "other@b.example", "website": "", "consent": True})
        o, _ = store.get(f"orders/{oid}.json")
        o.update(paid=True, status="ready", test=True)
        store.put(f"orders/{oid}.json", o, overwrite=True)
        with mock.patch.object(delivery, "_pdf_of", return_value=None):
            self.assertFalse(delivery.send_buyer_email(store, oid, alerts.append))
        self.assertEqual(len(alerts), 1)
        self.assertEqual(store.get(f"orders/{oid}.json")[0]["delivery_status"], "refused")
        # test mode off, flag on: the mailer says disabled/False -> the one alert of the buyer-email path
        del alerts[:]
        os.environ["AIVIS_TEST_MODE"] = "0"
        os.environ["AIVIS_BUYER_EMAIL"] = "1"
        o, _ = store.get(f"orders/{oid}.json")
        o.update(test=False, buyer_email_alerted=False)
        store.put(f"orders/{oid}.json", o, overwrite=True)
        with mock.patch.object(delivery, "_pdf_of", return_value=None):
            self.assertFalse(delivery.send_buyer_email(store, oid, alerts.append))
        self.assertEqual(len(alerts), 1)


class WebhookTests(Base):
    def test_3_bad_signature_and_replay(self):
        server.LOCAL_ORDERS = self.tmp
        os.environ["AVC_OUTBOX_DIR"] = os.path.join(self.tmp, "outbox")
        store = server.Store()
        oid, token = server.new_order({}, {"business": "Acme", "city": "Austin, TX", "niche": "dentist", "email": INBOX,
                                           "website": "", "consent": True})
        testmode.mark_order(store, oid, "synthetic-dental-often")
        good, other = testmode.new_secret(), testmode.new_secret()
        os.environ["POLAR_WEBHOOK_SECRET"] = good
        body = json.dumps({"type": "order.paid", "data": {
            "id": "pol_t1", "product_id": testmode.base_product_id(), "billing_reason": "purchase", "net_amount": 14900,
            "metadata": {"order_id": oid}, "customer": {"email": INBOX}}}).encode()
        code, _ = server.handle_polar(testmode.sign(other, body, "evt-bad"), body)
        self.assertEqual(code, 401)
        self.assertFalse(store.get(f"orders/{oid}.json")[0].get("paid"))
        self.assertIsNone(store.get(f"orders/{oid}.json")[0].get("status"))
        delivery.SYNC = True
        hdr = testmode.sign(good, body, "evt-good")
        self.assertEqual(server.handle_polar(hdr, body)[0], 200)
        o = store.get(f"orders/{oid}.json")[0]
        self.assertEqual((o["status"], o["attempts"], o["delivery_status"]), ("ready", 1, "outbox"))
        code, res = server.handle_polar(testmode.sign(good, body, "evt-good"), body)         # the same webhook id again
        self.assertEqual((code, res["status"]), (200, "duplicate"))
        o2 = store.get(f"orders/{oid}.json")[0]
        self.assertEqual(o2["attempts"], 1)
        self.assertEqual(len(glob.glob(os.path.join(self.tmp, "outbox", "*.eml"))), 1)


class MailerTests(Base):
    def send(self, to):
        delivery.MAIL_STATUS()
        return testmode.mailer(to=to, subject="s", text="t", attachments=[]), delivery.MAIL_STATUS()

    def test_4_refusals(self):
        os.environ["AVC_OUTBOX_DIR"] = os.path.join(self.tmp, "outbox")
        alerts = []
        testmode.install(alerts.append)
        self.addCleanup(testmode.install, lambda t: None)
        ok, st = testmode.mailer(to="someone-else@example.com", subject="s", text="t"), testmode.last_status()
        self.assertFalse(ok)
        self.assertEqual(st["delivery_status"], "refused")
        testmode.mailer(to="someone-else@example.com", subject="s", text="t")
        self.assertEqual(len(alerts), 1)                                    # alert once
        self.assertNotIn("someone-else", " ".join(alerts))
        self.assertFalse(os.path.exists(os.path.join(self.tmp, "outbox")))
        ok = testmode.mailer(to="  " + INBOX.upper() + " ", subject="s", text="t")   # trimmed, case-insensitive
        self.assertTrue(ok)
        self.assertEqual(testmode.last_status()["delivery_status"], "outbox")
        os.environ["AIVIS_TEST_MODE"] = "0"
        self.assertFalse(testmode.mailer(to=INBOX, subject="s", text="t"))
        self.assertEqual(testmode.last_status()["delivery_status"], "disabled")
        self.assertEqual(len(glob.glob(os.path.join(self.tmp, "outbox", "*.eml"))), 1)

    def test_4_smtp_vars_send(self):
        os.environ.update({"AVC_SMTP_HOST": "127.0.0.1", "AVC_SMTP_PORT": "2525", "AVC_SMTP_USER": "u",
                           "AVC_SMTP_PASSWORD": "p", "AVC_MAIL_FROM": "from@example.com",
                           "AVC_OUTBOX_DIR": os.path.join(self.tmp, "outbox")})
        with mock.patch("smtplib.SMTP") as smtp:
            self.assertTrue(testmode.mailer(to=INBOX, subject="s", text="t"))
        self.assertEqual(testmode.last_status()["delivery_status"], "sent")
        smtp.return_value.__enter__.return_value.send_message.assert_called_once()
        self.assertFalse(os.path.exists(os.path.join(self.tmp, "outbox")))

    def test_4_command_refuses_without_env(self):
        for drop in ("AIVIS_TEST_MODE", "AVC_TEST_INBOX"):
            saved = os.environ.pop(drop)
            code, res, _ = self.run_cmd()
            os.environ[drop] = saved
            self.assertNotEqual(code, 0)
            self.assertIsNone(res)
        os.environ["AIVIS_TEST_MODE"] = "true"          # exactly "1"
        self.assertNotEqual(self.run_cmd()[0], 0)


class EndpointTests(ServerCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.saved_env = dict(os.environ)
        self.saved = (server.LOCAL_ORDERS, delivery.LOCAL_ORIGIN)
        for k in ENV_KEYS:
            os.environ.pop(k, None)
        server.LOCAL_ORDERS = self.tmp
        os.environ.update({"AVC_TEST_INBOX": INBOX, "AVC_OUTBOX_DIR": os.path.join(self.tmp, "outbox")})
        p = mock.patch.object(socket.socket, "connect", _loopback_only)
        p.start()
        self.addCleanup(p.stop)

    def tearDown(self):
        server.LOCAL_ORDERS, delivery.LOCAL_ORIGIN = self.saved
        os.environ.clear()
        os.environ.update(self.saved_env)

    def post(self, token=TOKEN, body=b"{}"):
        c = http.client.HTTPConnection("127.0.0.1", self.port, timeout=60)
        h = {"Content-Type": "application/json", "Content-Length": str(len(body))}
        if token is not None:
            h["Authorization"] = "Bearer " + token
        c.request("POST", "/api/test/order", body=body, headers=h)
        r = c.getresponse()
        return r.status, json.loads(r.read() or b"{}")

    def health(self):
        c = http.client.HTTPConnection("127.0.0.1", self.port)
        c.request("GET", "/health/full")
        return json.loads(c.getresponse().read())

    def test_11_intake_strips_test_fields(self):
        """The real /api/intake with test mode on drops test/test_plan/test_case; the paid order stops at today's gate."""
        os.environ["AIVIS_TEST_MODE"] = "1"
        mailer = mock.Mock(return_value=True)
        saved = delivery.MAILER, delivery.SYNC
        delivery.MAILER, delivery.SYNC = mailer, True
        self.addCleanup(lambda: setattr(delivery, "MAILER", saved[0]) or setattr(delivery, "SYNC", saved[1]))
        body = json.dumps({"business": "Acme Dental", "city": "Austin, TX", "niche": "dentist", "email": "a@b.example",
                           "consent": True, "test": True, "test_plan": {"prompts": ["x"], "engines": ["chatgpt"]},
                           "test_case": "synthetic-dental-often"}).encode()
        c = http.client.HTTPConnection("127.0.0.1", self.port, timeout=60)
        c.request("POST", "/api/intake", body=body, headers={"Content-Type": "application/json"})
        r = c.getresponse()
        self.assertEqual(r.status, 200)
        oid = json.loads(r.read())["order_id"]
        store = server.Store()
        o, _ = store.get(f"orders/{oid}.json")
        for k in ("test", "test_plan", "test_case"):
            self.assertNotIn(k, o)
        self.assertFalse(testmode.is_test(o))
        secret = "whsec_dGVzdC1zZWNyZXQtMDEyMzQ1Njc4OWFiY2RlZg=="
        pbody = json.dumps({"type": "order.paid", "data": {
            "id": "pol_x2", "product_id": testmode.base_product_id(), "billing_reason": "purchase", "net_amount": 14900,
            "metadata": {"order_id": oid}, "customer": {"email": "a@b.example"}}}).encode()
        os.environ["POLAR_WEBHOOK_SECRET"] = secret
        server.handle_polar(testmode.sign(secret, pbody, "evt-x2"), pbody)
        o, _ = store.get(f"orders/{oid}.json")
        self.assertEqual(o["status"], "queued")
        self.assertEqual(o.get("attempts", 0), 0)                       # AUTORUN off: no run
        for k in ("test", "test_plan", "test_case", "delivery_status"):
            self.assertNotIn(k, o)
        mailer.assert_not_called()

    def test_5_endpoint(self):
        os.environ["AVC_TEST_TOKEN"] = TOKEN
        self.assertFalse(self.health()["test_mode"])
        self.assertEqual(self.post()[0], 404)                         # test mode off
        os.environ["AIVIS_TEST_MODE"] = "1"
        self.assertTrue(self.health()["test_mode"])
        os.environ.pop("AVC_TEST_TOKEN")
        self.assertEqual(self.post()[0], 404)                         # token unset
        os.environ["AVC_TEST_TOKEN"] = "short"
        self.assertEqual(self.post("short")[0], 404)                  # too short
        os.environ["AVC_TEST_TOKEN"] = TOKEN
        self.assertEqual(self.post("x" * 32)[0], 404)                 # wrong
        self.assertEqual(self.post(None)[0], 404)
        code, res = self.post()
        self.assertEqual(code, 200)
        self.assertEqual((res["status"], res["delivery_status"], res["engine_calls"], res["spent_usd"]),
                         ("ready", "outbox", 0, 0))
        self.assertEqual(set(res), {"order_id", "status", "report_url", "report_path", "pdf_path", "delivery_status",
                                    "outbox_file", "polar_event_id", "case", "engine_calls", "spent_usd"})
        self.assertEqual(self.post(body=b'{"case": "nope"}')[0], 400)


if __name__ == "__main__":
    unittest.main()
