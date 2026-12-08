"""CR-AVC-TRACK: the free check and paid orders are counted once and only as counts, and nothing personal reaches
the counts file or the daily snapshot. Acceptance 5, 6, 8. No network, no real AI call."""
import contextlib, io, json, os, threading, unittest
import agency_base as ab
import test_addons as ta
import test_free_check as tf
import track_base as tb
import server, track

ORDER_META = lambda ref: {"metadata": {"reference_id": ref}}      # noqa: E731


class Paid(ab.AgencyBase):
    def setUp(self):
        super().setUp()
        self.saved_track = (track.data_dir, track.clock)
        track.data_dir = lambda: self.tmp
        track.clock = lambda: tb.T0
        track.reset()
        os.environ["AVC_TRACK"] = "1"

    def tearDown(self):
        track.data_dir, track.clock = self.saved_track
        track.reset()
        super().tearDown()

    def n(self, kind, source=None):
        return sum(r[kind] for (d, s), r in track.merged("2000-01-01", "2100-01-01").items() if source in (None, s))

    def base(self, ref, mid=None, **kw):
        return self.pay(ta.PID["base"], ref, mid, amount=14900, **kw)

    def test_one_paid_order_with_the_attributed_source(self):
        self.base("pol_t1", extra=ORDER_META("email-k3m9x2q7ab"))
        self.assertEqual((self.n("paid_order", "email-k3m9x2q7ab"), self.n("paid_order"), self.n("renewal")), (1, 1, 0))

    def test_replays_count_nothing_more(self):
        self.base("pol_t2", "evt-a", extra=ORDER_META("x"))
        self.base("pol_t2", "evt-a", extra=ORDER_META("x"))                  # the same webhook id
        self.base("pol_t2", "evt-b", extra=ORDER_META("x"))                  # a second delivery, same Polar order id
        self.assertEqual(self.n("paid_order", "x"), 1)
        self.base("pol_t3", extra=ORDER_META("x"))
        self.assertEqual(self.n("paid_order", "x"), 2)

    def test_no_ref_is_direct_and_a_bad_one_is_other(self):
        self.base("pol_t4"); self.base("pol_t5", extra=ORDER_META("zzz"))
        self.assertEqual((self.n("paid_order", "direct"), self.n("paid_order", "other")), (1, 1))

    def test_subscription_cycle_is_a_renewal_not_a_paid_order(self):
        self.base("pol_t6", reason="subscription_cycle", extra=ORDER_META("ph"))
        self.assertEqual((self.n("renewal", "ph"), self.n("paid_order")), (1, 0))
        self.base("pol_t6", "evt-again", reason="subscription_cycle", extra=ORDER_META("ph"))
        self.assertEqual(self.n("renewal"), 1)

    def test_held_and_unknown_payments_still_count_once(self):
        self.pay(ta.PID["base"], "pol_held", amount=100)                       # wrong amount: held for review
        self.pay("00000000-0000-4000-8000-0000000000ff", "pol_unknown")          # unknown product
        self.assertEqual(self.n("paid_order"), 2)
        self.pay(ta.PID["base"], "pol_held", "evt-2", amount=100)
        self.assertEqual(self.n("paid_order"), 2)

    def test_refunds_are_not_counted(self):
        self.base("pol_t7"); self.refund("pol_t7")
        self.assertEqual(self.n("paid_order"), 1)
        self.assertEqual(sum(self.n(k) for k in ("renewal", "checkout_click")), 0)

    def test_agency_bundle_counts_once_on_the_create_only_write(self):
        self.assertEqual(self.pay(ab.BUNDLE5, "pol_b1", extra=ORDER_META("email-k3m9x2q7ab"))[1]["status"], "bundle")
        self.assertEqual(self.pay(ab.BUNDLE5, "pol_b1", "evt-b1-again", extra=ORDER_META("email-k3m9x2q7ab"))[1]["status"], "duplicate")
        self.assertEqual((self.n("paid_order", "email-k3m9x2q7ab"), self.n("paid_order")), (1, 1))

    def test_flag_off_counts_nothing(self):
        os.environ["AVC_TRACK"] = "0"
        self.base("pol_off"); self.pay(ab.BUNDLE5, "pol_off_b")
        self.assertEqual(self.n("paid_order"), 0)
        self.assertFalse(os.path.exists(os.path.join(self.tmp, "track.sqlite3")))


