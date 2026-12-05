"""R2-SSRF section 3: the two buyer-facing intake paths reject a port other than 80/443 and any userinfo.
Order.validate stays lenient (the fetch layer enforces). $0, no network."""
import os, sys, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "engine"))
import test_server as ts          # sets up the temp orders folder and the no-network guard
import agency
from aivis.order import Order

server = ts.server
MSG = "That website doesn't look right. Enter it like https://www.example.com (or leave it empty)."
CLIENT = {"business": "Acme Dental", "city": "Austin, TX", "niche": "dentist"}


def form(w):
    return server.clean({**ts.ORDER, "website": w})["website"]


def agency_row(w):
    return agency.clean_client({**CLIENT, "website": w})["website"]


class WebsiteIntake(unittest.TestCase):
    def both_reject(self, w):
        with self.assertRaises(ValueError, msg=w) as a:
            form(w)
        self.assertEqual(str(a.exception), MSG)
        with self.assertRaises(agency.AgencyError, msg=w) as b:
            agency_row(w)
        self.assertEqual(str(b.exception), MSG)

    def test_form_and_agency_intake_reject_userinfo(self):
        for w in ("https://user@site.example", "https://user:pass@site.example/", "https://@site.example", "user@site.example"):
            self.both_reject(w)

    def test_form_and_agency_intake_reject_ports_other_than_80_443(self):
        for w in ("https://site.example:8080", "site.example:6379/x", "http://site.example:22/", "https://site.example:0"):
            self.both_reject(w)

    def test_a_normal_website_is_still_accepted(self):
        for w, want in (("site.example", "https://site.example"), ("http://site.example:80/a?b=1", "http://site.example:80/a?b=1"),
                        ("https://www.site.example:443", "https://www.site.example:443"), ("", "")):
            self.assertEqual(form(w), want)
            self.assertEqual(agency_row(w), want)

    def test_a_stored_order_with_such_a_website_is_not_failed_by_validate(self):
        base = {"order_id": "ORD-1-abc123", "business_name": "Acme Dental", "city": "Austin, TX", "niche": "dentist"}
        o = Order.from_dict({**base, "website": "https://site.example:8080/x"})
        self.assertEqual(o.website, "https://site.example:8080/x")        # the fetch layer refuses it (blocked:port)
        self.assertEqual(Order.from_dict({**base, "website": "site.example:6379"}).website, "https://site.example:6379")


if __name__ == "__main__":
    unittest.main()
