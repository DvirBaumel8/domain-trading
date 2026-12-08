"""CR-avc-cost-control-c1 (a paid order always fits its cap) + the two cap modes + partial delivery + save-on-any-exception.
No engine call and no socket: fake engines that share a BudgetGuard like the paid providers (the same FakeEngine as
test_cost_control.py) or the `fake_apis` opener. CI runs this under --disable-socket (see TestNoPaidCall).

(a) hold gate       TestHoldGate          (b) a cap that fits   TestCapThatFits       (c) no paid call   TestNoPaidCall
customer mode       TestCustomerMode      operator mode         TestOperatorMode      cap is config      TestCapIsConfig
partial (F)         TestPartial           any exception         TestSavesOnAnyException
"""
import contextlib
import io
import json
import os
import pathlib
import re
import sys
import tempfile
import unittest
import urllib.request
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
sys.path.insert(0, HERE)

import fake_apis
from test_cost_control import CITY, KEYS, NICHE, ROSTER, FakeEngine, _first_prompt, _order
from aivis import config, jobs, signals
from aivis.__main__ import main as cli_main
from aivis.order import (CapExceeded, FreshPaidNotApproved, OrderError, OrderHeld, TIERS, estimate_cost, run_order)
from aivis.providers import BudgetGuard
from aivis.report_pro import render

ROOT = pathlib.Path(HERE).resolve().parents[2]
RALEIGH = dict(config.PAID_COST_PER_CALL)                       # the measured table: what one answer really costs
ENGINES = config.PAID_ENGINES
CAP_ENV = ("AIVIS_ORDER_CAP_USD", "AIVIS_HOLD_RATIO")


@contextlib.contextmanager
def env(**kw):
    """The cap and ratio env of one block: unset unless given."""
    saved = {k: os.environ.get(k) for k in CAP_ENV}
    for k in CAP_ENV:
        os.environ.pop(k, None)
    os.environ.update({k: str(v) for k, v in kw.items()})
    try:
        yield
    finally:
        for k, v in saved.items():
            os.environ.pop(k, None)
            if v is not None:
                os.environ[k] = v


def raleigh(guard, scale=1.0, est=None):
    """Three fake engines whose real cost per call is the measured table (x scale); est = what the config says."""
    return [FakeEngine(e, guard, est=(est or RALEIGH)[e], real=RALEIGH[e] * scale) for e in ENGINES]


def calls(engines):
    return sum(len(e.calls) for e in engines)


def paint(res, **kw):
    return render(res, sample=False, **kw)


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)

    def run_paid(self, order, engines, **kw):
        kw.setdefault("render", paint)
        return run_order(order, mode="paid", out_dir=self.tmp.name, providers=engines, roster=ROSTER, **kw)

    def read(self, oid, name):
        with open(os.path.join(self.tmp.name, oid, name), encoding="utf-8") as f:
            return json.load(f)

    def exists(self, oid, name):
        return os.path.exists(os.path.join(self.tmp.name, oid, name))

    def customer(self, oid, engines, **kw):
        return self.run_paid(_order(oid, engines=ENGINES), engines, purpose="customer_order", **kw)


