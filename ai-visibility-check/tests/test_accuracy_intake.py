"""R1 accuracy audit, part 2: POST /api/intake-accuracy (AVC_ACCURACY=1). Also the shared base of the R1 site tests (AccBase):
the handler is driven through server.H on in-memory connections, so there is no socket and the no-network guard of the CR is on.
Fictional data only (phone 555-0100 to 555-0199, example.test / example.com)."""
import base64
import hashlib
import hmac
import io
import json
import os
import sys
import tempfile
import time
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "site"))
sys.path.insert(0, os.path.join(HERE, "..", "engine"))
import delivery  # noqa: E402
import products  # noqa: E402
import server  # noqa: E402
from aivis.order import US_ONLY_MSG  # noqa: E402

GUARDED = ("urllib.request.urlopen", "socket.socket.connect", "socket.create_connection",
           "http.client.HTTPConnection.request", "http.client.HTTPSConnection.request")
PID = "00000000-0000-4000-8000-0000000000a1"            # test-only R1 product id, set through the environment
LINK = "https://buy.polar.sh/polar_cl_TESTONLYaccuracyLink01"
EMAIL = "owner.one@example.test"
FAKE_KEY = "test-key-not-real"
GOLDEN = os.path.join(HERE, "..", "engine", "tests", "fixtures", "accuracy", "golden")
PINS = os.path.join(HERE, "..", "engine", "tests", "fixtures", "accuracy", "job", "flagoff_pins.json")


def _boom(*a, **k):
    raise AssertionError("network")


class Conn:
    """An in-memory connection for server.H: no socket."""
    def __init__(self, raw):
        self.inp, self.out = io.BytesIO(raw), io.BytesIO()

    def makefile(self, mode, *a, **k):
        return self.inp if "r" in mode else self.out

    def sendall(self, b):
        self.out.write(b)

    def settimeout(self, t):
        pass

    def setsockopt(self, *a):
        pass


def http(method, path, body=b"", headers=None, length=None):
    h = {"Host": "127.0.0.1:1", "Content-Length": str(len(body) if length is None else length), **(headers or {})}
    raw = (f"{method} {path} HTTP/1.1\r\n" + "".join(f"{k}: {v}\r\n" for k, v in h.items()) + "\r\n").encode() + body
    c = Conn(raw)
    server.H(c, ("127.0.0.1", 1), None)
    head, _, rest = c.out.getvalue().partition(b"\r\n\r\n")
    return int(head.split(b" ", 2)[1]), head.decode("latin-1"), rest


def sign(body, mid):
    ts = str(int(time.time()))
    mac = hmac.new(b"test-secret", f"{mid}.{ts}.".encode() + body, hashlib.sha256).digest()
    return {"webhook-id": mid, "webhook-timestamp": ts, "webhook-signature": "v1," + base64.b64encode(mac).decode()}


def facts_body(**over):
    d = {"business_name": "Maple Leaf Dental", "city": "Austin, TX", "niche": "dentist", "street": "123 Main Street",
         "zip": "78701", "phone": "(512) 555-0142", "website": "https://www.example.com", "email": EMAIL,
         "services": ["teeth cleaning", "dental implants"], "consent": True,
         "hours": [["09:00", "17:00"]] * 5 + [["10:00", "14:00"], "closed"]}
    d.update(over)
    return d


