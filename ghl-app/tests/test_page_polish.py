"""Contract tests for the in-app page polish (docs/requests/CR-ghl-page-polish-2026-12-04.md), on the seeded sample."""
import json, os, re, struct, sys, tempfile, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))
from tests.test_base import Base
import legal, page, runs, store
import seed_sample, render_sample


def _css():
    with open(os.path.join(page.STATIC, "page.css"), encoding="utf-8") as f:
        return f.read()


def _js():
    with open(os.path.join(page.STATIC, "page.js"), encoding="utf-8") as f:
        return f.read()


class Req:
    def __init__(self, query=None, body=None):
        self.query = {k: [v] for k, v in (query or {}).items()}
        self.body = json.dumps(body).encode() if body is not None else b""
        self.headers = {}


class Sample(Base):
    def setUp(self):
        super().setUp()
        self.tmp = tempfile.TemporaryDirectory()
        self.meta = seed_sample.seed(self.tmp.name)
        self.addCleanup(self.cleanup)

    def cleanup(self):
        st = store.get_store()
        store.set_store(None)
        st.close()
        self.tmp.cleanup()

    def page_html(self, tok=None):
        return render_sample.render(tok or self.meta["token"])

    def view_html(self, tok=None):
        st, r = page.handle_view(Req(body={"context": tok or self.meta["token"]}))
        self.assertEqual(st, 200)
        return r.body.decode()

    def svg(self, html):
        m = re.search(r"<svg .*?</svg>", html, re.S)
        self.assertIsNotNone(m)
        return m.group(0)

    def cells(self, html):
        return re.findall(r"<td[^>]*>(.*?)</td>", html, re.S)


# ---------------------------------------------------------------- 1. trend chart
class TestTrendChart(Sample):
    def test_axes_markers_legend(self):
        html = self.page_html()
        s = self.svg(html)
        self.assertIn('<div class="chart-wrap" role="img" aria-label=', html)   # label lives on the wrapper (r3)
        self.assertRegex(s, r'viewBox="0 0 7\d\d 2\d\d"')
        for q in ("0%", "25%", "50%", "75%", "100%"):
            self.assertIn(f">{q}</text>", s)
        self.assertIn(">1 Dec</text>", s)
        self.assertIn(">12 Oct</text>", s)
        self.assertEqual(s.count('class="mk"'), 4 * 8)             # every (engine, run) point, one marker each (r2: shapes differ)
        for label in ("ChatGPT", "Gemini", "Claude", "Perplexity"):
            self.assertIn(f">{label}</text>", s)
        self.assertEqual(len(set(re.findall(r'<polyline[^>]*stroke="(#[0-9a-f]{6})"', s))), 4)   # one colour per engine

    def test_date_labels_thinned(self):
        s = self.svg(self.page_html())
        dates = re.findall(r'text-anchor="middle">([^<]+)</text>', s)
        self.assertLessEqual(len(dates), 8)                          # r3: one thinning rule, all 8 fit on desktop
        self.assertGreaterEqual(len(dates), 2)

    def test_free_twin_chart_and_few_runs(self):
        s = self.svg(self.page_html(self.meta["token_free"]))
        self.assertEqual(s.count('class="mk"'), 2 * 2)
        self.assertNotIn(">Claude</text>", s)
        self.assertIn("Not enough runs yet for a trend.", page._chart([{"started_at": "2026-12-01", "rates": {}}], {"openai"}))

    def test_full_width_css(self):
        css = _css()
        rule = re.search(r"\.chart\{([^}]*)\}", css).group(1)
        self.assertIn("width:100%", rule)
        self.assertNotIn("max-width", rule)


