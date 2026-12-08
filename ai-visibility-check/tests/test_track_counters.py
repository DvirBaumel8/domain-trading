"""CR-AVC-TRACK: sources, counters, the timer flush, the daily snapshot. Acceptance 1 (nothing written off), 9, 10."""
import os, sqlite3, unittest
import track_base as tb
import server, track


class Sources(tb.TrackCase):
    def src(self, ref):
        with track._LOCK:
            return track.source_for(tb.DAY, ref)

    def test_allowed_shapes(self):
        for ref in ("email-k3m9x2q7ab", "x", "x-pin", "x-0001", "apify-actor1", "ghl", "ghl-app", "ph", "reddit", "reddit-smb",
                    "dir-taaft", "yt-short", "video", "site", "e01", "e99", "email-agency", "agency-x", "producthunt"):
            self.assertEqual(self.src(ref), ref, ref)
        self.assertEqual(self.src("X-Pin"), "x-pin")                       # normalised

    def test_invented_or_malformed_is_other_and_none_is_direct(self):
        for ref in ("zzz", "email-k3m9x2q7a", "email-k3m9x2q7abc", "email-k3m9x2q7-b", "email-K3M9X2Q7AB1", "e00", "e100",
                    "x-", "apify-", "xx"):
            self.assertEqual(self.src(ref), "other", ref)
        for ref in ("", None, 5, "https://evil.example", "x y"):      # no ref, or an invalid one that is dropped
            self.assertEqual(self.src(ref), "direct", ref)
        self.assertEqual(self.src("email-K3M9X2Q7AB"), "email-k3m9x2q7ab")

    def test_2001_tags_stay_within_2000_plus_other(self):
        for i in range(1, 2002):
            track.record("view", f"x-{i:04d}")
        track.record("view", "zzz"); track.record("view", "")
        names = {s for (d, s) in track.merged(tb.DAY, tb.DAY)}
        self.assertEqual(len(names), 2000 + 2)
        self.assertEqual(names - {"other", "direct"}, {f"x-{i:04d}" for i in range(1, 2001)})
        self.assertEqual(track.merged(tb.DAY, tb.DAY)[(tb.DAY, "other")]["view"], 2)   # the 2001st and zzz
        track.record("view", "x-0001")                                      # a known one still counts under its own name
        self.assertEqual(track.merged(tb.DAY, tb.DAY)[(tb.DAY, "x-0001")]["view"], 2)

    def test_cap_survives_a_flush_and_a_restart(self):
        for i in range(1, 2001):
            track.record("view", f"x-{i:04d}")
        track.flush(); track.reset()
        track.record("view", "x-2001")
        self.assertIn((tb.DAY, "other"), track.merged(tb.DAY, tb.DAY))
        self.assertNotIn((tb.DAY, "x-2001"), track.merged(tb.DAY, tb.DAY))


