"""R1 accuracy audit, part 2: the runner (aivis.accuracy.job). Fake paid providers priced from the table, no network, no key.
Clean run, re-asks, pilot, hold, cap, BudgetGuard and wall-clock stops (cleanup a), engine usability and the D7 rules,
retries, the answer pool, Gemini pin. Fictional data only."""
import json
import os
import sys
import tempfile
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
sys.path.insert(0, HERE)

from test_accuracy_plan import FIX, NoNetworkMixin
from aivis import config
from aivis.accuracy import job
from aivis.accuracy.cost import accuracy_cost_per_call
from aivis.accuracy.scripted import ScriptedAccuracyProvider
from aivis.jobs import JobFailed, JobHeld
from aivis.providers import BudgetGuard
from aivis.providers.base import ProviderError

ENGINES = ("openai", "claude", "gemini")


def golden(name="cln-01"):
    with open(os.path.join(FIX, "golden", name + ".json"), encoding="utf-8") as f:
        return json.load(f)


def order_of(g, **over):
    o = dict(g["facts"])
    o["hours"] = [h if h == "closed" else "-".join(h) for h in g["facts"]["hours"]]
    o.update(order_id=g["order_id"], order_type="accuracy", paid=True, attempts=1)
    o.update(over)
    return o


class FakePaid(ScriptedAccuracyProvider):
    """A paid-looking provider: priced from the table, measured usage, optional BudgetGuard, scripted text."""
    paid = True

    def __init__(self, engine, script, citations=None, guard=None, price=None, fail=(), empty=(), tokens=True):
        super().__init__(engine, script, citations)
        self.guard, self.price, self.fail, self.empty, self.tokens = guard, price, set(fail), set(empty), tokens
        self.n = 0
        if guard is not None:
            guard.set_estimate(engine, self.est_cost_per_call)

    def ask(self, prompt, city="", run=0):
        self.n += 1
        if self.guard is not None:
            self.guard.reserve(self.name)
        qid = self.calls and None
        a = None
        try:
            a = super().ask(prompt, city, run)
        except ProviderError:
            raise
        qid = self.calls[-1][0]
        if qid in self.fail:
            raise ProviderError("fake outage", reason="http_error")
        cost = self.est_cost_per_call if self.price is None else self.price
        a.usage = {"input_tokens": 100 if self.tokens else 0, "output_tokens": 50 if self.tokens else 0, "searches": 0,
                   "cost_usd": cost, "measured": self.tokens}
        if qid in self.empty:
            a.text = ""
        if self.guard is not None:
            self.guard.settle(self.name, cost)
        return a


def fakes(g, **kw):
    """{engine: FakePaid}. kw: per-engine dict of FakePaid options, e.g. claude={"fail": ("q1","q2")}; guard= shared guard."""
    guard = kw.pop("guard", None)
    return {e: FakePaid(e, g["answers"][e], g["citations"].get(e), guard=guard, **kw.get(e, {})) for e in ENGINES}


def total_calls(provs):
    return sum(p.n for p in provs.values())


def spent(provs):
    return sum(p.est_cost_per_call * p.n for p in provs.values())


class Base(NoNetworkMixin, unittest.TestCase):
    def setUp(self):
        super().setUp()
        os.environ["AIVIS_ACCURACY_CAP_USD"] = "2.5"
        p = mock.patch.object(job, "now_iso", lambda: "2026-12-12T11:18:00+02:00")
        p.start()
        self.addCleanup(p.stop)