class AccBase(unittest.TestCase):
    """AVC_ACCURACY=1, a valid test product id, a temp order store, a fake alert channel, no network, no real key."""
    flag = "1"

    def setUp(self):
        for target in GUARDED:
            p = mock.patch(target, side_effect=_boom)
            p.start()
            self.addCleanup(p.stop)
        self.tmp = tempfile.mkdtemp()
        self.saved = (server.LOCAL_ORDERS, server.http_call, delivery.SYNC, server.now, delivery.MAILER)
        self.addCleanup(self._restore)
        env = {k: v for k, v in os.environ.items() if not k.startswith(("AVC_", "AIVIS_", "ORDERS_"))}
        env.update({"POLAR_WEBHOOK_SECRET": "test-secret", "ORDER_ALERT_WEBHOOK_URL": "http://alert.invalid/x",
                    "AIVIS_ALLOW_PAID": "1", "AIVIS_AUTORUN": "1", "OPENAI_API_KEY": FAKE_KEY, "ANTHROPIC_API_KEY": FAKE_KEY,
                    "GEMINI_API_KEY": FAKE_KEY, "AIVIS_ACCURACY_PRODUCT": PID, "AIVIS_ACCURACY_CAP_USD": "2.5"})
        if self.flag is not None:
            env["AVC_ACCURACY"] = self.flag
        p = mock.patch.dict(os.environ, env, clear=True)
        p.start()
        self.addCleanup(p.stop)
        server.LOCAL_ORDERS = self.tmp
        self.sent = []
        server.http_call = lambda req, timeout=15: (self.sent.append(json.loads(req.data)) or (200, b"ok"))
        delivery.SYNC = True
        server.now = lambda: self.clock
        self.clock = __import__("datetime").datetime(2026, 12, 14, 10, 0)

    def _restore(self):
        server.LOCAL_ORDERS, server.http_call, delivery.SYNC, server.now, delivery.MAILER = self.saved

    # ---- helpers
    def store(self):
        return server.Store()

    def texts(self):
        return [m["text"] for m in self.sent]

    def post(self, body, path="/api/intake-accuracy", ctype="application/json", **kw):
        data = body if isinstance(body, bytes) else json.dumps(body).encode()
        return http("POST", path, data, {"Content-Type": ctype}, **kw)

    def intake(self, **over):
        code, _, raw = self.post(facts_body(**over))
        self.assertEqual(code, 200, raw)
        return json.loads(raw)["order_id"]

    def order(self, oid):
        return self.store().get(f"orders/{oid}.json")[0]

    def orders(self):
        d = os.path.join(self.tmp, "orders")
        return [self.store().get(f"orders/{f}")[0] for f in sorted(os.listdir(d))] if os.path.isdir(d) else []

    def files(self, folder):
        d = os.path.join(self.tmp, folder)
        return sorted(os.listdir(d)) if os.path.isdir(d) else []

    def hook(self, body, mid):
        return server.handle_polar(sign(body, mid), body)

    def paid_body(self, ref, pid=PID, amount=3900, reason="purchase", email=EMAIL, extra=None):
        d = {"id": ref, "customer": {"email": email}, "product_id": pid}
        if reason is not None:
            d["billing_reason"] = reason
        if amount is not None:
            d["net_amount"] = amount
        d.update(extra or {})
        return json.dumps({"type": "order.paid", "data": d}).encode()

    def pay(self, ref, mid=None, **kw):
        return self.hook(self.paid_body(ref, **kw), mid or "evt-" + ref)

    def tree_text(self):
        """Every byte of every file under the store."""
        out = []
        for root, _, names in os.walk(self.tmp):
            for n in names:
                with open(os.path.join(root, n), "rb") as f:
                    out.append((os.path.join(root, n), f.read().decode("utf-8", "replace")))
        return out


class Valid(AccBase):
    def test_a_valid_record_is_stored_and_a_status_url_returned(self):
        code, head, raw = self.post(facts_body())
        self.assertEqual(code, 200)
        res = json.loads(raw)
        self.assertEqual(sorted(res), ["order_id", "status_url"])
        self.assertTrue(res["status_url"].startswith("/status/"))
        self.assertIn("Cache-Control: no-store", head)
        o = self.order(res["order_id"])
        self.assertEqual((o["order_type"], o["plan"], o["paid"], o["consent"]), ("accuracy", "accuracy", False, True))
        self.assertEqual(o["consent_version"], "r1-consent-2026-12-12")
        self.assertEqual((o["business_name"], o["city"], o["niche"], o["street"], o["zip"]),
                         ("Maple Leaf Dental", "Austin, TX", "dentist", "123 Main Street", "78701"))
        self.assertEqual(o["hours"][:2] + o["hours"][5:], ["09:00-17:00", "09:00-17:00", "10:00-14:00", "closed"])
        self.assertEqual(o["services"], ["teeth cleaning", "dental implants"])
        self.assertNotIn("competitors", o)
        self.assertEqual(o["token"], res["status_url"][len("/status/"):])
        tok, _ = self.store().get(f"tokens/{delivery._tkey(o['token'])}.json")
        self.assertEqual(tok, {"order_id": res["order_id"]})
        idx = self.store().get(f"index/{server.email_key(EMAIL)}.json")[0]
        self.assertEqual(idx["order_ids"], [res["order_id"]])
        self.assertTrue(any("New order" in t for t in self.texts()))

    def test_a_form_post_is_accepted_like_the_base_intake(self):
        q = ("business_name=Maple+Leaf+Dental&city=Austin%2C+TX&niche=dentist&street=123+Main+Street&phone=%28512%29+555-0142"
             "&email=owner.one%40example.test&consent=on&" + "&".join("hours=09%3A00-17%3A00" for _ in range(5)) +
             "&hours=10%3A00-14%3A00&hours=closed&services=teeth+cleaning")
        code, _, raw = self.post(q.encode(), ctype="application/x-www-form-urlencoded")
        self.assertEqual(code, 200, raw)
        self.assertEqual(self.order(json.loads(raw)["order_id"])["order_type"], "accuracy")

    def test_the_flag_on_with_no_product_id_still_accepts_an_intake(self):
        os.environ.pop("AIVIS_ACCURACY_PRODUCT")
        self.assertEqual(self.post(facts_body())[0], 200)

    def test_the_stored_record_has_no_competitors_and_no_free_text_beyond_the_facts(self):
        oid = self.intake()
        keys = set(self.order(oid))
        self.assertEqual(keys, {"order_id", "business_name", "city", "niche", "email", "website", "token", "plan", "order_type",
                                "ref", "paid_ref", "paid", "created_at", "street", "zip", "phone", "services", "consent",
                                "consent_version", "hours"})

    def test_the_status_page_of_an_unpaid_intake_waits_for_payment(self):
        res = json.loads(self.post(facts_body())[2])
        code, _, page = http("GET", res["status_url"])
        self.assertEqual(code, 200)
        self.assertIn(b"Waiting for your payment", page)


