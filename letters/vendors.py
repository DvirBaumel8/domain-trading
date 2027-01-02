"""The two outside services: PayPal takes the payment, Lob prints and posts. Each has a demo twin that does nothing outside."""
import base64, json, re, urllib.error, urllib.parse, urllib.request, uuid

import config
import letter
import upload


class Unclear(Exception):
    """No clear answer (network error, timeout, 5xx, 429): it may or may not have happened."""


class Refused(Exception):
    """A clear no."""


class Held(Unclear):
    """PayPal has the customer's money and has not released it yet: do not mail, and never ask for a second payment."""


class Declined(Refused):
    """The bank said no to the card: nothing was charged."""


def http(method, url, headers, body=None, timeout=30):
    """(status, parsed JSON). Raises Unclear when we cannot know the result."""
    req = urllib.request.Request(url, data=body, method=method, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            status, raw = r.status, r.read()
    except urllib.error.HTTPError as e:
        status, raw = e.code, e.read()
    except OSError as e:
        raise Unclear(type(e).__name__) from e
    if status >= 500 or status in (408, 429):
        raise Unclear(f"HTTP {status}")
    try:
        return status, json.loads(raw or b"{}")
    except ValueError as e:
        raise Unclear("answer is not JSON") from e


def money(cents):
    return f"{cents // 100}.{cents % 100:02d}"


class DemoPayments:
    def create(self, order, back, cancel, card=True):
        return "demo-" + order["id"], back

    def capture(self, order):
        return True

    lookup = refund = capture

    def dollars(self):
        return "demo"


class PayPal:
    API, SANDBOX = "https://api-m.paypal.com", "https://api-m.sandbox.paypal.com"

    def __init__(self, client_id, secret, brand, send=http, api=API):
        self.API = api
        self._auth, self._brand, self._send = f"{client_id}:{secret}", brand, send

    def _call(self, method, path, body=None, request_id=""):
        basic = base64.b64encode(self._auth.encode()).decode()
        status, tok = self._send("POST", self.API + "/v1/oauth2/token",
                                 {"Authorization": "Basic " + basic, "Content-Type": "application/x-www-form-urlencoded"},
                                 b"grant_type=client_credentials")
        if status != 200 or not tok.get("access_token"):
            raise Refused(f"payment login HTTP {status}")
        headers = {"Authorization": "Bearer " + tok["access_token"], "Content-Type": "application/json"}
        if request_id:
            headers["PayPal-Request-Id"] = request_id
        return self._send(method, self.API + path, headers, None if body is None else json.dumps(body).encode())

    def dollars(self):
        """Does the account hold US dollars? If not, a payment can stay pending until a person accepts it. Says only yes, no or why it is not known: `/health` is public."""
        try:
            status, d = self._call("GET", "/v1/reporting/balances")
        except (Unclear, Refused):
            return "unknown: no answer"
        if status != 200:
            return f"unknown: HTTP {status}"
        return "yes" if any(b.get("currency") == "USD" for b in d.get("balances") or []) else "no"

    def create(self, order, back, cancel, card=True):
        """(payment id, address where the customer approves): the card form, or PayPal's login for a customer who chose PayPal."""
        status, d = self._call("POST", "/v2/checkout/orders", {
            "intent": "CAPTURE",
            "purchase_units": [{"custom_id": order["id"], "description": self._words(cancel, order.get("letters", 1)),
                                "amount": {"currency_code": "USD", "value": money(order["cents"])}}],
            "payment_source": {"paypal": {"experience_context": {
                "brand_name": self._brand, "shipping_preference": "NO_SHIPPING", "user_action": "PAY_NOW",
                # Straight to the card form, in English: PayPal's login page hid the card option in some sandbox tries (30 Dec 2026).
                "landing_page": "GUEST_CHECKOUT" if card else "LOGIN", "locale": "en-US",
                "return_url": back, "cancel_url": cancel}}},
        }, "create-" + uuid.uuid4().hex)
        link = next((x["href"] for x in d.get("links", []) if x.get("rel") in ("payer-action", "approve")), "")
        if status not in (200, 201) or not d.get("id") or not link:
            raise Refused(f"payment create HTTP {status}")
        return d["id"], link

    @staticmethod
    def _words(page, letters=1):
        """PayPal keeps at most 127 characters. The order page is in it so that a customer who closed the page can find it again."""
        words = f"Printing and mailing {'one letter' if letters == 1 else f'{letters} letters'}"
        return f"{words}. Your order: {page}" if len(words) + len(page) <= 110 else words

    def refund(self, order):
        """Returns the whole payment, or the letter's own price when it is a `share` of a payment for several. True when PayPal says it is on its way back.
        Asking again never refunds twice: the same request id, and a share is looked for among the refunds PayPal already has (`invoice_id`)."""
        pid = urllib.parse.quote(order["payment_id"], safe="")
        status, d = self._call("GET", f"/v2/checkout/orders/{pid}")
        had = [unit.get("payments", {}) for unit in d.get("purchase_units", [])] if status == 200 else []
        captures = [c for p in had for c in p.get("captures", [])]
        if order.get("share") and any(order["id"] in (r.get("invoice_id"), r.get("custom_id")) and r.get("status") in ("COMPLETED", "PENDING") for p in had for r in p.get("refunds", [])):
            return True
        if any(c.get("status") == "REFUNDED" for c in captures):
            return True
        paid = next((c["id"] for c in captures if c.get("status") in ("COMPLETED", "PARTIALLY_REFUNDED")), "")
        if not paid:
            raise Refused(f"refund: no payment found, HTTP {status}")
        body = {"amount": {"currency_code": "USD", "value": money(order["cents"])}, "invoice_id": order["id"], "custom_id": order["id"]} if order.get("share") else {}
        status, d = self._call("POST", f"/v2/payments/captures/{urllib.parse.quote(paid, safe='')}/refund", body, "refund-" + order["id"])
        if status not in (200, 201) or d.get("status") not in ("COMPLETED", "PENDING"):
            raise Refused(f"refund HTTP {status}")
        return True

    def capture(self, order):
        """True only when the full amount arrived for this order."""
        pid = urllib.parse.quote(order["payment_id"], safe="")
        status, d = self._call("POST", f"/v2/checkout/orders/{pid}/capture", {}, "capture-" + order["id"] + "-" + order["payment_id"])
        if status in (200, 201):
            return self._paid(order, d)
        if any(x.get("issue") == "INSTRUMENT_DECLINED" for x in d.get("details") or []):
            raise Declined("card declined")
        return self.lookup(order)       # also covers "already captured"

    def lookup(self, order):
        pid = urllib.parse.quote(order["payment_id"], safe="")
        status, d = self._call("GET", f"/v2/checkout/orders/{pid}")
        return status == 200 and self._paid(order, d)

    @staticmethod
    def _paid(order, d):
        for unit in d.get("purchase_units", []):
            for c in unit.get("payments", {}).get("captures", []):
                if c.get("amount") == {"currency_code": "USD", "value": money(order["cents"])} and (c.get("custom_id") or unit.get("custom_id")) == order["id"]:
                    if c.get("status") == "COMPLETED":
                        return True
                    if c.get("status") == "PENDING":
                        raise Held(str((c.get("status_details") or {}).get("reason", "no reason given"))[:60])
        return False


class DemoMail:
    def send(self, to, subject, text, key, answer=""):
        pass


class Resend:
    """Resend API (docs read 29 Dec 2026): free up to 100 emails a day; the same Idempotency-Key within 24 hours never sends twice."""
    API = "https://api.resend.com/emails"

    def __init__(self, key, brand, sender, send=http):
        self._key, self._from, self._send = key, f"{brand} <{sender}>", send

    def send(self, to, subject, text, key, answer=""):
        """`answer`: where a reply goes when it is not to us: a visitor wrote to us from the contact page."""
        body = json.dumps({"from": self._from, "to": [to], "reply_to": answer or self._from, "subject": subject, "text": text}).encode()
        status, _ = self._send("POST", self.API, {"Authorization": "Bearer " + self._key, "Content-Type": "application/json", "Idempotency-Key": key,
                                                  "User-Agent": "letters/1.0"}, body)
        if status not in (200, 201):
            raise Refused(f"email HTTP {status}")


class DemoPrinter:
    def post(self, order, pdf):
        return {"letter_id": "demo", "tracking": "DEMO-NOT-MAILED" if config.SERVICES[order["service"]]["extra"] else "", "expected": ""}

    def tracking(self, letter_id):
        return ""

    def seen(self, letter_id):
        return {"in_transit"}


class Lob:
    """Lob API spec 1.22.0, read by Gavriel on 28 Dec 2026 (work order 15): an idempotency key lives 24 hours; a certified
    tracking number may come with the letter or up to 3 days later; a test key renders a proof and never prints or charges."""
    API = "https://api.lob.com/v1/letters"

    def __init__(self, key, send=http):
        self._auth, self._send = "Basic " + base64.b64encode((key + ":").encode()).decode(), send

    def post(self, order, pdf):
        """Prints and posts one letter. The order id is the idempotency key: asking again inside its lifetime never posts a second letter."""
        v, fields = order["values"], {"color": "false", "double_sided": "false", "use_type": "operational",
                                      "address_placement": "top_first_page", "description": "order " + order["id"]}
        for side in ("from", "to"):
            for name, key in (("name", "name"), ("address_line1", "line1"), ("address_line2", "line2"),
                              ("address_city", "city"), ("address_state", "state"), ("address_zip", "zip")):
                if v[f"{side}_{key}"]:
                    fields[f"{side}[{name}]"] = v[f"{side}_{key}"]
            fields[f"{side}[address_country]"] = "US"
        if letter.takes_file(order["kind"]):       # the customer's pages are not covered: Lob prints the addresses on a page of its own
            fields.update(address_placement="insert_blank_page", double_sided="true" if v["pages"] > upload.ONE_SIDED else "false")
        if config.SERVICES[order["service"]]["extra"]:
            fields["extra_service"] = config.SERVICES[order["service"]]["extra"]
        body, kind = _multipart(fields, pdf)
        status, d = self._send("POST", self.API, {"Authorization": self._auth, "Content-Type": kind, "Idempotency-Key": order["id"]}, body)
        if status not in (200, 201):
            raise Refused(f"printer HTTP {status}")
        if not d.get("id"):
            raise Unclear("the printer's answer has no letter id")
        return {"letter_id": d["id"], "tracking": d.get("tracking_number") or "", "expected": d.get("expected_delivery_date") or ""}

    def tracking(self, letter_id):
        """The certified tracking number, or '' while Lob has none yet."""
        status, d = self._send("GET", self.API + "/" + urllib.parse.quote(letter_id, safe=""), {"Authorization": self._auth})
        if status != 200:
            raise Refused(f"printer lookup HTTP {status}")
        return d.get("tracking_number") or ""

    def seen(self, letter_id):
        """The steps USPS has scanned for a certified letter, in one spelling: {"in_transit", "delivered", ...}. Empty when Lob shows none."""
        status, d = self._send("GET", self.API + "/" + urllib.parse.quote(letter_id, safe=""), {"Authorization": self._auth})
        if status != 200:
            raise Refused(f"printer lookup HTTP {status}")
        return {re.sub(r"[^a-z]+", "_", str(event.get("name", "")).lower()).strip("_") for event in d.get("tracking_events") or []}


def _multipart(fields, pdf):
    mark = uuid.uuid4().hex
    parts = [f'--{mark}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode() for k, v in fields.items()]
    parts += [f'--{mark}\r\nContent-Disposition: form-data; name="file"; filename="letter.pdf"\r\nContent-Type: application/pdf\r\n\r\n'.encode(),
              pdf, f"\r\n--{mark}--\r\n".encode()]
    return b"".join(parts), "multipart/form-data; boundary=" + mark
