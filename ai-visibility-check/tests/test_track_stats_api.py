"""CR-AVC-TRACK: GET /api/stats. Acceptance 7."""
import os
import track_base as tb
import track

KEYS = ("page_views", "page_views_raw", "free_check_starts", "free_check_completions_with_email", "checkout_clicks",
        "paid_orders", "renewals", "first_seen", "last_seen")


class Stats(tb.TrackCase):
    def fill(self):
        track.record("view_raw", "email-k3m9x2q7ab"); track.record("view_raw", "email-k3m9x2q7ab"); track.record("view_raw", "email-k3m9x2q7ab")
        track.record("view", "email-k3m9x2q7ab"); track.record("check_start", "email-k3m9x2q7ab")
        track.record("check_done", "email-k3m9x2q7ab")
        self.now += 90
        track.record("checkout_click", "email-k3m9x2q7ab")
        track.record("view", "x"); track.record("paid_order", "x"); track.record("renewal", "x")
        self.now += 86400
        track.record("view", "email-zzzzzzzzzz"); track.record("view", "")

    def test_off_missing_short_or_wrong_token_is_404(self):
        self.fill()
        self.assertEqual(self.stats()[0], 200)
        self.assertEqual(self.stats(token=None)[0], 404)
        self.assertEqual(self.stats(token="wrong" * 8)[0], 404)
        self.assertEqual(self.stats(token=tb.TOKEN + "x")[0], 404)
        os.environ["AVC_STATS_TOKEN"] = "short"
        self.assertEqual(self.stats(token="short")[0], 404)
        os.environ["AVC_STATS_TOKEN"] = tb.TOKEN
        h = {"Authorization": tb.TOKEN}                                      # not a Bearer header
        self.assertEqual(self.raw("GET", "/api/stats", headers=h)[0], 404)
        del os.environ["AVC_STATS_TOKEN"]
        self.assertEqual(self.stats(token="")[0], 404)
        os.environ["AVC_STATS_TOKEN"] = tb.TOKEN
        os.environ["AVC_TRACK"] = "0"
        self.assertEqual(self.stats()[0], 404)

    def test_shape_headers_and_totals(self):
        self.fill()
        st, j, hd = self.stats("from=2026-12-01&to=2026-12-09")
        self.assertEqual(st, 200)
        self.assertEqual(hd["Cache-Control"], "no-store"); self.assertEqual(hd["X-Robots-Tag"], "noindex")
        self.assertEqual((j["ok"], j["from"], j["to"], j["generated_at"]), (True, "2026-12-01", "2026-12-09", "2026-12-09T12:01:30Z"))
        self.assertEqual([(r["day"], r["source"]) for r in j["rows"]],
                         [("2026-12-08", "email-k3m9x2q7ab"), ("2026-12-08", "x"), ("2026-12-09", "direct"), ("2026-12-09", "email-zzzzzzzzzz")])
        r = j["rows"][0]
        self.assertEqual({k: r[k] for k in KEYS if k not in ("first_seen", "last_seen")},
                         {"page_views": 1, "page_views_raw": 3, "free_check_starts": 1, "free_check_completions_with_email": 0,
                          "checkout_clicks": 1, "paid_orders": 0, "renewals": 0})
        self.assertEqual((r["first_seen"], r["last_seen"]), ("2026-12-08T12:00:00Z", "2026-12-08T12:01:30Z"))
        self.assertEqual(r["free_check_completions"], 1)
        self.assertEqual(j["totals"], {"page_views": 4, "page_views_raw": 3, "free_check_starts": 1, "free_check_completions": 1,
                                       "free_check_completions_with_email": 0, "checkout_clicks": 1, "paid_orders": 1, "renewals": 1})
        self.assertEqual(self.stats("from=2026-12-01&to=2026-12-09")[1], j | {"generated_at": j["generated_at"]})

    def test_answers_from_memory_and_disk_without_a_flush(self):
        self.fill(); track.flush()
        track.record("view", "x")
        self.assertEqual(track.WRITES["flushes"], 1)
        st, j, _ = self.stats("from=2026-12-08&to=2026-12-09&source=x&group=source")
        self.assertEqual(j["rows"][0]["page_views"], 2)
        st, j, _ = self.stats("from=2026-12-08&to=2026-12-09&source=x&group=source")
        self.assertEqual(j["rows"][0]["page_views"], 2)

    def test_range_defaults_and_limits(self):
        self.fill()
        j = self.stats()[1]                                                  # today is 2026-12-09 on the injected clock
        self.assertEqual((j["from"], j["to"]), ("2026-12-03", "2026-12-09"))
        self.assertEqual(len(j["rows"]), 4)
        self.assertEqual(self.stats("from=2026-09-08&to=2026-12-08")[0], 200)                   # 92 days inclusive
        self.assertEqual(self.stats("from=2026-09-07&to=2026-12-08")[0], 400)                   # 93
        for q in ("from=2026-13-01", "from=yesterday", "to=2026-12-8", "from=2026-12-09&to=2026-12-01", "group=week", "from=%0a2026-12-01"):
            st, j, _ = self.stats(q)
            self.assertEqual(st, 400, q); self.assertFalse(j["ok"])
        self.assertEqual(self.stats("from=2026-12-08&to=2026-12-08")[1]["rows"][0]["day"], "2026-12-08")

    def test_source_filter_exact_and_prefix(self):
        self.fill(); track.record("view", "email-aaaaaaaaaa")
        q = "from=2026-12-01&to=2026-12-09&"
        self.assertEqual({r["source"] for r in self.stats(q + "source=email-*")[1]["rows"]},
                         {"email-k3m9x2q7ab", "email-zzzzzzzzzz", "email-aaaaaaaaaa"})
        self.assertEqual({r["source"] for r in self.stats(q + "source=x")[1]["rows"]}, {"x"})
        self.assertEqual({r["source"] for r in self.stats(q + "source=email-k3m9x2q7ab")[1]["rows"]}, {"email-k3m9x2q7ab"})
        self.assertEqual(self.stats(q + "source=nothing-*")[1]["rows"], [])
        self.assertEqual(self.stats(q + "source=nothing-*")[1]["totals"]["page_views"], 0)

    def test_group_day_and_source(self):
        self.fill()
        q = "from=2026-12-01&to=2026-12-09&"
        rows = self.stats(q + "group=day")[1]["rows"]
        self.assertEqual([(r["day"], r["page_views"]) for r in rows], [("2026-12-08", 2), ("2026-12-09", 2)])
        self.assertTrue(all("source" not in r for r in rows))
        rows = self.stats(q + "group=source")[1]["rows"]
        self.assertTrue(all("day" not in r for r in rows))
        self.assertEqual({r["source"]: r["page_views"] for r in rows}, {"email-k3m9x2q7ab": 1, "x": 1, "direct": 1, "email-zzzzzzzzzz": 1})
        self.assertEqual(self.stats(q + "group=both")[1], self.stats(q)[1] | {"generated_at": self.stats(q)[1]["generated_at"]})

    def test_zero_rows_are_left_out(self):
        track.record("view", "x")
        with track._LOCK:
            track._MEM[(tb.DAY, "ph")] = {**{k: 0 for k in track.KINDS}, "first": tb.T0, "last": tb.T0}
        self.assertEqual([r["source"] for r in self.stats("from=2026-12-08&to=2026-12-08")[1]["rows"]], ["x"])

    def test_query_is_read_only_and_post_is_not_a_route(self):
        self.assertEqual(self.raw("POST", "/api/stats", b"{}", {"Authorization": "Bearer " + tb.TOKEN})[0], 404)
