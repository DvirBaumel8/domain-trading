"""CR-AVC-TRACK-INTERNAL: our own traffic is kept apart from real visitors. Acceptance 1 to 8, 11, 13. Offline."""
import contextlib, io, json, os, threading, time, unittest
import agency_base as ab
import test_addons as ta
import test_free_check as tf
import track_base as tb
import track_internal_base as ib
import server, track
from track_internal_base import INTERNAL, BYPASS, MARK, JSON

HERE = os.path.dirname(os.path.abspath(__file__))
PIN = json.load(open(os.path.join(HERE, "fixtures", "track_main_pin.json")))
TOKEN_VALUES = (INTERNAL, BYPASS, ib.ORIGIN_KEY, tb.TOKEN)


class Store:
    """A dict standing in for the private store."""
    def __init__(s): s.d = {}
    def list_prefix(s, p): return [k for k in s.d if k.startswith(p)]
    def get(s, p): return (s.d.get(p), None)
    def put(s, p, o, overwrite=False):
        if p in s.d and not overwrite:
            return False
        s.d[p] = o
        return True


def fill_pin():
    """The records behind tests/fixtures/track_main_pin.json (that file was made from the merge base's code)."""
    for k, r in [("view_raw", "email-k3m9x2q7ab")] * 3 + [
            ("view", "email-k3m9x2q7ab"), ("check_start", "email-k3m9x2q7ab"), ("check_done", "email-k3m9x2q7ab"),
            ("view_raw", ""), ("view_raw", ""), ("check_start", ""), ("check_done", ""), ("check_done_email", ""),
            ("checkout_click", "x-test"), ("paid_order", "x-deploy-test"), ("renewal", "x"), ("view", "qa-run"),
            ("view_raw", "Bad Ref!")]:
        track.record(k, r)


class Off(ib.InternalCase):
    """Acceptance 1: the switch off is today, byte for byte."""
    switch = None

    def test_stats_and_snapshot_are_the_merge_base_bytes(self):
        fill_pin()
        self.now += 86400
        track.record("view", "x-agency"); track.record("view_raw", "")
        track.flush()
        for q in ({"from": "2026-12-01", "to": "2026-12-09"}, {"from": "2026-12-01", "to": "2026-12-09", "group": "day"},
                  {"from": "2026-12-01", "to": "2026-12-09", "group": "source"},
                  {"from": "2026-12-01", "to": "2026-12-09", "source": "x-*"}):
            code, obj = track.stats(q)
            self.assertEqual(json.dumps(obj), PIN[json.dumps(q, sort_keys=True)])
        st = Store()
        self.now += 86400
        track.snapshot(st)
        self.assertEqual(st.d, PIN["snapshot"])
        self.assertEqual(self.tables(), ["counts"])

    def test_a_full_sequence_leaves_only_the_counts_table(self):
        for v in (None, "0", "true", "yes"):
            os.environ.pop("AVC_TRACK_INTERNAL", None)
            if v is not None:
                os.environ["AVC_TRACK_INTERNAL"] = v
            self.raw("GET", "/?ref=x-test", headers=MARK)
            self.beacon(ref="x-deploy-test")
            self.raw("GET", "/go/payLinkCheck?ref=x-test", headers=MARK)
            self.check(headers=MARK, ref="x-test")
            self.check(headers={"X-AVC-Test-Token": BYPASS}, ref="x-deploy-test")
            track.flush()
            self.assertEqual(self.tables(), ["counts"], v)
            st, j, _ = self.stats()
            self.assertEqual(list(j), ["ok", "from", "to", "generated_at", "rows", "totals"])
        self.assertGreater(self.n("check_start"), 0)

    def test_tracking_off_writes_nothing(self):
        os.environ["AVC_TRACK"] = "0"; os.environ["AVC_TRACK_INTERNAL"] = "1"
        self.check(headers=MARK)
        track.flush()
        self.assertEqual(self.tables(), [])

    def test_switch_needs_tracking_on(self):
        os.environ["AVC_TRACK"] = "0"; os.environ["AVC_TRACK_INTERNAL"] = "1"
        self.assertFalse(track.internal_on())


