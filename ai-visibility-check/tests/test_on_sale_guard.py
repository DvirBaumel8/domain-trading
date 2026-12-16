"""CR-avc-agency-page-only-on-sale-2026-12-14: the on-sale registry (products.on_sale), its CI guard (site/onsale.py, also run by
deploy/golive_check.py), the read-only Polar drift check, and the four Agency Report Packs end to end. Offline and $0: the
agency switches are set inside the tests only (A3.2), every engine call goes to the fake vendors, no Polar URL is fetched
(each Buy button is followed to the /go/ interstitial page served in-process by the server)."""
import importlib.util, os, re, unittest
from unittest import mock

import agency_base as ab
from agency_base import BUYER, CLIENT_C, PACK_IDS, PACK_LINKS, PACK_PRICES_USD
import agency, onsale, products, server

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_spec = importlib.util.spec_from_file_location("golive_check", os.path.join(ROOT, "deploy", "golive_check.py"))
gc = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(gc)
AGENCY_KEYS = ["payLinkAgency1", "payLinkAgency5", "payLinkAgency10", "payLinkAgency25"]


def unset_agency():
    for k in [k for k in os.environ if k.startswith("AIVIS_AGENCY") or k == "AIVIS_PACK_DAILY_CAP_USD"]:
        os.environ.pop(k)