# ------------------------------------------------------------------ (a) the projection and the hold
class TestHoldGate(Base):
    def test_projection_is_the_raleigh_14_32(self):
        o = _order("A-1", engines=ENGINES)
        self.assertAlmostEqual(estimate_cost(o), 14.87, delta=0.05)
        self.assertAlmostEqual(config.project_cost(ENGINES, 30, 2), 60 * sum(RALEIGH.values()), places=3)
        self.assertEqual(RALEIGH, {"openai": 0.0751, "gemini": 0.1217, "claude": 0.0511})

    def test_a_12_dollar_cap_holds_run_order_with_zero_calls(self):
        g = BudgetGuard(12.0)
        es = raleigh(g)
        with env(AIVIS_ORDER_CAP_USD=12), self.assertRaises(OrderHeld) as cm:
            self.customer("A-2", es)
        self.assertEqual(calls(es), 0)
        self.assertEqual(g.spent, 0.0)
        e = cm.exception
        self.assertAlmostEqual(e.projected, 14.87, delta=0.05)
        self.assertEqual((e.cap, e.ratio, e.engines, e.after_pilot), (12.0, 0.85, list(ENGINES), False))
        log = self.read("A-2", "order-log.json")
        self.assertEqual(log["spent_usd"], 0.0)
        h = log["held"]
        self.assertEqual((h["cap_usd"], h["ratio"], h["hold_at_usd"]), (12.0, 0.85, 10.2))
        self.assertAlmostEqual(h["projected_usd"], 14.87, delta=0.05)
        self.assertIn("reason", h)
        self.assertFalse(self.exists("A-2", "report.html"))

    def test_the_hold_comes_before_the_pilot_and_before_the_providers_are_built(self):
        with env(AIVIS_ORDER_CAP_USD=12), mock.patch("aivis.order.build_providers") as bp, \
                mock.patch("aivis.order.run_pilot") as rp, self.assertRaises(OrderHeld):
            run_order(_order("A-2b", engines=ENGINES), mode="paid", out_dir=self.tmp.name, purpose="customer_order")
        bp.assert_not_called()
        rp.assert_not_called()

    def test_the_message_is_plain(self):
        with env(AIVIS_ORDER_CAP_USD=12), self.assertRaises(OrderHeld) as cm:
            self.customer("A-2c", raleigh(BudgetGuard(12)))
        self.assertIn("held: projected $14.87 is over 85% of the $12.00 cap", str(cm.exception))

    def test_a_hold_does_not_wipe_stored_answers(self):
        g = BudgetGuard(1.0)
        e = FakeEngine("openai", g, est=0.0125, real=0.0625)
        self.run_paid(_order("A-2e"), [e], cap_usd=1.0, approved_fresh_paid=True, pilot=False)
        self.assertEqual(len(self.read("A-2e", "answers.json")), 16)
        with env(AIVIS_ORDER_CAP_USD=1), self.assertRaises(OrderHeld):
            self.run_paid(_order("A-2e"), [FakeEngine("openai", BudgetGuard(1.0), est=0.05, real=0.05)],
                          purpose="customer_order")
        self.assertEqual(len(self.read("A-2e", "answers.json")), 16)        # a hold never touches paid answers

    def test_held_through_jobs_build_report(self):
        g = BudgetGuard(12.0)
        es = raleigh(g)
        o = {**vars(_order("A-3", engines=ENGINES))}
        with env(), self.assertRaises(jobs.JobHeld) as cm:
            jobs.build_report(o, 12.0, roster_fn=lambda t, c, s: [], providers=es)
        e = cm.exception
        self.assertIsInstance(e, jobs.JobFailed)
        self.assertEqual((e.spent, e.retryable, e.held), (0.0, False, True))
        self.assertTrue(str(e).startswith("held: projected $14.87 is over 85% of the $12.00 cap"), str(e))
        self.assertEqual(calls(es), 0)

    def test_hold_message_matches_the_gate(self):
        o = {**vars(_order("A-3b", engines=ENGINES))}
        with env():
            self.assertTrue(jobs.hold_message(o, 12.0).startswith("held: projected $14.87 is over 85% of the $12.00 cap"))
            self.assertEqual(jobs.hold_message(o, 18.0), "")
            self.assertEqual(jobs.hold_message(o, 12.0, json.dumps(
                [{"provider": e, "text": "x"} for e in ENGINES for _ in range(60)])), "")      # all stored: nothing to ask

    def test_a_cap_below_the_old_precheck_is_the_same_hold_type(self):
        env_keys = {k: "FAKE" for k in KEYS}
        env_keys["AIVIS_ALLOW_PAID"] = "1"
        from aivis.order import build_providers
        with mock.patch.dict(os.environ, env_keys), self.assertRaises(OrderHeld):
            build_providers(_order("A-4", engines=ENGINES), "paid", 14.0)       # projection over the cap itself: backstop


# ------------------------------------------------------------------ (b) a cap that fits runs to the end
class TestCapThatFits(Base):
    def test_cap_18_runs_the_whole_order_with_180_calls(self):
        g = BudgetGuard(18.0)
        es = raleigh(g)
        with env(AIVIS_ORDER_CAP_USD=18):
            res, log = self.customer("B-1", es)
        self.assertEqual(calls(es), 180)                                    # 30 x 2 x 3; the pilot's 3 are among them
        for e in es:
            self.assertEqual(len(set(e.calls)), 60, e.name)                 # no duplicate call
            self.assertEqual(e.calls[0], (_first_prompt(), 0))              # the pilot: prompt 1, repeat 0
        self.assertAlmostEqual(log["spent_usd"], 14.87, delta=0.01)
        self.assertNotIn("partial", log)
        self.assertEqual(res.score.total_answers, 180)
        for name in ("report.html", "answers.json", "order-log.json"):
            self.assertTrue(self.exists("B-1", name), name)
        self.assertNotIn("Partial report", open(os.path.join(self.tmp.name, "B-1", "report.html"), encoding="utf-8").read())
        self.assertEqual(log["pilot"]["go"], True)
        self.assertLessEqual(log["spent_usd"], 18.0)

    def test_the_boundary_is_strictly_over(self):
        for cap, runs in ((12.0, True), (11.98, False)):                    # hold line 6.00 at ratio 0.5; projection 6.00
            with self.subTest(cap=cap):
                g = BudgetGuard(cap)
                e = FakeEngine("openai", g, est=0.1, real=0.1)
                with env(AIVIS_ORDER_CAP_USD=cap, AIVIS_HOLD_RATIO=0.5):
                    if runs:
                        self.run_paid(_order("B-2a"), [e], purpose="customer_order")
                        self.assertEqual(len(e.calls), 60)
                    else:
                        with self.assertRaises(OrderHeld):
                            self.run_paid(_order("B-2b"), [e], purpose="customer_order")
                        self.assertEqual(len(e.calls), 0)

    def test_hold_ratio_1_with_a_15_dollar_cap_runs(self):
        g = BudgetGuard(15.0)
        es = raleigh(g)
        with env(AIVIS_ORDER_CAP_USD=15, AIVIS_HOLD_RATIO=1.0):
            _, log = self.customer("B-3", es)
        self.assertEqual(calls(es), 180)
        self.assertAlmostEqual(log["spent_usd"], 14.87, delta=0.01)
        with env(AIVIS_ORDER_CAP_USD=15), self.assertRaises(OrderHeld):    # default ratio: 15 x 0.85 = 12.75 < 14.87
            self.customer("B-3b", raleigh(BudgetGuard(15)))

    def test_invalid_hold_ratio_fails_closed(self):
        for bad in ("0", "1.5", "abc", "-1"):
            with self.subTest(bad=bad), env(AIVIS_ORDER_CAP_USD=18, AIVIS_HOLD_RATIO=bad):
                es = raleigh(BudgetGuard(18))
                with self.assertRaises(OrderError):
                    self.customer("B-4", es)
                self.assertEqual(calls(es), 0)


