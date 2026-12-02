"""Bug 3 (2 Dec 2026): the free page says "AI output with web search" from a constant (server.py free_job), not from what
ran. The label and a `method` field must come from the answer's provider mode. No network."""
import contextlib, io, os, sys, unittest
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import test_free_check as tfc
server = tfc.server


class MethodLabel(tfc.Base):
    def run_job(self, mode):
        class P(tfc.ScriptedProvider):
            pass
        P.mode = mode
        tfc.order.build_free_provider = lambda: P([tfc.NAMES])
        with contextlib.redirect_stderr(io.StringIO()):
            server.free_job("abcdef12-0000", dict(tfc.OK, niche="plumber", city="Denver, CO", business="Zed Co"))
        return server.JOBS["abcdef12-0000"]

    def test_web_search_run_says_web_search_and_exposes_method(self):
        j = self.run_job("web-search")
        self.assertIn("with web search", self.req("GET", j["report"])[1].decode())
        self.assertEqual(j.get("method"), "web-search")

    def test_memory_run_never_says_web_search(self):
        j = self.run_job("model-memory")
        page = self.req("GET", j["report"])[1].decode()
        self.assertNotIn("with web search", page)
        self.assertIn("memory", page.lower())
        self.assertEqual(j.get("method"), "model-memory")

    def test_instant_answer_names_its_method(self):                      # stored Austin dentists, 25 Nov, from memory
        from aivis.niches import get_niche  # noqa: F401
        r = server.instant(dict(business="Zed Dental", city="Austin, TX", niche="dentist", email="", consent=False, website=""))
        self.assertEqual(r["method"], "model-memory")


if __name__ == "__main__":
    unittest.main()