class Marker(ib.InternalCase):
    """Acceptance 2."""
    def test_marker_header_goes_to_internal_only(self):
        self.assertEqual(self.check(headers=MARK)[1]["status"], "instant")
        self.assertEqual((self.n("check_start", "direct", "internal"), self.n("check_start")), (1, 0))

    def test_wrong_empty_or_unconfigured_token_is_normal_traffic_with_the_same_answer(self):
        base = self.check()
        self.assertEqual(self.n("check_start"), 1)
        for hdr in ({"X-AVC-Internal": "w" * 32}, {"X-AVC-Internal": ""}, {"X-AVC-Internal": INTERNAL + "x"}):
            self.assertEqual(self.check(headers=hdr), base)
        self.assertEqual((self.n("check_start"), self.n("check_start", None, "internal")), (4, 0))
        for tok in (None, INTERNAL[:23]):
            os.environ.pop("AVC_INTERNAL_TOKEN", None)
            if tok:
                os.environ["AVC_INTERNAL_TOKEN"] = tok
            self.assertEqual(self.check(headers={"X-AVC-Internal": tok or INTERNAL}), base)
        self.assertEqual((self.n("check_start"), self.n("check_start", None, "internal")), (6, 0))

    def test_marker_on_page_beacon_and_go(self):
        self.raw("GET", "/", headers=MARK)
        self.beacon_marked()
        self.raw("GET", "/go/payLinkCheck", headers=MARK)
        self.assertEqual([self.n(k, None, "internal") for k in ("view_raw", "view", "checkout_click")], [1, 1, 1])
        self.assertEqual([self.n(k) for k in ("view_raw", "view", "checkout_click")], [0, 0, 0])

    def beacon_marked(self):
        self.raw("POST", "/api/t", json.dumps({"k": "view", "p": "/"}).encode(), {**JSON, **MARK})


class Bypass(ib.InternalCase):
    """Acceptance 3."""
    BYP = {"X-AVC-Test-Token": BYPASS}

    def test_instant_and_saved(self):
        self.check(headers=self.BYP)
        self.check(headers=self.BYP, city="Boise, ID")
        self.assertEqual(self.n("check_start", None, "internal"), 2)
        self.assertEqual((self.n("check_done", None, "internal"), self.n("check_start")), (1, 0))

    def test_a_wrong_bypass_token_is_normal(self):
        self.check(headers={"X-AVC-Test-Token": "z" * 32})
        self.assertEqual((self.n("check_start"), self.n("check_start", None, "internal")), (1, 0))

    def test_bypass_header_is_not_read_for_this_outside_check(self):
        self.raw("GET", "/", headers=self.BYP)
        self.assertEqual((self.n("view_raw"), self.n("view_raw", None, "internal")), (1, 0))

    def run_queued(self, headers, **kw):
        server.FREE_RUN = True
        tf.order.build_free_provider = lambda: tf.ScriptedProvider([tf.NAMES])
        done, orig = threading.Event(), server.free_job

        def wrapped(job, req):
            with contextlib.redirect_stderr(io.StringIO()):
                orig(job, req)
            done.set()
        server.free_job = wrapped
        try:
            st, j = self.check(headers=headers, city="Boise, ID", **kw)
            self.assertEqual(j["status"], "queued")
            self.assertTrue(done.wait(20))
        finally:
            server.free_job = orig

    def test_queued_completion_is_internal_too(self):
        sv = (server.FREE_RUN, tf.order.build_free_provider)
        try:
            self.run_queued(self.BYP, email="marker.person@example.com")
        finally:
            server.FREE_RUN, tf.order.build_free_provider = sv
        for k in ("check_start", "check_done", "check_done_email"):
            self.assertEqual((self.n(k, None, "internal"), self.n(k)), (1, 0), k)

    def test_queued_human_stays_human(self):
        sv = (server.FREE_RUN, tf.order.build_free_provider)
        try:
            self.run_queued({}, email="")
        finally:
            server.FREE_RUN, tf.order.build_free_provider = sv
        self.assertEqual((self.n("check_done"), self.n("check_done", None, "internal")), (1, 0))

    def test_bypass_behaviour_is_unchanged(self):
        self.check(headers=self.BYP)
        leads = server.Store()
        files = leads.list_prefix("leads/")
        self.assertTrue(any(leads.get(p)[0].get("bypass") is True for p in files))


