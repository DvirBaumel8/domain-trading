"""CR-avc-paid-quality-r3 R3-4: store write retry, the done marker, a publish-time store error. D1 to D5. No network, no sleeping."""
import base64, io, json, os, sys, unittest, contextlib
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import test_delivery as td            # noqa: E402  (path, env, fake vendor APIs)
import server, delivery               # noqa: E402

fake_apis = td.fake_apis


class FakeRemote:
    """Contents API double: scripted write statuses, then success. Records every call."""
    def __init__(self, write_statuses=(), always=None):
        self.files, self.calls, self.script, self.always = {}, [], list(write_statuses), always

    def __call__(self, req, timeout=15):
        method, url = req.get_method(), req.full_url
        path = url.split("/contents/", 1)[1]
        self.calls.append((method, path))
        if method == "PUT":
            if self.always:
                return self.always, b"{}"
            if self.script:
                return self.script.pop(0), b"{}"
            p = json.loads(req.data)
            if path in self.files and "sha" not in p:
                return 422, b"{}"
            self.files[path] = base64.b64decode(p["content"]).decode()
            return 201, b"{}"
        if path in self.files:
            return 200, json.dumps({"content": base64.b64encode(self.files[path].encode()).decode(), "sha": "s1"}).encode()
        return 404, b"{}"


class StoreRetry(unittest.TestCase):
    def setUp(self):
        self.saved = (server.http_call, server._write_sleep, dict(os.environ))
        os.environ.update({"ORDERS_REPO": "me/x", "ORDERS_GITHUB_TOKEN": "tok-secret"})
        self.naps = []
        server._write_sleep = self.naps.append
        self.addCleanup(self.restore)

    def restore(self):
        server.http_call, server._write_sleep = self.saved[:2]
        os.environ.clear(); os.environ.update(self.saved[2])

    def test_d1_overwrite_409_twice_then_ok_rereads_sha_each_time(self):
        gh = FakeRemote([409, 409]); gh.files["a.json"] = "{}"; server.http_call = gh
        self.assertTrue(server.Store().put("a.json", {"x": 1}, overwrite=True))
        puts = [c for c in gh.calls if c[0] == "PUT"]
        gets = [c for c in gh.calls if c[0] == "GET"]
        self.assertEqual(len(puts), 3)
        self.assertEqual(len(gets), 3)                          # the sha was read again before every attempt
        self.assertEqual(self.naps, [0.3, 0.6])
        self.assertEqual(json.loads(gh.files["a.json"]), {"x": 1})

    def test_d1_create_only_409_returns_false_without_retry(self):
        gh = FakeRemote([409]); server.http_call = gh
        self.assertFalse(server.Store().put("b.json", {}, overwrite=False))
        self.assertEqual(len([c for c in gh.calls if c[0] == "PUT"]), 1)
        self.assertEqual(self.naps, [])

    def test_d1_5xx_and_429_are_retried_on_create_and_put_text(self):
        gh = FakeRemote([503, 429]); server.http_call = gh
        self.assertTrue(server.Store().put("c.json", {}, overwrite=False))
        gh = FakeRemote([500, 409]); server.http_call = gh
        server.Store().put_text("r/report.html", "<p>x</p>")
        self.assertEqual(gh.files["r/report.html"], "<p>x</p>")

    def test_d2_always_failing_raises_with_the_status_after_4_attempts(self):
        for fn in (lambda s: s.put("a.json", {}, overwrite=True), lambda s: s.put_text("a.html", "x")):
            gh = FakeRemote(always=409); server.http_call = gh
            with self.assertRaises(RuntimeError) as cm:
                fn(server.Store())
            self.assertIn("orders store write failed (409)", str(cm.exception))
            self.assertEqual(len([c for c in gh.calls if c[0] == "PUT"]), 4)

    def test_a_hard_error_is_not_retried(self):
        gh = FakeRemote(always=403); server.http_call = gh
        with self.assertRaises(RuntimeError):
            server.Store().put("a.json", {}, overwrite=True)
        self.assertEqual(len([c for c in gh.calls if c[0] == "PUT"]), 1)

    def test_d3_done_marker_failure_does_not_raise_and_record_stays_claimed(self):
        store = server.Store()
        server.http_call = FakeRemote(); eid = "evt-12345678-abc"
        self.assertTrue(server.claim_event(store, eid, "order.refunded", {"id": "x"}))
        real_put = server.Store.put

        def put(self_, path, obj, overwrite=False):
            if isinstance(obj, dict) and obj.get("status") == "done":
                raise RuntimeError("orders store write failed (409)")
            return real_put(self_, path, obj, overwrite)
        err = io.StringIO()
        with mock.patch.object(server.Store, "put", put), contextlib.redirect_stderr(err):
            server.run_event(store, {"id": "x"}, eid, "order.refunded")        # must not raise
        self.assertIn("event done-marker failed", err.getvalue())
        self.assertEqual(store.get(f"events/{eid}.json")[0]["status"], "claimed")
        self.assertFalse(server.claim_event(store, eid, "order.refunded", {"id": "x"}))   # a second delivery is a duplicate

    def test_d5_worker_log_has_status_and_id_prefix_only(self):
        e = RuntimeError("orders store write failed (409)")
        self.assertEqual(server._store_status(e), " (store write 409)")
        self.assertEqual(server._store_status(ValueError("buyer@example.com tok-secret")), "")
        server._EQ.put((None, {"email": "buyer@example.com"}, "evt-abcdefgh-ijkl", "order.paid"))
        err = io.StringIO()
        with mock.patch.object(server, "run_event", side_effect=e), contextlib.redirect_stderr(err):
            import threading
            t = threading.Thread(target=server._event_loop, daemon=True); t.start()
            server._EQ.join()
        line = err.getvalue().strip()
        rec = json.loads(line)                  # one opslog JSON line; the pinned text is its message
        self.assertEqual((rec["event"], rec["level"], rec["message"]), ("event_worker_error", "error", "event worker error: RuntimeError (store write 409) evt-abcd"))
        self.assertNotIn("@", line)


