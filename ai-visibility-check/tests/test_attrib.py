"""CR-dist-1 (AVC attribution plumbing): first-touch channel counts behind AVC_ATTRIB. Acceptance 1 to 8.
Offline, fake data, $0: a loopback server, an injected clock, no AI call."""
from server_base import go_dest  # noqa: E402
import json, os, random, sqlite3, string, unittest
from unittest import mock
import test_free_check as tf
import track_base as tb
import attrib, server, track

GOOD_GSC = "abcDEF0123456789_-xyzABC"
NEWS_FT = "|newsletter|email|/"


class AttribCase(tb.TrackCase):
    def setUp(self):
        super().setUp()
        attrib.reset()
        os.environ["AVC_ATTRIB"] = "1"
        os.environ.pop("AVC_GSC_VERIFICATION_TOKEN", None)
        server.CHECK_LOG.clear(); server.JOBS.clear(); server.JOB_META.clear()
        self.addCleanup(attrib.reset)

    def ft_beacon(self, ft, p="/", ref="", ua=tb.BROWSER, headers=None):
        h = {"User-Agent": ua, "Content-Type": "application/json", **(headers or {})}
        return self.raw("POST", "/api/t", json.dumps({"k": "view", "p": p, "ref": ref, "ft": ft}).encode(), h)

    def check(self, ft, **kw):
        body = {**tf.OK, "niche": "dentist", "city": "Boise, ID", "business": "Marker Dental Co", "ft": ft, **kw}
        return self.raw("POST", "/api/check", json.dumps(body).encode(), {"Content-Type": "application/json"})

    def rows(self):
        return attrib.merged("2000-01-01", "2100-01-01")[0]

    def excluded(self):
        return attrib.merged("2000-01-01", "2100-01-01")[1]

    def by(self, query, token=tb.TOKEN):
        return self.stats(query, token)

    def channel_counts(self):
        out = {}
        for k, r in self.rows().items():
            out[k[1]] = out.get(k[1], 0) + sum(r[x] for x in track.KINDS)
        return out


# ---------------------------------------------------------------- 1. flag off
class FlagOff(AttribCase):
    def setUp(self):
        super().setUp()
        os.environ.pop("AVC_ATTRIB", None)

    def test_no_table_no_js_path_and_by_is_a_plain_404(self):
        self.ft_beacon("google.com|||/"); self.check("google.com|||/")
        self.raw("GET", "/go/payLinkCheck?ft=google.com%7C%7C%7C%2F"); self.raw("GET", "/health")
        track.flush()
        con = sqlite3.connect(os.path.join(self.tmp, "track.sqlite3"))
        names = {r[0] for r in con.execute("SELECT name FROM sqlite_master")}
        con.close()
        self.assertNotIn("attrib", names); self.assertNotIn("attrib_excluded", names)
        st, js, _ = self.raw("GET", "/assets/track.js")
        self.assertEqual(st, 200); self.assertNotIn(b"aivis_ft", js)
        with open(os.path.join(server.HERE, "assets", "track.js"), "rb") as fh:
            self.assertEqual(js, fh.read())
        self.assertEqual(self.raw("GET", "/assets/attrib.js")[0], 404)
        st, body, _ = self.raw("GET", "/api/stats?by=channel", headers={"Authorization": "Bearer " + tb.TOKEN})
        unknown = self.raw("GET", "/api/no-such-route")
        self.assertEqual((st, body), (404, unknown[1]))
        self.assertNotIn("attrib", server.health())
        self.assertNotIn(b"google-site-verification", self.raw("GET", "/")[1])

    def test_default_stats_are_byte_identical_with_the_switch_on_or_off(self):
        def run(on):
            track.reset(); attrib.reset()
            if on:
                os.environ["AVC_ATTRIB"] = "1"
            else:
                os.environ.pop("AVC_ATTRIB", None)
            self.ft_beacon("www.google.com|||/", ref="x"); self.check("|newsletter|email|/")
            self.raw("GET", "/go/payLinkCheck?ref=ph&ft=chatgpt.com%7C%7C%7C%2F")
            st, data, _ = self.raw("GET", "/api/stats?group=both", headers={"Authorization": "Bearer " + tb.TOKEN})
            for f in os.listdir(self.tmp):
                if f.startswith("track.sqlite3"):
                    os.remove(os.path.join(self.tmp, f))
            return st, data
        self.assertEqual(run(False), run(True))

    def test_privacy_page_has_no_new_sentence(self):
        self.assertNotIn(attrib_sentence(), self.raw("GET", "/privacy.html")[1])