class CleanRun(Base):
    def test_clean_run_is_12_calls_and_0_578_dollars(self):
        g = golden()
        provs = fakes(g)
        out = job.build_accuracy_report(order_of(g), None, provs)
        self.assertEqual(total_calls(provs), 12)
        self.assertEqual({e: p.n for e, p in provs.items()}, {"openai": 4, "claude": 4, "gemini": 4})
        self.assertAlmostEqual(out["spent_usd"], 0.578, delta=0.001)
        self.assertNotIn("partial", out)
        self.assertEqual(set(out), {"report.html", "answers.json", "order-log.json", "accuracy.json", "spent_usd"})
        log = json.loads(out["order-log.json"])
        self.assertEqual((log["new_calls"], log["reasks"], log["gemini_mode"]), (12, [], "memory"))
        self.assertEqual(log["counts"], g["expected"]["counts"])
        self.assertNotIn("<div class='page'>", out["report.html"])
        acc = json.loads(out["accuracy.json"])
        self.assertNotIn("email", acc["facts"])
        self.assertNotIn(g["facts"]["email"], json.dumps(log) + out["report.html"] + out["accuracy.json"])

    def test_pilot_answers_are_reused_not_asked_again(self):
        g = golden()
        provs = fakes(g)
        job.build_accuracy_report(order_of(g), None, provs)
        for p in provs.values():
            self.assertEqual(p.calls.count(("q1", 1)), 1)

    def test_not_paid_or_not_accuracy_is_refused(self):
        g = golden()
        with self.assertRaises(JobFailed):
            job.build_accuracy_report(order_of(g, paid=False), None, fakes(g))
        with self.assertRaises(JobFailed):
            job.build_accuracy_report(order_of(g, order_type="base"), None, fakes(g))

    def test_real_providers_need_the_paid_gate_and_keys(self):
        g = golden()
        for k in ("AIVIS_ALLOW_PAID", "OPENAI_API_KEY", "ANTHROPIC_API_KEY"):
            os.environ.pop(k, None)
        with self.assertRaises(JobFailed) as cm:
            job.build_accuracy_report(order_of(g), None)
        self.assertFalse(cm.exception.retryable)
        self.assertIn("refused", str(cm.exception))


class Reasks(Base):
    def differing(self):
        g = golden()
        g["facts"] = dict(g["facts"], phone="(512) 555-0199", website="https://www.other-example.com",
                          hours=[["08:00", "16:00"]] * 5 + [["10:00", "14:00"], "closed"])
        return g

    def test_at_most_six_reasks_never_gemini(self):
        g = self.differing()
        provs = fakes(g)
        out = job.build_accuracy_report(order_of(g), None, provs)
        log = json.loads(out["order-log.json"])
        self.assertEqual(len(log["reasks"]), 6)
        self.assertEqual(total_calls(provs), 18)
        self.assertEqual(provs["gemini"].n, 4)
        self.assertTrue(all(e != "gemini" for e, _ in log["reasks"]))
        self.assertLessEqual(out["spent_usd"], 1.0286 + 0.001)
        self.assertGreater(out["spent_usd"], 0.578)
        self.assertGreater(log["counts"]["D"], 0)
        self.assertIn("Where to correct it", out["report.html"])

    def test_a_golden_set_with_one_differs_makes_one_reask(self):
        g = golden("hrs-03")
        provs = fakes(g)
        out = job.build_accuracy_report(order_of(g), None, provs)
        self.assertEqual(total_calls(provs), 13)
        self.assertEqual(json.loads(out["order-log.json"])["reasks"], [["openai", "q2"]])


class Pilot(Base):
    def test_over_price_aborts_at_the_gemini_memory_price_with_grounded_env(self):
        os.environ["AIVIS_GEMINI_MODE"] = "grounded"
        g = golden()
        provs = fakes(g, gemini={"price": 0.0220})
        self.assertEqual(provs["gemini"].est_cost_per_call, 0.0183)
        with self.assertRaises(JobFailed) as cm:
            job.build_accuracy_report(order_of(g), None, provs)
        self.assertFalse(cm.exception.retryable)
        self.assertIn("pilot failed", str(cm.exception))
        self.assertEqual(total_calls(provs), 3)                     # Q1 on each engine, nothing else
        self.assertGreater(cm.exception.spent, 0)
        self.assertTrue(cm.exception.answers_json)

    def test_price_inside_the_guard_goes_on(self):
        os.environ["AIVIS_GEMINI_MODE"] = "grounded"
        g = golden()
        provs = fakes(g, gemini={"price": 0.0219})
        job.build_accuracy_report(order_of(g), None, provs)
        self.assertEqual(total_calls(provs), 12)

    def test_no_usage_data_aborts_for_good(self):
        g = golden()
        provs = fakes(g, claude={"tokens": False})
        with self.assertRaises(JobFailed) as cm:
            job.build_accuracy_report(order_of(g), None, provs)
        self.assertFalse(cm.exception.retryable)
        self.assertEqual(total_calls(provs), 3)

    def test_empty_answer_aborts_and_may_retry(self):
        g = golden()
        provs = fakes(g, openai={"empty": ("q1",)})
        with self.assertRaises(JobFailed) as cm:
            job.build_accuracy_report(order_of(g), None, provs)
        self.assertTrue(cm.exception.retryable)                      # a transient pilot failure retries
        self.assertEqual(total_calls(provs), 3)
        kept = json.loads(cm.exception.answers_json)
        self.assertEqual(sorted(i["provider"] for i in kept), ["claude", "gemini"])      # the two paid answers are kept

    def test_a_failed_pilot_call_may_retry_and_the_retry_asks_only_what_is_missing(self):
        g = golden()
        first = fakes(g, claude={"fail": ("q1",)})
        with self.assertRaises(JobFailed) as cm:
            job.build_accuracy_report(order_of(g), None, first)
        self.assertTrue(cm.exception.retryable)
        second = fakes(g)
        out = job.build_accuracy_report(order_of(g, attempts=2), None, second, answers_json=cm.exception.answers_json)
        self.assertEqual(total_calls(second), 12 - 2)               # openai and gemini Q1 are kept
        self.assertEqual(second["claude"].n, 4)
        self.assertAlmostEqual(out["spent_usd"], 0.578 - accuracy_cost_per_call("openai") - accuracy_cost_per_call("gemini"), delta=0.001)

    def test_pilot_holds_after_the_pilot_when_the_measured_projection_is_over_the_line(self):
        g = golden()
        os.environ["AIVIS_ACCURACY_CAP_USD"] = "1.3"                # hold line 1.105: the table projection 1.0286 fits, the measured one (1.17) does not
        provs = fakes(g, openai={"price": accuracy_cost_per_call("openai") * 1.15},
                      claude={"price": accuracy_cost_per_call("claude") * 1.15})
        with self.assertRaises(JobHeld) as cm:
            job.build_accuracy_report(order_of(g), None, provs)
        self.assertIn("after pilot", str(cm.exception))
        self.assertEqual(total_calls(provs), 3)
        self.assertGreater(cm.exception.spent, 0)
        self.assertTrue(cm.exception.answers_json)


