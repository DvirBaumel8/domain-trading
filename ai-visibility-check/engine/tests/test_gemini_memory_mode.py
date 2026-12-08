"""CR-AVC-GEMINI-MEMORY: AIVIS_GEMINI_MODE = grounded (default, as on main) | memory (no tools, labelled model-memory).
Offline: fake opener, no paid call, no network."""
import io
import json
import os
import re
import sys
import tempfile
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
sys.path.insert(0, HERE)

from pypdf import PdfReader

from test_cost_control import FakeEngine, ROSTER, _order
from aivis import config, report_pdf
from aivis.audit import run_audit
from aivis.niches import get_niche
from aivis.order import OrderError, OrderHeld, PilotFailed, _load_stored, run_order
from aivis.providers import Business, BudgetGuard, MockProvider, ProviderError, REGISTRY
from aivis.providers.paid import GeminiGroundedProvider
from aivis.report import to_markdown
from aivis.report_pro import render

ENV = {"GEMINI_API_KEY": "test-key-not-real"}
PROMPT = "Who is the best Playground Dental in Research Triangle, NC?"
USAGE = {"promptTokenCount": 230, "candidatesTokenCount": 1000, "thoughtsTokenCount": 1392}
GROUNDING = {"groundingChunks": [{"web": {"uri": "https://vertexaisearch.cloud.google.com/x"}}], "webSearchQueries": ["q1", "q2"]}
BODY_ON_MAIN = {"contents": [{"parts": [{"text": PROMPT}]}], "tools": [{"google_search": {}}],
                "generationConfig": {"thinkingConfig": {"thinkingLevel": "medium"}}}


class Opener:
    """Fake urlopen: records every request body, answers with `response`."""
    def __init__(self, response):
        self.response, self.bodies, self.urls = response, [], []

    def __call__(self, req, timeout=0):
        self.bodies.append(json.loads(req.data.decode()))
        self.urls.append(req.full_url)
        return self

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def read(self):
        return json.dumps(self.response).encode()


def response(grounding=None, text="1. Alpha Dental\n2. Beta Dental", usage=USAGE):
    cand = {"content": {"parts": [{"text": text}]}, "finishReason": "STOP"}
    if grounding is not None:
        cand["groundingMetadata"] = grounding
    return {"candidates": [cand], "usageMetadata": usage}


class Env(unittest.TestCase):
    def setUp(self):
        p = mock.patch.dict(os.environ, ENV)
        p.start()
        self.addCleanup(p.stop)
        for k in ("AIVIS_GEMINI_MODE", "AIVIS_COST_GEMINI", "AIVIS_HOLD_RATIO", "AIVIS_ORDER_CAP_USD"):
            os.environ.pop(k, None)

    def provider(self, resp, mode=None, cap=50.0):
        if mode is not None:
            os.environ["AIVIS_GEMINI_MODE"] = mode
        self.opener = Opener(resp)
        self.guard = BudgetGuard(cap)
        return GeminiGroundedProvider(budget=self.guard, allow_paid=True, opener=self.opener)


def strings(x):
    if isinstance(x, dict):
        for k, v in x.items():
            yield str(k)
            yield from strings(v)
    elif isinstance(x, list):
        for v in x:
            yield from strings(v)
    else:
        yield str(x)


