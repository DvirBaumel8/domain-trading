"""Contract tests for docs/requests/CR-ghl-page-polish-2026-12-04.md, on the seeded sample page."""
import glob, json, os, re, struct, sys, tempfile, unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tools"))
from tests.test_base import Base
from tests.test_page import PageBase, Req
import config, legal, page, runs, store
import seed_sample

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")


class SampleBase(Base):
    def setUp(self):
        super().setUp()
        self.tmp = tempfile.TemporaryDirectory()
        self.meta = seed_sample.seed(self.tmp.name)
        self.addCleanup(self.cleanup)
        r = page.handle_page(Req({"context": self.meta["token"]}))
        self.resp, self.html = r[1], r[1].body.decode()
        self.frag = page.handle_view(Req(body={"context": self.meta["token"]}))[1].body.decode()

    def cleanup(self):
        st = store.get_store()
        store.set_store(None)
        st.close()
        self.tmp.cleanup()


class TestChart(SampleBase):
    def test_axes_markers_legend(self):
        svg = re.search(r"<svg.*?</svg>", self.html, re.S).group(0)
        for lab in ("0%", "25%", "50%", "75%", "100%"):
            self.assertIn(f">{lab}<", svg)
        self.assertIn("viewBox=\"0 0 720 260\"", svg)
        self.assertIn('role="img"', svg)
        self.assertIn("aria-label=", svg)
        self.assertRegex(svg, r">\d{1,2} (Oct|Nov|Dec)<")
        self.assertEqual(svg.count("<circle"), 4 * 8)             # every (engine, run)
        for lab in ("ChatGPT", "Gemini", "Claude", "Perplexity"):
            self.assertIn(f">{lab}<", svg)
        self.assertLessEqual(len(re.findall(r'text-anchor="middle"', svg)), 6)   # thinned date labels

    def test_css_full_width(self):
        css = open(os.path.join(page.STATIC, "page.css")).read()
        self.assertRegex(css, r"\.chart\{[^}]*width:100%")
        self.assertNotIn("max-width:480px", css)

    def test_not_enough_runs(self):
        self.assertIn("Not enough runs yet", page._chart([{"started_at": "2026-12-01T00:00:00+00:00", "rates": {}}], {"openai"}))


class TestPositions(SampleBase):
    def test_cells(self):
        self.assertIn("#2 of 5", self.html)
        self.assertIn("Not mentioned", self.html)
        self.assertIn(">Mentioned<", self.html)                   # unranked mention
        self.assertNotRegex(self.html, r"<td>(Yes|No)</td>")
        self.assertNotIn(">Yes<", self.html); self.assertNotIn(">No<", self.html)

    def test_cell_variants(self):
        self.assertIn(">#2<", page._position_cell({"mentioned": True, "position": 2, "list_size": None}))
        self.assertIn(">#2 of 5<", page._position_cell({"mentioned": True, "position": 2, "list_size": 5}))
        self.assertIn("Mentioned", page._position_cell({"mentioned": True, "position": None, "list_size": None}))
        self.assertIn("Not mentioned", page._position_cell({"mentioned": False, "position": None, "list_size": 3}))

    def test_rows_pass_per_engine(self):
        v = page.page_view(self.meta["location"])
        c = v["rows"][0]["engines"]["openai"]
        self.assertEqual(c, {"mentioned": True, "position": 2, "list_size": 5})


class TestParseListSize(unittest.TestCase):
    def test_ranked(self):
        r = runs.parse_answer("1. **Rival One**\n2. **Acme Plumbing**\n3. **Rival Two**", "Acme Plumbing")
        self.assertEqual((r["position"], r["list_size"]), (2, 3))

    def test_unranked_mention(self):
        r = runs.parse_answer("1. **Rival One**\n2. **Rival Two**\nAlso Acme Plumbing is fine.", "Acme Plumbing")
        self.assertTrue(r["mentioned"])
        self.assertIsNone(r["position"])
        self.assertEqual(r["list_size"], 2)

    def test_not_mentioned_and_no_list(self):
        r = runs.parse_answer("1. **Rival One**\n2. **Rival Two**", "Acme Plumbing")
        self.assertEqual((r["mentioned"], r["list_size"]), (False, 2))
        r = runs.parse_answer("Nothing useful here.", "Acme Plumbing")
        self.assertIsNone(r["list_size"])

    def test_position_never_above_list_size(self):
        for text in ("1. **A**\n2. **Acme Plumbing**", "- Acme Plumbing", "1. **A**\n2. **B**\n3. **C**\n4. **Acme Plumbing**", ""):
            r = runs.parse_answer(text, "Acme Plumbing")
            if r["position"]:
                self.assertGreaterEqual(r["list_size"], r["position"])

    def test_many_competitors_not_capped_at_ten(self):
        text = "\n".join(f"{i}. **Rival {chr(65 + i)}**" for i in range(12)) + "\n13. **Acme Plumbing**"
        r = runs.parse_answer(text, "Acme Plumbing")
        self.assertEqual((r["position"], r["list_size"], len(r["competitors"])), (13, 13, 10))
        self.assertLessEqual(len(r["excerpt"]), 300)


