"""Pro v1.1 (flag GHL_PRO_V11_ENABLED): white-label report and email, workflow events, the workflow action, the free
site check, and the flag-off guarantee. Stored answers and stubs only: every engine caller raises if it is reached by
code that must not use AI, and the mail sender and event delivery are stubs, so nothing leaves the process."""
import http.client, json, os, re, sys, threading, unittest, urllib.parse
from datetime import datetime, timezone
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import action, app, events, page, report, runs, sitecheck, tiers, v11  # noqa: E402,E401
from tests.test_page import PageBase  # noqa: E402

NOW = datetime(2026, 12, 5, 12, tzinfo=timezone.utc)
FORBIDDEN = re.compile(r"high\s*level|\bghl\b|sub-?\s?account|agency|agencies|\blocations?\b|leadconnector|msgsndr", re.I)
PROMISES = re.compile(r"guarantee|#\s?1\b|number one|will rank|first place|top spot|ensure|boost your|more customers", re.I)
SECRET = "wf-secret-for-tests"


class Req:
    def __init__(self, query=None, body=None, headers=None, method="GET"):
        self.query = {k: [v] for k, v in (query or {}).items()}
        self.body = json.dumps(body).encode() if body is not None else b""
        self.headers, self.method = headers or {}, method


def A(pid, mentioned, position=None, comps=(), size=None):
    return {"prompt_id": pid, "mentioned": mentioned, "position": position, "list_size": size, "competitors": list(comps),
            "excerpt": "", "sources": []}


class V11Base(PageBase):
    def setUp(self):
        super().setUp()
        os.environ.update(GHL_PRO_V11_ENABLED="1", GHL_PUBLIC_URL="https://app.example.test", GHL_WORKFLOW_SECRET=SECRET,
                          GHL_SMTP_HOST="smtp.example.test", GHL_MAIL_FROM="reports@example.test")
        self.mail, self.delivered, self.ai_calls = [], [], []
        self._sender, self._deliver = report.SENDER, events.DELIVER
        report.SENDER = self.mail.append
        events.DELIVER = lambda url, body: self.delivered.append((url, body))
        self.addCleanup(setattr, report, "SENDER", self._sender)
        self.addCleanup(setattr, events, "DELIVER", self._deliver)
        for e in runs.ENGINES:
            runs.CALLERS[e] = self._stub(e)

    def _stub(self, eng):
        def f(prompt, loc):
            self.ai_calls.append((eng, prompt))
            return {"text": f"1. **Rival One**\n2. **{loc['name']}**\n3. **Rival Two**", "sources": []}
        return f

    def seed(self, loc, runs_, engine="openai"):
        """runs_: [(iso time, [answers])] oldest first, stored as finished runs."""
        for at, answers in runs_:
            self.store.add_run(loc, engine, status="done", started_at=at, answers=answers)

    def two_checks(self, loc="locA"):
        self.seed(loc, [("2026-11-28T09:00:00+00:00", [A(-1, True, 2, ["Rival One"]), A(-2, False, None, ["Rival One", "Rival Two"])]),
                        ("2026-12-04T09:00:00+00:00", [A(-1, True, 1, ["Rival One"]), A(-2, True, 2, ["Rival One"])])])

    def brand(self, loc="locA", **over):
        body = {"context": self.tok(loc), "brand_name": "Northwind Studio", "logo_url": "https://cdn.example.test/logo.png",
                "recipient": "client@example.test", "send_day": 1, "watch": "Rival One", "send_opt_in": True, **over}
        return v11.handle_brand(Req(body=body))


