"""Contract tests for the in-app page polish round 2 (docs/requests/CR-ghl-page-polish-r2-2026-12-04.md)."""
import os, re, sys, unittest
from datetime import datetime, timedelta, timezone
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, HERE)
from test_page_polish import Sample, _css, _js  # noqa: E402
from test_runs import RunsBase  # noqa: E402
import page, runs, tiers  # noqa: E402

LABELS = ("ChatGPT", "Gemini", "Claude", "Perplexity")
ALL_KEYS = dict(OPENAI_API_KEY="k", GEMINI_API_KEY="k", ANTHROPIC_API_KEY="k", PERPLEXITY_API_KEY="k")


def _narrow(css):
    m = re.search(r"@media\(max-width:(\d+)px\)\{(.*?)\n\}", css, re.S)
    assert m, "no narrow @media block"
    return int(m.group(1)), m.group(2)


# ---------------------------------------------------------------- 1. prompts table at 400px
class TestNarrowTable(Sample):
    def test_rows_carry_engine_labels_and_text(self):
        html = self.page_html()
        rows = re.findall(r"<tbody>(.*?)</tbody>", html, re.S)[0].split("<tr>")[1:]
        self.assertEqual(len(rows), 6)
        texts = set()
        for r in rows:
            self.assertIn('<td class="prompt">', r)
            for label in LABELS:
                m = re.search(rf'<td class="pos[^"]*" data-label="{label}">([^<]+)</td>', r)
                self.assertIsNotNone(m, label)
                texts.add(m.group(1))
            self.assertIn('data-label="Top competitors"', r)
            self.assertIn('data-label="Sources"', r)
        self.assertIn("Not mentioned", texts)
        self.assertTrue(any(re.fullmatch(r"#\d+ of \d+", t) for t in texts))

    def test_free_rows_have_only_free_engines(self):
        html = self.page_html(self.meta["token_free"])
        self.assertIn('data-label="ChatGPT"', html)
        self.assertNotIn('data-label="Claude"', html)

    def test_css_stacks_below_600(self):
        width, block = _narrow(_css())
        self.assertGreaterEqual(width, 560)
        self.assertLessEqual(width, 640)
        self.assertRegex(block, r"table,thead,tbody,tr,th,td\{display:block")
        self.assertIn("content:attr(data-label)", block)
        for m in re.finditer(r"min-width:(\d+)px", block):
            self.assertLessEqual(int(m.group(1)), 400)
        self.assertNotIn("nowrap", block)
        self.assertRegex(block, r"td\.pos\{white-space:normal")
        self.assertRegex(block, r"th:first-child,td:first-child\{position:static")


# ---------------------------------------------------------------- 2. editor fits the maximum
class TestEditor(Sample):
    def rows(self, html):
        return int(re.search(r'<textarea id="prompts" rows="(\d+)"', html).group(1))

    def test_pro_sample_rows(self):
        html = self.page_html()
        self.assertGreaterEqual(self.rows(html), page.MAX_PROMPTS)       # 6 saved prompts, Pro max 10

    def test_free_rows_and_saved_count(self):
        self.assertGreaterEqual(self.rows(self.page_html(self.meta["token_free"])), tiers.entitlements("free")["max_prompts"])
        self.assertEqual(page._editor_rows({"entitlements": {"max_prompts": 3}, "prompts": ["p"] * 12}), 12)
        self.assertEqual(page._editor_rows({"entitlements": {"max_prompts": 3}, "prompts": []}), page.MAX_PROMPTS)

    def test_autogrow(self):
        js = _js()
        self.assertIn("scrollHeight", js)
        self.assertRegex(js, r'addEventListener\("input"')
        self.assertNotRegex(js, r"localStorage|sessionStorage|document\.cookie")
        self.assertRegex(_css(), r"textarea\{[^}]*min-height:")


# ---------------------------------------------------------------- 3. equal series stay visible
class TestEqualSeries(unittest.TestCase):
    TREND = [{"started_at": f"2026-11-{d:02d}T09:00:00+00:00", "rates": {"openai": 0.5, "gemini": 0.5}} for d in (2, 9, 16)]

    def series(self, s):
        return re.findall(r'<polyline [^>]*stroke="(#[0-9a-f]{6})"[^>]*stroke-dasharray="([^"]+)"[^>]*points="([^"]+)"', s)

    def test_identical_rates_both_visible(self):
        s = re.search(r"<svg .*?</svg>", page._chart(self.TREND, {"openai", "gemini"}), re.S).group(0)   # desktop variant
        lines = self.series(s)
        self.assertEqual(len(lines), 2)
        (c1, d1, p1), (c2, d2, p2) = lines
        self.assertNotEqual(d1, d2)
        self.assertNotEqual(p1, p2)
        ys = [[float(xy.split(",")[1]) for xy in p.split()] for p in (p1, p2)]
        for a, b in zip(*ys):
            self.assertAlmostEqual(abs(a - b), page.OFFSET_PX, delta=0.11)        # 1 decimal in the SVG
        tags = {c: set(re.findall(rf'<(circle|rect|polygon) class="mk" fill="#fff" stroke="{c}"', s)) for c in (c1, c2)}
        self.assertNotEqual(tags[c1], tags[c2])
        self.assertEqual(s.count('class="mk"'), 2 * 3)
        self.assertIn('role="img"', page._chart(self.TREND, {"openai", "gemini"}))    # on the wrapper (r3)

    def test_legend_matches(self):
        s = page._chart(self.TREND, {"openai", "gemini", "anthropic", "perplexity"})
        dashes = set()
        for key, label in page.ENGINES:
            c = page.COLORS[key]
            shape, dash = page.STYLES[key]
            self.assertIn(f'class="lg-line" x1=', s)
            self.assertRegex(s, rf'<line class="lg-line"[^>]*stroke="{c}"[^>]*stroke-dasharray="{re.escape(dash)}"')
            tag = {"circle": "circle", "square": "rect"}.get(shape, "polygon")
            self.assertRegex(s, rf'<{tag} class="lg" fill="#fff" stroke="{c}"')
            self.assertRegex(s, rf'<polyline [^>]*stroke="{c}"[^>]*stroke-dasharray="{re.escape(dash)}"')
            self.assertIn(f">{label}</text>", s)
            dashes.add(dash)
        self.assertEqual(len(dashes), 4)
        self.assertEqual(len({st[0] for st in page.STYLES.values()}), 4)


