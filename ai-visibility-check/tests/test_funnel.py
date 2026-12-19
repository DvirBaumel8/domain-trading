"""CR-avc-redesign-analytics-v1 A5 (M14, M15, M17, M23): page buckets and the filtered checkout-click count.
Acceptance 11 and 12. Offline: loopback server, injected clock, made-up secrets."""
import os, re, sqlite3
import track_base as tb
import track_internal_base as ib
import funnel, track
from test_track_internal import Store
from track_internal_base import MARK

OLD_KEYS = ["ok", "from", "to", "generated_at", "rows", "totals"]
INTERNAL_KEYS = OLD_KEYS + ["internal", "all", "origins"]
NEW_KEYS = ["pages", "checkout_click_filtered", "checkout_excluded_by_reason", "suspected_bot", "funnel_note"]
GO = "/go/payLinkCheck"
IP = {"X-Forwarded-For": "203.0.113.9"}


class FunnelCase(ib.InternalCase):
    """AVC_TRACK, AVC_TRACK_INTERNAL, an origin key and AVC_FUNNEL=1 (the switch under test)."""
    funnel_switch = "1"

    def setUp(self):
        super().setUp()
        funnel.reset(); self.addCleanup(funnel.reset)
        os.environ.pop("AVC_FUNNEL", None)
        if self.funnel_switch is not None:
            os.environ["AVC_FUNNEL"] = self.funnel_switch

    def go(self, headers=None, method="GET", ip="203.0.113.9", ua=tb.BROWSER):
        return self.raw(method, GO, headers={"User-Agent": ua, "X-Forwarded-For": ip, **(headers or {})})

    def raw_clicks(self):
        return self.n("checkout_click")

    def j(self, query=""):
        st, j, hd = self.stats(query)
        self.assertEqual(st, 200)
        self.assertNotIn("Set-Cookie", hd)
        return j


class Off(FunnelCase):
    """Switch off (unset or not exactly 1): no table, no key, raw counts as today."""
    funnel_switch = None

    def test_full_sequence_adds_nothing(self):
        for v in (None, "0", "true"):
            os.environ.pop("AVC_FUNNEL", None)
            if v is not None:
                os.environ["AVC_FUNNEL"] = v
            self.raw("GET", "/", headers=IP)
            self.beacon(p="/sample-report.html", ip="203.0.113.9")
            self.go(); self.go(method="HEAD")
            track.flush()
            self.assertEqual(self.tables(), ["counts", "internal_counts", "origins"], v)
            self.assertEqual(list(self.j()), INTERNAL_KEYS, v)
        os.environ.pop("AVC_TRACK_INTERNAL")
        self.assertEqual(list(self.j()), OLD_KEYS)

    def test_needs_tracking(self):
        os.environ["AVC_FUNNEL"] = "1"; os.environ["AVC_TRACK"] = "0"
        self.assertFalse(funnel.on())
        self.assertFalse(funnel.page("/", ""))
        self.assertFalse(funnel.click("GET", {"User-Agent": tb.BROWSER}))

    def test_test_instance_counts_nothing(self):
        os.environ["AVC_FUNNEL"] = "1"; os.environ["AIVIS_TEST_MODE"] = "1"
        self.assertFalse(funnel.on())


