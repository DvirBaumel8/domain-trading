import json, os, sys, tempfile, time, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from tests.test_base import Base
import page, runs, store

SECRET = "test-shared-secret-value"


class Req:
    def __init__(self, query=None, body=None):
        self.query = {k: [v] for k, v in (query or {}).items()}
        self.body = json.dumps(body).encode() if body is not None else b""


class PageBase(Base):
    def setUp(self):
        super().setUp()
        os.environ.update(GHL_SHARED_SECRET=SECRET, OPENAI_API_KEY="sk-secret-openai", GHL_TOKEN_KEY="tok-key-secret-value",
                          GHL_CLIENT_SECRET="client-secret-xyz", GHL_APP_ENABLED="1")
        self.tmp = tempfile.TemporaryDirectory()
        self.path = os.path.join(self.tmp.name, "page.db")
        self.store = store.Store("sqlite:///" + self.path)
        store.set_store(self.store)
        self._callers = dict(runs.CALLERS)
        self.calls = []
        runs.CALLERS["openai"] = lambda p, loc: (self.calls.append(p) or {"text": f"1. **Rival One**\n2. **{loc['name']}**", "sources": []})
        page.now = lambda: 1_000_000.0
        self.addCleanup(setattr, page, "now", time.time)
        self.addCleanup(self.cleanup_store)
        self.install("locA")
        self.install("locB")

    def cleanup_store(self):
        runs.CALLERS.update(self._callers)
        store.set_store(None)
        self.store.close()
        self.tmp.cleanup()

    def install(self, loc, plan="paid"):
        self.store.save_install(loc, "agency", "AT-secret", "RT-secret", 1, "Location", "s")
        self.store.update_location(loc, "Acme Plumbing", None, "Austin", category="plumber")
        self.store.upsert_install(loc, plan=plan)

    def tok(self, loc="locA", secret=SECRET):
        return page.encrypt_context({"userId": "u", "activeLocation": loc}, secret)

    def save(self, prompts, loc="locA"):
        return page.handle_prompts(Req(body={"context": self.tok(loc), "prompts": prompts}))

    def view(self, loc="locA"):
        return page.handle_view(Req(body={"context": self.tok(loc)}))[1].body.decode()

    def press_run(self, loc="locA"):
        return page.handle_run(Req(body={"context": self.tok(loc)}))


class TestCrypto(unittest.TestCase):
    def test_aes_vector(self):
        key = bytes(range(32)); pt = bytes.fromhex("00112233445566778899aabbccddeeff")
        ct = page._block(list(pt), page._expand(key), False)
        self.assertEqual(ct.hex(), "8ea2b7ca516745bfeafc49904b496089")
        self.assertEqual(page._block(list(ct), page._expand(key), True), pt)


class TestIdentity(PageBase):
    def test_missing_or_forged(self):
        for q in ({}, {"context": "garbage"}, {"context": self.tok(secret="other")}, {"location_id": "locA"}):
            st, r = page.handle_page(Req(q))
            body = r.body.decode()
            self.assertIn("Open this page from inside your CRM account", body)
            self.assertNotIn("Mention rate", body)
        st, r = page.handle_view(Req(body={"context": self.tok(secret="other")}))
        self.assertEqual(st, 401)

    def test_no_secret_configured(self):
        os.environ.pop("GHL_SHARED_SECRET")
        self.assertIsNone(page.location_of(self.tok()))

    def test_not_installed_gets_plain_message(self):
        st, r = page.handle_page(Req({"context": self.tok("ghost")}))
        body = r.body.decode()
        self.assertEqual(st, 200)
        self.assertIn("not set up", body)
        self.assertNotIn("Plumbing", body)
        self.assertEqual(self.press_run("ghost")[0], 404)
        self.assertEqual(self.save(["x"], "ghost")[0], 404)


class TestStoreBacked(PageBase):
    def test_save_read_back_and_isolation(self):
        st, _ = self.save(["alpha one", "beta two", "gamma three"])
        self.assertEqual(st, 200)
        body = self.view()
        for p in ("alpha one", "beta two", "gamma three"):
            self.assertIn(p, body)
        other = self.view("locB")
        self.assertNotIn("alpha one", other)
        self.assertIn("best plumber in Austin", other)     # defaults, not locA's data

    def test_restart_keeps_prompts(self):
        self.save(["alpha one", "beta two", "gamma three"])
        self.store.close()
        store.set_store(store.Store("sqlite:///" + self.path))
        self.store = store.get_store()
        self.assertIn("beta two", self.view())

    def test_prompt_limits(self):
        self.assertEqual(self.save([f"p{i}" for i in range(11)])[0], 400)
        self.assertEqual(self.store.list_prompts("locA"), [])
        self.assertEqual(self.save(["a", "  ", "", "b"])[0], 200)
        self.assertEqual([p["text"] for p in self.store.list_prompts("locA")], ["a", "b"])

    def test_saved_prompts_listed_before_any_run(self):
        self.save(["first prompt", "second prompt", "third prompt"])
        body = self.view()
        self.assertNotIn("<tbody>", body)                  # CR-pass2 G3: no table of dashes before the first run
        rows = body.split('<ul class="questions">')[1].split("</ul>")[0]
        self.assertEqual(rows.count("<li>"), 3)
        order = [rows.index(t) for t in ("first prompt", "second prompt", "third prompt")]
        self.assertEqual(order, sorted(order))
        self.assertIn("Your first check hasn't run yet", body)
        self.assertIn("Not checked yet", body)
        self.assertNotIn("Rival One", body)
        self.assertNotIn("Not mentioned", body)
        self.assertIn("Next run:", body)
        self.assertEqual(self.calls, [])                  # nothing was run

    def test_rows_show_results_after_run(self):
        self.save(["a prompt"])
        self.press_run()
        rows = self.view().split("<tbody>")[1].split("</tbody>")[0]
        self.assertNotIn("Not checked yet", rows)
        self.assertIn("Rival One", rows)

    def test_results_shown_after_run(self):
        self.save(["best plumber in Austin"])
        self.assertEqual(self.press_run()[0], 202)
        body = self.view()
        self.assertIn("100%", body)
        self.assertIn("Rival One", body)
        self.assertIn("1970-01-12", body)                 # last run
        self.assertIn("1970-01-19", body)                 # next run: Monday of next week (Pro, weekly)
        self.assertEqual(body.count("not enabled"), 3)

    def test_footer_has_listing_disclaimer(self):
        import legal
        st, r = page.handle_page(Req({"context": self.tok()}))
        self.assertIn(legal.DISCLAIMER, r.body.decode())

    def test_trial_days_left(self):
        self.install("locT", plan="trial")
        self.store._tx(lambda: self.store._exec("UPDATE installs SET installed_at=? WHERE location_id=?",
                                                ("1970-01-10T00:00:00+00:00", "locT")))
        self.assertIn("Trial: 12 days left", self.view("locT"))
        self.assertNotIn("Trial:", self.view("locA"))


