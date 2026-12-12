"""The agency portal claim needs the purchase email AND the Polar order id of that bundle."""
import os, sys, unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import agency_base as ab  # noqa: E402
from agency_base import BUNDLE5, BUYER  # noqa: E402

NOMATCH = b'{"error": "We could not match those details."}'


class ClaimNeedsOrderId(ab.AgencyBase):
    def claim(self, body, n):
        return self.call("POST", "/agency/claim", body, {"CF-Connecting-IP": f"203.0.113.{n}"})

    def test_email_alone_returns_nothing(self):
        self.pay(BUNDLE5, "pol_n1")
        st, body, _ = self.claim({"email": BUYER}, 1)
        self.assertEqual((st, body), (404, NOMATCH))
        st, body, _ = self.claim({"email": BUYER, "order_id": "  "}, 2)
        self.assertEqual((st, body), (404, NOMATCH))

    def test_email_and_matching_order_id_open_the_portal(self):
        self.pay(BUNDLE5, "pol_n2")
        st, j = self.jcall("POST", "/agency/claim", {"email": BUYER, "order_id": "pol_n2"})
        self.assertEqual(st, 200)
        self.assertTrue(j["portal"].startswith("/agency/p/"))

    def test_wrong_order_id_or_wrong_email_look_alike(self):
        self.pay(BUNDLE5, "pol_n3")
        a = self.claim({"email": BUYER, "order_id": "pol_other"}, 3)
        b = self.claim({"email": "nobody@example.com", "order_id": "pol_n3"}, 4)
        self.assertEqual((a[0], a[1], b[0], b[1]), (404, NOMATCH, 404, NOMATCH))


if __name__ == "__main__":
    unittest.main()