class Refs(ib.InternalCase):
    """Acceptance 4."""
    INTERNAL_REFS = ("x-test", "x-test2", "x-deploy-test")
    HUMAN_REFS = ("x-agency", "x-pin", "email-k3m9x2q7ab")

    def test_each_route(self):
        for ref in self.INTERNAL_REFS + self.HUMAN_REFS:
            self.raw("GET", f"/?ref={ref}")
            self.beacon(ref=ref)
            self.raw("GET", f"/go/payLinkCheck?ref={ref}")
            self.check(ref=ref)
        for kind in ("view_raw", "view", "checkout_click", "check_start"):
            for ref in self.INTERNAL_REFS:
                self.assertEqual((self.n(kind, ref, "internal"), self.n(kind, ref)), (1, 0), (kind, ref))
            for ref in self.HUMAN_REFS:
                self.assertEqual((self.n(kind, ref, "internal"), self.n(kind, ref)), (0, 1), (kind, ref))

    def test_go_reference_id_form_and_internal_refs_env(self):
        os.environ["AVC_INTERNAL_REFS"] = "qa-run, Bad Ref!, ,x-test"
        self.assertTrue(track.ref_internal("qa-run"))
        self.assertFalse(track.ref_internal("Bad Ref!"))
        self.assertFalse(track.ref_internal("bad-ref"))
        self.assertFalse(track.ref_internal(""))
        self.raw("GET", "/go/payLinkCheck?reference_id=x-test")
        self.assertEqual(self.n("checkout_click", "x-test", "internal"), 1)

    def test_listed_refs_keep_their_source_shape(self):
        os.environ["AVC_INTERNAL_REFS"] = "qa-run"
        track.record("view", "qa-run")                     # not an allowed source shape: 'other', in the internal bucket
        self.assertEqual((self.n("view", "other", "internal"), self.n("view")), (1, 0))

    def test_bare_x_and_ext_are_not_internal(self):
        for r in ("x", "xtest", "ext-chrome", "email-k3m9x2q7ab"):
            self.assertFalse(track.ref_internal(r), r)

    def test_separate_source_caps(self):
        old = track.MAX_SOURCES_PER_DAY
        track.MAX_SOURCES_PER_DAY = 2
        try:
            for r in ("x-test-a", "x-test-b", "x-test-c", "x-test-d"):
                track.record("view", r)
            for r in ("x-h1", "x-h2", "x-h3"):
                track.record("view", r)
        finally:
            track.MAX_SOURCES_PER_DAY = old
        self.assertEqual(sorted({s for (_, s) in track.merged_internal("2000-01-01", "2100-01-01")}), ["other", "x-test-a", "x-test-b"])
        self.assertEqual(sorted({s for (_, s) in track.merged("2000-01-01", "2100-01-01")}), ["other", "x-h1", "x-h2"])

    def test_caps_read_their_own_table_after_a_restart(self):
        old = track.MAX_SOURCES_PER_DAY
        track.MAX_SOURCES_PER_DAY = 1
        try:
            track.record("view", "x-test-a"); track.record("view", "x-h1"); track.flush()
            track.reset()
            track.record("view", "x-test-a"); track.record("view", "x-h1"); track.record("view", "x-h2")
        finally:
            track.MAX_SOURCES_PER_DAY = old
        self.assertEqual(self.n("view", "x-h1"), 2)
        self.assertEqual(self.n("view", "other"), 1)
        self.assertEqual(self.n("view", "x-test-a", "internal"), 2)