class TestStoreListSize(Base):
    def setUp(self):
        super().setUp()
        os.environ["GHL_TOKEN_KEY"] = "polish-test-token-key"
        self.tmp = tempfile.TemporaryDirectory()
        self.url = "sqlite:///" + os.path.join(self.tmp.name, "s.db")
        self.addCleanup(self.tmp.cleanup)

    def test_round_trip_and_null(self):
        s = store.Store(self.url)
        s.save_install("L", "a", "x", "y", 1, "Location", "s")
        pid = s.replace_prompts("L", ["p1", "p2"])
        s.add_run("L", "openai", answers=[
            {"prompt_id": pid[0]["id"], "mentioned": True, "position": 2, "list_size": 5, "competitors": [], "excerpt": "", "sources": []},
            {"prompt_id": pid[1]["id"], "mentioned": False, "position": None, "competitors": [], "excerpt": "", "sources": []}])
        a = s.history("L", 1)["openai"][0]["answers"]
        self.assertEqual([(x["position"], x["list_size"]) for x in a], [(2, 5), (None, None)])
        s.close()

    def test_migrates_existing_database(self):
        s = store.Store(self.url)
        s._tx(lambda: (s._exec("ALTER TABLE answers DROP COLUMN list_size"), s._exec("DELETE FROM schema_migrations WHERE version=3")))
        s._tx(lambda: s._exec("INSERT INTO runs (location_id, started_at, engine, status) VALUES ('L','t','openai','done')"))
        s._tx(lambda: s._exec("INSERT INTO answers (run_id, prompt_id, engine, mentioned, position, competitors, excerpt, sources) "
                              "VALUES (1, 1, 'openai', 1, 3, '[]', '', '[]')"))
        s.close()
        s = store.Store(self.url)                                  # reopening applies migration 3
        self.assertEqual(s.schema_version(), store.MIGRATIONS[-1][0])
        self.assertGreaterEqual(s.schema_version(), 3)
        a = s._answers(1)
        self.assertEqual((a[0]["position"], a[0]["list_size"]), (3, None))
        s.close()


class TestBusinessName(PageBase):
    def test_name_city_escape_fallback(self):
        self.save(["x"])
        self.assertIn("Acme Plumbing &middot; Austin", self.view())
        self.store.update_location("locA", "<script>alert(1)</script>", None, "Austin")
        v = self.view()
        self.assertNotIn("<script>alert", v)
        self.assertIn("&lt;script&gt;", v)
        self.store.update_location("locA", "", None, "")
        self.assertIn(">Your business<", self.view())


class TestSampleName(SampleBase):
    def test_sample_name(self):
        self.assertIn("Riverbend Sample Plumbing &middot; Austin", self.html)
        self.assertIn("Riverbend Sample Plumbing", self.frag)


class TestLabels(SampleBase):
    def test_no_owner_names_outside_disclaimer(self):
        for body in (self.html, self.frag, page.handle_page(Req({"context": self.meta["token_free"]}))[1].body.decode()):
            rest = body.replace(legal.DISCLAIMER, "")
            self.assertNotIn("OpenAI", rest)
            self.assertNotIn("Anthropic", rest)
            self.assertIn("ChatGPT", rest)
            self.assertIn("Claude", rest)
        self.assertIn(legal.DISCLAIMER, self.html)

    def test_internal_keys_unchanged(self):
        self.assertEqual([k for k, _ in page.ENGINES], ["openai", "gemini", "anthropic", "perplexity"])