class Guard(ab.AgencyBase):
    """A3.4: the guard compares the registry with the pay-link keys, the page Buy buttons and the order.paid mapping."""
    def buttons(self, path):
        return re.findall(r'href="/go/(payLinkAgency\d+)"', self.call("GET", path)[1].decode())

    def test_agency_unset_no_pack_is_on_sale_and_the_guard_passes(self):
        unset_agency()
        self.assertEqual([e["key"] for e in products.on_sale()], ["payLinkCheck"])
        self.assertEqual(onsale.problems(server), [])
        self.assertEqual(self.call("GET", "/agency.html")[0], 404)
        for k in AGENCY_KEYS:
            self.assertEqual(self.call("GET", "/go/" + k)[0], 404, k)
        for p in onsale.pages(server):
            self.assertNotIn("payLinkAgency", self.call("GET", p)[1].decode(), p)

    def test_agency_set_all_four_packs_are_on_sale_and_the_guard_passes(self):
        os.environ.update(ab.all_packs_env())
        reg = {e["key"]: e for e in products.on_sale()}
        self.assertEqual(sorted(reg), sorted(["payLinkCheck"] + AGENCY_KEYS))
        for n, pid in PACK_IDS.items():                       # A3.3: id -> pack size and price
            e = reg[f"payLinkAgency{n}"]
            self.assertEqual((e["product_id"], e["reports"], e["price_usd"], e["page"]), (pid, n, PACK_PRICES_USD[n], "/agency.html"))
            self.assertEqual(products.paid_info(pid)["reports"], n)
        self.assertEqual(reg["payLinkCheck"]["product_id"], ab.BASE_ID)
        self.assertEqual(onsale.problems(server), [])
        self.assertEqual(self.buttons("/agency.html"), AGENCY_KEYS)

    def test_each_buy_button_renders_the_go_interstitial(self):
        """Amendment 2: each pack's Buy button is /go/<key>, and that page (served in-process) links to its own checkout
        and nothing else. The Polar URL itself is never fetched."""
        os.environ.update(ab.all_packs_env())
        for n in PACK_IDS:
            key = f"payLinkAgency{n}"
            self.assertIn(key, self.buttons("/agency.html"))
            st, _, body = onsale.http(server, "GET", "/go/" + key)
            self.assertEqual((st, body), (200, server.go_page(PACK_LINKS[n])))
            self.assertEqual(re.findall(r'href="(https://[^"]+)"', body.decode()), [PACK_LINKS[n]])
            st, _, body = onsale.http(server, "GET", f"/go/{key}?ref=x-agency")
            self.assertIn(PACK_LINKS[n] + "?reference_id=x-agency", body.decode())

    def test_a_pack_removed_from_the_registry_disappears_from_every_page_and_its_go_key_is_404(self):
        """Acceptance 2."""
        os.environ.update(ab.all_packs_env())
        os.environ.pop("AIVIS_AGENCY_LINK_10")
        self.assertNotIn("payLinkAgency10", [e["key"] for e in products.on_sale()])
        self.assertEqual(self.buttons("/agency.html"), ["payLinkAgency1", "payLinkAgency5", "payLinkAgency25"])
        self.assertEqual(self.call("GET", "/go/payLinkAgency10")[0], 404)
        for p in onsale.pages(server):
            self.assertNotIn("payLinkAgency10", self.call("GET", p)[1].decode(), p)
        self.assertEqual(onsale.problems(server), [])

    def test_the_guard_fails_without_a_delivery_mapping(self):
        os.environ.update(ab.all_packs_env())
        real = products.paid_info
        with mock.patch.object(products, "paid_info", lambda pid: None if pid == PACK_IDS[5] else real(pid)):
            self.assertEqual(onsale.problems(server), ["payLinkAgency5: no order.paid delivery mapping"])

    def test_the_guard_fails_without_a_page_button(self):
        os.environ.update(ab.all_packs_env())
        real = server.agency_web.bundle_page
        with mock.patch.object(server.agency_web, "bundle_page",
                               lambda raw: real(raw).replace(b'href="/go/payLinkAgency25"', b'href="/"')):
            self.assertEqual(onsale.problems(server), ["payLinkAgency25: no Buy button on /agency.html"])

    def test_the_guard_fails_without_a_pay_link_key_or_go_page(self):
        os.environ.update(ab.all_packs_env())
        real = products.on_sale
        with mock.patch.object(products, "on_sale", lambda: [dict(e, key="") if e["key"] == "payLinkAgency1" else e for e in real()]):
            found = onsale.problems(server)
        self.assertIn("Agency Report Pack (1): no pay-link key", found)
        with mock.patch.object(products, "go_links", lambda: {}):
            self.assertIn("payLinkCheck: /go/payLinkCheck does not serve its checkout page", onsale.problems(server))

    def test_the_guard_fails_on_a_button_or_go_key_for_a_product_not_on_sale(self):
        os.environ.update(ab.all_packs_env())
        real_page, real_links = server.agency_web.bundle_page, products.go_links
        with mock.patch.object(server.agency_web, "bundle_page",
                               lambda raw: real_page(raw).replace(b"</table>", b'<a href="/go/payLinkBundle">Buy</a></table>', 1)):
            self.assertEqual(onsale.problems(server), ["/agency.html: Buy button for payLinkBundle, which is not on sale"])
        with mock.patch.object(products, "go_links", lambda: {**real_links(), "payLinkBundle": products.PAY_LINKS["payLinkBundle"]}):
            self.assertEqual(onsale.problems(server), ["/go/payLinkBundle is served but payLinkBundle is not on sale"])

    def test_the_ci_self_check_states_pass(self):
        self.assertEqual(onsale.self_check(), {"unset": [], "agency": []})

    def test_golive_check_runs_the_guard(self):
        lines = gc.onsale_guard()
        self.assertEqual(lines, ["on-sale guard (unset): ok", "on-sale guard (agency): ok"])
        with mock.patch.object(gc, "onsale_guard", lambda: ["on-sale guard (agency): broken: payLinkAgency5: no Buy button"]):
            lines, broken, info = gc.evaluate("")
        self.assertTrue(broken)
        lines, broken, info = gc.evaluate("")
        self.assertFalse(broken)
        self.assertIn("agency packs: off", info)

    def test_golive_check_reads_the_agency_switches(self):
        good = "\n".join(f"{k}={v}" for k, v in ab.all_packs_env().items())
        self.assertEqual(gc.check_agency(gc.parse(good)[0]), ([], True))
        self.assertEqual(gc.check_agency({}), ([], False))
        bad = gc.check_agency(gc.parse(good.replace(PACK_LINKS[10], "http://x"))[0])[0]
        self.assertEqual(bad, ["AIVIS_AGENCY_LINK_10 is missing or not a Polar checkout link"])
        self.assertTrue(gc.check_agency({"AIVIS_AGENCY": "yes"})[0])
        self.assertTrue(gc.check_agency({"AIVIS_PACK_DAILY_CAP_USD": "lots"})[0])
        same = dict(gc.parse(good)[0], AIVIS_AGENCY_PRODUCT_25=PACK_IDS[1])
        self.assertIn("AIVIS_AGENCY_PRODUCT_25 repeats another pack's product id", gc.check_agency(same)[0])


