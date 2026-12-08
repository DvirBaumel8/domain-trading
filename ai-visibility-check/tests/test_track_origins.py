"""CR-AVC-TRACK-INTERNAL: the coarse origin of each counted visitor event. Acceptance 9, 10, 12. Offline."""
import hashlib, hmac, os, unittest
import track_internal_base as ib
import track
from track_internal_base import MARK


def origin(headers, peer="127.0.0.1"):
    return track.origin_of(headers, peer)


class Origins(ib.InternalCase):
    def rows(self):
        return self.sql("SELECT day, bucket, origin, country FROM origins ORDER BY day, bucket, origin")

    def test_formula(self):
        h = {"CF-Connecting-IP": "203.0.113.9"}
        want = hmac.new(ib.ORIGIN_KEY.encode(), b"avc-origin|2026-12-08|203.0.113.9", hashlib.sha256).hexdigest()[:16]
        self.assertEqual(origin(h)[0], want)
        self.assertRegex(want, r"^[0-9a-f]{16}$")

    def test_same_address_same_day_same_origin_next_day_and_other_address_differ(self):
        a, b = {"X-Forwarded-For": "203.0.113.9"}, {"X-Forwarded-For": "203.0.113.10"}
        o1 = origin(a)[0]
        self.assertEqual(o1, origin({"CF-Connecting-IP": "203.0.113.9"})[0])       # the same address, however it arrived
        self.assertNotEqual(o1, origin(b)[0])
        self.now += 86400
        self.assertNotEqual(o1, origin(a)[0])

    def test_socket_address_is_the_fallback(self):
        self.assertEqual(origin({}, "192.0.2.5")[0], origin({"X-Forwarded-For": "192.0.2.5"}, "10.0.0.1")[0])

    def test_events_over_http_get_their_origin_in_the_right_bucket(self):
        h = {"X-Forwarded-For": "203.0.113.9"}
        self.raw("GET", "/", headers=h)
        self.beacon(ip="203.0.113.9")
        self.raw("GET", "/", headers={**h, **MARK})
        self.check(headers=h)
        track.flush()
        o = origin(h)[0]
        rows = self.rows()
        self.assertEqual(rows, [("2026-12-08", "human", o, ""), ("2026-12-08", "internal", o, "")])
        self.assertEqual(self.sql("SELECT view_raw, view, check_start, check_done FROM origins WHERE bucket='human'"), [(1, 1, 1, 1)])

    def test_paid_orders_get_origin_none(self):
        track.record("paid_order", "x"); track.record("renewal", "x", True)
        track.flush()
        self.assertEqual(self.rows(), [("2026-12-08", "human", "none", ""), ("2026-12-08", "internal", "none", "")])

    def test_no_key_or_short_key_means_no_origin_rows_and_enabled_false(self):
        for key in (None, "k" * 31):
            os.environ.pop("AVC_TRACK_ORIGIN_KEY", None)
            if key:
                os.environ["AVC_TRACK_ORIGIN_KEY"] = key
            track.reset()
            self.raw("GET", "/")
            track.flush()
            self.assertNotIn("origins", self.tables())          # no row, and nothing to hold: no table either
            self.assertEqual(self.stats()[1]["origins"], {"enabled": False, "rows": []})

    def test_stats_origins_block(self):
        h = {"X-Forwarded-For": "203.0.113.9"}
        self.raw("GET", "/", headers=h)
        self.raw("GET", "/?ref=x-test", headers=h)
        j = self.stats("source=x-test&group=day")[1]               # the source filter and group do not change it
        self.assertEqual(j["origins"]["enabled"], True)
        o = origin(h)[0]
        self.assertEqual([(r["day"], r["bucket"], r["origin"], r["country"], r["page_views_raw"]) for r in j["origins"]["rows"]],
                         [("2026-12-08", "human", o, "", 1), ("2026-12-08", "internal", o, "", 1)])
        self.assertEqual(set(j["origins"]["rows"][0]) >= {"page_views", "first_seen", "last_seen", "renewals"}, True)

    def test_country(self):
        ip = {"CF-Connecting-IP": "203.0.113.9"}
        self.assertEqual(origin({**ip, "CF-IPCountry": "US"})[1], "US")
        for bad in ("XX", "T1", "usa", "us", "U", ""):
            self.assertEqual(origin({**ip, "CF-IPCountry": bad})[1], "", bad)
        self.assertEqual(origin({"X-Forwarded-For": "203.0.113.9", "CF-IPCountry": "US"})[1], "")
        self.assertEqual(origin({"CF-Connecting-IP": "not-an-ip", "CF-IPCountry": "US"}, "192.0.2.1")[1], "")

    def test_country_is_stored_with_the_origin(self):
        self.raw("GET", "/", headers={"CF-Connecting-IP": "203.0.113.9", "CF-IPCountry": "DE"})
        track.flush()
        self.assertEqual([r[3] for r in self.rows()], ["DE"])

    def test_cap_of_1000_origins_per_day_and_bucket(self):
        for i in range(1001):
            track.record("view", "", False, (f"{i:016x}", ""))
        track.record("view", "", True, ("f" * 16, ""))              # the internal bucket has its own 1,000
        track.record("view", "", False, (f"{3:016x}", ""))          # an origin already seen still counts under itself
        track.flush()
        h = self.sql("SELECT origin, view FROM origins WHERE bucket='human'")
        self.assertEqual(len(h), 1001)
        self.assertEqual(dict(h)["other"], 1)
        self.assertEqual(dict(h)[f"{3:016x}"], 2)
        self.assertEqual(self.sql("SELECT origin FROM origins WHERE bucket='internal'"), [("f" * 16,)])

    def test_cap_survives_a_restart(self):
        for i in range(1000):
            track.record("view", "", False, (f"{i:016x}", ""))
        track.flush(); track.reset()
        track.record("view", "", False, ("e" * 16, ""))
        track.flush()
        self.assertEqual(self.sql("SELECT view FROM origins WHERE origin='other'"), [(1,)])

    def test_1000_counted_requests_cause_no_per_request_disk_write(self):
        before = track.WRITES["flushes"]
        for i in range(1000):
            track.record("view_raw", "x-test" if i % 2 else "", i % 3 == 0, (f"{i % 50:016x}", "US"))
        self.assertEqual(track.WRITES["flushes"], before)
        self.assertEqual(self.tables(), [])
        track.flush()
        self.assertEqual(track.WRITES["flushes"], before + 1)

    def test_one_flush_writes_all_three_tables(self):
        track.record("view", "x", False, ("a" * 16, "US")); track.record("view", "x", True, ("b" * 16, ""))
        track.flush()
        self.assertEqual(self.tables(), ["counts", "internal_counts", "origins"])
        self.assertEqual(track.WRITES["flushes"], 1)

    def test_a_failed_flush_keeps_every_bucket_for_the_next_try(self):
        track.record("view", "x", False, ("a" * 16, "US")); track.record("view", "x", True, ("b" * 16, ""))
        orig = track._add_origins
        track._add_origins = lambda *a: (_ for _ in ()).throw(RuntimeError("disk"))
        try:
            self.assertEqual(track.flush(), 0)
        finally:
            track._add_origins = orig
        self.assertEqual(self.n("view"), 1)
        track.flush()
        self.assertEqual((self.sql("SELECT view FROM counts"), self.sql("SELECT view FROM internal_counts"),
                          self.sql("SELECT COUNT(*) FROM origins")), ([(1,)], [(1,)], [(2,)]))


class ExtRef(ib.InternalCase):
    switch = None

    def test_ext_chrome_has_its_own_source_row_with_the_switch_off(self):
        self.raw("GET", "/?ref=ext-chrome")
        self.raw("GET", "/?ref=ext-")
        self.assertEqual((self.n("view_raw", "ext-chrome"), self.n("view_raw", "other")), (1, 1))


if __name__ == "__main__":
    unittest.main()