class TestReport(V11Base):
    def test_report_page_pro_two_runs(self):
        self.two_checks()
        st, body = self.brand()
        self.assertEqual(st, 200)
        data = report.build("locA")
        self.assertEqual(data["checks"], 2)
        self.assertEqual(data["share_pct"], 75)                       # mean of 50% and 100%, not the latest run
        self.assertEqual(data["direction"], "up")
        st, resp = v11.handle_report(Req({"l": "locA", "t": report.sign("report", "locA")}))
        self.assertEqual(st, 200)
        h = resp.body.decode()
        for want in ("Northwind Studio", "https://cdn.example.test/logo.png", "75%", "Rival One", "Rival Two", "Trend",
                     "AI answers vary from one run to the next", "averaged across 2 checks", "questions and AI engines we asked"):
            self.assertIn(want, h)
        self.assertNotRegex(h, FORBIDDEN)
        self.assertNotRegex(h, PROMISES)
        self.assertNotIn("AI Visibility Tracker", h)                  # only the installer's name and logo

    def test_report_needs_two_checks_and_a_valid_link(self):
        self.seed("locA", [("2026-12-04T09:00:00+00:00", [A(-1, True, 1)])])
        self.assertIsNone(report.build("locA"))
        self.assertEqual(v11.handle_report(Req({"l": "locA", "t": report.sign("report", "locA")}))[0], 404)
        self.two_checks("locB")
        self.assertEqual(v11.handle_report(Req({"l": "locB", "t": "bad"}))[0], 404)
        self.assertEqual(v11.handle_report(Req({"l": "locA", "t": report.sign("report", "locB")}))[0], 404)

    def test_email_goes_only_to_the_set_recipient_on_schedule_and_once(self):
        self.two_checks()
        self.assertEqual(report.send_due(NOW, lambda l: "pro"), [])   # no brand yet: nothing is sent, nobody is guessed
        self.brand(recipient="")
        self.assertEqual(self.brand(recipient="", send_opt_in=True)[0], 400)   # opt-in needs a recipient
        self.brand(send_opt_in=False)
        self.assertEqual(report.send_due(NOW, lambda l: "pro"), [])   # not opted in
        self.store.save_brand("locA", send_opt_in=True, send_day=10, last_sent_period=None)
        self.assertEqual(report.send_due(NOW, lambda l: "pro"), [])   # day 10 of the month not reached on the 5th
        later = NOW.replace(day=10)
        self.assertEqual(report.send_due(later, lambda l: "pro"), ["locA"])
        self.assertEqual(report.send_due(later, lambda l: "pro"), [])   # once per month
        self.assertEqual(len(self.mail), 1)
        m = self.mail[0]
        self.assertEqual(m["To"], "client@example.test")
        self.assertIn("Northwind Studio", m["From"])
        self.assertIn("/report/unsubscribe?l=locA&t=", m["List-Unsubscribe"])
        self.assertEqual(m["List-Unsubscribe-Post"], "List-Unsubscribe=One-Click")
        text = m.get_body(("plain",)).get_content() + m.get_body(("html",)).get_content()
        self.assertNotRegex(text, FORBIDDEN)
        self.assertNotRegex(text, PROMISES)
        self.assertIn("AI answers vary", text)
        self.assertIn("/report/unsubscribe?l=locA&t=", text)
        nxt = datetime(2027, 1, 10, tzinfo=timezone.utc)
        self.assertEqual(report.send_due(nxt, lambda l: "pro"), ["locA"])   # the next month sends again

    def test_stop_link_works_and_stops_the_email(self):
        self.two_checks()
        self.brand()
        self.store.save_brand("locA", last_sent_period=None)
        t = report.sign("unsub", "locA")
        st, ask = v11.handle_unsubscribe(Req({"l": "locA", "t": t}))
        self.assertEqual(st, 200)
        self.assertTrue(self.store.get_brand("locA")["send_opt_in"])  # a GET (link preview) changes nothing
        st, done = v11.handle_unsubscribe(Req({"l": "locA", "t": t}, method="POST"))
        self.assertEqual(st, 200)
        self.assertFalse(self.store.get_brand("locA")["send_opt_in"])
        self.assertEqual(report.send_due(NOW.replace(day=20), lambda l: "pro"), [])
        self.assertEqual(v11.handle_unsubscribe(Req({"l": "locA", "t": "nope"}, method="POST"))[0], 404)
        os.environ["GHL_PRO_V11_ENABLED"] = "0"                       # the stop link in a sent email survives the flag
        self.assertEqual(v11.handle_unsubscribe(Req({"l": "locA", "t": t}, method="POST"))[0], 200)

    def test_failed_send_is_retried_and_not_lost(self):
        self.two_checks()
        self.brand()
        self.store.save_brand("locA", last_sent_period=None)
        report.SENDER = mock.Mock(side_effect=OSError("down"))
        self.assertEqual(report.send_due(NOW, lambda l: "pro"), [])
        self.assertIsNone(self.store.get_brand("locA")["last_sent_period"])
        report.SENDER = self.mail.append
        self.assertEqual(report.send_due(NOW, lambda l: "pro"), ["locA"])

    def test_opting_in_late_in_the_month_waits_for_next_month(self):
        self.two_checks()
        with mock.patch.object(page, "_utc_now", return_value=NOW):
            self.brand(send_day=1)
        self.assertEqual(self.store.get_brand("locA")["last_sent_period"], "2026-12")
        self.assertEqual(report.send_due(NOW, lambda l: "pro"), [])

    def test_no_mail_without_smtp_or_public_url(self):
        self.two_checks()
        self.brand()
        self.store.save_brand("locA", last_sent_period=None)
        os.environ["GHL_SMTP_HOST"] = ""
        self.assertEqual(report.send_due(NOW, lambda l: "pro"), [])
        self.assertEqual(self.mail, [])

    def test_installer_input_is_validated(self):
        for bad in ({"recipient": "a@b.test, c@d.test"}, {"recipient": "not-an-email"}, {"logo_url": "http://x.test/a.png"},
                    {"logo_url": "https://x.test/a.png\"onerror=\"x"}, {"send_day": 31}, {"send_day": "x"}):
            self.assertEqual(self.brand(**bad)[0], 400, bad)

    def test_brand_name_is_escaped(self):
        self.two_checks()
        self.brand(brand_name="<script>alert(1)</script> Co")
        h = v11.handle_report(Req({"l": "locA", "t": report.sign("report", "locA")}))[1].body.decode()
        self.assertNotIn("<script>alert", h)


