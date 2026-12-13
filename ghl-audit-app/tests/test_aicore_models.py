"""Every model the audit app can run is priced in libs/py/aicore/models.json (a model change is one line in llm.py plus a row)."""
import unittest

import llm
from aicore import client as aicore


class TestModelsPriced(unittest.TestCase):
    def test_default_models_have_price_rows(self):
        for engine, model in llm.DEFAULT_MODELS.items():
            self.assertTrue(aicore.is_priced(llm.PROVIDER[engine], model), (engine, model))

    def test_an_unpriced_model_is_refused_before_any_call_and_costs_nothing(self):
        calls = []
        meter = llm.Meter(1.0)
        client = llm.ClaudeSearch("k", "claude-unpriced", meter, opener=lambda *a, **k: calls.append(1))
        with self.assertRaises(llm.EngineError) as cm:
            client.ask("q")
        self.assertEqual((str(cm.exception), calls, meter.spent, meter._m.held()), ("claude:unpriced_model", [], 0.0, 0))


if __name__ == "__main__":
    unittest.main()
