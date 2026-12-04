"""Round 2 of the in-app page polish (docs/requests/CR-ghl-page-polish-r2-2026-12-04.md)."""
import os, re, sys, unittest
from datetime import datetime, timedelta, timezone
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, HERE)
from test_page_polish import Sample, _css, _js  # noqa: E402
from test_runs import RunsBase  # noqa: E402
import page, runs, tiers  # noqa: E402


def D(m, d, h=12, y=2026):
    return datetime(y, m, d, h, tzinfo=timezone.utc)


def narrow_block(css):
    """The body of the @media(max-width:...) block that stacks the table (<= 600px)."""
    for m in re.finditer(r"@media\(max-width:(\d+)px\)\{", css):
        depth, i = 1, m.end()
        while depth:
            depth += {"{": 1, "}": -1}.get(css[i], 0)
            i += 1
        body = css[m.end():i - 1]
        if int(m.group(1)) <= 700 and "display:block" in body and "tr" in body:
            return int(m.group(1)), body
    return None, ""


# ---------------------------------------------------------------- 1. 400px table
class TestNarrowTable(Sample):
    def test_media_block_stacks_table(self):
        width, body = narrow_block(_css())
        self.assertTrue(body, "no @media(max-width) block that stacks the table")
        self.assertGreaterEqual(width, 400)
        self.assertRegex(body, r"td[^{}]*\{[^}]*display:block|table,[^{}]*td[^{}]*\{[^}]*display:block")
        self.assertIn("attr(data-label)", body)

    def test_no_fixed_min_width_above_400(self):
        for m in re.finditer(r"min-width:(\d+)px", _css()):
            self.assertLessEqual(int(m.group(1)), 400, _css()[max(0, m.start() - 60):m.end()])

    def test_no_nowrap_on_engine_cells_when_narrow(self):
        _, body = narrow_block(_css())
        self.assertRegex(body, r"\.pos\{[^}]*white-space:normal")
        self.assertNotRegex(body, r"white-space:nowrap")

    def test_every_row_has_every_engine_label_and_text(self):
        h = self.page_html()
        rows = re.findall(r"<tr><td class=\"prompt\".*?</tr>", h, re.S)
        self.assertTrue(rows)
        for r in rows:
            for label in ("ChatGPT", "Claude", "Gemini", "Perplexity"):
                self.assertRegex(r, rf'<td class="pos[^"]*" data-label="{label}">[^<]+</td>')
            for label in ("Prompt", "Top competitors", "Sources"):
                self.assertIn(f'data-label="{label}"', r)
        self.assertRegex(h, r'data-label="ChatGPT">#\d+ of \d+</td>')
        self.assertIn(">Not mentioned</td>", h)


# ---------------------------------------------------------------- 2. editor
class TestEditorRows(Sample):
    def rows(self, tok=None):
        return int(re.search(r'<textarea id="prompts" rows="(\d+)"', self.page_html(tok)).group(1))

    def test_pro_rows_fit_maximum(self):
        self.assertGreaterEqual(self.rows(), page.MAX_PROMPTS)
        self.assertGreaterEqual(self.rows(), 10)

    def test_free_rows_floor(self):
        r = self.rows(self.meta["token_free"])
        self.assertGreaterEqual(r, tiers.entitlements("free")["max_prompts"])
        self.assertGreaterEqual(r, 10)

    def test_rows_at_least_saved_prompts(self):
        h = self.page_html()
        n = len(re.search(r"<textarea[^>]*>(.*?)</textarea>", h, re.S).group(1).split("\n"))
        self.assertGreaterEqual(self.rows(), n)

    def test_js_autogrow(self):
        js = _js()
        self.assertIn("scrollHeight", js)
        self.assertIn('addEventListener("input"', js)
        self.assertIn("style.height", js)
        for bad in ("localStorage", "sessionStorage", "document.cookie"):
            self.assertNotIn(bad, js)