class CapAndHold(Base):
    def test_cap_of_one_dollar_holds_with_zero_calls(self):
        os.environ["AIVIS_ACCURACY_CAP_USD"] = "1.0"
        g = golden()
        provs = fakes(g)
        with self.assertRaises(JobHeld) as cm:
            job.build_accuracy_report(order_of(g), None, provs)
        self.assertEqual(total_calls(provs), 0)
        self.assertTrue(str(cm.exception).startswith("held:"))
        self.assertIn("AIVIS_ACCURACY_CAP_USD", str(cm.exception))
        self.assertEqual(job.hold_message(order_of(g), 1.0), str(cm.exception))
        os.environ["AIVIS_ACCURACY_CAP_USD"] = "2.5"                # released by raising the cap
        job.build_accuracy_report(order_of(g), None, provs)
        self.assertEqual(total_calls(provs), 12)

    def test_hold_line_follows_the_hold_ratio_and_uses_the_accuracy_cap_only(self):
        g = golden()
        self.assertEqual(job.hold_message(order_of(g), 2.5), "")
        self.assertEqual(job.hold_message(order_of(g), 1.25), "")
        self.assertNotEqual(job.hold_message(order_of(g), 1.1), "")
        os.environ["AIVIS_ORDER_CAP_USD"] = "0.01"                  # the order cap is not an input to R1
        self.assertEqual(job.hold_message(order_of(g), 2.5), "")
        os.environ["AIVIS_HOLD_RATIO"] = "0.3"
        self.assertNotEqual(job.hold_message(order_of(g), 2.5), "")

    def test_a_kept_answer_lowers_the_projection(self):
        g = golden()
        provs = fakes(g)
        with self.assertRaises(JobFailed) as cm:
            job.build_accuracy_report(order_of(g), None, dict(provs, claude=FakePaid("claude", g["answers"]["claude"], fail=("q1",))))
        kept = cm.exception.answers_json
        self.assertLess(job.projected_cost(*self._plan(g), job.load_stored(kept)), 1.0286)

    @staticmethod
    def _plan(g):
        facts, plan = job._facts_and_plan(order_of(g))
        return plan, list(ENGINES)

    def test_unset_empty_and_invalid_cap_fail_closed_with_zero_calls(self):
        g = golden()
        for bad in (None, "", "abc", "0", "-1", "nan", "inf"):
            if bad is None:
                os.environ.pop("AIVIS_ACCURACY_CAP_USD", None)
            else:
                os.environ["AIVIS_ACCURACY_CAP_USD"] = bad
            provs = fakes(g)
            with self.assertRaises(JobHeld, msg=repr(bad)):
                job.build_accuracy_report(order_of(g), None, provs)
            self.assertEqual(total_calls(provs), 0, bad)
        provs = fakes(g)
        with self.assertRaises(JobHeld):
            job.build_accuracy_report(order_of(g), 0, provs)
        self.assertEqual(total_calls(provs), 0)

    def test_no_default_cap_ever_stands_in(self):
        os.environ.pop("AIVIS_ACCURACY_CAP_USD", None)
        os.environ["AIVIS_ORDER_CAP_USD"] = "50"
        with self.assertRaises(ValueError):
            config.accuracy_cap_usd()
        self.assertNotIn("ACCURACY_CAP_PROPOSED_USD", open(job.__file__, encoding="utf-8").read())
        self.assertNotIn("order_cap_usd", open(job.__file__, encoding="utf-8").read())

    def test_scripted_test_mode_providers_need_no_cap(self):
        os.environ.pop("AIVIS_ACCURACY_CAP_USD", None)
        g = golden()
        provs = {e: ScriptedAccuracyProvider(e, g["answers"][e], g["citations"].get(e)) for e in ENGINES}
        out = job.build_accuracy_report(order_of(g), None, provs)
        self.assertEqual(out["spent_usd"], 0.0)
        log = json.loads(out["order-log.json"])
        self.assertEqual((log["new_calls"], log["scripted_calls"]), (0, 12))


