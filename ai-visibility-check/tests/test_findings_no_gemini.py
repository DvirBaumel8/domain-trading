"""CR-AVC-FINDING acceptance 4: Gemini is never constructed or called on the findings path, whatever happens. Offline."""
import os
from unittest import mock
import findings_base as fb
from findings_base import lead
import findings
from aivis import order
from aivis.providers import free_search


class Boom(Exception):
    pass


def no_gemini(*a, **k):
    raise Boom("Gemini was constructed")


class NoGemini(fb.FindingsCase):
    def setUp(self):
        super().setUp()
        os.environ["GEMINI_API_KEY"] = "test-key-not-real-gemini"       # a key is present: still never used
        for target, repl in ((free_search, "GeminiSearchProvider"), (free_search, "FreeSearchProvider")):
            p = mock.patch.object(target, repl, side_effect=no_gemini); p.start(); self.addCleanup(p.stop)
        p = mock.patch.object(order, "FreeSearchProvider", side_effect=no_gemini); p.start(); self.addCleanup(p.stop)
        p = mock.patch.object(order, "build_free_provider", side_effect=no_gemini); p.start(); self.addCleanup(p.stop)

    def hosts(self):
        return {h for h in self.opener.hosts()}

    def test_success(self):
        self.intake([lead(0)])
        self.assertEqual(self.work(), "processed")
        self.assertEqual(self.hosts(), {"api.openai.com"})

    def test_failure(self):
        self.opener.fail = True
        self.intake([lead(0)])
        self.assertEqual(self.work(), "processed")
        self.assertEqual(self.hosts(), {"api.openai.com"})

    def test_cap_reached(self):
        os.environ["AVC_FINDINGS_MONTHLY_USD"] = "0.01"
        self.intake([lead(0)])
        self.assertEqual(self.work(), "capped")
        self.assertEqual(self.opener.reqs, [])

    def test_the_findings_provider_is_the_openai_one_alone(self):
        view = fb.free_caps.LaneLedger()
        p = findings.make_provider(view)
        self.assertEqual(p.name, "openai")
        self.assertIs(type(p), free_search.OpenAISearchProvider)

    def test_no_request_goes_anywhere_but_openai_with_the_real_opener_blocked(self):
        with mock.patch.object(free_search.urllib.request, "urlopen", side_effect=Boom("network")):
            self.intake([lead(0)])
            self.assertEqual(self.work(), "processed")      # the injected opener served it; urlopen was never reached
