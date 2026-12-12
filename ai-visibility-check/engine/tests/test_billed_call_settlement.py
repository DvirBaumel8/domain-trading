"""A paid request that was sent but failed (outcome unknown) or was discarded still counts on the spend guard."""
import io
import json
import os
import socket
import sys
import unittest
import urllib.error
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from aivis.providers import BudgetGuard, ProviderError
from aivis.providers.paid import GeminiGroundedProvider, OpenAIWebSearchProvider

ENV = {"OPENAI_API_KEY": "k-test", "GEMINI_API_KEY": "k-test"}


class Resp:
    def __init__(self, body):
        self.body = body

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def read(self):
        return self.body


def raiser(exc):
    def op(req, timeout=0):
        raise exc
    return op


@mock.patch.dict(os.environ, ENV)
class BilledButFailed(unittest.TestCase):
    def prov(self, cls, opener):
        g = BudgetGuard(5.0)
        return cls(budget=g, allow_paid=True, opener=opener), g

    def test_timeout_after_send_settles_the_projection(self):
        p, g = self.prov(OpenAIWebSearchProvider, raiser(socket.timeout("read timed out")))
        with self.assertRaises(ProviderError):
            p.ask("q")
        self.assertAlmostEqual(g.spent, p.est_cost_per_call)

    def test_unparseable_200_settles_the_projection(self):
        p, g = self.prov(OpenAIWebSearchProvider, lambda req, timeout=0: Resp(b"not json"))
        with self.assertRaises(ProviderError):
            p.ask("q")
        self.assertAlmostEqual(g.spent, p.est_cost_per_call)

    def test_refused_before_send_costs_nothing(self):
        err = urllib.error.URLError(ConnectionRefusedError())
        p, g = self.prov(OpenAIWebSearchProvider, raiser(err))
        with self.assertRaises(ProviderError):
            p.ask("q")
        self.assertEqual(g.spent, 0.0)

    def test_http_error_answer_costs_nothing(self):
        err = urllib.error.HTTPError("u", 429, "x", {}, io.BytesIO(b""))
        p, g = self.prov(OpenAIWebSearchProvider, raiser(err))
        with self.assertRaises(ProviderError):
            p.ask("q")
        self.assertEqual(g.spent, 0.0)

    def test_gemini_without_grounding_is_settled_and_permanent(self):
        body = json.dumps({"candidates": [{"content": {"parts": [{"text": "x"}]}}],
                           "usageMetadata": {"promptTokenCount": 100, "candidatesTokenCount": 200}}).encode()
        p, g = self.prov(GeminiGroundedProvider, lambda req, timeout=0: Resp(body))
        with self.assertRaises(ProviderError) as cm:
            p.ask("q")
        self.assertEqual((cm.exception.reason, cm.exception.permanent), ("grounding_missing", True))
        self.assertGreater(g.spent, 0.0)


if __name__ == "__main__":
    unittest.main()
