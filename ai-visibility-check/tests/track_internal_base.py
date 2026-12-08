"""Shared bootstrap for the CR-AVC-TRACK-INTERNAL tests. Not a test module. No network, injected clock, made-up secrets."""
import json, os, sqlite3
import track_base as tb
import server, track

INTERNAL = "i" * 12 + "n" * 12 + "t" * 8            # made-up AVC_INTERNAL_TOKEN (32 chars)
BYPASS = "b" * 12 + "y" * 12 + "p" * 8              # made-up AVC_TEST_BYPASS_TOKEN
ORIGIN_KEY = "k" * 16 + "e" * 16 + "y" * 8          # made-up AVC_TRACK_ORIGIN_KEY (40 chars)
MARK = {"X-AVC-Internal": INTERNAL}
JSON = {"Content-Type": "application/json"}


class InternalCase(tb.TrackCase):
    """Switch on, token and key set, as a host would have them after the owner's yes."""
    switch = "1"

    def setUp(self):
        super().setUp()
        if self.switch is not None:
            os.environ["AVC_TRACK_INTERNAL"] = self.switch
        os.environ["AVC_INTERNAL_TOKEN"] = INTERNAL
        os.environ["AVC_TEST_BYPASS_TOKEN"] = BYPASS
        os.environ["AVC_TRACK_ORIGIN_KEY"] = ORIGIN_KEY
        from aivis import free_caps                 # a private daily ledger: a queued check must not use the shared one
        self.led = free_caps.LEDGER
        free_caps.install(free_caps.CapLedger(clock=lambda: self.now, lane_load=server._lane_load, lane_save=server._lane_save,
                                              daily_caps={"gemini": 1e9, "openai": 1e9}, daily_max=10 ** 6))
        self.addCleanup(free_caps.install, self.led)

    def n(self, kind, source=None, bucket="human"):
        rows = track.merged_internal if bucket == "internal" else track.merged
        return sum(r[kind] for (d, s), r in rows("2000-01-01", "2100-01-01").items() if source in (None, s))

    def tables(self):
        p = os.path.join(self.tmp, "track.sqlite3")
        if not os.path.exists(p):
            return []
        con = sqlite3.connect(p)
        try:
            return sorted(r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table'"))
        finally:
            con.close()

    def sql(self, q, *a):
        con = sqlite3.connect(os.path.join(self.tmp, "track.sqlite3"))
        try:
            return con.execute(q, a).fetchall()
        finally:
            con.close()

    def check_body(self, **kw):
        import test_free_check as tf
        return json.dumps({**tf.OK, "niche": "dentist", "city": "Austin, TX", "business": "Marker Dental Co", **kw}).encode()

    def check(self, headers=None, **kw):
        server.CHECK_LOG.clear()                  # the per-hour limit is not what these tests are about
        st, data, _ = self.raw("POST", "/api/check", self.check_body(**kw), {**JSON, **(headers or {})})
        return st, json.loads(data)
