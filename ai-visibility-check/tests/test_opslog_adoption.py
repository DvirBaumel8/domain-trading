"""AVC logs its error and alert paths through libs/py/opslog: one JSON line on stderr, the webhook body unchanged. No network."""
import contextlib, io, json, os, sys, unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import test_delivery as td            # noqa: E402,F401  (path and env)
import server                         # noqa: E402


class OpsLogAdoption(unittest.TestCase):
    def lines(self, fn):
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            fn()
        return [json.loads(x) for x in err.getvalue().splitlines()]

    def test_alert_without_a_target_is_one_alert_line_and_returns_false(self):
        with mock.patch.dict(os.environ, {"ORDER_ALERT_WEBHOOK_URL": ""}):
            out = []
            (rec,) = self.lines(lambda: out.append(server.alert("Order X: ready, mail me at a@b.com")))
        self.assertEqual(out, [False])
        self.assertEqual((rec["product"], rec["event"], rec["level"]), ("ai-visibility-check", "operator_alert", "alert"))
        self.assertEqual(rec["text"], "Order X: ready, mail me at [email]")

    def test_the_webhook_body_is_unchanged(self):
        sent = []

        def fake(req, timeout=15):
            sent.append(json.loads(req.data))
            return 204, b""
        with mock.patch.dict(os.environ, {"ORDER_ALERT_WEBHOOK_URL": "https://hook.example/x"}), mock.patch.object(server, "http_call", fake):
            out = []
            (rec,) = self.lines(lambda: out.append(server.alert("Order X: ready")))
        self.assertEqual((out, sent), ([True], [{"text": "Order X: ready", "content": "Order X: ready"}]))
        self.assertEqual(rec["webhook"], True)

    def test_a_failing_webhook_is_logged_by_type(self):
        def boom(req, timeout=15):
            raise OSError("https://hook.example/secret-path")
        with mock.patch.dict(os.environ, {"ORDER_ALERT_WEBHOOK_URL": "https://hook.example/x"}), mock.patch.object(server, "http_call", boom):
            out = []
            recs = self.lines(lambda: out.append(server.alert("Order X: ready")))
        self.assertEqual(out, [False])
        self.assertEqual([r["event"] for r in recs], ["operator_alert", "alert_send_failed"])
        self.assertNotIn("secret-path", json.dumps(recs))


if __name__ == "__main__":
    unittest.main()