class PublishError(td.DeliveryTests):
    def test_d4_publish_store_error_queues_keeps_answers_and_retry_asks_nothing(self):
        os.environ["AIVIS_AUTORUN"] = "1"
        real = server.Store.put_text
        state = {"fail": True}

        def put_text(self_, path, text):
            if state["fail"] and path.startswith("reports/"):
                raise RuntimeError("orders store write failed (409)")
            return real(self_, path, text)
        with mock.patch.object(server.Store, "put_text", put_text):
            oid, token = self.paid_order()
            o = self.order(oid)
            self.assertEqual(o["status"], "queued")
            self.assertNotIn("refund", json.dumps(o).lower())
            self.assertIsNotNone(server.Store().get_text(f"answers/{oid}.json"))
            self.assertFalse(any("failed" in m["text"] for m in self.sent if "Order" in m["text"]))
            paid_calls = len(fake_apis.CALLS)
            self.assertGreater(paid_calls, 0)
            state["fail"] = False
            delivery.run_job(server.Store(), oid, lambda m: None)
        self.assertEqual(len(fake_apis.CALLS), paid_calls)            # the retry made zero engine calls
        self.assertEqual(self.order(oid)["status"], "ready")


class BlankAlert(td.DeliveryTests):
    def test_b6_the_blank_alert_is_sent_once_and_never_published(self):
        """jobs.build_report adds `blank_alert` (numbers only) when an engine is over 10% empty; run_job sends it once and
        does not publish it. The order is delivered as before."""
        import aivis.jobs as jobs
        real = jobs.build_report
        line = "Order X: empty answers over 10%: claude 14 of 60 (23%)"

        def fake(*a, **k):
            out = real(*a, **k)
            out["blank_alert"] = line
            return out
        os.environ["AIVIS_AUTORUN"] = "1"
        with mock.patch("aivis.jobs.build_report", fake):
            oid, token = self.paid_order()
        self.assertEqual(self.order(oid)["status"], "ready")
        self.assertEqual(sum(1 for m in self.sent if line in m.get("text", "")), 1)
        self.assertFalse(os.path.exists(os.path.join(self.tmp, "reports", oid, "blank_alert")))


if __name__ == "__main__":
    unittest.main()