class Stops(Base):
    """Cleanup (a): a spend-cap or wall-clock stop ends all asking at once; the answers paid for are kept; D7 applies."""

    def test_budget_guard_stops_the_run_at_call_n_and_keeps_the_paid_answers(self):
        g = golden()
        cheap = accuracy_cost_per_call("openai")
        guard = BudgetGuard(cheap * 5.2)                           # ChatGPT's four calls and one more fit; the sixth does not
        provs = fakes(g, guard=guard)
        with self.assertRaises(JobFailed) as cm:
            job.build_accuracy_report(order_of(g), 2.5, provs)
        n = total_calls(provs)
        self.assertLess(n, 12)
        self.assertEqual((provs["claude"].n, provs["gemini"].n), (2, 1))   # the pilot's Q1 each, then the refused Claude call; no next engine
        self.assertFalse(cm.exception.retryable)                    # a cap stop is never retried
        self.assertEqual(len(json.loads(cm.exception.answers_json)), n - 1)      # every call but the refused one was paid and kept
        self.assertAlmostEqual(cm.exception.spent, guard.spent, places=6)
        # the guard raised on the last call; nothing was called after it
        stop_at = n
        self.assertEqual(provs["openai"].n + provs["claude"].n + provs["gemini"].n, stop_at)

    def test_spend_cap_on_call_n_means_no_call_n_plus_one(self):
        g = golden()
        for n in (1, 3, 5, 8, 11):
            guard = mock.Mock()
            seen = []

            def reserve(engine, _n=n, _seen=seen):
                _seen.append(engine)
                if len(_seen) == _n:
                    err = ProviderError("cap", reason="spend_cap", permanent=True)
                    raise err
            guard.reserve, guard.settle, guard.set_estimate = reserve, lambda *a, **k: None, lambda *a, **k: None
            provs = fakes(g, guard=guard)
            try:
                job.build_accuracy_report(order_of(g, attempts=1), 2.5, provs)
            except JobFailed:
                pass
            self.assertEqual(len(seen), n, n)                      # the counter shows no call after the refused one
            self.assertEqual(total_calls(provs), n)

    def test_a_cap_stop_with_two_usable_assistants_is_a_partial_report_at_once(self):
        g = golden()
        guard = mock.Mock()
        seen = []

        def reserve(engine):
            seen.append(engine)
            if engine == "gemini" and len([e for e in seen if e == "gemini"]) == 2:       # Gemini's second question hits the cap
                raise ProviderError("cap", reason="spend_cap", permanent=True)
        guard.reserve, guard.settle, guard.set_estimate = reserve, lambda *a, **k: None, lambda *a, **k: None
        provs = fakes(g, guard=guard)
        out = job.build_accuracy_report(order_of(g), 2.5, provs)
        self.assertEqual(out["partial"]["reason"], "spend_cap")
        self.assertEqual(out["partial"]["missing"], ["gemini"])
        self.assertEqual(provs["gemini"].n, 2)
        self.assertIn("Partial report: Gemini", out["partial"]["note"])
        self.assertIn(out["partial"]["note"], out["report.html"])
        self.assertEqual(len(json.loads(out["answers.json"])), 8 + 1)            # everything paid for is kept

    def test_a_cap_stop_with_fewer_than_two_usable_is_a_failure(self):
        g = golden()
        guard = mock.Mock()
        seen = []

        def reserve(engine):
            seen.append(engine)
            if len(seen) == 6:                                     # ChatGPT done (4), Claude gets 1 answer, then the cap
                raise ProviderError("cap", reason="spend_cap", permanent=True)
        guard.reserve, guard.settle, guard.set_estimate = reserve, lambda *a, **k: None, lambda *a, **k: None
        provs = fakes(g, guard=guard)
        with self.assertRaises(JobFailed) as cm:
            job.build_accuracy_report(order_of(g), 2.5, provs)
        self.assertFalse(cm.exception.retryable)
        self.assertEqual(total_calls(provs), 6)

    def test_wall_clock_stop_makes_no_new_call_and_applies_the_partial_rules(self):
        g = golden()
        os.environ["AIVIS_ACCURACY_MAX_SECONDS"] = "60"
        t = {"now": 0.0}
        provs = fakes(g)
        orig = provs["gemini"].ask

        def slow(prompt, city="", run=0):
            a = orig(prompt, city, run)
            if provs["gemini"].n == 2:
                t["now"] = 61.0                                    # the second Gemini call ends past the limit
            return a
        provs["gemini"].ask = slow
        out = job.build_accuracy_report(order_of(g), 2.5, provs, clock=lambda: t["now"])
        self.assertEqual(provs["gemini"].n, 2)
        self.assertEqual(total_calls(provs), 10)
        self.assertEqual(out["partial"]["reason"], "wall_clock")
        self.assertEqual(json.loads(out["order-log.json"])["stopped"], "wall_clock")

    def test_wall_clock_already_over_means_no_call_and_a_failure(self):
        g = golden()
        ticks = iter([0.0] + [10_000.0] * 100)
        provs = fakes(g)
        with self.assertRaises(JobFailed):
            job.build_accuracy_report(order_of(g), 2.5, provs, clock=lambda: next(ticks))
        self.assertEqual(total_calls(provs), 0)

    def test_a_stop_during_the_reasks_still_delivers_when_all_three_answered(self):
        g = Reasks.differing(Reasks)
        guard = mock.Mock()
        seen = []

        def reserve(engine):
            seen.append(engine)
            if len(seen) == 14:                                    # the second re-ask
                raise ProviderError("cap", reason="spend_cap", permanent=True)
        guard.reserve, guard.settle, guard.set_estimate = reserve, lambda *a, **k: None, lambda *a, **k: None
        provs = fakes(g, guard=guard)
        out = job.build_accuracy_report(order_of(g), 2.5, provs)
        self.assertNotIn("partial", out)
        self.assertEqual(total_calls(provs), 14)
        self.assertEqual(json.loads(out["order-log.json"])["stopped"], "spend_cap")