class Provider(Env):
    def test_default_is_grounded_and_body_unchanged(self):
        for value in (None, "", "grounded"):
            if value is not None:
                os.environ["AIVIS_GEMINI_MODE"] = value
            p = self.provider(response(GROUNDING))
            a = p.ask(PROMPT)
            self.assertEqual(self.opener.bodies, [BODY_ON_MAIN])
            self.assertEqual(config.gemini_mode(), "grounded")
            self.assertEqual((a.mode, a.usage["searches"], len(a.citations)), ("web-search", 2, 1))
            self.assertAlmostEqual(a.usage["cost_usd"], config.usage_cost("gemini", 230, 2392, 2, p.model), places=6)
            self.assertEqual(p.est_cost_per_call, 0.1247)

    def test_grounded_still_refuses_an_answer_without_grounding(self):
        with self.assertRaises(ProviderError) as cm:
            self.provider(response(None)).ask(PROMPT)
        self.assertIn("grounding did not run", str(cm.exception))

    def test_memory_body_has_no_tools_or_search_words(self):
        p = self.provider(response(None), "memory")
        p.ask(PROMPT)
        body = self.opener.bodies[0]
        self.assertNotIn("tools", body)
        text = body["contents"][0]["parts"][0]["text"]
        self.assertEqual(text, PROMPT)                       # the prompt itself may hold such words: compared, not scanned
        rest = json.loads(json.dumps(body))
        rest["contents"][0]["parts"][0]["text"] = ""
        for s in strings(rest):
            for word in ("tools", "search", "ground"):
                self.assertNotIn(word, s.lower())
        self.assertEqual(body["generationConfig"], BODY_ON_MAIN["generationConfig"])
        self.assertEqual(set(body), {"contents", "generationConfig"})
        self.assertEqual(self.opener.urls[0], "https://generativelanguage.googleapis.com/v1beta/models/"
                                              f"{config.model_for('gemini')}:generateContent")

    def test_memory_answer_fields(self):
        p = self.provider(response(None), "memory")
        a = p.ask(PROMPT)
        self.assertEqual((a.mode, a.citations, a.usage["searches"]), ("model-memory", [], 0))
        self.assertEqual(a.usage["cost_usd"], config.usage_cost("gemini", 230, 2392, 0, p.model))
        self.assertTrue(a.usage["measured"])
        self.assertEqual(p.est_cost_per_call, config.GEMINI_MEMORY_COST_PER_CALL)

    def test_memory_discards_unexpected_grounding_but_counts_cost(self):
        for meta in (GROUNDING, {"webSearchQueries": ["q"]}, {"groundingChunks": [{"web": {"uri": "https://x.example"}}]}):
            p = self.provider(response(meta), "memory")
            with self.assertRaises(ProviderError) as cm:
                p.ask(PROMPT)
            self.assertEqual(cm.exception.reason, "grounding_unexpected")
            self.assertEqual(len(self.opener.bodies), 1)                  # final: one billed call, never asked again
            self.assertAlmostEqual(self.guard.spent, config.usage_cost("gemini", 230, 2392, 0, p.model), places=6)
            self.assertEqual(self.guard.by_engine["gemini"], round(self.guard.spent, 6))

    def test_memory_empty_grounding_metadata_is_not_unexpected(self):
        for meta in ({}, {"groundingChunks": [], "webSearchQueries": []}, {"searchEntryPoint": {}}):
            a = self.provider(response(meta), "memory").ask(PROMPT)
            self.assertEqual((a.mode, a.usage["searches"], a.citations), ("model-memory", 0, []))

    def test_bad_mode_value(self):
        os.environ["AIVIS_GEMINI_MODE"] = "grounding"
        with self.assertRaises(ValueError) as cm:
            config.gemini_mode()
        self.assertEqual(str(cm.exception), "AIVIS_GEMINI_MODE must be grounded or memory")
        with tempfile.TemporaryDirectory() as d:
            for dry in (True, False):
                with self.assertRaises(OrderError) as cm:
                    run_order(_order("B-1", engines=("gemini",)), mode="paid", cap_usd=17, dry_run=dry, out_dir=d,
                              providers=[])
                self.assertIn("AIVIS_GEMINI_MODE", str(cm.exception))

    def test_mode_is_case_and_space_tolerant(self):
        os.environ["AIVIS_GEMINI_MODE"] = " Memory "
        self.assertEqual(config.gemini_mode(), "memory")