# ------------------------------------------------------------------ (c) no test makes a paid call
class TestNoPaidCall(unittest.TestCase):
    def test_ci_runs_both_suites_with_sockets_disabled(self):
        wf = ROOT / ".github" / "workflows" / "avc-tests.yml"
        if not wf.exists():
            self.skipTest("workflow file not in this checkout")
        text = wf.read_text(encoding="utf-8")
        self.assertEqual(len(re.findall(r"--disable-socket", text)), 2)        # tests/ and engine/tests/: the existing guard

    def test_no_test_module_uses_an_unpatched_urlopen_for_a_paid_engine(self):
        bad = []
        for d in (pathlib.Path(HERE), pathlib.Path(HERE).parent.parent / "tests"):
            for f in d.glob("test_*.py"):
                src = f.read_text(encoding="utf-8")
                if re.search(r"from urllib\.request import[^\n]*\burlopen\b", src) or \
                        re.search(r"fake_apis\.REAL_URLOPEN\s*\(", src):
                    bad.append(f.name)
        self.assertEqual(bad, [])

    def test_a_real_engine_run_here_goes_through_the_fake_opener_only(self):
        seen = []

        def opener(req, timeout=None, *a, **k):
            seen.append(req.full_url.split("/")[2])
            return fake_apis.fake_urlopen(req, timeout)
        fake_apis.POOLS["cur"] = ROSTER
        fake_apis.TARGET["name"] = "DrainMaster"
        with mock.patch.dict(os.environ, {**{k: "FAKE" for k in KEYS}, "AIVIS_ALLOW_PAID": "1"}), \
                mock.patch.object(urllib.request, "urlopen", opener), mock.patch.object(signals, "fetch_and_analyze"), \
                tempfile.TemporaryDirectory() as d, env():
            run_order(_order("C-1", plan="lean", engines=("openai",)), mode="paid", out_dir=d, roster=ROSTER,
                      cap_usd=5.0, approved_fresh_paid=True)
        self.assertEqual(set(seen), {"api.openai.com"})