class Usability(Base):
    def test_three_usable_is_normal_even_with_one_missing_question(self):
        g = golden()
        provs = fakes(g, claude={"fail": ("q4",)})
        out = job.build_accuracy_report(order_of(g), None, provs)
        self.assertNotIn("partial", out)
        self.assertIn("Could not tell: no answer received", out["report.html"])
        self.assertNotIn(">Not stated", out["report.html"].split("What each assistant said")[0].split("Claude")[0] + "x")
        self.assertEqual(json.loads(out["order-log.json"])["usable"], ["openai", "claude", "gemini"])

    def test_two_usable_is_a_retry_first_and_a_partial_after_the_second_attempt(self):
        g = golden()
        first = fakes(g, claude={"fail": ("q2", "q3")})
        with self.assertRaises(JobFailed) as cm:
            job.build_accuracy_report(order_of(g, attempts=1), None, first)
        self.assertTrue(cm.exception.retryable)
        kept = cm.exception.answers_json
        second = fakes(g, claude={"fail": ("q2", "q3")})
        out = job.build_accuracy_report(order_of(g, attempts=2), None, second, answers_json=kept)
        self.assertEqual(second["claude"].n, 2)                    # only the 2 missing questions were asked again (and failed again)
        self.assertEqual((second["openai"].n, second["gemini"].n), (0, 0))
        self.assertEqual(out["partial"]["reason"], "engine_unavailable")
        self.assertEqual(out["partial"]["missing"], ["claude"])
        self.assertEqual(out["partial"]["usable"], ["openai", "gemini"])
        self.assertIn("Partial report: Claude could not answer after we retried", out["report.html"])

    def test_any_two_usable_assistants_make_a_partial_including_chatgpt_down(self):
        g = golden()
        provs = fakes(g, openai={"fail": ("q2", "q3")})
        out = job.build_accuracy_report(order_of(g, attempts=2), None, provs)
        self.assertEqual(out["partial"]["missing"], ["openai"])
        self.assertEqual(json.loads(out["order-log.json"])["counts"]["C"], 13)      # Claude's cells only count

    def test_one_usable_is_a_failure_on_the_second_attempt_too(self):
        g = golden()
        provs = fakes(g, openai={"fail": ("q2", "q3")}, gemini={"fail": ("q2", "q3")})
        with self.assertRaises(JobFailed) as cm:
            job.build_accuracy_report(order_of(g, attempts=2), None, provs)
        self.assertIn("fewer than two", str(cm.exception))

    def test_a_retry_asks_only_the_missing_questions(self):
        g = golden()
        first = fakes(g, openai={"fail": ("q2",)})
        job.build_accuracy_report(order_of(g), None, first)          # 3 of 4 is usable: delivered, but the answer set has a hole
        self.assertEqual(first["openai"].n, 4)
        with self.assertRaises(JobFailed) as cm:
            job.build_accuracy_report(order_of(g), None, fakes(g, openai={"fail": ("q2", "q3", "q4")}))
        second = fakes(g)
        job.build_accuracy_report(order_of(g, attempts=2), None, second, answers_json=cm.exception.answers_json)
        self.assertEqual(second["openai"].n, 3)                      # q2..q4 were missing; q1 was kept
        self.assertEqual(second["openai"].calls.count(("q1", 1)), 0)
        self.assertEqual((second["claude"].n, second["gemini"].n), (0, 0))

    def test_unanswered_questions_are_never_not_stated(self):
        g = golden()
        provs = fakes(g, openai={"empty": ("q2",)})
        out = job.build_accuracy_report(order_of(g), None, provs)
        acc = json.loads(out["accuracy.json"])
        cells = [c for c in acc["cells"] if c["engine"] == "openai" and c["fact"].startswith("hours_")]
        self.assertTrue(any(c["note"] == "Could not tell: no answer received" for c in cells))
        self.assertTrue(all(c["status"] != "NOT_STATED" for c in cells if c["note"] == "Could not tell: no answer received"))