class TestFreeAccount(V11Base):
    def setUp(self):
        super().setUp()
        self.install("locFree", plan="free")
        self.two_checks("locFree")

    def test_free_gets_no_branded_email_and_the_page_still_works(self):
        st, body = v11.handle_brand(Req(body={"context": self.tok("locFree"), "brand_name": "X", "recipient": "a@b.test",
                                              "send_opt_in": True}))
        self.assertEqual((st, json.loads(body.body)["error"]["code"]), (403, "pro_required"))
        self.store.save_brand("locFree", recipient="a@b.test", send_opt_in=True, send_day=1, brand_name="X")   # even a stored row
        self.assertEqual(report.send_due(NOW, lambda l: tiers.effective_plan(l, NOW)), [])
        self.assertEqual(self.mail, [])
        self.assertEqual(v11.handle_report(Req({"l": "locFree", "t": report.sign("report", "locFree")}))[0], 404)
        h = self.view("locFree")
        self.assertIn("Trend", h)
        self.assertIn("Prompts", h)
        self.assertIn("part of the Pro plan", h)
        self.assertNotIn('id="brand"', h)
        self.assertEqual(v11.handle_action(Req(body={"extras": {"locationId": "locFree"}, "data": {"question_1": "q"}},
                                               headers={"X-Workflow-Secret": SECRET}))[0], 403)
        self.assertFalse(tiers.v11_features("free")["workflow"])