# ------------------------------------------------------------------ cap is config, read at call time
class TestCapIsConfig(Base):
    def test_changing_the_env_changes_the_gate_in_run_order_without_a_reload(self):
        with env(AIVIS_ORDER_CAP_USD=12), self.assertRaises(OrderHeld):
            self.customer("D-1", raleigh(BudgetGuard(12)))
        with env(AIVIS_ORDER_CAP_USD=18):
            es = raleigh(BudgetGuard(18))
            self.customer("D-1", es)
            self.assertEqual(calls(es), 180)

    def test_changing_the_env_changes_the_gate_in_jobs(self):
        o = {**vars(_order("D-2", engines=ENGINES))}
        with env(AIVIS_ORDER_CAP_USD=12):
            self.assertEqual(jobs.order_cap_usd(), 12.0)
            with self.assertRaises(jobs.JobHeld):
                jobs.build_report(o, jobs.order_cap_usd(), roster_fn=lambda t, c, s: [], providers=raleigh(BudgetGuard(12)))
        with env(AIVIS_ORDER_CAP_USD=18):
            self.assertEqual(jobs.order_cap_usd(), 18.0)
            files = jobs.build_report(o, jobs.order_cap_usd(), roster_fn=lambda t, c, s: [],
                                      providers=raleigh(BudgetGuard(18)))
            self.assertAlmostEqual(files["spent_usd"], 14.87, delta=0.01)
        with env():
            self.assertEqual(jobs.order_cap_usd(), config.DEFAULT_ORDER_CAP_USD)

    def test_an_invalid_or_non_positive_cap_fails_closed(self):
        for bad in ("0", "-3", "abc"):
            with self.subTest(bad=bad), env(AIVIS_ORDER_CAP_USD=bad):
                with self.assertRaises(jobs.JobFailed) as cm:
                    jobs.order_cap_usd()
                self.assertFalse(cm.exception.retryable)
                es = raleigh(BudgetGuard(5))
                with self.assertRaises(OrderError):
                    self.customer("D-3", es)
                self.assertEqual(calls(es), 0)

    def test_no_cap_or_ratio_literal_outside_config_and_tests(self):
        root = pathlib.Path(HERE).parent / "aivis", pathlib.Path(HERE).parents[1] / "site"
        lit = re.compile(r"(?<![\w.$])(12(\.0+)?|18(\.0+)?)(?![\w.])")
        ratio = re.compile(r"(?<![\w.])0\.85(?![\w])")
        bad = []
        for d in root:
            for f in sorted(d.glob("*.py")):
                if f.name == "config.py":
                    continue
                for i, line in enumerate(f.read_text(encoding="utf-8").splitlines(), 1):
                    if ratio.search(line) or (lit.search(line) and re.search(r"cap|usd", line, re.I)):
                        bad.append(f"{f.name}:{i}: {line.strip()[:80]}")
        self.assertEqual(bad, [])

    def test_the_old_default_is_gone(self):
        from aivis import order
        self.assertFalse(hasattr(config, "DEFAULT_CAP_USD"))
        self.assertFalse(hasattr(order, "DEFAULT_CAP_USD"))


# ------------------------------------------------------------------ cap mode 1: paid customer orders
class TestCustomerMode(Base):
    def test_default_cap_18_and_hold_line_15_30(self):
        with env():
            self.assertEqual(config.order_cap_usd(), 18.0)
            self.assertEqual(config.hold_ratio(), 0.85)
            self.assertAlmostEqual(config.hold_at(config.order_cap_usd()), 15.30, places=6)
        with env(AIVIS_ORDER_CAP_USD=20, AIVIS_HOLD_RATIO=0.5):
            self.assertEqual((config.order_cap_usd(), config.hold_at(20)), (20.0, 10.0))

    def test_the_raleigh_order_completes_at_the_default_cap(self):
        g = BudgetGuard(18)
        es = raleigh(g)
        with env():
            _, log = self.customer("E-1", es)
        self.assertEqual(calls(es), 180)
        self.assertAlmostEqual(log["spent_usd"], 14.87, delta=0.01)
        self.assertEqual((log["cap_usd"], log["purpose"]), (18.0, "customer_order"))

    def test_12_holds_it_and_hold_ratio_1_with_a_cap_above_the_projection_runs(self):
        with env(AIVIS_ORDER_CAP_USD=12):
            es = raleigh(BudgetGuard(12))
            with self.assertRaises(OrderHeld):
                self.customer("E-2", es)
            self.assertEqual(calls(es), 0)
        with env(AIVIS_ORDER_CAP_USD=14.9, AIVIS_HOLD_RATIO=1.0):
            es = raleigh(BudgetGuard(14.9))
            self.customer("E-2b", es)
            self.assertEqual(calls(es), 180)

    def test_an_order_that_is_not_paid_is_refused_in_customer_mode(self):
        es = raleigh(BudgetGuard(18))
        with env(), self.assertRaises(OrderError) as cm:
            self.run_paid(_order("E-3", engines=ENGINES, paid=False), es, purpose="customer_order", unpaid_override=True)
        self.assertIn("not marked paid", str(cm.exception))
        self.assertEqual(calls(es), 0)

    def test_jobs_requires_paid_true(self):
        o = {**vars(_order("E-4", engines=ENGINES)), "paid": False}
        with self.assertRaises(jobs.JobFailed):
            jobs.build_report(o, 18.0, roster_fn=lambda t, c, s: [], providers=raleigh(BudgetGuard(18)))