class Pages(FunnelCase):
    def test_bucket_rule(self):
        for p, b in (("/", "home"), ("/sample-report.html", "sample"), ("/for/plumbers", "for"), ("/city", "city"),
                     ("/city/dentists-austin-tx", "city"), ("/thanks.html", "thanks"), ("/faq.html", "other"),
                     ("/more.html", "other"), ("/ai-answers/x", "other")):
            self.assertEqual(funnel.bucket(p), b, p)

    def test_buckets_come_from_the_beacon_path_by_day_and_source(self):
        for i, p in enumerate(("/", "/sample-report.html", "/for/plumbers", "/city/dentists-austin-tx", "/city",
                               "/thanks.html", "/faq.html")):
            self.beacon(p=p, ref="x-abc", ip=f"203.0.113.{i + 1}")
        self.beacon(p="/", ip="203.0.113.50")                               # direct
        self.beacon(p="/", ua="Googlebot/2.1", ip="203.0.113.51")           # a bot: not a view, no bucket
        self.beacon(p="/nope.html", ip="203.0.113.52")                      # not a public page: nothing
        self.raw("POST", "/api/t", b'{"k":"view","p":"/","ref":"x-abc"}', {"Content-Type": "application/json", **MARK})
        track.flush()
        j = self.j()
        self.assertEqual(list(j)[:len(INTERNAL_KEYS)], INTERNAL_KEYS)        # every old key first, in its old order
        self.assertEqual(list(j)[len(INTERNAL_KEYS):], NEW_KEYS + ["funnel_internal"])
        self.assertEqual(j["pages"]["totals"], {"home": 2, "sample": 1, "for": 1, "city": 2, "thanks": 1, "tool": 0,
                                                 "tool_check": 0, "other": 1})
        self.assertEqual(sum(j["pages"]["totals"].values()), j["totals"]["page_views"])
        by_src = {r["source"]: r for r in j["pages"]["rows"]}
        self.assertEqual(by_src["x-abc"]["city"], 2)
        self.assertEqual(by_src["direct"]["home"], 1)
        self.assertEqual(by_src["x-abc"]["day"], tb.DAY)
        self.assertEqual(j["funnel_internal"]["pages"]["home"], 1)        # our own view: kept apart
        self.assertTrue(j["funnel_note"]["internal_excluded"])
        self.assertIn("clicks, not people", j["funnel_note"]["text"])
        self.assertEqual(self.j("group=day")["pages"]["rows"], [{"day": tb.DAY, "home": 2, "sample": 1, "for": 1, "city": 2,
                                                                  "thanks": 1, "tool": 0, "tool_check": 0, "other": 1}])
        self.assertEqual(self.j("source=x-*")["pages"]["totals"]["home"], 1)
        self.assertIn("funnel_counts", self.tables())
        cols = [r[1] for r in self.sql("PRAGMA table_info(funnel_counts)")]
        self.assertEqual(cols, ["day", "scope", "source", "name", "n"])     # counts only: no address, agent or header

    def test_internal_off_reports_without_funnel_internal(self):
        os.environ.pop("AVC_TRACK_INTERNAL")
        self.beacon(p="/")
        j = self.j()
        self.assertEqual(list(j), OLD_KEYS + NEW_KEYS)
        self.assertFalse(j["funnel_note"]["internal_excluded"])
        self.assertEqual(j["suspected_bot"], {"enabled": False, "rows": []})


class Clicks(FunnelCase):
    REQUESTS = (({}, "GET", tb.BROWSER), ({}, "GET", "avc-smoke/1.0"), ({}, "GET", "Googlebot/2.1"),
                ({}, "HEAD", tb.BROWSER), ({"Sec-Purpose": "prefetch;prerender"}, "GET", tb.BROWSER),
                ({"Purpose": "prefetch"}, "GET", tb.BROWSER))

    def replay(self):
        for i, (h, m, ua) in enumerate(self.REQUESTS):
            self.now += 60
            st, _, hd = self.go(h, m, ip=f"198.51.100.{i + 1}", ua=ua)
            self.assertEqual(st, 200)
            self.assertNotIn("Set-Cookie", hd)
        track.flush()

    def test_a_go_get_without_any_beacon_is_not_filtered(self):
        self.go()
        track.flush()
        j = self.j()
        self.assertEqual(j["totals"]["checkout_clicks"], 1)
        self.assertEqual(j["checkout_click_filtered"]["totals"], {"checkout_clicks": 1, "checkout_clicks_filtered": 1})
        self.assertEqual(j["checkout_excluded_by_reason"], {})

    def test_raw_is_unchanged_and_each_excluded_hit_has_its_reason(self):
        os.environ["AVC_FUNNEL"] = "0"
        self.replay()
        raw_off = self.raw_clicks()
        self.assertEqual(raw_off, 4)            # today: browser, self UA and both prefetches; never the bot or the HEAD
        track.reset(); funnel.reset()
        os.remove(os.path.join(self.tmp, "track.sqlite3"))
        os.environ["AVC_FUNNEL"] = "1"
        self.replay()
        self.assertEqual(self.raw_clicks(), raw_off)
        j = self.j()
        self.assertEqual(j["totals"]["checkout_clicks"], 4)
        self.assertEqual(j["checkout_click_filtered"]["totals"], {"checkout_clicks": 4, "checkout_clicks_filtered": 1})
        self.assertEqual(j["checkout_excluded_by_reason"], {"bot": 1, "head": 1, "prefetch": 2, "self_ua": 1})
        self.assertEqual(self.sql("SELECT reason, n FROM funnel_excluded ORDER BY reason"),
                         [("bot", 1), ("head", 1), ("prefetch", 2), ("self_ua", 1)])

    def test_an_unknown_key_counts_nothing(self):
        self.assertEqual(self.raw("GET", "/go/payLinkMaps")[0], 404)
        track.flush()
        self.assertEqual(self.j()["checkout_excluded_by_reason"], {})

    def test_three_go_gets_in_the_window_from_one_origin_are_a_burst(self):
        for _ in range(3):
            self.go(); self.now += 2
        self.now += funnel.BURST_WINDOW
        self.go()                                                            # after the window: a click again
        track.flush()
        j = self.j()
        self.assertEqual(j["checkout_click_filtered"]["totals"], {"checkout_clicks": 4, "checkout_clicks_filtered": 3})
        self.assertEqual(j["checkout_excluded_by_reason"], {"burst": 1})

    def test_internal_click_is_kept_apart(self):
        self.go(MARK)
        track.flush()
        j = self.j()
        self.assertEqual(j["checkout_click_filtered"]["totals"]["checkout_clicks_filtered"], 0)
        self.assertEqual(j["funnel_internal"]["checkout_clicks_filtered"], 1)


