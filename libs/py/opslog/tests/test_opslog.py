import contextlib, io, json, unittest

import opslog


def capture(fn):
    err = io.StringIO()
    with contextlib.redirect_stderr(err):
        fn()
    return [json.loads(x) for x in err.getvalue().splitlines()]


class OpsLog(unittest.TestCase):
    def setUp(self):
        opslog.configure("test-product")

    def test_one_json_line_with_the_fixed_keys(self):
        (rec,) = capture(lambda: opslog.log("vendor_call_failed", "warning", status=403, path="/oauth/token"))
        self.assertEqual(list(rec)[:4], ["ts", "product", "event", "level"])
        self.assertEqual((rec["product"], rec["event"], rec["level"], rec["status"], rec["path"]),
                         ("test-product", "vendor_call_failed", "warning", 403, "/oauth/token"))
        self.assertRegex(rec["ts"], r"^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d\.\d{3}Z$")

    def test_event_is_normalised_and_level_defaults(self):
        (rec,) = capture(lambda: opslog.log("Engine failed!", "nonsense"))
        self.assertEqual((rec["event"], rec["level"]), ("engine_failed", "info"))

    def test_any_bearer_value_is_masked_even_a_short_one(self):
        for raw in ("Bearer abc.def", "bearer x", "Authorization: Bearer eyJhbGciOi.payload.sig"):
            out = opslog.redact({"note": raw})["note"]
            self.assertNotIn("abc.def", out)
            self.assertIn("Bearer [redacted]", out)
            self.assertNotIn("eyJ", out)

    def test_sensitive_field_names_are_masked(self):
        fields = {"api_key": "K1", "access_token": "T1", "client_secret": "S1", "password": "P1", "Authorization": "A1",
                  "user_email": "a@b.com", "status": 200}
        (rec,) = capture(lambda: opslog.log("x", **fields))
        for k in fields:
            if k != "status":
                self.assertEqual(rec[k], "[redacted]", k)
        self.assertEqual(rec["status"], 200)

    def test_sensitive_looking_values_are_scrubbed(self):
        (rec,) = capture(lambda: opslog.log("x", note="sent to dvir@example.com with Bearer abcdef123456.xyz ok",
                                            nested={"a": ["mail me: q@z.org"], "token": "T"}))
        self.assertEqual(rec["note"], "sent to [email] with Bearer [redacted] ok")
        self.assertEqual(rec["nested"], {"a": ["mail me: [email]"], "token": "[redacted]"})

    def test_reserved_names_cannot_overwrite_the_header(self):
        (rec,) = capture(lambda: opslog.log("x", ts="no", product="no", level="no", event="no"))
        self.assertEqual((rec["product"], rec["event"], rec["level"], rec["f_product"], rec["f_level"], rec["f_event"]), ("test-product", "x", "info", "no", "no", "no"))

    def test_alert_logs_and_calls_the_injected_sender_only(self):
        sent = []
        out = []
        recs = capture(lambda: out.append(opslog.alert("charge_unposted", "Scan 4 not charged", sender=lambda t: sent.append(t) or 204, scan_id=4)))
        self.assertEqual((recs[0]["level"], recs[0]["text"], recs[0]["scan_id"]), ("alert", "Scan 4 not charged", 4))
        self.assertEqual((sent, out), (["Scan 4 not charged"], [204]))

    def test_alert_without_a_sender_sends_nothing(self):
        out = []
        recs = capture(lambda: out.append(opslog.alert("new_order", "hello")))
        self.assertEqual((len(recs), out), (1, [None]))

    def test_a_failing_sender_is_logged_by_type(self):
        def boom(text):
            raise ValueError("secret detail")
        out = []
        recs = capture(lambda: out.append(opslog.alert("new_order", "hello", sender=boom)))
        self.assertEqual(out, [False])
        self.assertEqual((recs[1]["event"], recs[1]["error"]), ("alert_send_failed", "ValueError"))
        self.assertNotIn("secret detail", json.dumps(recs))

    def test_named_logger_is_kept_for_stdlib_capture(self):
        with self.assertLogs("ghl.oauth", "WARNING") as cm:
            opslog.log("webhook_failed", "warning", logger="ghl.oauth", kind="INSTALL")
        self.assertEqual(json.loads(cm.output[0].split(":", 2)[2])["event"], "webhook_failed")

    def test_unserialisable_and_long_values_never_raise(self):
        (rec,) = capture(lambda: opslog.log("x", obj=object(), long="a" * 2000))
        self.assertTrue(rec["obj"].startswith("<object"))
        self.assertEqual(len(rec["long"]), 503)


if __name__ == "__main__":
    unittest.main()