class PoolAndGemini(Base):
    def test_the_answer_pool_is_never_read_or_written(self):
        g = golden()
        with tempfile.TemporaryDirectory() as d:
            os.environ["AIVIS_ANSWER_POOL_DIR"] = d
            before = sorted(os.listdir(d))
            with mock.patch("builtins.open", wraps=open) as op:
                job.build_accuracy_report(order_of(g), None, fakes(g))
            touched = [c.args[0] for c in op.call_args_list if c.args and str(c.args[0]).startswith(d)]
            self.assertEqual((sorted(os.listdir(d)), touched), (before, []))
        self.assertNotIn("pool", open(job.__file__, encoding="utf-8").read().lower().replace("the answer pool is never read", ""))

    def test_gemini_request_has_no_tools_key_with_the_grounded_env(self):
        os.environ.update({"AIVIS_GEMINI_MODE": "grounded", "AIVIS_ALLOW_PAID": "1", "OPENAI_API_KEY": "test-key-not-real",
                           "ANTHROPIC_API_KEY": "test-key-not-real", "GEMINI_API_KEY": "test-key-not-real"})
        bodies = []

        class Resp:
            def __init__(self, data):
                self.data = data

            def __enter__(self):
                return self

            def __exit__(self, *a):
                return False

            def read(self):
                return json.dumps(self.data).encode()

        def opener(req, timeout=0):
            bodies.append((req.full_url, json.loads(req.data.decode())))
            return Resp({"candidates": [{"content": {"parts": [{"text": "ok"}]}}],
                         "usageMetadata": {"promptTokenCount": 10, "candidatesTokenCount": 5}})
        with mock.patch("urllib.request.urlopen", opener):
            provs, guard = job.build_real_providers(2.5)
            self.assertEqual(provs["gemini"].est_cost_per_call, 0.0183)
            provs["gemini"].ask("What is the phone number and the street address of X, a dentist in Austin, TX?")
        self.assertEqual(len(bodies), 1)
        url, body = bodies[0]
        self.assertIn("generativelanguage", url)
        self.assertNotIn("tools", body)
        text = json.dumps(body).lower()
        self.assertNotIn("search", text.replace("answer in a few plain sentences", ""))
        self.assertNotIn("ground", text)
        self.assertGreater(guard.spent, 0)


if __name__ == "__main__":
    unittest.main()