def attrib_sentence():
    return server.PRIVACY_ATTRIB_SENTENCE.strip()


# ---------------------------------------------------------------- 2. channel rules
class Channels(AttribCase):
    def test_table(self):
        P = attrib.parse_ft
        cases = [
            (P("google.com|newsletter||/"), "x-launch", "x-launch"),           # ref beats utm
            (P("google.com|newsletter||/"), "", "newsletter"),                 # utm beats referrer
            (P("www.google.com|||/"), "", "organic_search"),
            (P("bing.com|||/"), "", "organic_search"),
            (P("duckduckgo.com|||/"), "", "organic_search"),
            (P("chatgpt.com|||/"), "", "ai_assistant"),
            (P("gemini.google.com|||/"), "", "ai_assistant"),
            (P("www.perplexity.ai|||/"), "", "ai_assistant"),
            (P("github.com|||/"), "", "github"),
            (P("console.apify.com|||/"), "", "apify"),
            (P("rapidapi.com|||/"), "", "rapidapi"),
            (P("t.co|||/"), "", "social"),
            (P("old.reddit.com|||/"), "", "social"),
            (P("dev.to|||/"), "", "dev_blog"),
            (P("junk-host.example|||/"), "", "referral_other"),
            (P("|||/"), "", "direct"),
            (P("|||/"), "email-k3m9x2q7ab", "direct"),                          # a ref with no campaign prefix
        ]
        for ft, ref, want in cases:
            self.assertEqual(attrib.channel(ft, ref), want, (ft, ref))

    def test_own_host_is_direct_and_the_host_is_dropped(self):
        self.assertTrue(attrib.record("view", "check.example.org|||/", "", own={"check.example.org"}))
        (key,) = self.rows()
        self.assertEqual(key[1:3], ("direct", ""))

    def test_fields_are_dropped_never_repaired(self):
        self.assertEqual(attrib.parse_ft("Google.COM|News Letter|e/mail|/x"),
                         {"rh": "google.com", "us": "", "um": "", "lp": "/x"})
        self.assertEqual(attrib.parse_ft("a|b|c"), {"rh": "", "us": "", "um": "", "lp": ""})
        self.assertEqual(attrib.parse_ft(None)["rh"], "")
        self.assertEqual(attrib.parse_ft("x" * 300)["rh"], "")
        self.assertEqual(attrib.parse_ft("evil.com/path?email=a@b.co|||/")["rh"], "")

    def test_landing_must_be_a_public_path_else_other(self):
        attrib.record("view", "|||/"); attrib.record("view", "|||/status/abc"); attrib.record("view", "|||/for/zzz-none")
        self.assertEqual(sorted(k[5] for k in self.rows()), ["/", "other"])

    def test_5000_random_hosts_stop_at_3000_keys_plus_other(self):
        rnd = random.Random(7)
        for _ in range(5000):
            h = "".join(rnd.choice(string.ascii_lowercase) for _ in range(12)) + ".example"
            attrib.record("view", h + "|||/")
        rows = self.rows()
        self.assertEqual(len(rows), 3001)
        other = rows[(tb.DAY, *attrib.OTHER)]
        self.assertEqual(other["view"], 2000)
        track.flush(); attrib.reset()                       # the cap is read back from disk after a restart
        attrib.record("view", "another.example|||/")
        self.assertEqual(self.rows()[(tb.DAY, *attrib.OTHER)]["view"], 2001)