class TestEvents(V11Base):
    def fired(self, loc):
        return [e for e in self.store.list_events(loc)]

    def test_share_drop_fires_once_with_payload(self):
        self.seed("locA", [("2026-11-28T09:00:00+00:00", [A(-1, True, 1, ["Rival One"]), A(-2, True, 2, ["Rival One"])]),
                           ("2026-12-04T09:00:00+00:00", [A(-1, False, None, ["Rival One"]), A(-2, False, None, ["Rival One"])])])
        new = events.evaluate("locA", NOW)
        drops = [e for e in new if e["type"] == "share_drop"]
        self.assertEqual(len(drops), 1)
        e = drops[0]
        self.assertEqual((e["engine"], e["previous"]["named_share_pct"], e["new"]["named_share_pct"], e["drop_points"]),
                         ("openai", 100, 0, 100))
        self.assertEqual(e["business"]["name"], "Acme Plumbing")
        self.assertEqual(sorted(e["questions_lost"]), ["best plumber in Austin", "top-rated plumber in Austin"])
        self.assertTrue(e["link"].startswith("https://app.example.test/report?l=locA&t="))
        self.assertEqual(events.evaluate("locA", NOW), [])             # same history: nothing new
        self.assertEqual(len([x for x in self.fired("locA") if x["type"] == "share_drop"]), 1)

    def test_small_drop_below_the_default_does_not_fire(self):
        a = [A(i, True, 1) for i in range(-1, -11, -1)]
        b = [A(i, i != -1, 1 if i != -1 else None) for i in range(-1, -11, -1)]    # 100% -> 90%: 10 points
        self.seed("locA", [("2026-11-28T09:00:00+00:00", a), ("2026-12-04T09:00:00+00:00", b)])
        self.assertEqual([e for e in events.evaluate("locA", NOW) if e["type"] == "share_drop"], [])
        os.environ["GHL_EVENT_DROP_POINTS"] = "10"
        self.assertEqual(len([e for e in events.evaluate("locA", NOW) if e["type"] == "share_drop"]), 1)

    def test_watched_competitor_now_ahead_fires_once(self):
        self.brand(watch="Rival One", send_opt_in=False)
        self.seed("locA", [("2026-11-28T09:00:00+00:00", [A(-1, True, 1, ["Rival One"])]),
                           ("2026-12-04T09:00:00+00:00", [A(-1, True, 2, ["Rival One"])])])
        new = [e for e in events.evaluate("locA", NOW) if e["type"] == "competitor_ahead"]
        self.assertEqual(len(new), 1)
        e = new[0]
        self.assertEqual((e["competitor"], e["engine"], e["competitor_watched"]), ("Rival One", "openai", True))
        self.assertEqual((e["previous"]["business_position"], e["new"]["business_position"], e["new"]["competitor_position"]), (1, 2, 1))
        self.assertIn("best plumber", e["question"])
        self.assertEqual(events.evaluate("locA", NOW), [])

    def test_newly_seen_competitor_ahead_fires_but_a_known_unwatched_one_does_not(self):
        self.seed("locA", [("2026-11-28T09:00:00+00:00", [A(-1, True, 1, ["Old Rival"]), A(-2, True, 1, ["Old Rival"])]),
                           ("2026-12-04T09:00:00+00:00", [A(-1, True, 2, ["Brand New Co"]), A(-2, True, 2, ["Old Rival"])])])
        new = [e for e in events.evaluate("locA", NOW) if e["type"] == "competitor_ahead"]
        self.assertEqual([e["competitor"] for e in new], ["Brand New Co"])
        self.assertTrue(new[0]["competitor_newly_seen"])

    def test_first_named_fires_once_ever(self):
        self.seed("locA", [("2026-11-28T09:00:00+00:00", [A(-1, False, None, ["Rival One"])]),
                           ("2026-12-04T09:00:00+00:00", [A(-1, True, 3, ["Rival One"])])])
        new = [e for e in events.evaluate("locA", NOW) if e["type"] == "first_named"]
        self.assertEqual(len(new), 1)
        self.assertEqual((new[0]["previous"], new[0]["new"]["named"], new[0]["new"]["position"]), ({"named": False}, True, 3))
        self.assertEqual(events.evaluate("locA", NOW), [])
        self.seed("locA", [("2026-12-05T09:00:00+00:00", [A(-1, True, 1)])])
        self.assertEqual([e for e in events.evaluate("locA", NOW) if e["type"] == "first_named"], [])

    def test_no_event_without_a_previous_check_or_for_old_history_or_free(self):
        self.seed("locA", [("2026-12-04T09:00:00+00:00", [A(-1, True, 1)])])
        self.assertEqual(events.evaluate("locA", NOW), [])
        self.seed("locB", [("2026-09-01T09:00:00+00:00", [A(-1, True, 1)]), ("2026-09-08T09:00:00+00:00", [A(-1, False)])])
        self.assertEqual(events.evaluate("locB", NOW), [])             # stale: never replayed
        self.assertFalse(tiers.v11_features("free")["workflow"])

    def test_tick_stores_and_delivers_to_a_subscribed_workflow_once(self):
        os.environ["GHL_APP_ENABLED"] = "1"
        for loc in ("locA", "locB"):                                   # no weekly run is due: only stored history is read
            self.store.claim_run(loc, "install")
            self.store.claim_run(loc, runs.week_key(NOW)[0])
        self.seed("locA", [("2026-11-28T09:00:00+00:00", [A(-1, True, 1)]), ("2026-12-04T09:00:00+00:00", [A(-1, False)])])
        sub = {"extras": {"locationId": "locA"}, "meta": {"key": "ai_share_dropped"},
               "triggerData": {"targetUrl": "https://services.leadconnectorhq.com/workflows-marketplace/triggers/execute/a/b"}}
        hdr = {"X-Workflow-Secret": SECRET}
        self.assertEqual(v11.handle_subscribe(Req(body=sub, headers={}))[0], 401)
        self.assertEqual(v11.handle_subscribe(Req(body=sub, headers=hdr))[0], 200)
        bad = {**sub, "triggerData": {"targetUrl": "https://evil.example.test/x"}}
        self.assertEqual(v11.handle_subscribe(Req(body=bad, headers=hdr))[0], 400)
        out = runs.tick(NOW)
        self.assertEqual(out["v11"]["events"], 1)
        self.assertEqual(len(self.delivered), 1)
        self.assertEqual(self.delivered[0][1]["type"], "share_drop")
        runs.tick(NOW)
        self.assertEqual(len(self.delivered), 1)                       # repeating the same history delivers nothing again