class Counters(tb.TrackCase):
    def test_flag_off_counts_nothing_and_writes_nothing(self):
        for v in ("", "0", "true", "on", "1 ", "01"):
            os.environ["AVC_TRACK"] = v
            self.assertFalse(track.record("view", "x"), v)
        del os.environ["AVC_TRACK"]
        self.assertFalse(track.record("view", "x"))
        track.flush(); track.flush_due()
        self.assertEqual(track.merged("2000-01-01", "2100-01-01"), {})
        self.assertFalse(os.path.exists(os.path.join(self.tmp, "track.sqlite3")))
        self.assertFalse(track.enabled())

    def test_unknown_kind_and_exceptions_never_raise(self):
        self.assertFalse(track.record("nope", "x"))
        track.clock = lambda: 1 / 0
        self.assertFalse(track.record("view", "x"))

    def test_1000_loads_cause_no_disk_write_until_the_timer(self):
        db = os.path.join(self.tmp, "track.sqlite3")
        track.flush_due()                       # the timer thread's first look: starts the 30 s window
        for _ in range(1000):
            track.record("view_raw", "x"); track.flush_due()
        self.assertFalse(os.path.exists(db)); self.assertEqual(track.WRITES["flushes"], 0)
        self.now += 29
        track.flush_due()
        self.assertFalse(os.path.exists(db))
        self.now += 1
        track.flush_due()
        self.assertEqual(track.WRITES["flushes"], 1)
        con = sqlite3.connect(db)
        self.assertEqual(con.execute("SELECT view_raw FROM counts WHERE source='x'").fetchone(), (1000,))
        con.close()
        self.now += 60
        track.flush_due()                       # nothing new: no second write
        self.assertEqual(track.WRITES["flushes"], 1)

    def test_merge_of_disk_and_memory_does_not_double_count(self):
        track.record("view", "x"); track.record("view", "x")
        track.flush()
        track.record("view", "x"); track.record("checkout_click", "x")
        r = track.merged(tb.DAY, tb.DAY)[(tb.DAY, "x")]
        self.assertEqual((r["view"], r["checkout_click"]), (3, 1))
        track.flush(); track.flush()
        r = track.merged(tb.DAY, tb.DAY)[(tb.DAY, "x")]
        self.assertEqual((r["view"], r["checkout_click"]), (3, 1))

    def test_first_and_last_seen(self):
        track.record("view", "x"); self.now += 100; track.record("view", "x"); track.flush()
        self.now += 50; track.record("view", "x")
        r = track.merged(tb.DAY, tb.DAY)[(tb.DAY, "x")]
        self.assertEqual((r["first"], r["last"]), (tb.T0, tb.T0 + 150))

    def test_days_are_utc(self):
        self.now = tb.T0 + 12 * 3600 - 1; track.record("view", "x")      # 23:59:59 UTC
        self.now += 1; track.record("view", "x")
        self.assertEqual(sorted(d for d, s in track.merged("2026-12-01", "2026-12-31")), ["2026-12-08", "2026-12-09"])

    def test_failed_flush_keeps_the_counts(self):
        track.record("view", "x")
        track.data_dir = lambda: os.path.join(self.tmp, "orders", "x.txt", "no")    # not creatable below a file
        os.makedirs(os.path.join(self.tmp, "orders"), exist_ok=True)
        open(os.path.join(self.tmp, "orders", "x.txt"), "w").close()
        self.assertEqual(track.flush(), 0)
        self.assertEqual(track.merged(tb.DAY, tb.DAY)[(tb.DAY, "x")]["view"], 1)


class Snapshot(tb.TrackCase):
    def test_previous_day_written_once_and_restored_after_a_lost_disk(self):
        store = server.Store()
        track.record("view", "x"); track.record("paid_order", "email-k3m9x2q7ab")
        self.assertFalse(track.snapshot(store) and store.get("analytics/2026-12-08.json")[0])   # today is never written
        self.now += 86400
        track.record("view", "x")
        self.assertTrue(track.snapshot(store))
        self.assertFalse(track.snapshot(store))                     # one write per day
        snap = store.get("analytics/2026-12-08.json")[0]
        self.assertEqual({r["source"] for r in snap["rows"]}, {"x", "email-k3m9x2q7ab"})
        self.assertEqual(set(snap), {"day", "rows"})
        os.remove(os.path.join(self.tmp, "track.sqlite3"))          # the VM is lost: only the current day is gone
        track.reset()
        track.snapshot(store)
        got = track.merged("2026-12-08", "2026-12-08")
        self.assertEqual((got[(tb.DAY, "x")]["view"], got[(tb.DAY, "email-k3m9x2q7ab")]["paid_order"]), (1, 1))

    def test_off_writes_nothing(self):
        os.environ["AVC_TRACK"] = "0"
        self.assertFalse(track.snapshot(server.Store()))
        self.assertEqual(server.Store().list_prefix("analytics/"), [])


if __name__ == "__main__":
    unittest.main()
