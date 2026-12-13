"""CR-AVC-FREEMIUM-B2, Part T: the trend section of /sub/<token>. Stored result.json fixtures only: no engine, no network."""
import json, os, re
from unittest import mock

from monthly_base import BUYER, MonthlyBase, monthly, server
import monthly_trend

PROMPTS = [[f"Question {i}?", "x"] for i in range(20)]
LEAKS = ("Acme Dental", "<script>alert(1)</script>", "alert(1)", "New Co", BUYER, "Question 1?", "gpt", "claude-", "gemini-", "spent", "$2.9")
_TOKEN_PATH = re.compile(r"(/(?:sub|r)/)[A-Za-z0-9_-]{16,}")


def scrub_tokens(page):
    """Blank the random tokens in /sub/<token> and /r/<token> paths, so a token that happens to contain "gpt" is no leak."""
    return _TOKEN_PATH.sub(r"\1TOKEN", page)


def ci(hits, n=20):
    from aivis.score import wilson
    return list(wilson(hits, n))


def result(date, score, hits=(("openai", 5), ("gemini", 5), ("claude", 5)), mode=None, prompts=PROMPTS, names=("Acme Dental",), blank=0):
    mode = mode or {}
    return {"date": date, "prompts": prompts,
            "score": {"score": score, "total_answers": 60, "blank_answers": blank, "competitors": [[n, 3, 0.1] for n in names],
                      "providers": [{"provider": p, "mode": mode.get(p, "model-memory"), "answers": 20, "target_hits": h,
                                     "rate": h / 20, "ci": ci(h)} for p, h in hits]}}