class TestLook(SampleBase):
    def test_header_logo(self):
        self.assertRegex(self.html, r'<header class="top"><img src="/page/static/logo-64\.png" alt="AI Answer Tracker"')

    def test_png_routes(self):
        routes = {}
        page.register(routes)
        for name, size in (("logo-64.png", 64), ("logo-512.png", 512)):
            st, r = routes[("GET", "/page/static/" + name)](Req())
            self.assertEqual((st, r.content_type), (200, "image/png"))
            self.assertEqual(struct.unpack(">II", r.body[16:24]), (size, size))

    def test_css(self):
        css = open(os.path.join(page.STATIC, "page.css")).read()
        self.assertIn('system-ui,-apple-system,"Segoe UI",Roboto,"Helvetica Neue",Arial,sans-serif', css)
        for bad in ("http", "@import", "@font-face", "url("):
            self.assertNotIn(bad, css)
        self.assertNotIn("localStorage", open(os.path.join(page.STATIC, "page.js")).read() + css)

    def test_no_external_resources(self):
        self.assertEqual(re.findall(r"<script[^>]*src=\"(?!/page/static/)", self.html), [])
        for tag in re.findall(r"<(?:link|img)[^>]*>", self.html):
            self.assertIn('/page/static/', tag)
            self.assertNotIn("http", tag)
        no_links = re.sub(r"<a [^>]*>", "", self.html)
        self.assertNotIn("https://", no_links)

    def test_long_source_is_domain_link(self):
        url = "https://www.reviews.example.com/" + "a" * 300 + "?q=1"
        h = page._source(url)
        self.assertIn(">reviews.example.com</a>", h)
        self.assertEqual(h.count(url), 2)                          # href and title only
        self.assertIn('rel="noopener noreferrer"', h)
        self.assertIn("white-space:nowrap", open(os.path.join(page.STATIC, "page.css")).read())

    def test_non_http_source_is_text(self):
        h = page._source("javascript:alert(1)")
        self.assertNotIn("<a ", h)
        h = page._source('ftp://x.example/"><b>')
        self.assertNotIn("<a ", h); self.assertNotIn("<b>", h)

    def test_headers(self):
        h = self.resp.headers
        self.assertIn("default-src 'none'; script-src 'self'; style-src 'self'; connect-src 'self'; img-src 'self' data:; "
                      "base-uri 'none'; form-action 'self'; frame-ancestors https:", h["Content-Security-Policy"])
        self.assertNotIn("Set-Cookie", h)
        self.assertNotIn("document.cookie", open(os.path.join(page.STATIC, "page.js")).read())

    def test_cards_and_sources_in_table(self):
        self.assertIn('class="big"', self.html)
        self.assertIn('href="https://reviews.example.com/austin-plumbing"', self.html)


class TestPromptsTableFit(SampleBase):
    def test_sources_one_per_line(self):
        css = open(os.path.join(page.STATIC, "page.css")).read()
        self.assertRegex(css, r"\.src\{[^}]*display:block")
        self.assertRegex(css, r"\.src\{[^}]*text-overflow:ellipsis")
        cells = re.findall(r'<td class="srcs">(.*?)</td>', self.html, re.S)
        self.assertTrue(cells)
        self.assertTrue(any(c.count("<a ") >= 2 for c in cells))   # sample has multi-source rows
        for c in cells:
            for a in re.findall(r"<a [^>]*>", c):
                self.assertIn("title=", a)

    def test_no_wide_min_width(self):
        css = open(os.path.join(page.STATIC, "page.css")).read()
        for m in re.finditer(r"min-width:(\d+)px", css):
            sel = css[:m.start()].rsplit("}", 1)[-1]
            if "table" in sel.split("{")[0]:
                self.assertLessEqual(int(m.group(1)), 700)
        self.assertNotRegex(css, r"table\{[^}]*min-width:(?:[7-9]\d\d|\d{4,})px")
        self.assertIn(".scroll{overflow-x:auto}", css)
        self.assertIn('<div class="scroll"><table>', self.html)


class TestGeminiNote(SampleBase):
    def test_quiet_note(self):
        m = re.search(r'<[^>]*class="([^"]*)"[^>]*>Gemini answers without live web search\.<', self.html)
        self.assertTrue(m)
        cls = m.group(1)
        self.assertIn("muted", cls)
        for bad in ("banner", "warning", "notice"):
            self.assertNotIn(bad, cls)
        css = open(os.path.join(page.STATIC, "page.css")).read()
        rule = re.search(r"\.note\{([^}]*)\}", css).group(1)
        self.assertNotRegex(rule, r"border|background|#f59e0b|#fef3c7|red")


class TestSampleTool(Base):
    def test_render(self):
        import render_sample
        with tempfile.TemporaryDirectory() as d:
            files = render_sample.render(d)
            for f in files + [os.path.join(d, n) for n in ("page.css", "logo-64.png")]:
                self.assertTrue(os.path.getsize(f))
            self.assertIn("Riverbend Sample Plumbing", open(files[0]).read())
            self.assertIn('src="logo-64.png"', open(files[0]).read())


if __name__ == "__main__":
    unittest.main()