class TestRunNow(PageBase):
    def test_twice_same_utc_day(self):
        self.save(["x"])
        self.assertEqual(self.press_run()[0], 202)
        st, r = self.press_run()
        self.assertEqual(st, 429)
        self.assertIn("Already ran today", r.body.decode())
        page.now = lambda: 1_000_000.0 + 86400
        self.assertEqual(self.press_run()[0], 202)

    def test_over_cap_refused(self):
        self.save(["x"])
        self.store.add_spend("1970-01-12", "openai", 5.0, "locA")
        st, r = self.press_run()
        self.assertEqual(st, 429)
        self.assertIn("cap_reached", r.body.decode())
        self.assertEqual(self.calls, [])

    def test_kill_switch_off_starts_nothing(self):
        """CR-ghl-app1-risk-g1-g2-g3 (G3): with GHL_APP_ENABLED off, Run now answers 503 paused, no engine call, no run record."""
        self.save(["x"])
        for off in ("0", "", "no"):
            os.environ["GHL_APP_ENABLED"] = off
            st, r = self.press_run()
            body = r.body.decode()
            self.assertEqual(st, 503)
            self.assertIn("Checks are paused right now. Please try again later.", body)
            self.assertNotIn("GHL_APP_ENABLED", body); self.assertNotIn("$", body)
            self.assertEqual(self.calls, [])
            self.assertEqual(runs.run_now("locA"), {"started": False, "reason": "paused"})
            self.assertEqual(self.calls, [])
        self.assertFalse(any(self.store.history("locA", 5).values()))
        os.environ["GHL_APP_ENABLED"] = "1"
        self.assertEqual(self.press_run()[0], 202)                     # on again: Run now works as before
        self.assertTrue(self.calls)

    def test_no_engine(self):
        os.environ.pop("OPENAI_API_KEY")
        self.assertEqual(self.press_run()[0], 409)


class TestNoMemoryFallback(unittest.TestCase):
    def test_no_trace(self):
        root = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
        needle = "_" + "Memory"
        for d, _, files in os.walk(root):
            for f in files:
                if f.endswith((".py", ".js", ".css", ".md")) and f != "test_page.py":
                    with open(os.path.join(d, f), errors="ignore") as fh:
                        self.assertNotIn(needle, fh.read(), f)
        for name in ("_mem", "_view", "_save", "_run"):
            self.assertFalse(hasattr(page, name), name)


class TestHeadersAndCopy(PageBase):
    def test_frame_ancestors_and_no_secrets(self):
        self.save(["x"]); self.press_run()
        for req in (Req(), Req({"context": self.tok()})):
            st, r = page.handle_page(req)
            self.assertIn("frame-ancestors https:", r.headers["Content-Security-Policy"])
            self.assertNotIn("X-Frame-Options", r.headers)
            blob = r.body.decode() + json.dumps(r.headers) + self.view() + self.press_run()[1].body.decode()
            for s in (SECRET, "sk-secret-openai", "client-secret-xyz", "tok-key-secret-value", "AT-secret", "RT-secret"):
                self.assertNotIn(s, blob)
        for path in ("page.css", "page.js"):
            with open(os.path.join(page.STATIC, path)) as f:
                for s in (SECRET, "sk-secret"):
                    self.assertNotIn(s, f.read())

    def test_not_enabled_label(self):
        st, r = page.handle_page(Req({"context": self.tok()}))
        body = r.body.decode()
        self.assertEqual(body.count("not enabled"), 3)    # gemini + anthropic + perplexity
        self.assertIn("ChatGPT", body)                    # listing label; "OpenAI" only in the footer disclaimer

    def test_neutral_copy(self):
        st, r = page.handle_page(Req({"context": self.tok()}))
        body = r.body.decode()
        self.assertIn("ChatGPT", body)
        self.assertIn("AI assistants", body)
        self.assertIn("viewport", body)

    def test_html_escaped(self):
        self.save(["<script>x</script>"])
        self.assertNotIn("<script>x", self.view())


if __name__ == "__main__":
    unittest.main()