class Trend(MonthlyBase):
    def setUp(self):
        super().setUp()
        monthly_trend.reset()

    def cycles(self, n):
        """n finished cycles (the first one matched to the intake)."""
        oids = [self.first_cycle()]
        for i in range(2, n + 1):
            self.mpay(f"pol_m{i}", reason="subscription_cycle")
            oids.append(self.sub_orders()[i - 1]["order_id"])
        return oids

    def put(self, oid, obj=None, raw=None):
        self.store().put_text(f"reports/{oid}/result.json", raw if raw is not None else json.dumps(obj))

    def page(self):
        st, body, h = self.call("GET", f"/sub/{self.sub()['token']}")
        self.assertEqual(st, 200)
        return body.decode()

    def set_order(self, oid, **kw):
        o = self.store().get(f"orders/{oid}.json")[0]; o.update(kw); self.store().put(f"orders/{oid}.json", o, overwrite=True)

    # 10
    def test_no_finished_month(self):
        self.intake(); self.hook(self.mbody("pol_m1"), "evt-1")
        self.set_order(self.sub_orders()[0]["order_id"], status="queued")
        t = self.page()
        self.assertIn("How your score moved", t)
        self.assertIn("Your first re-check is not finished yet. The first numbers will appear here when it is.", t)

    def test_one_finished_month_is_a_starting_point(self):
        o, = self.cycles(1); self.put(o, result("2026-11-27", 41))
        t = self.page()
        self.assertIn("This is your starting point. The next re-check will show what changed.", t)
        self.assertIn("Score 41 out of 100", t); self.assertIn("named in 5 of 20 answers (range 11% to 47%)", t)
        self.assertNotIn("What changed since last month", t)

    def test_two_months_newest_first_with_a_verdict_and_the_caveats(self):
        a, b = self.cycles(2); self.put(a, result("2026-11-27", 30)); self.put(b, result("2026-12-27", 31))
        t = self.page()
        self.assertLess(t.index("2026-12-27"), t.index("2026-11-27"))
        self.assertIn("What changed since last month", t)
        self.assertEqual(t.count("within normal variation."), 3)
        self.assertIn("Nothing changed beyond normal variation this month.", t)
        self.assertIn("Each re-check asks 20 questions once per assistant, so the ranges are wide. A change inside the range is not proof that anything changed.", t)
        self.assertIn("AI answers change from one ask to the next; this is a measurement, not a ranking and not a prediction.", t)
        self.assertIn('href="/r/', t)

    def test_fourteen_months_show_twelve_and_the_rest_counted(self):
        os.environ["AIVIS_MONTHLY_PLAN_CAP_USD"] = "100"
        for i, o in enumerate(self.cycles(14)):
            self.put(o, result(f"2026-{(i % 12) + 1:02d}-15", 30 + i))
        t = self.page()
        self.assertIn("and 2 earlier months", t)
        self.assertEqual(t.count("out of 100"), 12)

    # 11
    def test_range_verdicts_per_assistant(self):
        a, b = self.cycles(2)
        self.put(a, result("2026-11-27", 20, hits=(("openai", 0), ("gemini", 10), ("claude", 10))))
        self.put(b, result("2026-12-27", 60, hits=(("openai", 12), ("gemini", 10), ("claude", 0))))
        t = self.page()
        self.assertIn("ChatGPT: named more often than last month (the ranges do not overlap).", t)
        self.assertIn("Claude: named less often than last month (the ranges do not overlap).", t)
        self.assertIn("Gemini: within normal variation.", t)
        self.assertNotIn("Nothing changed beyond normal variation", t)

    def test_verdict_function_touching_ranges_are_normal_variation(self):
        self.assertEqual(monthly_trend.verdict({"lo": 0.3, "hi": 0.5}, {"lo": 0.1, "hi": 0.3}), "same")
        self.assertEqual(monthly_trend.verdict({"lo": 0.31, "hi": 0.5}, {"lo": 0.1, "hi": 0.3}), "more")
        self.assertEqual(monthly_trend.verdict({"lo": 0.1, "hi": 0.29}, {"lo": 0.3, "hi": 0.5}), "less")
        self.assertEqual(monthly_trend.verdict({"lo": 0.1, "hi": 0.3}, {"lo": 0.3, "hi": 0.5}), "same")

    # 12
    def not_comparable(self, new, old=None, **order):
        a, b = self.cycles(2)
        self.put(a, old or result("2026-11-27", 30)); self.put(b, new)
        if order:
            self.set_order(order.pop("which") == "a" and a or b, **order)
        t = self.page()
        self.assertNotIn("named more often", t); self.assertNotIn("named less often", t); self.assertNotIn("within normal variation.", t)
        self.assertNotIn("Nothing changed", t)
        self.assertEqual(t.count("out of 100"), 2)
        return t

    def test_not_comparable_when_either_month_is_partial(self):
        a, b = self.cycles(2)
        self.put(a, result("2026-11-27", 30)); self.put(b, result("2026-12-27", 31))
        for which, oid, other in (("previous month", a, b), ("this month", b, a)):
            with self.subTest(partial=which):
                monthly_trend.reset()
                self.set_order(other, partial=False)
                self.set_order(oid, partial=True)
                t = self.page()
                self.assertIn("one of these months stopped early because of the spending limit", t)
                for gone in ("named more often", "named less often", "within normal variation.", "Nothing changed"):
                    self.assertNotIn(gone, t)
                self.assertEqual(t.count("out of 100"), 2)

    def test_not_comparable_a_different_set_of_assistants(self):
        self.assertIn("different assistants", self.not_comparable(result("2026-12-27", 31, hits=(("openai", 5), ("gemini", 5)))))

    def test_not_comparable_a_mode_changed(self):
        t = self.not_comparable(result("2026-12-27", 31, mode={"gemini": "web-search"}))
        self.assertIn("Gemini was answered with web search one month and from the model&#x27;s memory the other", t)

    def test_not_comparable_different_questions(self):
        t = self.not_comparable(result("2026-12-27", 31, prompts=PROMPTS[:19] + [["Another?", "x"]]))
        self.assertIn("the 20 questions changed, so the two months are not directly comparable", t)

    # 13
    def test_other_states_are_not_in_the_trend_and_a_bad_file_is_not_available(self):
        a, b, c, d, e = self.cycles(5)
        self.put(a, result("2026-08-27", 30)); self.put(b, raw="{not json"); self.put(d, result("2026-10-27", 30))
        self.set_order(c, status="failed"); self.set_order(e, status="running")
        t = self.page()
        self.assertEqual(t.count("out of 100"), 2); self.assertIn("numbers not available", t)
        self.assertIn("a person is looking at it", t); self.assertIn("being prepared", t)
        for broken in ('{"date": "x"}', "", "[]", '{"date":"2026-01-01","prompts":[],"score":{"score":150,"providers":[]}}'):
            monthly_trend.reset(); self.put(b, raw=broken)
            self.assertIn("numbers not available", self.page())
        self.refund("pol_m2")
        self.assertEqual(self.page().count("out of 100"), 2)

    # 14
    def test_no_business_name_email_cost_or_prompt_text_and_everything_escaped(self):
        a, b = self.cycles(2)
        names = ("Acme Dental", "<script>alert(1)</script>")
        self.put(a, result("2026-11-27", 30, names=names)); self.put(b, result("2026-12-27", 31, names=names + ("New Co",)))
        st, body, h = self.call("GET", f"/sub/{self.sub()['token']}")
        t = scrub_tokens(body.decode())
        for bad in LEAKS:
            self.assertNotIn(bad, t)
        self.assertIn("Other businesses named: 3 this month, 2 last month; 1 are new and 0 no longer appear. The names are in each report.", t)
        self.assertIn("noindex", h["X-Robots-Tag"]); self.assertEqual(h["Cache-Control"], "no-store")
        self.assertEqual(h["Referrer-Policy"], "no-referrer")
        self.assertEqual(self.call("GET", "/sub/" + "A" * 22)[0], 404)

    def test_a_token_with_gpt_in_it_is_no_leak_but_page_copy_still_is(self):
        a, b = self.cycles(2); self.put(a, result("2026-11-27", 30)); self.put(b, result("2026-12-27", 31))
        t = self.page().replace(self.sub()["token"], "OHkF_iJWt2gpt-6R2m9ceg")
        self.assertIn("/sub/OHkF_iJWt2gpt-6R2m9ceg/unsubscribe", t)
        clean = scrub_tokens(t)
        for bad in LEAKS:
            self.assertNotIn(bad, clean)
        for leak in ("gpt-4o", "Acme Dental", "spent $2.90"):
            self.assertIn(leak, scrub_tokens(t.replace("How your score moved", "How your score moved " + leak)))
        self.assertIn("gpt", scrub_tokens('<a href="/sub/x">gpt</a> <script>{"m":"gpt"}</script>'))

    def test_the_31st_request_a_minute_is_429(self):
        self.first_cycle(); tok = self.sub()["token"]
        codes = [self.call("GET", f"/sub/{tok}")[0] for _ in range(31)]
        self.assertEqual((codes[29], codes[30]), (200, 429))

    # 15
    def test_a_second_view_reads_no_result_json(self):
        a, b = self.cycles(2); self.put(a, result("2026-11-27", 30)); self.put(b, result("2026-12-27", 31))
        self.page()
        calls = []
        real = server.Store.get_text
        with mock.patch.object(server.Store, "get_text", lambda s, p: (calls.append(p), real(s, p))[1]):
            self.page()
        self.assertEqual([c for c in calls if c.endswith("result.json")], [])

    def test_the_memo_is_bounded(self):
        for i in range(monthly_trend.MEMO_MAX + 5):
            monthly_trend._MEMO[(i, i)] = None
        o = self.cycles(1)[0]; self.put(o, result("2026-11-27", 30)); self.page()
        self.assertLessEqual(len(monthly_trend._MEMO), monthly_trend.MEMO_MAX)

    def test_the_trend_module_imports_no_engine_or_free_check_code(self):
        import inspect
        src = inspect.getsource(monthly_trend) + inspect.getsource(monthly)
        for banned in ("free_caps", "free_config", "findings"):
            self.assertNotIn("import " + banned, src); self.assertNotIn("from " + banned, src)