class Paid(ab.AgencyBase):
    """Acceptance 5, and the agency-bundle choice."""
    def setUp(self):
        super().setUp()
        self.saved_track = (track.data_dir, track.clock)
        track.data_dir = lambda: self.tmp
        track.clock = lambda: tb.T0
        track.reset()
        os.environ["AVC_TRACK"] = "1"; os.environ["AVC_TRACK_INTERNAL"] = "1"

    def tearDown(self):
        track.data_dir, track.clock = self.saved_track
        track.reset()
        for k in ("AVC_TRACK_INTERNAL", "AVC_TRACK"):
            os.environ.pop(k, None)
        super().tearDown()

    def n(self, kind, bucket="human"):
        rows = track.merged_internal if bucket == "internal" else track.merged
        return sum(r[kind] for r in rows("2000-01-01", "2100-01-01").values())

    def order(self, test):
        oid, _ = server.new_order(dict(ta.ORDER, email="t@x.co"), dict(ta.ORDER, email="t@x.co", consent=True))
        if test:
            st = self.store()
            o = st.get(f"orders/{oid}.json")[0]
            st.put(f"orders/{oid}.json", {**o, "test": True}, overwrite=True)
        return oid

    def base(self, ref, mid=None, **kw):
        return self.pay(ta.PID["base"], ref, mid, amount=14900, **kw)

    def test_test_order_is_internal_and_replay_counts_nothing_more(self):
        oid = self.order(True)
        self.base("pol_ti1", extra={"metadata": {"order_id": oid}})
        self.base("pol_ti1", "evt-again", extra={"metadata": {"order_id": oid}})
        self.assertEqual((self.n("paid_order", "internal"), self.n("paid_order")), (1, 0))

    def test_normal_order_is_human(self):
        oid = self.order(False)
        self.base("pol_ti2", extra={"metadata": {"order_id": oid}})
        self.assertEqual((self.n("paid_order", "internal"), self.n("paid_order")), (0, 1))

    def test_missing_or_unreadable_order_is_not_internal(self):
        self.base("pol_ti3", extra={"metadata": {"order_id": "ORD-000009-abcdef"}})
        self.base("pol_ti4", extra={"metadata": {"order_id": "../x"}})
        self.assertEqual((self.n("paid_order", "internal"), self.n("paid_order")), (0, 2))

    def test_renewal_of_a_test_order_is_internal(self):
        oid = self.order(True)
        self.base("pol_ti5", reason="subscription_cycle", extra={"metadata": {"order_id": oid}})
        self.assertEqual((self.n("renewal", "internal"), self.n("renewal")), (1, 0))

    def test_payload_test_flag_and_internal_ref(self):
        self.base("pol_ti6", extra={"test": True})
        self.base("pol_ti7", extra={"metadata": {"reference_id": "x-test"}})
        self.assertEqual((self.n("paid_order", "internal"), self.n("paid_order")), (2, 0))

    def test_agency_bundle_uses_only_the_ref_and_the_payload_flag(self):
        oid = self.order(True)                                 # a bundle never reads orders/<oid>.json
        self.pay(ab.BUNDLE5, "pol_tb1", extra={"metadata": {"order_id": oid}})
        self.pay(ab.BUNDLE5, "pol_tb2", extra={"metadata": {"reference_id": "x-deploy-test"}})
        self.pay(ab.BUNDLE5, "pol_tb3", extra={"test": True})
        self.assertEqual((self.n("paid_order", "internal"), self.n("paid_order")), (2, 1))

    def test_switch_off_counts_as_before(self):
        os.environ["AVC_TRACK_INTERNAL"] = "0"
        oid = self.order(True)
        self.base("pol_ti8", extra={"metadata": {"order_id": oid, "reference_id": "x-test"}})
        self.assertEqual(self.n("paid_order"), 1)
        track.flush()
        import sqlite3
        con = sqlite3.connect(os.path.join(self.tmp, "track.sqlite3"))
        self.assertEqual([r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table'")], ["counts"])
        con.close()


class Stats(ib.InternalCase):
    """Acceptance 7 and 8."""
    def fill(self):
        track.record("view_raw", "email-k3m9x2q7ab"); track.record("view", "email-k3m9x2q7ab")
        track.record("check_start", "", True); track.record("check_start", "email-k3m9x2q7ab", True)
        track.record("view_raw", "x-test"); track.record("paid_order", "x", True)
        self.now += 86400
        track.record("view", "")
        track.record("check_done", "x-agency")

    def test_shape_and_sums(self):
        self.fill()
        st, j, _ = self.stats("from=2026-12-01&to=2026-12-09")
        self.assertEqual(list(j), ["ok", "from", "to", "generated_at", "rows", "totals", "internal", "all", "origins"])
        self.assertEqual(j["totals"]["free_check_starts"], 0)
        self.assertEqual(j["internal"]["totals"]["free_check_starts"], 2)
        for g in ("both", "day", "source"):
            for extra in ("", "&source=email-*", "&source=x"):
                st, j, _ = self.stats(f"from=2026-12-01&to=2026-12-09&group={g}{extra}")
                self.assertEqual(st, 200)
                for field in j["totals"]:
                    self.assertEqual(j["all"]["totals"][field] if field not in ("first_seen", "last_seen") else 0,
                                     j["totals"][field] + j["internal"]["totals"][field] if field not in ("first_seen", "last_seen") else 0)
                self.assertEqual(len(j["all"]["rows"]) >= len(j["rows"]), True)
                keyf = lambda r: (r.get("day", ""), r.get("source", ""))     # noqa: E731
                allr = {keyf(r): r for r in j["all"]["rows"]}
                for part in (j["rows"], j["internal"]["rows"]):
                    for r in part:
                        self.assertIn(keyf(r), allr)
                for k, r in allr.items():
                    for f in j["totals"]:
                        if f in ("first_seen", "last_seen"):
                            continue
                        want = sum(x[f] for x in j["rows"] + j["internal"]["rows"] if keyf(x) == k)
                        self.assertEqual(r[f], want, (g, extra, k, f))

    def test_filters_apply_to_internal_and_all(self):
        self.fill()
        j = self.stats("from=2026-12-01&to=2026-12-09&source=email-*")[1]
        self.assertEqual([r["source"] for r in j["internal"]["rows"]], ["email-k3m9x2q7ab"])
        self.assertEqual([r["source"] for r in j["all"]["rows"]], ["email-k3m9x2q7ab"])
        j = self.stats("from=2026-12-01&to=2026-12-09&group=day")[1]
        self.assertTrue(all("source" not in r for r in j["internal"]["rows"] + j["all"]["rows"]))

    def test_old_rows_are_reported_as_they_are_and_never_rewritten(self):
        import sqlite3
        p = os.path.join(self.tmp, "track.sqlite3")
        con = sqlite3.connect(p)
        con.execute("CREATE TABLE counts (day TEXT NOT NULL, source TEXT NOT NULL, "
                    + ", ".join(f"{k} INTEGER NOT NULL DEFAULT 0" for k in track.KINDS)
                    + ", first_seen INTEGER NOT NULL, last_seen INTEGER NOT NULL, PRIMARY KEY (day, source))")
        con.execute("INSERT INTO counts VALUES ('2026-12-07','direct',37,1,7,7,0,0,0,0,1796600000,1796600900)")
        con.commit(); con.close()
        before = self.sql("SELECT * FROM counts")
        j = self.stats("from=2026-12-01&to=2026-12-09")[1]
        self.assertEqual((j["internal"]["rows"], j["all"]["rows"]), ([], j["rows"]))
        self.assertEqual(j["totals"]["free_check_starts"], 7)
        track.record("view", "x", True); track.record("view", "x"); track.flush()
        self.assertEqual([r for r in self.sql("SELECT * FROM counts") if r[0] == "2026-12-07"], before)

    def test_origins_disabled_without_a_key(self):
        os.environ.pop("AVC_TRACK_ORIGIN_KEY")
        j = self.stats()[1]
        self.assertEqual(j["origins"], {"enabled": False, "rows": []})

    def test_stats_is_still_404_without_the_token(self):
        self.assertEqual(self.stats(token=None)[0], 404)


class Unlock(ib.InternalCase):
    """Acceptance 6."""
    def setUp(self):
        super().setUp()
        import freemium_base as fb
        import freemium
        import aivis.order as order
        from aivis import free_caps
        self.fb, self.freemium = fb, freemium
        os.environ["AVC_FREEMIUM_UI"] = "1"
        self.sv = (server.FREE_RUN, order.build_free_provider, free_caps.LEDGER)
        server.FREE_RUN = True
        order.build_free_provider = lambda: fb.Provider()
        for d in (server.JOBS, server.JOB_META, server.CHECK_LOG, server.ROSTER_CACHE):
            d.clear()
        free_caps.install(free_caps.CapLedger(clock=lambda: self.now, lane_load=server._lane_load, lane_save=server._lane_save,
                                              daily_caps={"gemini": 1e9, "openai": 1e9}, daily_max=10 ** 6))
        freemium.reset()
        self.addCleanup(self.restore)

    def restore(self):
        from aivis import free_caps
        import aivis.order as order
        server.FREE_RUN, order.build_free_provider, led = self.sv
        free_caps.install(led)
        self.freemium.reset()
        for d in (server.JOBS, server.JOB_META, server.CHECK_LOG):
            d.clear()

    def go_check(self, headers, **kw):
        body = {**self.fb.FORM, **kw}
        st, data, _ = self.raw("POST", "/api/check", json.dumps(body).encode(), {**JSON, **headers})
        j = json.loads(data)
        job = j["id"]
        end = time.time() + 20
        while time.time() < end:
            if self.n("check_done", None, "internal") + self.n("check_done") >= 1:
                break
            time.sleep(0.02)
        return job

    def unlock(self, job, headers=None):
        return self.raw("POST", f"/api/check/{job}/unlock", json.dumps(self.fb.GOOD).encode(), {**JSON, **(headers or {})})

    def test_internal_check_unlocks_as_internal(self):
        for hdr in (MARK, {"X-AVC-Test-Token": BYPASS}):
            track.reset(); self.freemium.reset()
            for d in (server.JOBS, server.JOB_META, server.CHECK_LOG):
                d.clear()
            job = self.go_check(hdr)
            self.assertEqual(self.unlock(job)[0], 200)             # the unlock request itself carries no marker
            self.assertEqual((self.n("check_done_email", None, "internal"), self.n("check_done_email")), (1, 0), hdr)
            self.assertEqual(self.unlock(job)[0], 200)             # once per job
            self.assertEqual(self.n("check_done_email", None, "internal"), 1)

    def test_human_check_unlocks_as_human(self):
        job = self.go_check({})
        self.unlock(job)
        self.assertEqual((self.n("check_done_email"), self.n("check_done_email", None, "internal")), (1, 0))

    def test_marker_on_the_unlock_request_makes_it_internal(self):
        job = self.go_check({})
        self.unlock(job, MARK)
        self.assertEqual((self.n("check_done_email"), self.n("check_done_email", None, "internal")), (0, 1))

    def test_held_entry_keeps_the_mark_beside_the_ref(self):
        job = self.go_check(MARK, ref="x-pin")
        h = self.freemium.HELD[job]
        self.assertEqual((h["ref"], h["internal"]), ("x-pin", True))
        self.assertEqual(h["origin"][0], track.origin_of({"X-Forwarded-For": "127.0.0.1"}, "127.0.0.1")[0])

    def test_the_carried_tuple_stays_two_values(self):
        import inspect
        src = inspect.getsource(server)
        self.assertIn('"_track": (rec["ref"], bool(req["email"]))', src)
        self.freemium.reset()
        out = {"names": {"names": [{"name": "A"}] * 4}, "citations": [], "suggestions": []}
        self.freemium.gate_job("j1", out, {"_track": ("x", True), "business": "b", "city": "c", "niche": "n"}, "1 Dec 2026", 1e12)
        self.assertEqual((self.freemium.HELD["j1"]["internal"], self.freemium.HELD["j1"]["origin"]), (False, None))
        self.assertTrue(self.freemium.HELD["j1"]["counted"])


class Privacy(ib.InternalCase):
    """Acceptance 11 and the privacy page."""
    IP, UA = "198.51.100.77", "MarkerBrowser/9.9 (SecretAgent)"
    EMAIL, BIZ = "marker.person@example.com", "Marker Dental Co"

    def test_no_marker_token_key_email_or_name_in_the_database_or_the_snapshot(self):
        hdr = {"User-Agent": self.UA, "X-Forwarded-For": self.IP, "CF-Connecting-IP": self.IP, "CF-IPCountry": "US"}
        for extra in ({}, MARK):
            h = {**hdr, **extra}
            self.raw("GET", "/?ref=email-k3m9x2q7ab", headers=h)
            self.raw("POST", "/api/t", json.dumps({"k": "view", "p": "/", "ref": "x-pin"}).encode(), {**h, **JSON})
            self.raw("GET", "/go/payLinkCheck?ref=x-test", headers=h)
            self.raw("POST", "/api/check", self.check_body(email=self.EMAIL), {**h, **JSON})
        self.now += 86400
        st = server.Store()
        self.assertTrue(track.snapshot(st))
        track.flush()
        with open(os.path.join(self.tmp, "track.sqlite3"), "rb") as f:
            db = f.read()
        with open(os.path.join(server.LOCAL_ORDERS, "analytics", "2026-12-08.json"), "rb") as f:
            sn = f.read()
        self.assertIn(b"origin_rows", sn)
        for blob, name in ((db, "sqlite"), (sn, "snapshot")):
            for m in (self.IP, "198.51", "MarkerBrowser", "SecretAgent", "marker.person", "example.com", self.BIZ, "Austin",
                      "Mozilla", "127.0.0.1", *TOKEN_VALUES):
                self.assertNotIn(m.encode(), blob, (name, m))

    def page(self):
        return self.raw("GET", "/privacy.html")[1]

    def test_privacy_sentence_only_with_origins_enabled(self):
        on = self.page()
        self.assertIn(server.PRIVACY_ORIGIN_SENTENCE, on)
        base = on.replace(server.PRIVACY_ORIGIN_SENTENCE, b"")
        self.assertIn(server.PRIVACY_ITEM, base)
        for env in (("AVC_TRACK_ORIGIN_KEY", None), ("AVC_TRACK_ORIGIN_KEY", "short"), ("AVC_TRACK_INTERNAL", None),
                    ("AVC_TRACK_INTERNAL", "0")):
            os.environ["AVC_TRACK_ORIGIN_KEY"] = ib.ORIGIN_KEY
            os.environ["AVC_TRACK_INTERNAL"] = "1"
            os.environ.pop(env[0])
            if env[1]:
                os.environ[env[0]] = env[1]
            self.assertEqual(self.page(), base, env)


class SnapshotRestore(ib.InternalCase):
    """Acceptance 13 and the addendum's restore rules."""
    def make(self):
        track.record("view", "x-pin", False, ("aaaaaaaaaaaaaaaa", "US")); track.record("view", "x-test", True, ("bbbbbbbbbbbbbbbb", ""))
        self.now += 86400
        st = Store()
        self.assertTrue(track.snapshot(st))
        return st

    def lose(self):
        track.reset()
        os.remove(os.path.join(self.tmp, "track.sqlite3"))

    def test_snapshot_has_rows_plus_the_two_new_keys(self):
        st = self.make()
        obj = st.d["analytics/2026-12-08.json"]
        self.assertEqual(list(obj), ["day", "rows", "internal_rows", "origin_rows"])
        self.assertEqual([r["source"] for r in obj["internal_rows"]], ["x-test"])
        self.assertEqual(sorted(r["bucket"] for r in obj["origin_rows"]), ["human", "internal"])

    def test_restore_brings_back_all_three_and_twice_changes_nothing(self):
        st = self.make()
        self.lose()
        track.restore(st)
        once = [self.sql(f"SELECT * FROM {t}") for t in ("counts", "internal_counts", "origins")]
        self.assertTrue(all(once))
        track.restore(st); track.restore(st)
        self.assertEqual([self.sql(f"SELECT * FROM {t}") for t in ("counts", "internal_counts", "origins")], once)

    def test_a_day_with_only_internal_rows_is_not_restored_again(self):
        track.record("view", "x-test", True, ("bbbbbbbbbbbbbbbb", ""))
        self.now += 86400
        st = Store()
        track.snapshot(st)
        self.assertEqual(st.d["analytics/2026-12-08.json"]["rows"], [])
        self.lose()
        track.restore(st); track.restore(st)
        self.assertEqual(self.sql("SELECT view FROM internal_counts"), [(1,)])
        self.assertEqual(self.sql("SELECT view FROM origins"), [(1,)])

    def test_old_snapshot_without_the_new_keys_restores_as_today(self):
        st = Store()
        st.d["analytics/2026-12-07.json"] = {**PIN["snapshot"]["analytics/2026-12-09.json"], "day": "2026-12-07"}
        track.restore(st)
        self.assertTrue(self.sql("SELECT * FROM counts"))
        self.assertEqual(self.tables(), ["counts"])        # nothing new to hold: no new table

    def test_switch_off_ignores_new_keys_and_creates_no_table(self):
        st = self.make()
        self.lose()
        os.environ["AVC_TRACK_INTERNAL"] = "0"
        track.restore(st)
        self.assertEqual(self.tables(), ["counts"])
        self.assertTrue(self.sql("SELECT * FROM counts"))
        track.snapshot(st)
        self.assertEqual(self.tables(), ["counts"])


class Ext(unittest.TestCase):
    def test_ext_prefix(self):
        self.assertTrue(track.allowed("ext-chrome"))
        self.assertFalse(track.allowed("ext-"))
        self.assertFalse(track.allowed("ext"))


if __name__ == "__main__":
    unittest.main()
