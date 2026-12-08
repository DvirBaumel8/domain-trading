"""Shared fixtures for the monthly-plan tests (CR-AVC-FREEMIUM-B1). Not a test module. No network, no engine call:
every run uses the fake build_report of agency_base."""
import datetime, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import agency_base as ab  # noqa: E402
import server, delivery, products, monthly, agency  # noqa: E402,F401  (re-exported to tests)

MPID = "00000000-0000-4000-8000-0000000000aa"          # test-only product id, set through the environment
MLINK = "https://buy.polar.sh/polar_cl_TESTONLYmonthlyLink0001"
SUB = "sub_test_0000000001"
SUB2 = "sub_test_0000000002"
MONTHLY_ENV = ("AVC_MONTHLY", "AIVIS_MONTHLY_PRODUCT", "AIVIS_MONTHLY_LINK", "AIVIS_MONTHLY_PLAN_CAP_USD",
               "AIVIS_MONTHLY_PORTAL_URL", "AIVIS_GEMINI_MODE", "AIVIS_ORDER_CAP_USD", "AIVIS_ROUNDS", "AIVIS_PROMPTS")
BUYER = ab.BUYER
ORDER = {"business": "DrainMaster", "city": "Columbus, OH", "niche": "plumber", "email": BUYER, "website": ""}


class MonthlyBase(ab.AgencyBase):
    def setUp(self):
        super().setUp()
        for k in MONTHLY_ENV:
            os.environ.pop(k, None)
        os.environ.update({"AVC_MONTHLY": "1", "AIVIS_MONTHLY_PRODUCT": MPID, "AIVIS_MONTHLY_LINK": MLINK,
                           "AIVIS_MONTHLY_PLAN_CAP_USD": "30", "AIVIS_GEMINI_MODE": "memory"})
        self.utc = datetime.datetime(2026, 12, 8, 12, 0, tzinfo=datetime.timezone.utc)
        self.saved_m = (monthly.utcnow, monthly.mono)
        monthly.utcnow = lambda: self.utc
        self.mono_t = 1000.0
        monthly.mono = lambda: self.mono_t
        monthly.reset_limits()
        self.saved_hooks = (delivery.GATE, delivery.SETTLE, delivery.OPTED_OUT, delivery.STATUS_EXTRA, delivery.MAILER)
        self.fake_engine(cost=2.9)

    def tearDown(self):
        monthly.utcnow, monthly.mono = self.saved_m
        (delivery.GATE, delivery.SETTLE, delivery.OPTED_OUT, delivery.STATUS_EXTRA, delivery.MAILER) = self.saved_hooks
        super().tearDown()

    def intake(self, email=BUYER):
        return super().intake(email)

    # -- webhooks
    def mbody(self, ref, reason="subscription_create", amount=2900, sid=SUB, pid=MPID, **kw):
        extra = {"subscription_id": sid} if sid is not None else {}
        extra.update(kw.pop("extra", {}))
        return self.paid_body(pid, ref, amount=amount, reason=reason, extra=extra, **kw)

    def mpay(self, ref, mid=None, **kw):
        return self.hook(self.mbody(ref, **kw), mid or "evt-" + ref)

    def sub_event(self, kind, modified_at=None, sid=SUB, mid=None, **data):
        d = {"id": sid, **data}
        if modified_at:
            d["modified_at"] = modified_at
        body = json.dumps({"type": "subscription." + kind, "data": d}).encode()
        return self.hook(body, mid or f"sube-{kind}-{sid}-{modified_at}-{len(self.sent)}")

    def sub(self, sid=SUB):
        return self.store().get(f"subscriptions/{sid}.json")[0]

    def sub_orders(self, sid=SUB):
        return sorted((o for o in self.orders() if o.get("subscription_id") == sid), key=lambda o: o["cycle"])

    def first_cycle(self, ref="pol_m1", email=BUYER):
        """A subscriber with an intake and a paid first cycle."""
        self.intake(email)
        code, res = self.mpay(ref, email=email)
        self.assertEqual((code, res["status"]), (200, "paid"), res)
        return res["order_id"]

    def token_of(self, oid):
        return self.store().get(f"orders/{oid}.json")[0]["token"]