# ---------------------------------------------------------------- 4. Free cadence and next run agree
def D(day, h=9):
    return datetime(2026, 12, 7, h, tzinfo=timezone.utc) + timedelta(days=day)     # day 0 = Monday 7 Dec 2026


class TestFreeCadence(RunsBase):
    def setUp(self):
        super().setUp()
        p = mock.patch.dict(os.environ, ALL_KEYS)
        p.start()
        self.addCleanup(p.stop)

    def tick_keys(self, day, loc="F1"):
        return [s["key"] for s in runs.tick(D(day))["started"] if s["location_id"] == loc]

    def view(self, day, loc="F1"):
        with mock.patch.object(page, "now", return_value=D(day).timestamp()):
            return page.page_view(loc), page.render_body(loc)

    def start(self, plan="free"):
        self.loc("F1" if plan == "free" else "P1", plan=plan, installed="2026-11-01T00:00:00+00:00")
        self.assertEqual(self.tick_keys(0, "F1" if plan == "free" else "P1"), ["install"])     # the scheduled run on day 0

    def test_a_every_two_weeks(self):
        self.start()
        self.assertEqual(self.view(1)[0]["next_run"], D(14).strftime("%Y-%m-%d"))
        for day in (1, 6, 7, 10, 13):
            self.assertEqual(self.tick_keys(day), [], day)
        self.assertEqual(self.tick_keys(14), [runs.week_key(D(14))[0]])
        self.assertEqual(self.tick_keys(14), [])
        self.assertEqual(self.view(15)[0]["next_run"], D(28).strftime("%Y-%m-%d"))

    def test_b_manual_run_mid_cycle(self):
        self.start()
        self.assertTrue(runs.run_now("F1", D(6))["started"])
        v, body = self.view(6)
        self.assertEqual(v["next_run"], D(20).strftime("%Y-%m-%d"))
        self.assertIn("every 2 weeks", body)
        for day in (7, 13, 14, 19):
            self.assertEqual(self.tick_keys(day), [], day)
        self.assertEqual(self.tick_keys(20), [runs.week_key(D(20))[0]])

    def test_c_env_three_weeks(self):
        os.environ["GHL_FREE_EVERY_WEEKS"] = "3"
        self.start()
        v, body = self.view(2)
        self.assertEqual(v["next_run"], D(21).strftime("%Y-%m-%d"))
        self.assertIn("every 3 weeks", body)
        self.assertNotIn("every 2 weeks", body)
        self.assertEqual(self.tick_keys(14), [])
        self.assertEqual(self.tick_keys(20), [])
        self.assertEqual(self.tick_keys(21), [runs.week_key(D(21))[0]])

    def test_d_pro_unchanged(self):
        self.start("pro")
        v, _ = self.view(2, "P1")
        self.assertEqual(v["next_run"], "2026-12-14")                     # next Monday, as before
        self.assertEqual(v["next_run"], runs.next_run_date(D(2), 1))
        self.assertEqual(self.tick_keys(7, "P1"), ["2026-W51"])

    def test_no_run_yet_keeps_first_run_rule(self):
        self.loc("F1", plan="free")
        v, _ = self.view(2)
        self.assertEqual(v["next_run"], runs.next_run_date(D(2), 2))

    def test_overdue_shows_today(self):
        self.start()
        self.assertEqual(self.view(30)[0]["next_run"], D(30).strftime("%Y-%m-%d"))


# ---------------------------------------------------------------- 5. TestPromptsTableFit (restored from 7a8714c8, new layout)
class TestPromptsTableFit(Sample):
    def setUp(self):
        super().setUp()
        self.html = self.page_html()

    def test_sources_one_per_line(self):
        css = _css()
        self.assertRegex(css, r"\.src\{[^}]*display:block")
        self.assertRegex(css, r"\.src\{[^}]*text-overflow:ellipsis")
        cells = re.findall(r'<td class="srcs"[^>]*>(.*?)</td>', self.html, re.S)
        self.assertTrue(cells)
        self.assertTrue(any(c.count("<a ") >= 2 for c in cells))   # sample has multi-source rows
        for c in cells:
            for a in re.findall(r"<a [^>]*>[^<]*</a>", c):
                self.assertIn('class="src"', a)
                self.assertIn("title=", a)
                text = re.search(r">([^<]*)</a>", a).group(1)
                self.assertNotIn("/", text)
                self.assertNotIn("http", text)

    def test_no_wide_min_width(self):
        css = _css()
        for m in re.finditer(r"min-width:(\d+)px", css):
            sel = css[:m.start()].rsplit("}", 1)[-1]
            if "table" in sel.split("{")[0]:
                self.assertLessEqual(int(m.group(1)), 700)
        self.assertNotRegex(css, r"table\{[^}]*min-width:(?:[7-9]\d\d|\d{4,})px")
        self.assertIn(".scroll{overflow-x:auto", css)
        self.assertIn('<div class="scroll"><table>', self.html)
        _, block = _narrow(css)                                     # and the 400px check of item 1
        self.assertRegex(block, r"table\{min-width:0")


if __name__ == "__main__":
    unittest.main()
