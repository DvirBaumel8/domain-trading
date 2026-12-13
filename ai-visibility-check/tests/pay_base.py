"""Shared fixtures for the paid-order tests (webhooks, fake engine, local server). Not a test module. No network, no real AI call."""
import datetime, http.client, json, os, sys  # noqa: F401
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import test_addons as ta  # noqa: E402  (sets sys.path and env; Base starts the local server and fake vendor APIs)
import ratelimit, server, delivery, products  # noqa: E402,F401  (re-exported to tests)
from aivis.jobs import JobFailed  # noqa: E402

fake_apis, sign = ta.fake_apis, ta.sign
BUYER = "buyer@example.com"


class PayBase(ta.Base):
    def setUp(self):
        self.saved_fake = (dict(fake_apis.TARGET), {k: list(v) for k, v in fake_apis.POOLS.items()})
        super().setUp()
        ratelimit.reset_limits()
        self.engine_calls, self.patches = [], []

    def tearDown(self):
        for p in reversed(self.patches):
            p.stop()
        fake_apis.TARGET.clear(); fake_apis.TARGET.update(self.saved_fake[0])      # other test files rely on the defaults
        fake_apis.POOLS.clear(); fake_apis.POOLS.update(self.saved_fake[1])
        super().tearDown()

    # -- a stand-in for the engine job: counts starts, costs `cost`, or fails
    def fake_engine(self, cost=0.5, fail=False):
        def build(order_dict, cap, roster_fn=None, providers=None):
            self.engine_calls.append(order_dict["order_id"])
            if fail:
                raise JobFailed("fake engine failure", spent=0.0, retryable=True)
            return {"report.html": "<html>REPORT</html>", "answers.json": "[]", "order-log.json": "{}", "spent_usd": cost}
        p = mock.patch("aivis.jobs.build_report", build)
        p.start(); self.patches.append(p)

    # -- webhooks
    def paid_body(self, pid, ref, amount=24500, reason="purchase", email=BUYER, extra=None, items=None, etype="order.paid"):
        d = {"id": ref, "customer": {"email": email}}
        if pid:
            d["product_id"] = pid
        if items is not None:
            d["items"] = items
        if reason is not None:
            d["billing_reason"] = reason
        if amount is not None:
            d["net_amount"] = amount
        d.update(extra or {})
        return json.dumps({"type": etype, "data": d}).encode()

    def pay(self, pid, ref, mid=None, **kw):
        return self.hook(self.paid_body(pid, ref, **kw), mid or "evt-" + ref)

    def refund(self, ref, mid=None):
        return self.hook(self.paid_body("", ref, etype="order.refunded"), mid or "ref-" + ref)

    # -- http
    def call(self, method, path, body=None, headers=None, raw=False):
        c = http.client.HTTPConnection("127.0.0.1", self.port)
        data = body if raw else (json.dumps(body).encode() if body is not None else None)
        c.request(method, path, body=data, headers={**({"Content-Length": str(len(data))} if data is not None else {}),
                                                    **(headers or {})})
        r = c.getresponse()
        out = r.read()
        return r.status, out, dict(r.getheaders())

    def jcall(self, method, path, body=None, headers=None):
        st, out, h = self.call(method, path, body, headers)
        try:
            return st, json.loads(out)
        except ValueError:
            return st, out.decode("utf-8", "replace")