class FreeCheck(tb.TrackCase):
    def setUp(self):
        super().setUp()
        server.CHECK_LOG.clear(); server.JOBS.clear(); server.JOB_META.clear()
        self.sv = (server.FREE_RUN, tf.order.build_free_provider)
        server.ROSTER_CACHE.clear()

    def tearDown(self):
        server.FREE_RUN, tf.order.build_free_provider = self.sv
        server.CHECK_LOG.clear(); server.JOBS.clear(); server.JOB_META.clear()
        super().tearDown()

    def check(self, **kw):
        body = {**tf.OK, "niche": "dentist", "city": "Austin, TX", "business": "Marker Dental Co", **kw}
        st, data, _ = self.raw("POST", "/api/check", json.dumps(body).encode(), {"Content-Type": "application/json"})
        return st, json.loads(data)

    def kinds(self):
        return {k: self.count(k) for k in ("check_start", "check_done", "check_done_email")}

    def test_instant_with_and_without_an_email(self):
        st, j = self.check(email="marker.person@example.com", ref="email-k3m9x2q7ab")
        self.assertEqual((st, j["status"]), (200, "instant"))
        self.assertEqual(self.kinds(), {"check_start": 1, "check_done": 1, "check_done_email": 1})
        self.assertEqual(self.count("check_done_email", "email-k3m9x2q7ab"), 1)
        self.check(email="", ref="x")
        self.assertEqual(self.kinds(), {"check_start": 2, "check_done": 2, "check_done_email": 1})

    def test_saved_outcome_is_a_start_only(self):
        st, j = self.check(city="Boise, ID", email="a.b@example.com")
        self.assertEqual((st, j["status"]), (200, "saved"))
        self.assertEqual(self.kinds(), {"check_start": 1, "check_done": 0, "check_done_email": 0})

    def test_refused_checks_are_not_starts(self):
        self.assertEqual(self.check(business="")[0], 400)
        self.assertEqual(self.check(email="not-an-email")[0], 400)
        self.assertEqual(self.kinds(), {"check_start": 0, "check_done": 0, "check_done_email": 0})

    def run_queued(self, outcomes, **kw):
        server.FREE_RUN = True
        tf.order.build_free_provider = lambda: tf.ScriptedProvider(outcomes)
        done, orig = threading.Event(), server.free_job

        def wrapped(job, req):
            with contextlib.redirect_stderr(io.StringIO()):
                orig(job, req)
            done.set()
        server.free_job = wrapped
        try:
            st, j = self.check(city="Boise, ID", **kw)
            self.assertEqual((st, j["status"]), (200, "queued"))
            self.assertTrue(done.wait(20))
        finally:
            server.free_job = orig

    def test_queued_job_counts_a_completion_when_it_finishes_done(self):
        self.run_queued([tf.NAMES], email="marker.person@example.com", ref="ghl")
        self.assertEqual(self.kinds(), {"check_start": 1, "check_done": 1, "check_done_email": 1})
        self.assertEqual(self.count("check_done_email", "ghl"), 1)

    def test_queued_job_without_an_email(self):
        self.run_queued([tf.NAMES], email="")
        self.assertEqual(self.kinds(), {"check_start": 1, "check_done": 1, "check_done_email": 0})

    def test_failed_job_is_not_a_completion(self):
        self.run_queued(["!rate_limited"], email="marker.person@example.com")
        self.assertEqual(self.kinds(), {"check_start": 1, "check_done": 0, "check_done_email": 0})

    def test_flag_off_counts_nothing(self):
        os.environ["AVC_TRACK"] = "0"
        self.check(email="a.b@example.com")
        self.assertEqual(self.kinds(), {"check_start": 0, "check_done": 0, "check_done_email": 0})


class NothingPersonal(tb.TrackCase):
    IP, UA = "198.51.100.77", "MarkerBrowser/9.9 (SecretAgent)"
    EMAIL, BIZ, CITY = "marker.person@example.com", "Marker Dental Co", "Austin, TX"

    def test_markers_never_reach_the_counts_file_or_the_snapshot(self):
        hdr = {"User-Agent": self.UA, "X-Forwarded-For": self.IP, "CF-Connecting-IP": self.IP, "Referer": "https://marker-ref.example/p"}
        ref = "email-k3m9x2q7ab"
        self.raw("GET", f"/?ref={ref}", headers=hdr)
        self.raw("POST", "/api/t", json.dumps({"k": "view", "p": "/", "ref": ref}).encode(), {**hdr, "Content-Type": "application/json"})
        self.raw("GET", f"/go/payLinkCheck?ref={ref}", headers=hdr)
        body = {**tf.OK, "niche": "dentist", "city": self.CITY, "business": self.BIZ, "email": self.EMAIL, "ref": ref}
        self.raw("POST", "/api/check", json.dumps(body).encode(), {**hdr, "Content-Type": "application/json"})
        self.now += 86400
        self.assertTrue(track.snapshot(server.Store()))
        track.flush()
        with open(os.path.join(self.tmp, "track.sqlite3"), "rb") as f:
            db = f.read()
        snap = os.path.join(server.LOCAL_ORDERS, "analytics", "2026-12-08.json")
        with open(snap, "rb") as f:
            sn = f.read()
        self.assertIn(ref.encode(), db); self.assertIn(ref.encode(), sn)
        for blob, name in ((db, "sqlite"), (sn, "snapshot")):
            for marker in (self.IP, "MarkerBrowser", "SecretAgent", "marker.person", "example.com", self.BIZ, "Marker Dental",
                           "Austin", "marker-ref", "Mozilla", "127.0.0.1", "Referer"):
                self.assertNotIn(marker.encode(), blob, (name, marker))
        for blob in (db, sn):                           # the beacon's address is never held by tracking either
            self.assertNotIn(b"198.51", blob)
        self.assertEqual(sorted(json.loads(sn)), ["day", "rows"])
        self.assertEqual(set(json.loads(sn)["rows"][0]), {"source", *track.KINDS, "first_seen", "last_seen"})

    def test_table_has_only_counts_and_times(self):
        track.record("view", "x"); track.flush()
        import sqlite3
        con = sqlite3.connect(os.path.join(self.tmp, "track.sqlite3"))
        cols = [r[1] for r in con.execute("PRAGMA table_info(counts)")]
        con.close()
        self.assertEqual(cols, ["day", "source", *track.KINDS, "first_seen", "last_seen"])

    def test_the_rate_limiter_keeps_the_address_in_memory_only(self):
        self.raw("POST", "/api/t", b'{"k":"view","p":"/"}', {"X-Forwarded-For": self.IP})
        self.assertIn(self.IP, track._RATE)
        track.record("view", "x"); track.flush()
        self.assertNotIn(self.IP.encode(), open(os.path.join(self.tmp, "track.sqlite3"), "rb").read())


if __name__ == "__main__":
    unittest.main()