# ---------------------------------------------------------------- 3. exclusions
class Exclusions(AttribCase):
    def test_each_case_adds_nothing_to_rows_and_one_to_its_reason(self):
        os.environ["AVC_INTERNAL_REFS"] = "ours"
        cases = [
            ("bot", dict(ua="Googlebot/2.1")), ("bot", dict(ua="curl/8.0")), ("bot", dict(ua="")),
            ("self_ua", dict(ua="avc-smoke/1")), ("self_ua", dict(ua="Mozilla avc-qa")), ("self_ua", dict(ua="github-actions")),
            ("self_ua", dict(ua="render-health")), ("self_ua", dict(ua="UptimeRobot/2.0")), ("self_ua", dict(ua="Pingdom.com")),
            ("self_ua", dict(ua="kube-probe/1.29")),
            ("internal", dict(headers={"X-AVC-Internal": "anything"})), ("internal", dict(ref="x-test-1")),
            ("internal", dict(ref="ours")),
            ("self_referrer", dict(ft="localhost|||/")), ("self_referrer", dict(ft="127.0.0.1|||/")),
            ("self_referrer", dict(ft="my-app.onrender.com|||/")), ("self_referrer", dict(ft="[::1]|||/")),
        ]
        for i, (why, kw) in enumerate(cases):
            before = dict(self.excluded())
            self.ft_beacon(kw.get("ft", "google.com|||/"), ref=kw.get("ref", ""), ua=kw.get("ua", tb.BROWSER),
                           headers=kw.get("headers"))
            self.assertEqual(self.rows(), {}, repr((why, kw)) + repr(self.rows()))
            after = self.excluded()
            self.assertEqual(after.get((tb.DAY, why), 0) - before.get((tb.DAY, why), 0), 1, (why, kw))
            self.assertEqual(sum(after.values()) - sum(before.values()), 1, (why, kw))

    def test_health_and_the_beacon_limit(self):
        self.raw("GET", "/health"); self.raw("GET", "/healthz")
        self.assertEqual(self.excluded()[(tb.DAY, "health")], 2)
        for _ in range(track.BEACON_PER_MINUTE + 3):
            self.ft_beacon("google.com|||/", ref="", ua=tb.BROWSER, headers={"X-Forwarded-For": "203.0.113.9"})
        self.assertEqual(self.excluded()[(tb.DAY, "rate_limit")], 3)
        self.assertEqual(self.channel_counts(), {"organic_search": track.BEACON_PER_MINUTE})

    def test_curl_empty_ua_and_marker_are_never_visitors_on_any_route(self):
        for h in ({"User-Agent": "curl/8.0"}, {"User-Agent": ""}, {"X-AVC-Internal": "x"}):
            self.raw("GET", "/go/payLinkCheck?ft=google.com%7C%7C%7C%2F", headers=h)
            body = {**tf.OK, "niche": "dentist", "city": "Boise, ID", "business": "Marker Dental Co", "ft": "google.com|||/"}
            self.raw("POST", "/api/check", json.dumps(body).encode(), {"Content-Type": "application/json", **h})
        self.assertEqual(self.rows(), {})
        self.assertEqual(sum(self.excluded().values()), 6)


# ---------------------------------------------------------------- 4. privacy
class Privacy(AttribCase):
    def test_disk_and_snapshot_hold_no_personal_data(self):
        ip, email, biz = "198.51.100.77", "a@b.co", "Marker Dental Co"
        h = {"X-Forwarded-For": ip}
        self.ft_beacon("news.example.org|||/", headers=h)
        # the browser sends the host only; a forged body with a path and query is dropped, not trimmed
        self.ft_beacon("news.example.org/p?email=a@b.co|||/", headers=h)
        self.check("news.example.org|||/", email=email)
        self.raw("GET", "/go/payLinkCheck?ft=news.example.org%7C%7C%7C%2F", headers=h)
        track.flush()
        store = server.Store()
        self.now += 86400
        track.snapshot(store)
        snap = json.dumps(store.get(f"analytics/{tb.DAY}.json")[0])
        with open(os.path.join(self.tmp, "track.sqlite3"), "rb") as fh:
            disk = fh.read()
        for needle in (ip, email, biz, "email=", "/p?", "Mozilla", "Chrome/130"):
            self.assertNotIn(needle.encode(), disk, needle)
            self.assertNotIn(needle, snap, needle)
        self.assertIn("news.example.org", snap)
        self.assertEqual(self.channel_counts(), {"referral_other": 3, "direct": 1})

    def test_privacy_sentence_only_with_the_switch_on(self):
        self.assertIn(attrib_sentence(), self.raw("GET", "/privacy.html")[1])