class BurstReplay(FunnelCase):
    """Acceptance 12: 17 Dec 18:16 IST, 23 raw GETs in 9 seconds from one origin, 0 beacon views, one /go/ GET with a
    browser user agent."""
    PAGES = ("/", "/more.html", "/for/plumbers", "/faq.html", "/sample-report.html", "/for/dentists", "/city")

    def replay(self, go_at):
        for i in range(23):
            self.now = tb.T0 + i * 9 / 22
            if i == go_at:
                st, _, _ = self.go()
            else:
                st, _, _ = self.raw("GET", self.PAGES[i % len(self.PAGES)], headers=IP)
            self.assertEqual(st, 200)
        self.assertEqual(self.now - tb.T0, 9)
        track.flush()
        return self.j()

    def test_go_inside_the_burst_raw_one_filtered_zero_reason_burst_and_flagged(self):
        j = self.replay(go_at=11)
        self.assertEqual(j["totals"]["checkout_clicks"], 1)                  # raw: as today
        self.assertEqual(j["totals"]["page_views_raw"], 22)
        self.assertEqual(j["totals"]["page_views"], 0)
        self.assertEqual(j["checkout_click_filtered"]["totals"], {"checkout_clicks": 1, "checkout_clicks_filtered": 0})
        self.assertEqual(j["checkout_excluded_by_reason"], {"burst": 1})
        o = track.origin_of(IP, "127.0.0.1")[0]
        self.assertEqual(j["suspected_bot"]["rows"], [{"day": tb.DAY, "origin": o, "page_views_raw": 22, "page_views": 0,
                                                       "checkout_clicks": 1, "reason": "view_raw_without_beacon"}])
        self.assertEqual(self.n("view_raw"), 22)                            # a flag, never a deletion

    def test_go_first_is_still_a_click_but_the_origin_is_flagged(self):
        j = self.replay(go_at=0)
        self.assertEqual(j["checkout_click_filtered"]["totals"], {"checkout_clicks": 1, "checkout_clicks_filtered": 1})
        self.assertEqual(j["checkout_excluded_by_reason"], {})
        self.assertEqual([r["reason"] for r in j["suspected_bot"]["rows"]], ["view_raw_without_beacon"])

    def test_without_origins_no_burst_rule_and_no_flag(self):
        os.environ.pop("AVC_TRACK_ORIGIN_KEY")
        j = self.replay(go_at=11)
        self.assertEqual(j["checkout_click_filtered"]["totals"], {"checkout_clicks": 1, "checkout_clicks_filtered": 1})
        self.assertEqual(j["suspected_bot"], {"enabled": False, "rows": []})

    def test_a_visitor_with_beacon_views_is_not_flagged(self):
        for i in range(12):
            self.raw("GET", "/", headers=IP); self.beacon(p="/", ip="203.0.113.9"); self.now += 30
        track.flush()
        self.assertEqual(self.j()["suspected_bot"]["rows"], [])