# ---------------------------------------------------------------- 2. position per engine
class TestListSize(unittest.TestCase):
    def test_ranked(self):
        a = runs.parse_answer("1. **Rival One**\n2. **Acme Plumbing**\n3. **Rival Two**\n4. **Rival Three**", "Acme Plumbing")
        self.assertEqual((a["mentioned"], a["position"], a["list_size"]), (True, 2, 4))

    def test_unranked_mention(self):
        a = runs.parse_answer("1. **Rival One**\n2. **Rival Two**\nAlso Acme Plumbing is fine.", "Acme Plumbing")
        self.assertEqual((a["mentioned"], a["position"], a["list_size"]), (True, None, 2))

    def test_not_mentioned(self):
        a = runs.parse_answer("1. **Rival One**\n2. **Rival Two**\n3. **Rival Three**", "Acme Plumbing")
        self.assertEqual((a["mentioned"], a["position"], a["list_size"]), (False, None, 3))
        self.assertIsNone(runs.parse_answer("No list at all.", "Acme Plumbing")["list_size"])

    def test_position_never_above_list_size(self):
        for text in ("1. **Acme Plumbing**", "- **Acme Plumbing LLC**\n- **Acme Plumbing**\n- **Other Co**",
                     "1. **A1 Rivals**\n2. **B2 Rivals**\n3. **Acme Plumbing**"):
            a = runs.parse_answer(text, "Acme Plumbing")
            self.assertIsNotNone(a["position"], text)
            self.assertLessEqual(a["position"], a["list_size"], text)

    def test_excerpt_only(self):
        a = runs.parse_answer("1. **Acme Plumbing**\n" + "x" * 2000, "Acme Plumbing")
        self.assertLessEqual(len(a["excerpt"]), 300)
        self.assertNotIn("text", a)


class TestListSizeStore(unittest.TestCase):
    def setUp(self):
        self._key = os.environ.get(store.KEY_ENV)
        os.environ[store.KEY_ENV] = "test-key-for-unit-tests"
        self.tmp = tempfile.TemporaryDirectory()
        self.url = "sqlite:///" + os.path.join(self.tmp.name, "s.db")

    def tearDown(self):
        os.environ.pop(store.KEY_ENV, None)
        if self._key is not None:
            os.environ[store.KEY_ENV] = self._key
        self.tmp.cleanup()

    def test_round_trip(self):
        s = store.Store(self.url)
        s.add_run("L", "openai", answers=[{"prompt_id": 1, "mentioned": True, "position": 2, "list_size": 5,
                                           "competitors": [], "sources": []},
                                          {"prompt_id": 2, "mentioned": False, "competitors": [], "sources": []}])
        a = s.history("L", 1)["openai"][0]["answers"]
        self.assertEqual([(x["position"], x["list_size"]) for x in a], [(2, 5), (None, None)])
        s.close()

    def test_migration_on_existing_database(self):
        full = store.MIGRATIONS
        store.MIGRATIONS = [m for m in full if m[0] < 3]
        try:
            s = store.Store(self.url)
            self.assertEqual(s.schema_version(), 2)
            # a row as the old code wrote it (no list_size column yet)
            s._tx(lambda: s._exec("INSERT INTO runs (location_id, started_at, engine, status, cost_usd) "
                                  "VALUES ('L', '2026-01-01T00:00:00+00:00', 'openai', 'done', 0)"))
            run_id = s._exec("SELECT id FROM runs").fetchone()[0]
            s._tx(lambda: s._exec("INSERT INTO answers (run_id, prompt_id, engine, mentioned, position, competitors, excerpt, sources) "
                                  "VALUES (?, 1, 'openai', ?, 3, '[\"A\"]', '', '[]')", (run_id, True)))
            s.close()
        finally:
            store.MIGRATIONS = full
        s = store.Store(self.url)
        self.assertEqual(s.schema_version(), store.MIGRATIONS[-1][0])
        old = s.history("L", 1)["openai"][0]["answers"][0]
        self.assertEqual((old["position"], old["list_size"], old["competitors"]), (3, None, ["A"]))
        s.add_run("L", "openai", started_at="2999-01-01T00:00:00+00:00",
                  answers=[{"prompt_id": 1, "mentioned": True, "position": 1, "list_size": 4, "competitors": [], "sources": []}])
        self.assertEqual(s.history("L", 1)["openai"][0]["answers"][0]["list_size"], 4)
        s.close()