# ---------------------------------------------------------------- 5. end to end
class EndToEnd(AttribCase):
    def test_utm_landing_check_and_checkout_give_one_row(self):
        st, js, _ = self.raw("GET", "/assets/track.js")
        self.assertIn(b"aivis_ft", js)                              # the browser part is served in front of track.js
        self.assertEqual(self.raw("GET", "/?utm_source=newsletter&utm_medium=email")[0], 200)
        self.ft_beacon(NEWS_FT)
        st, _, _ = self.check(NEWS_FT)
        self.assertEqual(st, 200)
        st, body, hd = self.raw("GET", "/go/payLinkCheck?ft=%7Cnewsletter%7Cemail%7C%2F&other=ignored")
        self.assertEqual(st, 200); self.assertNotIn("ft=", go_dest(body)); self.assertNotIn("other", go_dest(body))
        server.paid_count("paid_order", "", False)                  # no reference_id: direct, not newsletter
        rows = self.rows()
        r = rows[(tb.DAY, "newsletter", "", "newsletter", "email", "/")]
        self.assertEqual((r["view"], r["check_start"], r["checkout_click"]), (1, 1, 1))
        self.assertEqual(sum(sum(x[k] for k in track.KINDS) for x in rows.values()), 4)
        server.paid_count("paid_order", "x-launch", False)
        self.assertEqual(self.channel_counts()["x-launch"], 1)


# ---------------------------------------------------------------- 6. by=channel
class ByQuery(AttribCase):
    def test_limits_and_shape(self):
        attrib.record("view", "google.com|||/"); attrib.record("check_start", "google.com|||/")
        attrib.record("view", "|||/")
        attrib.exclude("bot")
        self.now -= 86400 * 3
        attrib.record("view", "github.com|||/")
        self.now += 86400 * 3
        st, j, hd = self.by("by=channel&from=2026-12-08&to=2026-12-08")
        self.assertEqual(st, 200); self.assertEqual(hd["Cache-Control"], "no-store")
        self.assertEqual(j["rows"], [
            {"channel": "direct", "page_views": 1, "free_check_starts": 0, "checkout_clicks": 0, "paid_orders": 0},
            {"channel": "organic_search", "page_views": 1, "free_check_starts": 1, "checkout_clicks": 0, "paid_orders": 0}])
        self.assertEqual((j["excluded_total"], j["excluded_by_reason"], j["attributed_share"]), (1, {"bot": 1}, 0.6667))
        self.assertIn("generated_at", j)
        self.assertEqual(len(self.by("by=channel")[1]["rows"]), 3)                   # default: the last 7 days
        self.assertEqual(self.by("by=channel&source=org*")[1]["rows"][0]["channel"], "organic_search")
        self.assertEqual(self.by("by=referrer&to=2026-12-08&from=2026-12-08")[1]["rows"][1]["referrer_host"], "google.com")
        self.assertEqual(set(self.by("by=utm")[1]["rows"][0]), {"utm_source", "utm_medium", "page_views", "free_check_starts",
                                                               "checkout_clicks", "paid_orders"})
        self.assertEqual(self.by("by=landing")[1]["rows"], [{"landing": "/", "page_views": 3, "free_check_starts": 1,
                                                            "checkout_clicks": 0, "paid_orders": 0}])
        self.assertEqual(self.by("by=channel&from=2026-01-01&to=2026-12-08")[0], 400)  # over 92 days
        self.assertEqual(self.by("by=channel&from=2026-09-08&to=2026-12-08")[0], 200)  # 92 days
        self.assertEqual(self.by("by=channel&from=08-12-2026")[0], 400)
        self.assertEqual(self.by("by=weekday")[0], 400)
        self.assertEqual(self.by("by=channel", token="w" * 32)[0], 404)
        self.assertEqual(self.by("by=channel", token=None)[0], 404)


# ---------------------------------------------------------------- 7. Search Console
class Gsc(AttribCase):
    def test_valid_token_on_index_only(self):
        os.environ["AVC_GSC_VERIFICATION_TOKEN"] = GOOD_GSC
        tag = f'<meta name="google-site-verification" content="{GOOD_GSC}">'.encode()
        self.assertIn(tag, self.raw("GET", "/")[1])
        self.assertIn(tag, self.raw("GET", "/index.html")[1])
        for p in ("/faq.html", "/privacy.html", "/more.html"):
            self.assertNotIn(b"google-site-verification", self.raw("GET", p)[1], p)
        os.environ["AIVIS_PREVIEW"] = "1"
        self.assertNotIn(b"google-site-verification", self.raw("GET", "/")[1])

    def test_bad_values_add_nothing(self):
        for bad in ("", "short", 'abcdefghijklmnopqrstuvwxyz"><script>', "abcdefghijklmnopqrstu<v>", "a" * 101,
                    "abcdefghijklmnopqrst uvw"):
            os.environ["AVC_GSC_VERIFICATION_TOKEN"] = bad
            body = self.raw("GET", "/")[1]
            self.assertNotIn(b"google-site-verification", body, bad)
            self.assertNotIn(b"<script>", body.split(b"</head>")[0].split(b"<head>")[-1][-200:], bad)

    def test_works_without_attrib_switch(self):
        os.environ.pop("AVC_ATTRIB", None)
        os.environ["AVC_GSC_VERIFICATION_TOKEN"] = GOOD_GSC
        self.assertIn(b"google-site-verification", self.raw("GET", "/")[1])


