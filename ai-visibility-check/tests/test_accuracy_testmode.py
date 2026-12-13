"""R1 accuracy audit, part 2: $0 test mode for the R1 order (AIVIS_TEST_MODE=1). Intake, a signed fake order.paid, a run with
ScriptedAccuracyProvider, the report page and the .eml in the outbox; the 20 golden sets replayed through the real runner with
zero engine calls and spent $0. The in-process flow has no socket at all (the no-network guard of the CR is on); the command
line test uses loopback only, like tests/test_testmode.py."""
import email
import glob
import importlib.util
import json
import os
import socket
import sys
import tempfile
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "scripts"))

from test_accuracy_intake import EMAIL, GOLDEN, AccBase, facts_body, http  # noqa: E402
import delivery  # noqa: E402
import server  # noqa: E402
import testmode  # noqa: E402
from aivis.accuracy import job as ajob  # noqa: E402

INBOX = "test-inbox@example.com"
CASES = sorted(os.path.splitext(os.path.basename(p))[0] for p in glob.glob(os.path.join(GOLDEN, "*.json")))


def golden(case):
    with open(os.path.join(GOLDEN, case + ".json"), encoding="utf-8") as f:
        return json.load(f)


class TM(AccBase):
    def setUp(self):
        super().setUp()
        os.environ.update({"AIVIS_TEST_MODE": "1", "AVC_TEST_INBOX": INBOX, "AVC_OUTBOX_DIR": os.path.join(self.tmp, "outbox"),
                           "POLAR_WEBHOOK_SECRET": "whsec_" + "QUJD" * 11})
        for k in ("OPENAI_API_KEY", "ANTHROPIC_API_KEY", "GEMINI_API_KEY", "AIVIS_ACCURACY_CAP_USD", "AIVIS_ALLOW_PAID"):
            os.environ.pop(k, None)             # a test order needs no key, no cap and no paid gate
        testmode._alerted.clear()
        testmode.install(server.alert)
        self.alerts = []
        server.http_call = lambda req, timeout=15: (self.alerts.append(json.loads(req.data)) or (200, b"ok"))
        delivery.LOCAL_ORIGIN = "http://127.0.0.1:1"
        self.engine_calls = []
        p = mock.patch.object(ajob, "build_real_providers", side_effect=AssertionError("a paid provider was built"))
        p.start()
        self.addCleanup(p.stop)

    def flow(self, case):
        secret = os.environ["POLAR_WEBHOOK_SECRET"]

        def post_intake(d):
            code, _, raw = self.post(d)
            self.assertEqual(code, 200, raw)
            return json.loads(raw)

        def post_webhook(body, headers):
            code, obj = server.handle_polar(headers, body, secret=secret)
            return code, obj

        def fetch(path):
            code, _, raw = http("GET", path)
            return raw if code == 200 else None
        return testmode.run_accuracy_flow(self.store(), case, "http://127.0.0.1:1", post_intake, post_webhook, fetch, secret,
                                          os.path.join(self.tmp, "out"), wait=20)