class TestAction(V11Base):
    def data(self, **over):
        return {"business_name": "Acme Plumbing", "city": "Austin", "website": "acme.example.test",
                "question_1": "who fixes burst pipes in Austin?", "question_2": "best plumber near Austin", **over}

    def test_stubbed_action_returns_the_fields(self):
        r = action.check("locA", self.data(competitors="Rival Two, Someone Else"), NOW)
        self.assertEqual((r["named"], r["position"], r["top_competitor"]), (True, 2, "Rival One"))
        self.assertEqual((r["named_share"], r["share_basis"], r["watched_competitors_named"]), (100, "this_run", ["Rival Two"]))
        self.assertEqual(r["answers_checked"], 2)                      # openai only is configured, 2 questions
        self.assertTrue(r["link"].startswith("https://app.example.test/result?l=locA&id="))
        self.assertEqual({p for _, p in self.ai_calls}, {"who fixes burst pipes in Austin?", "best plumber near Austin"})
        q = dict(urllib.parse.parse_qsl(urllib.parse.urlsplit(r["link"]).query))
        st, resp = v11.handle_result(Req(q))
        self.assertEqual(st, 200)
        h = resp.body.decode()
        self.assertIn("burst pipes", h)
        self.assertNotRegex(h, FORBIDDEN)
        self.assertEqual(v11.handle_result(Req({**q, "t": "x"}))[0], 404)
        self.assertGreater(self.store.spend_total(location_id="locA"), 0)   # counted against the spend caps

    def test_share_is_the_history_average_when_history_exists(self):
        self.two_checks()
        r = action.check("locA", self.data(), NOW)
        self.assertEqual((r["named_share"], r["share_basis"]), (75, "history_average"))

    def test_daily_cap_rejects_a_second_check_and_calls_nothing(self):
        action.check("locA", self.data(), NOW)
        n = len(self.ai_calls)
        with self.assertRaises(action.ActionError) as c:
            action.check("locA", self.data(), NOW)
        self.assertEqual((c.exception.code, c.exception.status), ("already_ran_today", 429))
        self.assertEqual(len(self.ai_calls), n)
        action.check("locA", self.data(), NOW.replace(day=6))           # the next UTC day is allowed
        self.assertEqual(runs.run_now("locA", NOW)["reason"], "already_ran_today")   # the same slot as Run now

    def test_monthly_cap_rejects(self):
        os.environ["GHL_PER_LOCATION_CAP_USD"] = "0.01"
        with self.assertRaises(action.ActionError) as c:
            action.check("locA", self.data(), NOW)
        self.assertEqual(c.exception.code, "cap_reached")
        self.assertEqual(self.ai_calls, [])

    def test_input_checks_and_route_auth(self):
        for bad in ({"question_1": "", "question_2": ""}, self.data(question_3="c", questions=["d"]), self.data(question_1="x" * 301)):
            with self.assertRaises(action.ActionError):
                action.check("locA", bad, NOW)
        body = {"extras": {"locationId": "locA"}, "data": self.data()}
        self.assertEqual(v11.handle_action(Req(body=body, headers={"X-Workflow-Secret": "wrong"}))[0], 401)
        os.environ["GHL_WORKFLOW_SECRET"] = ""
        self.assertEqual(v11.handle_action(Req(body=body, headers={"X-Workflow-Secret": ""}))[0], 401)
        os.environ["GHL_WORKFLOW_SECRET"] = SECRET
        st, resp = v11.handle_action(Req(body=body, headers={"X-Workflow-Secret": SECRET}))
        self.assertEqual(st, 200)
        self.assertTrue(json.loads(resp.body)["named"])
        self.assertEqual(v11.handle_action(Req(body={"data": self.data()}, headers={"X-Workflow-Secret": SECRET}))[0], 400)