# ------------------------------------------------------------------ cap mode 2: everything else is $0
class TestOperatorMode(Base):
    def stored_half(self, oid):
        g = BudgetGuard(1.0)
        self.run_paid(_order(oid), [FakeEngine("openai", g, est=0.0125, real=0.0625)], cap_usd=1.0,
                      approved_fresh_paid=True, pilot=False)
        self.assertEqual(len(self.read(oid, "answers.json")), 16)

    def test_default_cap_is_zero_and_a_fresh_paid_call_is_refused(self):
        g = BudgetGuard(18)
        es = raleigh(g)
        with env(AIVIS_ORDER_CAP_USD=18), self.assertRaises(FreshPaidNotApproved) as cm:
            self.run_paid(_order("F-1", engines=ENGINES), es)               # purpose defaults to "operator"
        self.assertEqual((cm.exception.reason, calls(es), g.spent), ("fresh_paid_not_approved", 0, 0.0))
        self.assertIsInstance(cm.exception, OrderError)

    def test_a_cap_without_approval_is_not_a_budget(self):
        es = raleigh(BudgetGuard(18))
        with self.assertRaises(FreshPaidNotApproved):
            self.run_paid(_order("F-1b", engines=ENGINES), es, cap_usd=18.0)
        self.assertEqual(calls(es), 0)

    def test_the_env_cap_gives_an_operator_run_no_budget(self):
        es = raleigh(BudgetGuard(5))
        with env(AIVIS_ORDER_CAP_USD=5):
            with self.assertRaises(FreshPaidNotApproved):
                self.run_paid(_order("F-2", engines=ENGINES), es)
            with self.assertRaises(OrderError):                             # approved but no explicit cap: not taken from env
                self.run_paid(_order("F-2b", engines=ENGINES), es, approved_fresh_paid=True)
        self.assertEqual(calls(es), 0)

    def test_approval_needs_an_explicit_cap_above_zero(self):
        for cap in (None, 0, 0.0, -1):
            with self.subTest(cap=cap):
                es = raleigh(BudgetGuard(5))
                with self.assertRaises(OrderError):
                    self.run_paid(_order("F-3", engines=ENGINES), es, approved_fresh_paid=True, cap_usd=cap)
                self.assertEqual(calls(es), 0)

    def test_cli_order_paid_without_approval_exits_2_naming_the_flags(self):
        d = tempfile.mkdtemp()
        intake = os.path.join(d, "intake.json")
        json.dump({"order_id": "F-CLI", "business_name": "DrainMaster", "city": CITY, "niche": NICHE, "plan": "check",
                   "paid": True}, open(intake, "w"))
        fake_apis.CALLS.clear()
        out, err = io.StringIO(), io.StringIO()
        with mock.patch.dict(os.environ, {**{k: "FAKE" for k in KEYS}, "AIVIS_ALLOW_PAID": "1", "AIVIS_ORDER_CAP_USD": "18"}), \
                mock.patch.object(urllib.request, "urlopen", fake_apis.fake_urlopen), \
                mock.patch.object(signals, "fetch_and_analyze"), contextlib.redirect_stdout(out), \
                contextlib.redirect_stderr(err), self.assertRaises(SystemExit) as cm:
            cli_main(["order", "--intake", intake, "--mode", "paid", "--roster", os.path.join(
                HERE, "fixtures", "raleigh", "roster-anon.csv"), "--out", d])
        self.assertEqual(cm.exception.code, 2)
        self.assertIn("--approve-fresh-paid", err.getvalue())
        self.assertIn("--cap", err.getvalue())
        self.assertEqual(fake_apis.CALLS, [])

    def test_cli_dry_run_prints_projected_cap_hold_at_and_the_verdict(self):
        d = tempfile.mkdtemp()
        intake = os.path.join(d, "intake.json")
        json.dump({"order_id": "F-DRY", "business_name": "DrainMaster", "city": CITY, "niche": NICHE, "plan": "check"},
                  open(intake, "w"))
        for cap, word in (("18", "GO"), ("12", "HOLD")):
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                cli_main(["order", "--intake", intake, "--mode", "paid", "--dry-run", "--cap", cap, "--out", d])
            first = out.getvalue().splitlines()[0]
            self.assertIn("projected $14.87", first)
            self.assertIn(f"cap ${float(cap):.2f}", first)
            self.assertIn(f"hold_at ${float(cap) * 0.85:.2f}", first)
            self.assertTrue(first.endswith(word), first)

    def test_cli_cost_prints_the_table_and_the_verdict(self):
        out = io.StringIO()
        with env(), contextlib.redirect_stdout(out):
            cli_main(["cost", "--prompts", "30", "--repeats", "2"])
        text = out.getvalue()
        for e in ENGINES:
            self.assertIn(e, text)
        self.assertIn("TOTAL per audit: $14.87", text)
        self.assertIn("hold line $15.30: GO", text)

    def test_smoke_without_approval_makes_no_call(self):
        from aivis.smoke import run_smoke
        fake_apis.CALLS.clear()
        with mock.patch.dict(os.environ, {"AIVIS_ALLOW_PAID": "1", **{k: "FAKE" for k in KEYS}}):
            rows = run_smoke(opener=fake_apis.fake_urlopen)
        self.assertEqual(fake_apis.CALLS, [])
        self.assertTrue(all(not r["ok"] and "--approve-fresh-paid" in r["error"] for r in rows))

    def test_reuse_works_at_zero_with_the_default_cap(self):
        g = BudgetGuard(20)
        self.run_paid(_order("G-1", engines=("openai",)), [FakeEngine("openai", g, est=0.05, real=0.05)],
                      cap_usd=20.0, approved_fresh_paid=True)
        e = FakeEngine("openai", BudgetGuard(0), est=0.05, real=0.05)
        res, log = self.run_paid(_order("G-1", engines=("openai",)), [e])    # operator, no cap, no approval
        self.assertEqual((len(e.calls), log["new_calls"], log["spent_usd"], log["cap_usd"]), (0, 0, 0.0, 0.0))
        self.assertEqual((res.score.total_answers, log["reused_answers"]), (60, 60))
        self.assertTrue(self.exists("G-1", "report.html"))

    def test_reuse_needs_no_key_and_no_providers(self):
        fake_apis.POOLS["cur"] = ROSTER
        fake_apis.TARGET["name"] = "DrainMaster"
        with mock.patch.dict(os.environ, {**{k: "FAKE" for k in KEYS}, "AIVIS_ALLOW_PAID": "1"}), \
                mock.patch.object(urllib.request, "urlopen", fake_apis.fake_urlopen), mock.patch.object(signals, "fetch_and_analyze"):
            self.run_paid(_order("G-2", plan="lean", engines=("openai",)), None, cap_usd=5.0, approved_fresh_paid=True)
        clean = {k: v for k, v in os.environ.items() if k not in KEYS and k != "AIVIS_ALLOW_PAID"}
        fake_apis.CALLS.clear()
        with mock.patch.dict(os.environ, clean, clear=True):
            res, log = self.run_paid(_order("G-2", plan="lean", engines=("openai",)), None)
        self.assertEqual((log["new_calls"], log["spent_usd"], fake_apis.CALLS), (0, 0.0, []))
        self.assertEqual(res.score.total_answers, 20)

    def test_half_stored_without_approval_raises_and_calls_nothing(self):
        self.stored_half("G-3")
        e = FakeEngine("openai", BudgetGuard(0), est=0.05, real=0.05)
        with self.assertRaises(FreshPaidNotApproved):
            self.run_paid(_order("G-3"), [e])
        self.assertEqual(len(e.calls), 0)
        self.assertEqual(len(self.read("G-3", "answers.json")), 16)

    def test_approved_run_is_pilot_first_and_within_its_own_cap(self):
        with mock.patch.dict(TIERS, {"check": (5, 1)}), env():
            g = BudgetGuard(2.0)
            a, b = FakeEngine("openai", g, est=0.05, real=0.05), FakeEngine("claude", g, est=0.05, real=0.05)
            _, log = self.run_paid(_order("H-1", engines=("openai", "claude")), [a, b], approved_fresh_paid=True,
                                   cap_usd=2.0)
            self.assertEqual((a.calls[0], b.calls[0]), ((_first_prompt(), 0), (_first_prompt(), 0)))
            self.assertEqual(len(a.calls) + len(b.calls), 10)
            self.assertLessEqual(log["spent_usd"], 2.0)
            self.assertAlmostEqual(log["spent_usd"], 0.5, places=4)
            self.assertEqual((log["cap_usd"], log["purpose"]), (2.0, "operator"))

    def test_an_approved_cap_below_the_projection_holds_with_zero_calls(self):
        with mock.patch.dict(TIERS, {"check": (5, 1)}), env():
            es = [FakeEngine("openai", BudgetGuard(0.4), est=0.05, real=0.05)]
            with self.assertRaises(OrderHeld):                              # projected 0.25 > 0.85 x 0.20
                self.run_paid(_order("H-2"), es, approved_fresh_paid=True, cap_usd=0.20)
            self.assertEqual(len(es[0].calls), 0)

    def test_the_18_dollar_default_is_not_used_by_an_approved_operator_run(self):
        with env():
            es = raleigh(BudgetGuard(2.0))
            with self.assertRaises(OrderHeld):                              # 14.87 > 0.85 x 2.00, while $18 would run it
                self.run_paid(_order("H-3", engines=ENGINES), es, approved_fresh_paid=True, cap_usd=2.0)
            self.assertEqual(calls(es), 0)
            es = raleigh(BudgetGuard(18))
            self.customer("H-3b", es)
            self.assertEqual(calls(es), 180)

    def test_dry_run_pilot_needs_approval_and_a_cap(self):
        from aivis.order import run_pilot_only
        with self.assertRaises(FreshPaidNotApproved):
            run_pilot_only(_order("H-4", engines=ENGINES), cap_usd=18.0, providers=raleigh(BudgetGuard(18)))
        with self.assertRaises(OrderError):
            run_pilot_only(_order("H-4", engines=ENGINES), cap_usd=None, approved_fresh_paid=True,
                           providers=raleigh(BudgetGuard(18)))

    def test_samples_and_re_renders_need_no_cap_and_no_approval(self):
        from aivis.audit import result_from_saved
        from aivis.niches import get_niche
        raw = [{"provider": "openai", "prompt": "q", "intent": "x", "repeat": 0, "mode": "web-search",
                "text": "1. Alpha Plumbing"}]
        with env():
            res = result_from_saved(get_niche(NICHE), CITY, "DrainMaster", raw, ROSTER)
            self.assertEqual(res.score.total_answers, 1)
        _, log = run_order(_order("H-5", paid=False), mode="mock", out_dir=self.tmp.name)       # mock: no cap involved
        self.assertNotIn("held", log)