class Costs(Env):
    def test_memory_profile_prices_back_within_1_percent(self):
        p = config.GEMINI_MEMORY_COST_PROFILE
        priced = config.usage_cost("gemini", p["in"], p["out"], p["searches"], config.model_for("gemini"))
        self.assertLessEqual(abs(priced - config.GEMINI_MEMORY_COST_PER_CALL) / config.GEMINI_MEMORY_COST_PER_CALL, 0.01)

    def test_project_cost_by_mode(self):
        engines = config.PAID_ENGINES
        self.assertAlmostEqual(config.project_cost(engines, 30, 2), 14.322, delta=0.001)
        os.environ["AIVIS_GEMINI_MODE"] = "memory"
        self.assertAlmostEqual(config.project_cost(engines, 30, 2), 7.938, delta=0.001)
        self.assertEqual(config.cost_per_call("openai"), 0.0637)
        self.assertEqual(config.cost_per_call("claude"), 0.0503)

    def test_cost_override_wins(self):
        os.environ["AIVIS_COST_GEMINI"] = "0.5"
        self.assertEqual(config.cost_per_call("gemini"), 0.5)
        os.environ["AIVIS_GEMINI_MODE"] = "memory"
        self.assertEqual(config.cost_per_call("gemini"), 0.5)

    def test_hold_line_in_memory_mode(self):
        os.environ["AIVIS_GEMINI_MODE"] = "memory"
        os.environ["AIVIS_HOLD_RATIO"] = "0.85"
        for cap, held in ((17.0, False), (8.0, True)):
            with tempfile.TemporaryDirectory() as d:
                g = BudgetGuard(cap)
                es = [FakeEngine(e, g, est=config.cost_per_call(e), real=config.cost_per_call(e)) for e in config.PAID_ENGINES]
                _, log = run_order(_order("H-1", engines=config.PAID_ENGINES), mode="paid", cap_usd=cap, dry_run=True,
                                   out_dir=d, providers=es, purpose="customer_order")
                self.assertEqual(log["hold"], held)
                self.assertEqual(log["gemini_mode"], "memory")
                self.assertAlmostEqual(log["projected_usd"], 7.938, delta=0.001)
        with tempfile.TemporaryDirectory() as d:
            g = BudgetGuard(8.0)
            es = [FakeEngine(e, g, est=config.cost_per_call(e), real=config.cost_per_call(e)) for e in config.PAID_ENGINES]
            with self.assertRaises(OrderHeld):
                run_order(_order("H-2", engines=config.PAID_ENGINES), mode="paid", cap_usd=8.0, out_dir=d, providers=es,
                          purpose="customer_order")
            self.assertEqual([len(e.calls) for e in es], [0, 0, 0])

    def test_order_log_records_the_mode(self):
        for value, want in (("", "grounded"), ("memory", "memory")):
            os.environ["AIVIS_GEMINI_MODE"] = value
            with tempfile.TemporaryDirectory() as d:
                _, log = run_order(_order("L-1", engines=("gemini",)), mode="paid", cap_usd=17, dry_run=True, out_dir=d,
                                   providers=[])
            self.assertEqual(log["gemini_mode"], want)

    def test_pilot_aborts_at_1_2x_the_memory_estimate(self):
        os.environ["AIVIS_GEMINI_MODE"] = "memory"
        for real, aborts in ((0.0183 * 1.19, False), (0.0221, True)):
            with tempfile.TemporaryDirectory() as d:
                g = BudgetGuard(50.0)
                e = FakeEngine("gemini", g, est=config.GEMINI_MEMORY_COST_PER_CALL, real=real)
                kw = dict(mode="paid", cap_usd=50.0, approved_fresh_paid=True, out_dir=d, providers=[e], roster=ROSTER)
                if aborts:
                    with self.assertRaises(PilotFailed):
                        run_order(_order("P-1", engines=("gemini",)), **kw)
                    self.assertEqual(len(e.calls), 1)                  # before the run
                else:
                    run_order(_order("P-1", engines=("gemini",)), **kw)
                    self.assertGreater(len(e.calls), 1)


def stored_file(folder, items):
    os.makedirs(folder, exist_ok=True)
    with open(os.path.join(folder, "answers.json"), "w", encoding="utf-8") as f:
        json.dump(items, f)


def item(engine, mode="web-search", prompt="q", model="m1"):
    x = {"provider": engine, "model": model, "prompt": prompt, "text": "1. Alpha", "citations": [], "repeat": 0}
    if mode is not None:
        x["mode"] = mode
    return x