class Privacy(FunnelCase):
    def test_no_cookie_and_no_new_client_storage(self):
        for method, path in (("GET", "/"), ("GET", GO), ("HEAD", GO), ("GET", "/sample-report.html")):
            self.assertNotIn("Set-Cookie", self.raw(method, path, headers=IP)[2])
        self.assertNotIn("Set-Cookie", self.beacon(p="/")[2])
        for js in ("/assets/track.js", "/assets/app.js", "/assets/config.js"):
            body = self.raw("GET", js)[1]
            self.assertNotIn(b"localStorage", body, js)
            self.assertNotIn(b"document.cookie", body, js)
            self.assertNotIn(b"indexedDB", body, js)
        track_js = self.raw("GET", "/assets/track.js")[1]
        self.assertEqual(set(re.findall(rb'sessionStorage\.setItem\(([a-zA-Z_]+)', track_js)), {b"flag"})   # the same flag only

    def test_served_privacy_text_is_unchanged_by_the_switch(self):
        on = self.raw("GET", "/privacy.html")[1]
        os.environ.pop("AVC_FUNNEL")
        self.assertEqual(self.raw("GET", "/privacy.html")[1], on)


class Schema(FunnelCase):
    def test_old_db_is_read_and_new_tables_are_ignored_by_old_code(self):
        con = sqlite3.connect(os.path.join(self.tmp, "track.sqlite3"))       # a database from before this change
        con.execute("CREATE TABLE counts (day TEXT NOT NULL, source TEXT NOT NULL, " + track._KIND_DDL
                    + ", first_seen INTEGER NOT NULL, last_seen INTEGER NOT NULL, PRIMARY KEY (day, source))")
        con.execute(f"INSERT INTO counts (day, source, {track._COLS}, first_seen, last_seen) VALUES ('{tb.DAY}', 'x', "
                    + ", ".join(["1"] * len(track.KINDS)) + f", {tb.T0}, {tb.T0})")
        con.commit(); con.close()
        j = self.j()
        self.assertEqual(j["totals"]["checkout_clicks"], 1)
        self.assertEqual(j["checkout_click_filtered"]["totals"], {"checkout_clicks": 1, "checkout_clicks_filtered": 0})
        self.go(); self.beacon(p="/"); track.flush()
        self.assertTrue({"funnel_counts", "funnel_excluded"} <= set(self.tables()))
        os.environ.pop("AVC_FUNNEL")                                          # the old code path on the new database
        j = self.j()
        self.assertEqual(list(j), INTERNAL_KEYS)
        self.assertEqual(j["totals"]["checkout_clicks"], 2)

    def test_snapshot_carries_the_funnel_and_restores_after_a_lost_disk(self):
        st = Store()
        self.beacon(p="/sample-report.html"); self.go(method="HEAD"); self.go()
        self.now += 86400
        track.snapshot(st)
        snap = st.d[f"analytics/{tb.DAY}.json"]
        self.assertEqual(snap["funnel"]["excluded"], [{"reason": "head", "n": 1}])
        self.assertIn({"scope": "human", "source": "direct", "name": "page_sample", "n": 1}, snap["funnel"]["rows"])
        os.remove(os.path.join(self.tmp, "track.sqlite3")); track.reset(); funnel.reset()
        track.restore(st)
        j = self.j(f"from={tb.DAY}&to={tb.DAY}")
        self.assertEqual(j["pages"]["totals"]["sample"], 1)
        self.assertEqual(j["checkout_excluded_by_reason"], {"head": 1})
        self.assertEqual(j["checkout_click_filtered"]["totals"]["checkout_clicks_filtered"], 1)

    def test_switch_off_snapshot_has_no_funnel_key(self):
        os.environ.pop("AVC_FUNNEL")
        st = Store()
        self.beacon(p="/"); self.now += 86400
        track.snapshot(st)
        self.assertNotIn("funnel", st.d[f"analytics/{tb.DAY}.json"])