class Flow(TM):
    def test_the_whole_path_with_scripted_answers(self):
        res = self.flow("cln-01")
        self.assertEqual((res["status"], res["delivery_status"]), ("ready", "outbox"))
        self.assertEqual((res["engine_calls"], res["spent_usd"]), (0, 0.0))
        o = self.order(res["order_id"])
        self.assertEqual((o["order_type"], o["test"], o["paid"], o["status"]), ("accuracy", True, True, "ready"))
        report = open(res["report_path"], encoding="utf-8").read()
        self.assertIn("AI Accuracy Audit", report)
        self.assertIn("26 right, 0 differ, 0 not stated, 0 could not be checked, across 26 checks", report)
        self.assertNotIn("<div class='page'>", report)
        eml = glob.glob(os.path.join(self.tmp, "outbox", "*.eml"))
        self.assertEqual(len(eml), 1)
        msg = email.message_from_file(open(eml[0], encoding="utf-8"))
        self.assertEqual(msg["Subject"], "Your AI Accuracy Audit report is ready")
        self.assertEqual(msg["To"], INBOX)
        text = msg.get_payload(decode=True).decode()
        self.assertIn("/r/" + o["token"], text)
        self.assertFalse(msg.is_multipart())                                       # no attachment: no PDF yet
        self.assertEqual(o["email"], INBOX)

    def test_a_partial_golden_set_and_the_refund_task_of_a_test_order(self):
        res = self.flow("hrs-03")
        self.assertEqual(res["status"], "ready")
        self.assertEqual(json.loads(self.store().get_text(f"reports/{res['order_id']}/accuracy.json"))["counts"]["D"], 1)
        self.assertEqual(self.store().list_prefix("refund_tasks"), [])

    def test_the_twenty_golden_sets_replay_with_zero_engine_calls_and_zero_dollars(self):
        self.assertEqual(len(CASES), 20)
        for case in CASES:
            g = golden(case)
            res = self.flow(case)
            self.assertEqual(res["status"], "ready", case)
            self.assertEqual((res["engine_calls"], res["spent_usd"]), (0, 0.0), case)
            oid = res["order_id"]
            acc = json.loads(self.store().get_text(f"reports/{oid}/accuracy.json"))
            log = json.loads(self.store().get_text(f"reports/{oid}/order-log.json"))
            self.assertEqual(acc["counts"], g["expected"]["counts"], case)
            self.assertEqual(log["reasks"], g["expected"]["reasks"], case)
            self.assertEqual((log["new_calls"], log["spent_usd"], log["scripted_calls"]), (0, 0.0, 12 + len(g["expected"]["reasks"])), case)
            table = {}
            for c in acc["cells"]:
                table.setdefault(c["engine"], {})[c["fact"]] = c["status"]
            self.assertEqual(table, g["expected"]["table"], case)
            self.assertTrue(all(c["quote"] for c in acc["cells"] if c["status"] == "DIFFERS"), case)
        self.assertTrue(all(o["spent_usd"] == 0 for o in self.orders()))

    def test_the_golden_sets_through_the_runner_alone(self):
        from aivis.accuracy.scripted import ScriptedAccuracyProvider
        for case in CASES:
            g = golden(case)
            provs = {e: ScriptedAccuracyProvider(e, g["answers"][e], g["citations"].get(e)) for e in ("openai", "claude", "gemini")}
            o = dict(g["facts"], hours=[h if h == "closed" else "-".join(h) for h in g["facts"]["hours"]], order_id=g["order_id"],
                     order_type="accuracy", paid=True)
            out = ajob.build_accuracy_report(o, None, provs)
            self.assertEqual(out["spent_usd"], 0.0, case)
            self.assertEqual(json.loads(out["order-log.json"])["new_calls"], 0, case)
            self.assertEqual(json.loads(out["order-log.json"])["counts"], g["expected"]["counts"], case)

    def test_the_run_uses_the_scripted_provider_only(self):
        res = self.flow("cln-02")
        o = self.order(res["order_id"])
        self.assertEqual(o["test_case"], "accuracy:cln-02")
        self.assertEqual(o["plan_id"], golden("cln-02")["order_id"])
        self.assertEqual(json.loads(self.store().get_text(f"reports/{res['order_id']}/order-log.json"))["gemini_mode"], "memory")


class Rules(TM):
    def test_test_fields_in_an_intake_never_make_a_test_order(self):
        code, _, raw = self.post(facts_body(test=True, test_script={"answers": {}}, plan_id="ORD-GOLD-001", test_case="x", paid=True))
        self.assertEqual(code, 200)
        o = self.order(json.loads(raw)["order_id"])
        for k in ("test", "test_script", "plan_id", "test_case"):
            self.assertNotIn(k, o)
        self.assertFalse(o["paid"])

    def test_marking_needs_test_mode(self):
        oid = self.intake()
        del os.environ["AIVIS_TEST_MODE"]
        with self.assertRaises(RuntimeError):
            testmode.mark_accuracy_order(self.store(), oid, "cln-01")
        os.environ["AIVIS_TEST_MODE"] = "1"
        with self.assertRaises(ValueError):
            testmode.mark_accuracy_order(self.store(), oid, "no-such-set")
        base = server.new_order({"business": "DrainMaster", "city": "Columbus, OH", "niche": "plumber", "email": EMAIL},
                                {"business": "DrainMaster", "city": "Columbus, OH", "niche": "plumber", "email": EMAIL,
                                 "website": "", "consent": True})[0]
        with self.assertRaises(RuntimeError):
            testmode.mark_accuracy_order(self.store(), base, "cln-01")

    def test_a_test_order_with_test_mode_off_is_not_run(self):
        oid = self.intake()
        testmode.mark_accuracy_order(self.store(), oid, "cln-01")
        del os.environ["AIVIS_TEST_MODE"]
        os.environ["AIVIS_ALLOW_PAID"] = "1"
        o = self.order(oid)
        o.update(paid=True, paid_ref="pol_t")
        self.store().put(f"orders/{oid}.json", o, overwrite=True)
        delivery.run_job(self.store(), oid, server.alert)
        self.assertEqual(self.order(oid)["status"], "failed")
        self.assertFalse(self.store().get_text(f"reports/{oid}/report.html"))

    def test_the_test_endpoint_needs_the_token_and_test_mode(self):
        code, _, raw = http("POST", "/api/test/order", b"{}", {"Content-Type": "application/json"})
        self.assertEqual(code, 404)
        del os.environ["AIVIS_TEST_MODE"]
        os.environ["AVC_TEST_TOKEN"] = "t" * 32
        self.assertEqual(http("POST", "/api/test/order", b"{}", {"Authorization": "Bearer " + "t" * 32})[0], 404)

    def test_the_scripted_providers_are_not_paid_and_hold_no_key(self):
        oid = self.intake()
        testmode.mark_accuracy_order(self.store(), oid, "cln-01")
        provs = testmode.accuracy_providers_for(self.order(oid))
        self.assertEqual(sorted(provs), ["claude", "gemini", "openai"])
        self.assertTrue(all(not p.paid for p in provs.values()))
        self.assertEqual(provs["gemini"].mode, "model-memory")