class Stored(Env):
    def load(self, items, mode):
        with tempfile.TemporaryDirectory() as d:
            stored_file(d, items)
            return _load_stored(d, {"gemini": "m1", "openai": "m1"}, gemini_mode=mode)

    def test_stored_answers_not_reused_across_modes(self):
        grounded, memory = item("gemini", "web-search"), item("gemini", "model-memory")
        self.assertEqual(set(self.load([grounded], "grounded")), {("gemini", "q", 0)})
        self.assertEqual(self.load([grounded], "memory"), {})
        self.assertEqual(set(self.load([memory], "memory")), {("gemini", "q", 0)})
        self.assertEqual(self.load([memory], "grounded"), {})

    def test_stored_without_mode_counts_as_web_search(self):
        legacy = item("gemini", None)
        self.assertEqual(len(self.load([legacy], "grounded")), 1)
        self.assertEqual(self.load([legacy], "memory"), {})

    def test_other_engines_unaffected(self):
        for mode in ("grounded", "memory"):
            self.assertEqual(len(self.load([item("openai", "web-search")], mode)), 1)

    def test_default_follows_the_environment(self):
        with tempfile.TemporaryDirectory() as d:
            stored_file(d, [item("gemini", "model-memory")])
            self.assertEqual(_load_stored(d, {"gemini": "m1"}), {})
            os.environ["AIVIS_GEMINI_MODE"] = "memory"
            self.assertEqual(len(_load_stored(d, {"gemini": "m1"})), 1)


class Tagged(MockProvider):
    def __init__(self, name, mode, **k):
        super().__init__([Business("Alpha Dental", 3.0), Business("Beta Dental", 2.0)], seed=1,
                         referees=get_niche("dentist").referees, **k)
        self.name, self.mode = name, mode

    def ask(self, prompt, city="", run=0):
        a = super().ask(prompt, city, run)
        a.provider, a.mode = self.name, self.mode
        return a


def audit(gemini_mode, citation_opener=None):
    provs = [Tagged("openai", "web-search"), Tagged("gemini", gemini_mode), Tagged("claude", "web-search")]
    return run_audit(get_niche("dentist"), "Austin, TX", "Zed Co", ["Alpha Dental", "Beta Dental"], provs,
                     n_prompts=6, repeats=1, seed=1, citation_opener=citation_opener)


class Report(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.mixed, cls.same = audit("model-memory"), audit("web-search")

    def test_report_labels_mixed_modes(self):
        from aivis import report_parts as rp
        html = render(self.mixed, date="2026-12-08")
        self.assertIn("<th>Mode</th>", html)
        self.assertIn("<td>model-memory</td>", html)
        self.assertIn(rp.MODE_NOTE.rstrip("."), html)
        md = to_markdown(self.mixed)
        self.assertIn("| AI tool | Mode |", md)
        self.assertIn("| gemini | model-memory |", md)
        pdf = report_pdf.build(self.mixed, "2026-12-08", "AI Visibility Check")
        text = re.sub(r"\s+", " ", "\n".join(p.extract_text() for p in PdfReader(io.BytesIO(pdf)).pages))
        self.assertIn("model-memory", text)
        self.assertIn(rp.MODE_NOTE, text)
        self.assertNotIn("<th>Mode</th>", render(self.same, date="2026-12-08"))

    def test_pooled_score_unchanged(self):
        a, b = self.mixed.score, self.same.score
        self.assertEqual((a.score, a.total_answers), (b.score, b.total_answers))
        self.assertEqual([(p.provider, p.answers, p.target_hits, p.ci) for p in a.providers],
                         [(p.provider, p.answers, p.target_hits, p.ci) for p in b.providers])

    def test_no_redirect_lookup_for_memory_gemini(self):
        calls = []
        redirect = "https://vertexaisearch.cloud.google.com/grounding-api-redirect/abc"

        class Cited(Tagged):
            def ask(self, prompt, city="", run=0):
                a = super().ask(prompt, city, run)
                a.citations = [redirect] if self.name == "gemini" and self.mode == "web-search" else []
                return a

        def run(mode):
            provs = [Cited("openai", "web-search"), Cited("gemini", mode)]
            run_audit(get_niche("dentist"), "Austin, TX", "Zed Co", ["Alpha Dental"], provs, n_prompts=3, repeats=1, seed=1,
                      citation_opener=lambda url, timeout=5: calls.append(url) or "")
        run("model-memory")
        self.assertEqual(calls, [])
        run("web-search")
        self.assertTrue(calls)                                    # the counting opener does see a grounded redirect


class Registry(unittest.TestCase):
    def test_registry_name_and_class_kept(self):
        self.assertIs(REGISTRY["gemini"], GeminiGroundedProvider)


if __name__ == "__main__":
    unittest.main()