class TestPositionCells(Sample):
    def test_cells(self):
        html = self.page_html()
        cells = self.cells(html)
        self.assertIn("#2 of 5", cells)
        self.assertIn("Not mentioned", cells)
        self.assertNotIn("Yes", cells)
        self.assertNotIn("No", cells)

    def test_rows_pass_position(self):
        v = page.page_view(self.meta["location"])
        self.assertEqual(v["rows"][0]["mentioned"]["openai"], {"mentioned": True, "position": 2, "list_size": 5})

    def test_cell_forms(self):
        self.assertIn(">#2 of 5<", page._cell({"mentioned": True, "position": 2, "list_size": 5}))
        self.assertIn(">#2<", page._cell({"mentioned": True, "position": 2, "list_size": None}))
        self.assertIn(">Mentioned<", page._cell({"mentioned": True, "position": None, "list_size": 3}))
        self.assertIn(">Not mentioned<", page._cell({"mentioned": False}))
        self.assertIn(">Not mentioned<", page._cell(None))


# ---------------------------------------------------------------- 3. business name
class TestBusinessName(Sample):
    def test_name_and_city(self):
        self.assertIn("Riverbend Sample Plumbing &middot; Austin", self.page_html())
        self.assertIn("Riverbend Sample Plumbing", self.view_html())

    def test_escaped_and_fallback(self):
        st = store.get_store()
        st.update_location(self.meta["location"], "<script>alert(1)</script>", None, "")
        html = self.view_html()
        self.assertNotIn("<script>alert", html)
        self.assertIn("&lt;script&gt;alert(1)&lt;/script&gt;", html)
        self.assertIn('id="business">Your business</p>', page._business_line({"name": "", "city": ""}))
        self.assertIn("Your business &middot; Austin", page._business_line({"name": "  ", "city": "Austin"}))


# ---------------------------------------------------------------- 4. engine labels
class TestEngineLabels(Sample):
    def test_listing_labels_only(self):
        for html in (self.page_html(), self.view_html(), self.page_html(self.meta["token_free"]),
                     self.view_html(self.meta["token_free"])):
            self.assertEqual(html.count(legal.DISCLAIMER), 1)
            rest = html.replace(legal.DISCLAIMER, "")
            self.assertNotIn("OpenAI", rest)
            self.assertNotIn("Anthropic", rest)
            self.assertIn("ChatGPT", rest)
            self.assertIn("Claude", rest)


# ---------------------------------------------------------------- 5. look
def _png_size(data):
    assert data[:8] == b"\x89PNG\r\n\x1a\n"
    return struct.unpack(">II", data[16:24])