class FixtureSite:
    def __init__(self, files):
        self.files, self.urls = files, []

    def __call__(self, url):
        self.urls.append(url)
        if url not in self.files:
            return 404, {}, "Not found"
        v = self.files[url]
        return (v if isinstance(v, tuple) else (200, {}, v))


LD = '<script type="application/ld+json">{"@context":"https://schema.org","@type":"LocalBusiness","name":"Acme"}</script>'
HOME = f"<html><head><title>Acme</title>{LD}</head><body>hi</body></html>"
O = "https://good.example.test"


class TestSiteCheck(V11Base):
    def run_check(self, files):
        for e in runs.ENGINES:
            runs.CALLERS[e] = mock.Mock(side_effect=AssertionError("the site check must never call an AI engine"))
        return sitecheck.run_check("good.example.test", "Acme Plumbing", FixtureSite(files))

    def verdict(self, r):
        return {c["id"]: c["passed"] for c in r["checks"]}

    def test_llms_present_all_pass(self):
        r = self.run_check({O + "/": HOME, O + "/llms.txt": "# Acme\n> Plumber in Austin\n", O + "/robots.txt": "User-agent: *\nAllow: /\n"})
        self.assertEqual(self.verdict(r), {"llms_txt": True, "schema": True, "crawlers": True})
        self.assertEqual((r["passed"], r["ai_calls"]), (3, 0))

    def test_llms_missing_fails_with_a_hint(self):
        r = self.run_check({O + "/": HOME})
        self.assertEqual(self.verdict(r), {"llms_txt": False, "schema": True, "crawlers": True})
        c = r["checks"][0]
        self.assertIn("# Acme Plumbing", c["hint"])
        self.assertIn(O + "/llms.txt", c["hint"])

    def test_llms_that_is_a_web_page_does_not_count(self):
        r = self.run_check({O + "/": HOME, O + "/llms.txt": "<!doctype html><html>soft 404</html>"})
        self.assertFalse(self.verdict(r)["llms_txt"])

    def test_crawlers_disallowed_fails(self):
        robots = "User-agent: GPTBot\nUser-agent: ClaudeBot\nDisallow: /\n\nUser-agent: *\nAllow: /\n"
        r = self.run_check({O + "/": HOME, O + "/llms.txt": "# Acme\n", O + "/robots.txt": robots})
        self.assertEqual(self.verdict(r), {"llms_txt": True, "schema": True, "crawlers": False})
        c = r["checks"][2]
        self.assertIn("GPTBot", c["detail"])
        self.assertIn("ClaudeBot", c["detail"])
        self.assertNotIn("PerplexityBot", c["detail"])
        self.assertIn("User-agent: GPTBot\nAllow: /", c["hint"])
        r = self.run_check({O + "/": HOME, O + "/robots.txt": "User-agent: *\nDisallow: /\n"})
        self.assertFalse(self.verdict(r)["crawlers"])

    def test_noindex_and_no_schema(self):
        page_ = '<html><head><meta name="robots" content="noindex, nofollow"></head><body></body></html>'
        r = self.run_check({O + "/": page_, O + "/llms.txt": "# A\n"})
        self.assertEqual(self.verdict(r), {"llms_txt": True, "schema": False, "crawlers": False})
        r = self.run_check({O + "/": (200, {"x-robots-tag": "noindex"}, HOME)})
        self.assertFalse(self.verdict(r)["crawlers"])

    def test_microdata_counts_and_unreadable_site_fails_cleanly(self):
        micro = '<div itemscope itemtype="https://schema.org/Plumber"></div>'
        self.assertTrue(self.verdict(self.run_check({O + "/": micro}))["schema"])

        def down(url):
            raise sitecheck.FetchError("timeout")
        r = sitecheck.run_check("good.example.test", "A", down)
        self.assertEqual(r["passed"], 0)
        self.assertEqual(sitecheck.run_check("", "A")["error"], "no_website")

    def test_output_is_clean_and_ai_free(self):
        r = self.run_check({O + "/": "<html></html>", O + "/robots.txt": "User-agent: *\nDisallow: /\n"})
        h = sitecheck.render(r)
        self.assertNotRegex(h, FORBIDDEN)
        self.assertNotRegex(h, PROMISES)
        self.assertIn("Fail", h)
        self.assertEqual(self.ai_calls, [])

    def test_route_uses_the_stored_website_for_every_plan(self):
        self.install("locFree", plan="free")
        self.store.update_location("locFree", website="good.example.test")
        v11._last_check.clear()
        with mock.patch.object(sitecheck, "safe_fetch", FixtureSite({O + "/": HOME, O + "/llms.txt": "# A\n"})):
            st, resp = v11.handle_sitecheck(Req(body={"context": self.tok("locFree")}))
        self.assertEqual(st, 200)
        self.assertIn("Pass", resp.body.decode())
        self.assertEqual(v11.handle_sitecheck(Req(body={"context": self.tok("locFree")}))[0], 429)   # throttled

    def test_fetch_refuses_private_addresses(self):
        for addr in ("127.0.0.1", "10.0.0.5", "169.254.169.254", "192.168.1.1", "::1", "100.64.0.1", "::ffff:10.0.0.1"):
            with mock.patch("socket.getaddrinfo", return_value=[(2, 1, 6, "", (addr, 0))]):
                with self.assertRaises(sitecheck.FetchError, msg=addr):
                    sitecheck.safe_fetch("http://example.test/")
        with mock.patch("socket.getaddrinfo", return_value=[(2, 1, 6, "", ("93.184.216.34", 0)), (2, 1, 6, "", ("10.0.0.1", 0))]):
            with self.assertRaises(sitecheck.FetchError):
                sitecheck.safe_fetch("http://example.test/")        # one private answer refuses the host
        for url in ("file:///etc/passwd", "ftp://example.test/", "http://u:p@example.test/"):
            with self.assertRaises(sitecheck.FetchError):
                sitecheck.safe_fetch(url)