class Drift(unittest.TestCase):
    """Item 3: the registry against a Polar catalog given as data (no Polar call)."""
    REG = [{"key": "payLinkCheck", "product_id": ab.BASE_ID, "price_usd": 149},
           *({"key": f"payLinkAgency{n}", "product_id": pid, "price_usd": PACK_PRICES_USD[n]} for n, pid in PACK_IDS.items())]

    def catalog(self, archived=(), **over):
        cat = [{"id": e["product_id"], "is_archived": e["product_id"] in archived,
                "prices": [{"amount_type": "fixed", "price_amount": e["price_usd"] * 100}]} for e in self.REG]
        cat.append({"id": "46231531-e36e-4149-aa6c-2d8c59edba87", "is_archived": True, "name": "AI Visibility Bundle"})
        return cat

    def test_matched_catalog_passes(self):
        self.assertEqual(onsale.drift(self.REG, self.catalog()), [])

    def test_an_archived_product_still_in_the_registry_fails(self):
        self.assertEqual(onsale.drift(self.REG, self.catalog(archived={PACK_IDS[10]})),
                         ["payLinkAgency10: on sale on the site but archived in Polar"])

    def test_a_product_missing_from_the_catalog_fails(self):
        cat = [p for p in self.catalog() if p["id"] != PACK_IDS[25]]
        self.assertEqual(onsale.drift(self.REG, cat), ["payLinkAgency25: on sale on the site but missing from the Polar catalog"])

    def test_a_price_that_differs_fails(self):
        cat = self.catalog()
        cat[1]["prices"][0]["price_amount"] = 4900
        self.assertEqual(onsale.drift(self.REG, cat), ["payLinkAgency1: the site price differs from the Polar price"])

    def test_an_active_polar_product_with_no_button_fails_unless_ignored(self):
        extra = "00000000-0000-4000-8000-0000000000ee"
        cat = self.catalog() + [{"id": extra, "is_archived": False}]
        self.assertEqual(onsale.drift(self.REG, cat), [f"Polar product {extra} is on sale with no Buy button on the site"])
        self.assertEqual(onsale.drift(self.REG, cat, ignore=[extra]), [])

    def test_the_live_registry_with_agency_on_matches_the_a33_catalog(self):
        with mock.patch.dict(os.environ, ab.all_packs_env()):
            self.assertEqual(onsale.drift(products.on_sale(), self.catalog()), [])
        with mock.patch.dict(os.environ, {"AIVIS_AGENCY": ""}):
            self.assertEqual(onsale.drift(products.on_sale(), self.catalog(), ignore=PACK_IDS.values()), [])


class PacksEndToEnd(ab.AgencyBase):
    """Amendment 2: for each pack, a signed fake order.paid delivers it end to end at $0: the pack of N reports is created,
    the buyer opens the portal, runs a report through the fake vendors, and gets the page and the PDF."""
    def test_each_pack_is_delivered(self):
        os.environ.update(ab.all_packs_env())
        ab.fake_apis.TARGET["name"] = CLIENT_C["business"]
        for n, pid in PACK_IDS.items():
            with self.subTest(pack=n):
                ref = f"pol_pack_{n}"
                code, res = self.pay(pid, ref, amount=PACK_PRICES_USD[n] * 100)       # signed by the test secret (hook)
                self.assertEqual((code, res["status"], res["reports"]), (200, "bundle", n))
                st, j = self.jcall("POST", "/agency/claim", {"order_id": ref, "email": BUYER})
                self.assertEqual(st, 200, j)
                token = j["portal"].rsplit("/", 1)[1]
                self.assertEqual(self.state(token)["left"], n)
                self.assertEqual(self.run_client(token, CLIENT_C)[0], 200)
                (o,) = self.orders_of(agency.bundle_id(ref))
                self.assertEqual(o["status"], "ready")
                self.assertEqual(self.state(token)["left"], n - 1)
                st, body, _ = self.call("GET", "/r/" + o["token"])
                self.assertEqual(st, 200)
                self.assertIn(CLIENT_C["business"], body.decode())
                st, body, h = self.call("GET", f"/r/{o['token']}.pdf")
                self.assertEqual((st, h["Content-Type"], body[:4]), (200, "application/pdf", b"%PDF"))

    def test_a_pack_paid_below_its_price_is_held(self):
        os.environ.update(ab.all_packs_env())
        for n, pid in PACK_IDS.items():
            self.assertEqual(self.pay(pid, f"pol_low_{n}", amount=PACK_PRICES_USD[n] * 100 - 1)[1]["status"], "held", n)
        self.assertEqual(self.bundles(), [])

    def test_agency_unset_a_pack_payment_is_an_unknown_product(self):
        unset_agency()
        self.assertEqual(self.pay(PACK_IDS[25], "pol_off", amount=107500)[1]["status"], "unknown_product")
        self.assertEqual(self.bundles(), [])


if __name__ == "__main__":
    unittest.main()