class Rejections(AccBase):
    def refused(self, body, message=None, **kw):
        code, _, raw = self.post(body, **kw)
        self.assertEqual(code, 400, raw)
        err = json.loads(raw)["error"]
        if message:
            self.assertEqual(err, message)
        self.assertEqual(self.orders(), [])         # nothing stored before payment
        return err

    def test_non_us_city_state_and_phone_use_the_us_only_message(self):
        self.refused(facts_body(city="Toronto, ON"), US_ONLY_MSG)
        self.refused(facts_body(city="London, UK"), US_ONLY_MSG)
        self.refused(facts_body(city="Austin, CA"), US_ONLY_MSG)                       # not a real place in that state
        self.refused(facts_body(street="123 Main Street, Dallas, NY 10001"), US_ONLY_MSG)    # a state that is not the city's
        self.refused(facts_body(phone="+44 20 7946 0958"), US_ONLY_MSG)
        self.refused(facts_body(phone="(512) 555-014"), US_ONLY_MSG)                   # 9 digits
        self.refused(facts_body(phone="(112) 555-0142"), US_ONLY_MSG)                  # area code starts with 1
        self.refused(facts_body(phone="+52 55 5555 0142"), US_ONLY_MSG)

    def test_consent_and_email_missing_are_400(self):
        for bad in (None, False, "no", ""):
            self.refused(facts_body(consent=bad))
        b = facts_body()
        del b["consent"]
        self.refused(b)
        self.refused(facts_body(email=""))
        b = facts_body()
        del b["email"]
        self.refused(b)
        self.refused(facts_body(email="not-an-email"))

    def test_other_field_errors_are_400(self):
        self.refused(facts_body(business_name="A"))
        self.refused(facts_body(niche="not-a-trade"))
        self.refused(facts_body(street="Main Street"))                               # must start with a number
        self.refused(facts_body(zip="7870"))
        self.refused(facts_body(hours=[["09:00", "17:00"]] * 6))
        self.refused(facts_body(hours=[["9am", "5pm"]] * 7))
        self.refused(facts_body(services=["a b", "c d", "e f", "g h"]))
        self.refused(facts_body(services=["x"]))
        self.refused(b"not json")
        self.refused(b"[1,2]")

    def test_every_field_limit_accepts_the_maximum_and_refuses_one_over(self):
        for field, limit, make in (
                ("business_name", 120, lambda n: "N" * n),
                ("street", 100, lambda n: "1 " + "S" * (n - 2)),
                ("email", 120, lambda n: "e" * (n - len("@example.test")) + "@example.test"),
                ("website", 200, lambda n: "https://www.example.com/" + "p" * (n - len("https://www.example.com/"))),
        ):
            ok = self.post(facts_body(**{field: make(limit)}))
            self.assertIn(ok[0], (200,), (field, ok[2]))
            self.assertEqual(self.post(facts_body(**{field: make(limit + 1)}))[0], 400, field)
        self.assertEqual(self.post(facts_body(services=["s" * 60]))[0], 200)
        self.assertEqual(self.post(facts_body(services=["s" * 61]))[0], 400)
        self.assertEqual(self.post(facts_body(phone="(512) 555-0142" + " " * 40))[0], 400)       # over 40 characters
        self.assertEqual(self.post(facts_body(city="Austin, TX" + " " * 80))[0], 400)

    def test_body_limit_is_8192_bytes(self):
        pad = {"note": "x" * 8000}
        small = json.dumps(facts_body()).encode()
        self.assertLess(len(small), 8192)
        big = json.dumps(dict(facts_body(), **pad)).encode()
        self.assertGreater(len(big), 8192)
        code, _, raw = self.post(big)
        self.assertEqual((code, json.loads(raw)["error"]), (400, "Request too large."))
        exact = json.dumps(dict(facts_body(), pad="")).encode()
        pad_len = 8192 - len(exact)
        edge = json.dumps(dict(facts_body(), pad="p" * pad_len)).encode()
        self.assertEqual(len(edge), 8192)
        self.assertEqual(self.post(edge)[0], 200)
        self.assertEqual(self.post(edge + b" ")[0], 400)                           # one byte over
        self.assertEqual(len(self.orders()), 1)
        code, _, _ = http("POST", "/api/intake-accuracy", b"", {"Content-Type": "application/json"}, length="x")
        self.assertEqual(code, 400)

    def test_html_and_controls_are_stripped_and_never_echoed_raw(self):
        evil = facts_body(business_name="Maple <script>alert(1)</script>Leaf\x00 Dental\x07",
                          services=["teeth <b>cleaning</b>\x1b"], street="123 <i>Main</i> Street\x00")
        code, _, raw = self.post(evil)
        self.assertEqual(code, 200)
        self.assertNotIn(b"<", raw)
        o = self.order(json.loads(raw)["order_id"])
        self.assertEqual(o["business_name"], "Maple alert(1)Leaf Dental")
        self.assertEqual(o["services"], ["teeth cleaning"])
        self.assertEqual(o["street"], "123 Main Street")
        self.assertNotRegex(json.dumps(o), r"<|\\u0000|\\u0007|\\u001b")
        code, _, raw = self.post(facts_body(business_name="<script>x</script>"))        # nothing left but a short word: too short
        self.assertEqual(code, 400)
        self.assertNotIn(b"<script", raw)

    def test_a_refusal_never_echoes_what_was_typed(self):
        marker = "Zq9Marker"
        code, _, raw = self.post(facts_body(city=f"{marker}, XX", phone=f"{marker}"))
        self.assertEqual(code, 400)
        self.assertNotIn(marker.encode(), raw)