# ---------------------------------------------------------------- 8. flush, restart, faults
class Durability(AttribCase):
    def test_counts_survive_a_flush_and_a_restart(self):
        attrib.record("view", "google.com|||/"); attrib.exclude("bot")
        track.flush(); attrib.reset()
        attrib.record("view", "google.com|||/")
        r = self.rows()[(tb.DAY, "organic_search", "google.com", "", "", "/")]
        self.assertEqual(r["view"], 2)
        track.flush(); track.flush()
        self.assertEqual(self.rows()[(tb.DAY, "organic_search", "google.com", "", "", "/")]["view"], 2)
        self.assertEqual(self.excluded()[(tb.DAY, "bot")], 1)

    def test_snapshot_and_restore_after_a_lost_disk(self):
        store = server.Store()
        attrib.record("view", "github.com|||/"); attrib.exclude("health")
        self.now += 86400
        self.assertTrue(track.snapshot(store))
        snap = store.get(f"analytics/{tb.DAY}.json")[0]
        self.assertEqual(snap["attrib"]["rows"][0]["channel"], "github")
        self.assertEqual(snap["attrib"]["excluded"], [{"reason": "health", "n": 1}])
        os.remove(os.path.join(self.tmp, "track.sqlite3")); track.reset(); attrib.reset()
        track.restore(store)
        self.assertEqual(self.rows()[(tb.DAY, "github", "github.com", "", "", "/")]["view"], 1)
        track.restore(store)                                        # a second restore changes nothing
        self.assertEqual(self.rows()[(tb.DAY, "github", "github.com", "", "", "/")]["view"], 1)

    def test_off_snapshot_has_no_attrib_key(self):
        os.environ.pop("AVC_ATTRIB", None)
        track.record("view", "x")
        self.now += 86400
        self.assertTrue(track.snapshot(server.Store()))
        self.assertEqual(set(server.Store().get(f"analytics/{tb.DAY}.json")[0]), {"day", "rows"})

    def test_record_never_raises_and_never_changes_a_response(self):
        with mock.patch.object(attrib, "channel", side_effect=RuntimeError("boom")), \
                mock.patch.object(attrib, "exclude", side_effect=RuntimeError("boom")):
            self.assertFalse(attrib.record("view", "google.com|||/"))
            self.assertFalse(attrib.event("view", "curl", "google.com|||/"))
            st, body, _ = self.ft_beacon("google.com|||/")
            self.assertEqual((st, body), (204, b""))
            st, _, hd = self.raw("GET", "/go/payLinkCheck?ft=x")
            self.assertEqual(st, 200)
            self.assertEqual(self.check("google.com|||/")[0], 200)
            self.assertEqual(self.raw("GET", "/health")[0], 200)
        self.assertFalse(attrib.record("no-such-kind", "|||/"))
        self.assertFalse(attrib.exclude("no-such-reason"))

    def test_failed_flush_keeps_the_rows(self):
        attrib.record("view", "google.com|||/")
        os.makedirs(os.path.join(self.tmp, "orders"), exist_ok=True)
        open(os.path.join(self.tmp, "orders", "x.txt"), "w").close()
        track.data_dir = lambda: os.path.join(self.tmp, "orders", "x.txt", "no")
        self.assertEqual(attrib.flush(), 0)
        self.assertEqual(sum(r["view"] for r in attrib._MEM.values()), 1)

    def test_health_full_has_attrib_true(self):
        self.assertIs(server.health()["attrib"], True)


if __name__ == "__main__":
    unittest.main()