class CommandLine(unittest.TestCase):
    """scripts/testmode_order.py --type accuracy: a local server on loopback, a local store, no external channel."""
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.saved_env = dict(os.environ)
        os.environ.pop("AVC_ACCURACY", None)
        os.environ.update({"AIVIS_TEST_MODE": "1", "AVC_TEST_INBOX": INBOX})
        for k in ("AVC_OUTBOX_DIR", "ORDERS_REPO", "ORDERS_GITHUB_TOKEN", "ORDER_ALERT_WEBHOOK_URL", "AIVIS_ACCURACY_PRODUCT"):
            os.environ.pop(k, None)
        self.saved = (server.LOCAL_ORDERS, delivery.LOCAL_ORIGIN, delivery.MAILER, delivery.SYNC)
        real = socket.socket.connect

        def loopback(sock, address, *a, **k):
            host = address[0] if isinstance(address, tuple) else address
            if host not in ("127.0.0.1", "localhost", "::1"):
                raise AssertionError(f"network use in a test: {host}")
            return real(sock, address, *a, **k)
        p = mock.patch.object(socket.socket, "connect", loopback)
        p.start()
        self.addCleanup(p.stop)
        spec = importlib.util.spec_from_file_location("testmode_order_acc", os.path.join(HERE, "..", "scripts", "testmode_order.py"))
        self.cmd = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.cmd)

    def tearDown(self):
        server.LOCAL_ORDERS, delivery.LOCAL_ORIGIN, delivery.MAILER, delivery.SYNC = self.saved
        os.environ.clear()
        os.environ.update(self.saved_env)

    def run_cmd(self, *args):
        out = os.path.join(self.tmp, "out")
        with mock.patch("sys.stdout"), mock.patch("sys.stderr"):
            code = self.cmd.main(["--out", out, *args])
        path = os.path.join(out, "result.json")
        return code, (json.load(open(path)) if os.path.exists(path) else None), out

    def test_type_accuracy_runs_the_whole_path_and_restores_the_environment(self):
        code, res, out = self.run_cmd("--type", "accuracy")
        self.assertEqual(code, 0, res)
        self.assertEqual((res["status"], res["delivery_status"], res["engine_calls"], res["spent_usd"]), ("ready", "outbox", 0, 0.0))
        self.assertEqual(res["case"], "accuracy:cln-01")
        eml = glob.glob(os.path.join(out, "outbox", "*.eml"))
        self.assertEqual(len(eml), 1)
        self.assertEqual(email.message_from_file(open(eml[0], encoding="utf-8"))["Subject"], "Your AI Accuracy Audit report is ready")
        self.assertIn("AI Accuracy Audit", open(res["report_path"], encoding="utf-8").read())
        self.assertNotIn("AVC_ACCURACY", os.environ)                       # set for the script's process only
        self.assertNotIn("AIVIS_ACCURACY_PRODUCT", os.environ)

    def test_a_chosen_set_and_an_unknown_one(self):
        code, res, _ = self.run_cmd("--type", "accuracy", "--case", "hrs-03")
        self.assertEqual((code, res["case"]), (0, "accuracy:hrs-03"))
        code, res, _ = self.run_cmd("--type", "accuracy", "--case", "nope")
        self.assertEqual(code, 2)

    def test_it_refuses_without_test_mode(self):
        del os.environ["AIVIS_TEST_MODE"]
        self.assertEqual(self.run_cmd("--type", "accuracy")[0], 2)

    def test_the_base_default_is_unchanged(self):
        self.assertEqual(self.cmd.main.__defaults__, (None,))
        with mock.patch("sys.stdout"), mock.patch("sys.stderr"):
            code = self.cmd.main(["--out", os.path.join(self.tmp, "base")])
        self.assertEqual(code, 0)
        self.assertEqual(json.load(open(os.path.join(self.tmp, "base", "result.json")))["case"], "synthetic-dental-often")


if __name__ == "__main__":
    unittest.main()