class TestFlagOff(PageBase):
    """With GHL_PRO_V11_ENABLED unset (the default) the app is v1.0.0."""
    def setUp(self):
        super().setUp()
        self.mail = []
        self._sender = report.SENDER
        report.SENDER = self.mail.append
        self.addCleanup(setattr, report, "SENDER", self._sender)
        self.httpd = app.http.server.ThreadingHTTPServer(("127.0.0.1", 0), app.H)
        t = threading.Thread(target=lambda: self.httpd.serve_forever(poll_interval=0.05), daemon=True)
        t.start()
        self.addCleanup(t.join, 5)
        self.addCleanup(self.httpd.server_close)
        self.addCleanup(self.httpd.shutdown)

    def call(self, method, path, body=None):
        c = http.client.HTTPConnection("127.0.0.1", self.httpd.server_address[1])
        c.request(method, path, body=json.dumps(body).encode() if body else None)
        r = c.getresponse()
        out = r.status, r.read().decode()
        c.close()
        return out

    def test_default_is_off_and_features_are_off(self):
        self.assertFalse(tiers.v11_enabled())
        for plan in ("free", "pro", "trial"):
            self.assertEqual(tiers.v11_features(plan), {"site_check": False, "branded_report": False, "workflow": False})

    def test_every_new_path_is_a_404_like_an_unknown_route(self):
        unknown = self.call("GET", "/nope")
        self.assertEqual(unknown[0], 404)
        for method, path in (("GET", "/report"), ("GET", "/result"), ("GET", "/report/static/report.css"),
                             ("POST", "/page/brand"), ("POST", "/page/sitecheck"), ("POST", "/workflow/action/check"),
                             ("POST", "/workflow/trigger/subscribe"), ("GET", "/report/unsubscribe")):
            st, body = self.call(method, path, {"x": 1} if method == "POST" else None)
            self.assertEqual(st, 404, path)
            self.assertEqual(json.loads(body)["error"]["code"], "not_found", path)
        self.assertEqual(self.call("GET", "/page/brand")[0], 404)       # not 405: the path does not exist

    def test_page_tick_and_old_routes_are_unchanged(self):
        h = self.view("locA")
        self.assertNotIn("AI-readiness", h)
        self.assertNotIn('id="brand"', h)
        self.assertNotIn("sitecheck", h)
        self.assertEqual(self.call("GET", "/page")[0], 200)
        self.assertIn(page.NOT_IN_HL, self.call("GET", "/page")[1])    # sign-in path as before
        self.assertEqual(self.call("GET", "/health")[0], 200)
        os.environ["GHL_APP_ENABLED"] = "1"
        out = runs.tick(NOW)
        self.assertNotIn("v11", out)
        self.assertEqual(set(out), {"enabled", "started", "skipped_trial", "skipped_free"})
        self.assertEqual(self.mail, [])

    def test_off_means_no_mail_and_no_events_even_with_stored_rows(self):
        os.environ["GHL_APP_ENABLED"] = "1"
        self.store.save_brand("locA", recipient="a@b.test", send_opt_in=True, send_day=1, brand_name="X")
        self.store.add_run("locA", "openai", started_at="2026-11-28T09:00:00+00:00", answers=[A(-1, True, 1)])
        self.store.add_run("locA", "openai", started_at="2026-12-04T09:00:00+00:00", answers=[A(-1, False)])
        runs.tick(NOW)
        self.assertEqual(self.mail, [])
        self.assertEqual(self.store.list_events("locA"), [])

    def test_uninstall_removes_the_new_rows(self):
        self.store.save_brand("locA", recipient="a@b.test")
        self.store.add_event("locA", "k", "share_drop", {})
        self.store.save_subscription("locA", "ai_share_dropped", "https://services.leadconnectorhq.com/x")
        self.store.add_action_result("locA", {"x": 1})
        self.store.delete_location("locA")
        self.assertEqual(self.store.count_rows("locA"), 0)
        self.assertIsNone(self.store.get_brand("locA"))


class TestPanelOn(V11Base):
    def test_pro_panel_shows_report_settings_and_site_check(self):
        self.two_checks()
        h = self.view()
        for want in ("AI-readiness check", 'id="sitecheck"', 'id="brand"', "Email this report every month", "open the report"):
            self.assertIn(want, h)
        self.assertNotRegex(re.sub(r"<[^>]+>", " ", h.split('id="v11"')[1].split("Edit prompts")[0]), FORBIDDEN)

    def test_migration_is_additive(self):
        self.assertEqual(self.store.schema_version(), 6)      # 6 = webhooks_seen


if __name__ == "__main__":
    unittest.main()