class TestLook(Sample):
    def test_logo_in_header(self):
        html = self.page_html()
        header = re.search(r'<header class="top">.*?</header>', html, re.S).group(0)
        self.assertRegex(header, r'<img [^>]*src="/page/static/logo-64\.png"')
        self.assertIn('alt="AI Visibility Tracker"', header)
        self.assertIn("AI Visibility Tracker", header)
        self.assertIn("How AI assistants mention your business", header)

    def test_logo_routes(self):
        routes = {}
        page.register(routes)
        for name, size in (("logo-64.png", 64), ("logo-512.png", 512)):
            st, r = routes[("GET", f"/page/static/{name}")](Req())
            self.assertEqual((st, r.content_type), (200, "image/png"))
            self.assertEqual(_png_size(r.body), (size, size))

    def test_css_local_fonts_only(self):
        css = _css()
        self.assertIn('system-ui,-apple-system,"Segoe UI",Roboto,"Helvetica Neue",Arial,sans-serif', css)
        for bad in ("http", "@import", "@font-face", "url("):
            self.assertNotIn(bad, css)

    def test_no_external_resources(self):
        for html in (self.page_html(), self.view_html()):
            for tag in re.findall(r"<(?:script|link|img|source|iframe)\b[^>]*>", html):
                self.assertNotRegex(tag, r'(src|href)="(https?:)?//', tag)
            self.assertNotIn("@import", html)
            self.assertNotIn("@font-face", html)
            # https:// only inside the href/title of a source link
            stripped = re.sub(r'<a class="src" href="[^"]*" title="[^"]*"', "", html)
            self.assertNotIn("http://", stripped)
            self.assertNotIn("https://", stripped)

    def test_source_links(self):
        html = self.page_html()
        self.assertIn('<a class="src" href="https://reviews.example.com/austin-plumbing" '
                      'title="https://reviews.example.com/austin-plumbing" target="_blank" rel="noopener noreferrer">'
                      'reviews.example.com</a>', html)
        long = "https://www." + "very-long-subdomain-" * 6 + "example.com/" + "deep/path/" * 30 + "?q=1"
        out = page._source(long)
        host = ("very-long-subdomain-" * 6 + "example.com")
        self.assertIn(f">{host}</a>", out)
        self.assertEqual(out.count(long), 2)                       # href and title only
        self.assertNotIn(">www.", out)
        for bad in ("javascript:alert(1)", "ftp://x.example/a", "<b>x</b>", "not a url"):
            out = page._source(bad)
            self.assertNotIn("<a", out)
            self.assertNotIn("<b>", out)
        css = _css()
        rule = re.search(r"\.src\{([^}]*)\}", css).group(1)
        for d in ("white-space:nowrap", "text-overflow:ellipsis", "overflow:hidden"):
            self.assertIn(d, rule)

    def test_headers_unchanged(self):
        routes = {}
        page.register(routes)
        csp = ("default-src 'none'; script-src 'self'; style-src 'self'; connect-src 'self'; img-src 'self' data:; "
               "base-uri 'none'; form-action 'self'; frame-ancestors https:")
        for st, r in (page.handle_page(Req({"context": self.meta["token"]})), page.handle_view(Req(body={"context": self.meta["token"]})),
                      routes[("GET", "/page/static/logo-64.png")](Req())):
            self.assertEqual(r.headers["Content-Security-Policy"], csp)
            self.assertNotIn("Set-Cookie", r.headers)

    def test_no_cookie_or_storage_in_script(self):
        js = _js()
        for bad in ("document.cookie", "localStorage", "sessionStorage"):
            self.assertNotIn(bad, js)

    def test_cards_and_panels(self):
        html = self.page_html()
        self.assertEqual(html.count('<section class="panel">'), 3)
        self.assertEqual(len(re.findall(r'<p class="big">\d+%</p>', html)), 4)
        css = _css()
        self.assertIn("border-radius:12px", css)
        self.assertIn("box-shadow", css)


# ---------------------------------------------------------------- client-side prompt limit (#254)
class TestClientPromptLimit(Sample):
    def test_limit_rendered_for_script(self):
        free = self.page_html(self.meta["token_free"])
        self.assertIn('data-max-prompts="3"', free)
        self.assertIn("up to 3.", free)
        self.assertIn('data-max-prompts="10"', self.page_html())

    def test_script_has_no_hardcoded_limit(self):
        js = _js()
        self.assertIn("data-max-prompts", js)
        self.assertIn("Your plan allows up to", js)
        self.assertNotRegex(js, r"\b10\b(?!\))")
        self.assertNotIn("At most", js)


# ---------------------------------------------------------------- 6. Gemini note
class TestGeminiNote(Sample):
    def test_quiet_note(self):
        html = self.page_html()
        m = re.search(r'<p class="([^"]*)">Gemini answers without live web search\.</p>', html)
        self.assertIsNotNone(m)
        cls = m.group(1).split()
        self.assertIn("muted", cls)
        self.assertIn("note", cls)
        for bad in ("banner", "warning", "notice"):
            self.assertNotIn(bad, cls)
        css = _css()
        for rule in re.findall(r"[^}]*\.note[^{]*\{([^}]*)\}", css):
            self.assertNotIn("background", rule)
            self.assertNotIn("border", rule)
            for warm in ("#f59e0b", "#fef3c7", "#b45309", "#dc2626", "#fde68a", "#92400e"):
                self.assertNotIn(warm, rule)


# ---------------------------------------------------------------- the tool
class TestRenderTool(Base):
    def test_writes_html_and_static(self):
        with tempfile.TemporaryDirectory() as out:
            paths = render_sample.main(out)
            self.assertEqual(len(paths), 2)
            with open(paths[0], encoding="utf-8") as f:
                html = f.read()
            self.assertIn('src="static/logo-64.png"', html)
            self.assertIn('href="static/page.css"', html)
            self.assertNotIn("<script", html)
            for f in ("page.css", "logo-64.png", "logo-512.png"):
                self.assertTrue(os.path.exists(os.path.join(out, "static", f)))


if __name__ == "__main__":
    unittest.main()
