"""R1 accuracy audit, part 2: /health. With AVC_ACCURACY=1 one extra key, accuracy: true when R1 is ready (a valid product id, a
valid checkout link and a valid cap), else false; never a value. With the flag off the JSON bytes equal main (see
test_accuracy_flagoff.py for the pin)."""
import json
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from test_accuracy_intake import LINK, PID, AccBase, http  # noqa: E402
import server  # noqa: E402


class Health(AccBase):
    def setUp(self):
        super().setUp()
        os.environ["AIVIS_ACCURACY_LINK"] = LINK

    def get(self):
        code, head, raw = http("GET", "/health/full")
        self.assertEqual(code, 200)
        return json.loads(raw), raw

    def test_ready_when_id_link_and_cap_are_valid(self):
        body, _ = self.get()
        self.assertIs(body["accuracy"], True)
        self.assertEqual(server.health()["accuracy"], True)

    def test_each_missing_or_invalid_part_makes_it_false(self):
        cases = (("AIVIS_ACCURACY_PRODUCT", None), ("AIVIS_ACCURACY_PRODUCT", "not-a-uuid"), ("AIVIS_ACCURACY_LINK", None),
                 ("AIVIS_ACCURACY_LINK", "https://example.com/pay"), ("AIVIS_ACCURACY_LINK", "http://buy.polar.sh/polar_cl_x"),
                 ("AIVIS_ACCURACY_CAP_USD", None), ("AIVIS_ACCURACY_CAP_USD", ""), ("AIVIS_ACCURACY_CAP_USD", "abc"),
                 ("AIVIS_ACCURACY_CAP_USD", "0"), ("AIVIS_ACCURACY_CAP_USD", "-1"), ("AIVIS_ACCURACY_CAP_USD", "nan"))
        for name, value in cases:
            saved = os.environ.get(name)
            if value is None:
                os.environ.pop(name, None)
            else:
                os.environ[name] = value
            self.assertIs(self.get()[0]["accuracy"], False, (name, value))
            os.environ[name] = saved
        self.assertIs(self.get()[0]["accuracy"], True)

    def test_a_product_id_that_clashes_with_a_live_product_is_not_ready(self):
        os.environ["AIVIS_ACCURACY_PRODUCT"] = "5a9d5f7a-72a6-4ea4-8ae7-e9d4ac498fde"
        self.assertIs(self.get()[0]["accuracy"], False)

    def test_never_a_value(self):
        body, raw = self.get()
        for secret in (PID, LINK, "2.5", "polar_cl", "buy.polar.sh"):
            self.assertNotIn(secret.encode(), raw, secret)
        self.assertEqual(type(body["accuracy"]), bool)

    def test_exactly_one_more_key_and_the_others_are_unchanged(self):
        on, _ = self.get()
        os.environ["AVC_ACCURACY"] = "0"
        off, raw_off = self.get()
        self.assertNotIn("accuracy", off)
        self.assertEqual({k: v for k, v in on.items() if k != "accuracy"}, off)
        self.assertEqual(list(on).count("accuracy"), 1)

    def test_only_the_exact_string_one_turns_the_key_on(self):
        for v in ("", "0", "true", "yes", "on", " 1", "1 "):
            os.environ["AVC_ACCURACY"] = v
            self.assertNotIn("accuracy", self.get()[0], repr(v))
        del os.environ["AVC_ACCURACY"]
        self.assertNotIn("accuracy", self.get()[0])

    def test_the_cap_is_never_defaulted_to_ready(self):
        os.environ.pop("AIVIS_ACCURACY_CAP_USD")
        os.environ["AIVIS_ORDER_CAP_USD"] = "50"
        self.assertIs(self.get()[0]["accuracy"], False)


if __name__ == "__main__":
    unittest.main()