class OtherRoutes(AccBase):
    def test_the_base_intake_still_stores_a_base_order(self):
        code, _, raw = self.post({"business": "DrainMaster", "city": "Columbus, OH", "niche": "plumber", "email": EMAIL,
                                  "website": "", "consent": True}, path="/api/intake")
        self.assertEqual(code, 200)
        res = json.loads(raw)
        self.assertEqual(sorted(res), ["order_id", "status", "status_url"])
        o = self.order(res["order_id"])
        self.assertEqual((o["order_type"], o["plan"]), ("base", "check"))

    def test_a_get_of_the_route_is_a_404(self):
        self.assertEqual(http("GET", "/api/intake-accuracy")[0], 404)


class FlagOff(AccBase):
    flag = None

    def test_the_route_is_a_404_exactly_like_an_unknown_path_with_the_flag_unset_or_zero(self):
        unknown = http("POST", "/api/no-such-route", json.dumps(facts_body()).encode(), {"Content-Type": "application/json"})
        for flag in (None, "0", "", "true", "yes", "on"):
            os.environ.pop("AVC_ACCURACY", None)
            if flag is not None:
                os.environ["AVC_ACCURACY"] = flag
            got = self.post(facts_body())
            self.assertEqual(got[0], 404, flag)
            self.assertEqual(got[2], unknown[2], flag)
        self.assertEqual(self.orders(), [])
        self.assertEqual(products.accuracy_on(), False)


if __name__ == "__main__":
    unittest.main()