# ---------------------------------------------------------------- 3. equal series
class TestEqualSeries(unittest.TestCase):
    def chart(self, engines=("openai", "gemini")):
        trend = [{"started_at": f"2026-11-{d:02d}T10:00:00+00:00", "rates": {e: r for e in engines}}
                 for d, r in ((3, 0.4), (10, 0.5), (17, 0.5), (24, 0.6))]
        return page._chart(trend, set(engines))

    def test_two_identical_series_both_visible(self):
        s = self.chart()
        lines = re.findall(r'<polyline[^>]*>', s)
        self.assertEqual(len(lines), 2)
        dashes = [re.search(r'stroke-dasharray="([^"]*)"', l).group(1) for l in lines]
        self.assertNotEqual(dashes[0], dashes[1])
        pts = [re.search(r'points="([^"]*)"', l).group(1) for l in lines]
        self.assertNotEqual(pts[0], pts[1])                        # the vertical offset
        self.assertEqual([p.split()[0].split(",")[0] for p in pts][0], pts[1].split()[0].split(",")[0])   # same x
        self.assertEqual(len({page.COLORS["openai"], page.COLORS["gemini"]}), 2)

    def test_marker_shapes_differ_one_per_point(self):
        s = self.chart()
        body = s.replace("<title>", "<title>")
        plain = re.findall(r'<(circle|rect|polygon) (?!class="lg")', body)
        self.assertEqual(len(plain), 2 * 4)
        self.assertEqual(plain.count("circle"), 4)
        self.assertEqual(len(plain) - plain.count("circle"), 4)
        self.assertNotEqual(plain[0], plain[-1])

    def test_legend_matches(self):
        s = self.chart()
        leg = re.findall(r'<line x1="(\d+)" y1="16"[^>]*stroke="(#[0-9a-f]{6})" stroke-width="2.5" stroke-dasharray="([^"]*)"/>'
                         r'<(circle|rect|polygon) class="lg"', s)
        self.assertEqual(len(leg), 2)
        self.assertEqual(len({l[2] for l in leg}), 2)
        self.assertEqual(len({l[3] for l in leg}), 2)
        lines = re.findall(r'<polyline[^>]*stroke="(#[0-9a-f]{6})"[^>]*stroke-dasharray="([^"]*)"', s)
        self.assertEqual([(l[1], l[2]) for l in leg], [(c, d) for c, d in lines])
        shapes = re.findall(r'<(circle|rect|polygon) (?!class="lg")', s)
        self.assertEqual(leg[0][3], shapes[0])
        self.assertEqual(leg[1][3], shapes[4])
        for label in ("ChatGPT", "Gemini"):
            self.assertIn(f">{label}</text>", s)

    def test_four_engines_four_shapes_and_dashes(self):
        s = self.chart(("openai", "gemini", "anthropic", "perplexity"))
        self.assertEqual(len(set(re.findall(r'stroke-dasharray="([^"]*)"', s))), 4)
        kinds = set(re.findall(r'<(circle|rect|polygon) class="lg"', s))
        self.assertEqual(kinds, {"circle", "rect", "polygon"})
        self.assertEqual(len(re.findall(r'<polygon class="lg"', s)), 2)     # diamond and triangle differ by points
        pts = re.findall(r'<polygon class="lg" points="([^"]*)"', s)
        self.assertNotEqual(len(pts[0].split()), len(pts[1].split()))
        self.assertEqual(len(set(re.findall(r'<polyline[^>]*points="([^"]*)"', s))), 4)

    def test_aria_and_axes_kept(self):
        s = self.chart()
        self.assertIn('role="img"', s)
        self.assertIn("aria-label=", s)
        self.assertIn(">100%</text>", s)