# ------------------------------------------------------------------ F: a cap hit still delivers a partial report
class TestPartial(Base):
    def engines(self, cap, n_engines=2):
        g = BudgetGuard(cap)
        names = ("openai", "claude")[:n_engines]
        # the pilot call costs the estimate; every later call is 1.4x: the run was allowed to start, then ran into the cap
        return g, [FakeEngine(n, g, est=0.05, real=lambda k: 0.05 if k == 0 else 0.07) for n in names]

    def go(self, oid, cap=6.0, **kw):
        g, es = self.engines(cap)
        with env(AIVIS_ORDER_CAP_USD=cap, AIVIS_HOLD_RATIO=1.0):
            res, log = self.run_paid(_order(oid, engines=("openai", "claude")), es, purpose="customer_order", **kw)
        return g, es, res, log

    def test_a_cap_stop_with_answers_returns_a_partial_report(self):
        g, es, res, log = self.go("P-1")
        n, m = res.score.total_answers, 120
        self.assertTrue(70 <= n <= 90, n)
        self.assertLessEqual(log["spent_usd"], 6.0 + 1e-9)
        self.assertLessEqual(g.spent, 6.0 + 1e-9)
        p = log["partial"]
        self.assertEqual((p["reason"], p["answers"], p["expected"], p["cap_usd"]), ("spend_cap", n, m, 6.0))
        self.assertEqual(p["engine"], res.stopped["engine"])
        html = open(os.path.join(self.tmp.name, "P-1", "report.html"), encoding="utf-8").read()
        self.assertIn(f"Partial report: we stopped after {n} of {m} answers because the spending limit for this report "
                      f"was reached. Numbers below use only those {n} answers.", html)
        self.assertEqual(sum(p_.answers for p_ in res.score.providers), n)           # per-engine counts add up
        for p_ in res.score.providers:
            self.assertIn(f"{p_.target_hits}/{p_.answers} (", html)
        self.assertIn("Method (partial).", html)
        self.assertEqual(len(self.read("P-1", "answers.json")), n)                   # artifacts of the stopped run
        self.assertEqual(self.read("P-1", "order-log.json")["stopped"]["reason"], "spend_cap")

    def test_an_unreached_engines_pilot_answer_counts_toward_the_partial_n(self):
        g = BudgetGuard(6.0)       # the pilot projects 120 x 0.05 = 6.0 (goes), then one call costs 5.90: the cap hits in round-robin right after it
        es = [FakeEngine(n, g, est=0.05, real=lambda k: 0.05 if k == 0 else 5.90) for n in ("openai", "claude")]
        with env(AIVIS_ORDER_CAP_USD=6.0, AIVIS_HOLD_RATIO=1.0):
            res, log = self.run_paid(_order("P-6", engines=("openai", "claude")), es, purpose="customer_order")
        self.assertEqual(res.stopped["engine"], "claude")                           # round-robin: openai's first call used the room, claude is refused at its second question
        by = {p_.provider: p_.answers for p_ in res.score.providers}
        self.assertEqual(by.get("claude"), 1)                                       # its paid pilot answer is in the report
        n = res.score.total_answers
        self.assertEqual((log["partial"]["answers"], len(self.read("P-6", "answers.json"))), (n, n))
        self.assertIn(f"stopped after {n} of 120 answers", open(os.path.join(self.tmp.name, "P-6", "report.html"),
                                                               encoding="utf-8").read())

    def test_zero_valid_answers_still_fails_and_saves_the_log(self):
        g = BudgetGuard(0.04)
        e = FakeEngine("openai", g, est=0.05, real=0.05)
        with env(AIVIS_ORDER_CAP_USD=0.04, AIVIS_HOLD_RATIO=1.0), mock.patch("aivis.config.project_cost", return_value=0.01), \
                self.assertRaises(CapExceeded):
            self.run_paid(_order("P-2"), [e], purpose="customer_order", pilot=False)
        self.assertEqual(len(e.calls), 0)
        self.assertFalse(self.exists("P-2", "report.html"))
        self.assertEqual(self.read("P-2", "order-log.json")["stopped"]["reason"], "spend_cap")

    def test_a_complete_run_has_no_partial_note_and_no_partial_flag(self):
        g = BudgetGuard(18)
        es = raleigh(g)
        with env():
            _, log = self.customer("P-3", es)
        self.assertNotIn("partial", log)
        html = open(os.path.join(self.tmp.name, "P-3", "report.html"), encoding="utf-8").read()
        self.assertNotIn("Partial report", html)
        self.assertIn("<b>Method.</b>", html)

    def test_through_jobs_build_report(self):
        g, es = self.engines(6.0)
        o = {**vars(_order("P-4", engines=("openai", "claude")))}
        with env(AIVIS_HOLD_RATIO=1.0):
            files = jobs.build_report(o, 6.0, roster_fn=lambda t, c, s: [], providers=es)
        self.assertEqual(files["partial"]["reason"], "spend_cap")
        self.assertIn("Partial report: we stopped after", files["report.html"])
        self.assertLessEqual(files["spent_usd"], 6.0 + 1e-9)
        self.assertEqual(len(json.loads(files["answers.json"])), files["partial"]["answers"])

    def test_through_jobs_zero_answers_is_a_failure_with_nothing_to_show(self):
        e = FakeEngine("openai", BudgetGuard(0.04), est=0.05, real=0.05)
        o = {**vars(_order("P-5"))}
        with env(AIVIS_HOLD_RATIO=1.0), mock.patch("aivis.config.project_cost", return_value=0.01), \
                self.assertRaises(jobs.JobFailed) as cm:
            jobs.build_report(o, 0.04, roster_fn=lambda t, c, s: [], providers=[e])
        self.assertFalse(cm.exception.retryable)
        self.assertNotIsInstance(cm.exception, jobs.JobHeld)


