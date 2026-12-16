"""Shared fixtures for the Agency Report Pack tests (CR-133, restored by CR-avc-agency-page-only-on-sale-2026-12-14). Not a
test module. No network, no real AI call, no Polar call. The agency switches are set here, inside the tests only (A3.2).

The product ids are the Polar ids of the four packs and the base check (A3.3): public identifiers, used here only to prove the
id -> pack size mapping. The checkout links are test-only (`TESTONLY`): no test ever fetches a Polar URL."""
import os

from pay_base import PayBase, BUYER as _PAY_BUYER, ta, fake_apis, sign, server, delivery, products, JobFailed  # noqa: F401
import agency  # noqa: E402,F401  (re-exported to tests)
import ratelimit  # noqa: E402,F401

PACK_IDS = {1: "a3f28570-ea53-4569-b5f0-d6bb99fb8770", 5: "9d884ffa-3bd1-4d69-a22d-49f566f2a328",
            10: "950d6ba2-e629-4048-bba9-0660e9bb2d34", 25: "73803293-df7e-47c1-8764-1a9ba197104d"}
PACK_PRICES_USD = {1: 59, 5: 245, 10: 475, 25: 1075}
BASE_ID = "5a9d5f7a-72a6-4ea4-8ae7-e9d4ac498fde"
PACK_LINKS = {n: f"https://buy.polar.sh/polar_cl_TEST-agency-pack-{n:02d}" for n in PACK_IDS}
BUNDLE1, BUNDLE5 = PACK_IDS[1], PACK_IDS[5]
AGENCY_ENV = [f"AIVIS_AGENCY_{w}_{n}" for w in ("PRODUCT", "LINK") for n in (1, 5, 10, 25)]
BUYER = "agency.buyer@example.com"
AGENCY = {"name": "Northwind Digital", "accent": "#1D4ED8", "contact_line": "northwind.example"}
CLIENT_A = {"business": "Austin Dental Spa", "city": "Austin, TX", "niche": "dentist", "website": "https://example.com"}
CLIENT_B = {"business": "Phoenix Roofing Co", "city": "Phoenix, AZ", "niche": "roofer", "website": "https://example.org"}
CLIENT_C = {"business": "Saint Paul Plumbing", "city": "Saint Paul, MN", "niche": "plumber"}
MORE = [{"business": f"{n} Plumbing", "city": c, "niche": "plumber"} for n, c in (
    ("Denver", "Denver, CO"), ("Boise", "Boise, ID"), ("Tampa", "Tampa, FL"), ("Reno", "Reno, NV"),
    ("Omaha", "Omaha, NE"), ("Tulsa", "Tulsa, OK"), ("Fargo", "Fargo, ND"), ("Macon", "Macon, GA"))]


def all_packs_env():
    """AIVIS_AGENCY=1 and the four packs' product ids and test-only links (what a test sets to put all four on sale)."""
    return {"AIVIS_AGENCY": "1", **{f"AIVIS_AGENCY_PRODUCT_{n}": pid for n, pid in PACK_IDS.items()},
            **{f"AIVIS_AGENCY_LINK_{n}": link for n, link in PACK_LINKS.items()}}


class AgencyBase(PayBase):
    def setUp(self):
        super().setUp()
        self.saved_env = {k: os.environ.pop(k, None) for k in AGENCY_ENV + ["AIVIS_AGENCY", "AIVIS_PACK_DAILY_CAP_USD"]}
        os.environ["AIVIS_AGENCY"] = "1"
        os.environ["AIVIS_AGENCY_PRODUCT_1"], os.environ["AIVIS_AGENCY_PRODUCT_5"] = BUNDLE1, BUNDLE5
        self.saved_agency = (agency.now, ratelimit.mono)
        agency.now = lambda: self.clock

    def tearDown(self):
        for k, v in self.saved_env.items():
            os.environ.pop(k, None)
            if v is not None:
                os.environ[k] = v
        agency.now, ratelimit.mono = self.saved_agency
        super().tearDown()

    def paid_body(self, pid, ref, amount=24500, reason="purchase", email=BUYER, **kw):
        return super().paid_body(pid, ref, amount=amount, reason=reason, email=email, **kw)

    def bundles(self):
        return [self.store().get(f"bundles/{f}")[0] for f in self.files("bundles")]

    def new_bundle(self, pid=BUNDLE5, ref="pol_ord_1", n=None):
        self.assertEqual(self.pay(pid, ref)[1]["status"], "bundle")
        st, j = self.jcall("POST", "/agency/claim", {"order_id": ref, "email": BUYER})
        self.assertEqual(st, 200)
        token = j["portal"].rsplit("/", 1)[1]
        return token, agency.bundle_id(ref)

    def run_client(self, token, client, **extra):
        return self.jcall("POST", f"/agency/p/{token}/run", {**client, **extra})

    def state(self, token):
        return self.jcall("GET", f"/agency/p/{token}/state")[1]

    def orders_of(self, bid):
        return [o for o in self.orders() if o.get("bundle_id") == bid]