# ---------------------------------------------------------------- 4. Free cadence
class TestFreeCadence(RunsBase):
    def setUp(self):
        super().setUp()
        for k in ("OPENAI_API_KEY", "GEMINI_API_KEY"):
            os.environ[k] = "k"
        self.loc("F1", plan="free", installed="2026-11-01T00:00:00+00:00")
        self.day0 = D(12, 1)

    def at(self, n, h=12):
        return self.day0 + timedelta(days=n, hours=h - 12)

    def started(self, n):
        return [s["key"] for s in runs.tick(self.at(n))["started"] if s["location_id"] == "F1"]

    def view(self, n):
        with mock.patch.object(page, "now", lambda: self.at(n).timestamp()):
            return page.page_view("F1")

    def html(self, n):
        with mock.patch.object(page, "now", lambda: self.at(n).timestamp()):
            return page.render_body("F1")

    def test_scheduled_run_next_is_two_weeks_later(self):
        self.assertEqual(self.started(0), ["install"])
        self.assertEqual(self.view(0)["next_run"], "2026-12-15")                 # day 14
        for n in (1, 6, 7, 8, 13):
            self.assertEqual(self.started(n), [], n)
        self.assertEqual(self.started(14), ["2026-W51"])
        self.assertEqual(self.view(14)["next_run"], "2026-12-29")

    def test_manual_mid_cycle_run_moves_next_run(self):
        self.started(0)
        self.assertTrue(runs.run_now("F1", self.at(6))["started"])
        v = self.view(6)
        self.assertEqual(v["next_run"], "2026-12-21")                            # day 20, not day 7 or 14
        self.assertEqual(v["last_run"], "2026-12-07")
        self.assertIn("every 2 weeks", self.html(6))
        for n in (7, 13, 14, 19):
            self.assertEqual(self.started(n), [], n)                             # the scheduler follows the page
        self.assertEqual(self.started(20), ["2026-W52"])

    def test_every_weeks_three(self):
        os.environ["GHL_FREE_EVERY_WEEKS"] = "3"
        self.started(0)
        self.assertEqual(self.view(0)["next_run"], "2026-12-22")                 # day 21
        self.assertIn("every 3 weeks", self.html(0))
        self.assertNotIn("every 2 weeks", self.html(0))
        for n in (7, 14, 20):
            self.assertEqual(self.started(n), [], n)
        self.assertEqual(self.started(21), ["2026-W52"])

    def test_banner_and_next_run_share_the_value(self):
        self.assertEqual(tiers.entitlements("free")["every_weeks"], 2)
        self.assertIn("every 2 weeks", page._upgrade_copy(tiers.entitlements("free")))

    def test_pro_next_run_unchanged(self):
        self.loc("P1", plan="pro", installed="2026-11-01T00:00:00+00:00")
        runs.tick(self.at(0))
        runs.run_now("P1", self.at(2))
        with mock.patch.object(page, "now", lambda: self.at(2).timestamp()):
            v = page.page_view("P1")
        self.assertEqual(v["next_run"], runs.next_run_date(self.at(2), 1))
        self.assertEqual(v["next_run"], "2026-12-07")                            # the Monday after the latest run
        self.assertEqual([s["key"] for s in runs.tick(self.at(6))["started"] if s["location_id"] == "P1"], ["2026-W50"])

    def test_no_run_yet_keeps_calendar_rule(self):
        self.assertEqual(self.view(0)["next_run"], runs.next_run_date(self.at(0), 2))


# ---------------------------------------------------------------- 5. restored table-fit tests
class TestPromptsTableFit(Sample):
    def test_sources_one_per_line(self):
        css = _css()
        self.assertRegex(css, r"\.src\{[^}]*display:block")
        self.assertRegex(css, r"\.src\{[^}]*text-overflow:ellipsis")
        cells = re.findall(r'<td class="srcs"[^>]*>(.*?)</td>', self.page_html(), re.S)
        self.assertTrue(cells)
        self.assertTrue(any(c.count("<a ") >= 2 for c in cells))      # the sample has multi-source rows
        for c in cells:
            links = re.findall(r"<a [^>]*>[^<]*</a>", c)
            for a in links:
                self.assertIn("title=", a)
                self.assertRegex(a, r'class="src"')                   # display:block: its own line
                self.assertNotIn("/", re.search(r">([^<]*)</a>", a).group(1))   # domain text only
            self.assertEqual(c.count("<a "), len(links))

    def test_no_wide_table_min_width_on_desktop(self):
        css = _css()
        for m in re.finditer(r"min-width:(\d+)px", css):
            sel = css[:m.start()].rsplit("}", 1)[-1].split("{")[0]
            if "table" in sel:
                self.assertLessEqual(int(m.group(1)), 700)
        self.assertNotRegex(css, r"table\{[^}]*min-width:(?:[7-9]\d\d|\d{4,})px")
        self.assertIn('<div class="scroll"><table>', self.page_html())

    def test_400px_block_exists(self):
        width, body = narrow_block(_css())
        self.assertTrue(body)
        self.assertGreaterEqual(width, 400)


if __name__ == "__main__":
    unittest.main()