# ------------------------------------------------------------------ any unexpected exception still saves the answers
class Exploding(FakeEngine):
    """Raises a plain RuntimeError (not a ProviderError) on call number `boom`."""
    def __init__(self, *a, boom=7, **k):
        super().__init__(*a, **k)
        self.boom = boom

    def ask(self, prompt, city="", run=0):
        if len(self.calls) == self.boom:
            self.calls.append((prompt, run))
            raise RuntimeError("engine blew up")
        return super().ask(prompt, city, run)


class TestSavesOnAnyException(Base):
    def test_run_loop_exception_saves_answers_and_the_log_then_propagates(self):
        g = BudgetGuard(10.0)
        e = Exploding("openai", g, est=0.05, real=0.05, boom=7)
        with self.assertRaises(RuntimeError):
            self.run_paid(_order("X-1"), [e], cap_usd=10.0, approved_fresh_paid=True, pilot=False)
        self.assertEqual(len(self.read("X-1", "answers.json")), 7)
        log = self.read("X-1", "order-log.json")
        self.assertEqual(log["error"], "RuntimeError")
        self.assertAlmostEqual(log["spent_usd"], 7 * 0.05, places=4)
        self.assertFalse(self.exists("X-1", "report.html"))
        # the retry asks only what is missing
        e2 = FakeEngine("openai", BudgetGuard(10.0), est=0.05, real=0.05)
        _, log2 = self.run_paid(_order("X-1"), [e2], cap_usd=10.0, approved_fresh_paid=True)
        self.assertEqual((len(e2.calls), log2["reused_answers"]), (53, 7))

    def test_exception_in_the_pilot_saves_the_pilot_answers_that_were_paid(self):
        g = BudgetGuard(10.0)
        a = FakeEngine("openai", g, est=0.05, real=0.05)
        b = Exploding("claude", g, est=0.05, real=0.05, boom=0)
        with self.assertRaises(RuntimeError):
            self.run_paid(_order("X-2", engines=("openai", "claude")), [a, b], cap_usd=10.0, approved_fresh_paid=True)
        self.assertEqual(len(self.read("X-2", "answers.json")), 1)       # openai's pilot answer is kept
        self.assertEqual(len(a.calls), 1)

    def test_stored_answers_are_not_lost_when_a_later_run_blows_up(self):
        self.run_paid(_order("X-3"), [FakeEngine("openai", BudgetGuard(1.0), est=0.0125, real=0.0625)], cap_usd=1.0,
                      approved_fresh_paid=True, pilot=False)
        self.assertEqual(len(self.read("X-3", "answers.json")), 16)
        with self.assertRaises(RuntimeError):
            self.run_paid(_order("X-3"), [Exploding("openai", BudgetGuard(10.0), est=0.05, real=0.05, boom=3)],
                          cap_usd=10.0, approved_fresh_paid=True, pilot=False)
        self.assertEqual(len(self.read("X-3", "answers.json")), 19)

    def test_through_jobs_the_failed_job_carries_the_answers(self):
        e = Exploding("openai", BudgetGuard(18.0), est=0.05, real=0.05, boom=5)
        o = {**vars(_order("X-4"))}
        with env(), self.assertRaises(jobs.JobFailed) as cm:
            jobs.build_report(o, 18.0, roster_fn=lambda t, c, s: [], providers=[e])
        self.assertEqual(len(json.loads(cm.exception.answers_json)), 5)
        self.assertAlmostEqual(cm.exception.spent, 5 * 0.05, places=4)
        self.assertTrue(cm.exception.retryable)


if __name__ == "__main__":
    unittest.main()
