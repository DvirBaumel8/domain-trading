"""The one map of Polar products: product id -> order type, whether it autoruns, manual parts.

Product ids are public identifiers, not secrets. Checkout URLs live only in PAY_LINKS below; the served assets/config.js is generated from it.
`price_usd` (integer dollars) is the one place prices live: the Dvir-approved Polar prices. The site's
wording is checked against it in tests/test_addons.py.

Order types: base | maps | listings_check | listings | content | bundle.
Only `base` and `bundle` may reach the paid-run path (delivery.on_paid, behind its own gate).
maps / listings_check / listings / content are delivered by hand: no engine is ever called for them.
"""
import datetime, json, math, os, re, sys, urllib.parse

MANUAL_DELIVERY_BUSINESS_DAYS = 3        # Mon-Fri; inside the 5 business days promised in refunds.html

# What a human owes for each manual part. Keep in step with the one-line descriptions on index.html.
MANUAL_PARTS = {
    "maps": {"name": "Google Maps Visibility Check",
             "owed": ["Google Maps profile check (name, address, phone, categories, services, description)",
                      "4 posts", "map-visibility baseline once access is given"]},
    "listings_check": {"name": "Listings Consistency Check",
                       "owed": ["17 directories AI assistants read: listed, wrong or missing (report)",
                                "ordered checklist"]},
    "listings": {"name": "Listings Consistency Audit",
                 "owed": ["17 directories AI assistants read: listed, wrong or missing (report)",
                          "ordered checklist",
                          "ready-to-paste corrected-listing pack: fixed name, address, phone, hours and "
                          "description texts per directory, plus a step list"]},
    "content": {"name": "AI Content Pack",
                "owed": ["full-site crawl", "priority table", "rewrites for 5 pages",
                         "ready-to-paste structured data"]},
}

PRODUCTS = {
    "5a9d5f7a-72a6-4ea4-8ae7-e9d4ac498fde": {"type": "base", "name": "AI Visibility Check",
                                             "price_usd": 149, "autorun": True, "manual": ()},
    "5ee66135-2547-4885-81e3-f24bed392e29": {"type": "maps", "name": MANUAL_PARTS["maps"]["name"],
                                             "price_usd": 149, "autorun": False, "manual": ("maps",)},
    "f6bd53b9-59db-4f91-ac76-078ec720fa0c": {"type": "listings_check", "name": MANUAL_PARTS["listings_check"]["name"],
                                             "site_name": "Listings Consistency Check",
                                             "price_usd": 99, "autorun": False, "manual": ("listings_check",)},
    "f6e7aa8b-3886-4280-a584-b771c47f49ab": {"type": "listings", "name": MANUAL_PARTS["listings"]["name"],
                                             "site_name": "Listings with fix pack",
                                             "price_usd": 249, "autorun": False, "manual": ("listings",)},
    "10ba0ce6-36ac-4bcf-ab98-8d15bdf22e49": {"type": "content", "name": MANUAL_PARTS["content"]["name"],
                                             "price_usd": 249, "autorun": False, "manual": ("content",)},
    "46231531-e36e-4149-aa6c-2d8c59edba87": {"type": "bundle", "name": "AI Visibility Bundle",
                                             "price_usd": 397, "autorun": True, "manual": ("maps", "listings", "content")},
}
AUTORUN_TYPES = frozenset(p["type"] for p in PRODUCTS.values() if p["autorun"])
TYPES = {p["type"]: p for p in PRODUCTS.values()}

# config.js key of each buy button -> order type (checked against the exact URLs in the tests)
PAY_KEYS = {"payLinkCheck": "base", "payLinkMaps": "maps", "payLinkListingsCheck": "listings_check",
            "payLinkListings": "listings",
            "payLinkContent": "content", "payLinkBundle": "bundle"}

# The one server-side map of Polar checkout URLs. Only the base check (and the agency / monthly links behind their
# own flags) is served; the add-on ones never are (addons_checkout_on). Kept to recognise the products, not to sell.
PAY_LINKS = {
    "payLinkCheck": "https://buy.polar.sh/polar_cl_y4lp8S18BldD0ZyWWdevI07SSgM4eXEwJ6zOI4Fw8mv",
    "payLinkMaps": "https://buy.polar.sh/polar_cl_WLbIDFdoECel8rAZTJvC6UaexF6pSCNv9MpoY1vyfj2",
    "payLinkListingsCheck": "https://buy.polar.sh/polar_cl_DrKvZJBKUGDt4puhZpW7sRsQTINuzc7QuXYyB3Q7geb",
    "payLinkListings": "https://buy.polar.sh/polar_cl_m2zedkpR2g1l5AFs08clQMdfhGWqRr94czipg06Tuhk",
    "payLinkContent": "https://buy.polar.sh/polar_cl_7Vku9OAnFyhBOiQTJtvGUXvSTSqJyV6B69tvV2UXXtw",
    "payLinkBundle": "https://buy.polar.sh/polar_cl_oYtWtZ6fV3CZgv4QbZnQtpAlOs0Vta35Gx3zx2z7sjw",
}
ADDON_PAY_KEYS = ("payLinkMaps", "payLinkListingsCheck", "payLinkListings", "payLinkContent", "payLinkBundle")


# Agency Report Packs (CR-133; on sale, Dvir 26 Nov and 14 Dec 2026). Behind AIVIS_AGENCY: only the exact value '1' turns the
# feature on. N reports -> the Polar list price in whole USD. Product ids and checkout links come only from the environment
# (AIVIS_AGENCY_PRODUCT_<N>, AIVIS_AGENCY_LINK_<N>); in code and storage a pack is a "bundle" (type agency_bundle).
AGENCY_BUNDLE_PRICES_USD = {1: 59, 5: 245, 10: 475, 25: 1075}
AGENCY_SIZES = (1, 5, 10, 25)
AGENCY_PACK_NAME = "Agency Report Pack"
AGENCY_PAY_KEYS = {"payLinkAgency1": 1, "payLinkAgency5": 5, "payLinkAgency10": 10, "payLinkAgency25": 25}
_UUID = re.compile(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}")
_LINK = re.compile(r"https://buy\.polar\.sh/polar_cl_[A-Za-z0-9_-]+")


def agency_on():
    """AIVIS_AGENCY, read at request time: only the exact string '1' turns the agency feature on."""
    return os.environ.get("AIVIS_AGENCY") == "1"


def agency_product_ids():
    """N -> product id, read from AIVIS_AGENCY_PRODUCT_<N> at request time. Only valid UUIDs count; an id used for an
    earlier size or equal to a PRODUCTS id is ignored for the later size and only its count is logged (never a value)."""
    out, ignored = {}, 0
    for n in AGENCY_SIZES:
        v = os.environ.get(f"AIVIS_AGENCY_PRODUCT_{n}", "").strip().lower()
        if not _UUID.fullmatch(v):
            continue
        if v in out.values() or v in {k.lower() for k in PRODUCTS}:
            ignored += 1
            continue
        out[n] = v
    if ignored:
        print(f"agency: {ignored} duplicate or clashing product setting(s) ignored", file=sys.stderr)
    return out


def agency_bundles():
    """Product id -> {type: agency_bundle, reports: N, price_usd}, only for sizes whose id is set and valid."""
    return {pid: {"type": "agency_bundle", "name": AGENCY_PACK_NAME, "reports": n,
                  "price_usd": AGENCY_BUNDLE_PRICES_USD[n], "autorun": False, "manual": ()}
            for n, pid in agency_product_ids().items()}


def agency_info(product_id):
    """The bundle product for this id, or None (also None while the flag is off)."""
    if not agency_on() or not isinstance(product_id, str):
        return None
    return agency_bundles().get(product_id.strip().lower())


def agency_pay_links():
    """Bundle checkout URLs to show, from AIVIS_AGENCY_LINK_<N>: only valid ones, only with the flag on. On the test instance
    (AIVIS_TEST_MODE=1) they come from AVC_POLAR_SANDBOX_LINKS only, never from the production settings."""
    if not agency_on():
        return {}
    if test_instance():
        return {k: v for k, v in sandbox_links().items() if k in AGENCY_PAY_KEYS}
    out = {}
    for key, n in AGENCY_PAY_KEYS.items():
        v = os.environ.get(f"AIVIS_AGENCY_LINK_{n}", "").strip()
        if _LINK.fullmatch(v):
            out[key] = v
    return out


# Monthly plan (CR-AVC-FREEMIUM-B). Behind AVC_MONTHLY: only the exact value '1' turns it on. The product id and the
# checkout link come from the environment; none is invented here.
MONTHLY_PRICE_USD = 29          # the one place the number lives
MONTHLY_PAY_KEY = "payLinkMonthly"
MONTHLY_REASONS = ("subscription_create", "subscription_cycle")
_SUB_ID = re.compile(r"[A-Za-z0-9_-]{8,64}")


def monthly_on():
    """AVC_MONTHLY, read at request time: only the exact string '1' turns the monthly plan on."""
    return os.environ.get("AVC_MONTHLY") == "1"


def monthly_product_id():
    """AIVIS_MONTHLY_PRODUCT: a valid UUID that is not a PRODUCTS id or an agency id, else "". Only a count is logged."""
    v = os.environ.get("AIVIS_MONTHLY_PRODUCT", "").strip().lower()
    if not _UUID.fullmatch(v):
        return ""
    if v in {k.lower() for k in PRODUCTS} or v in agency_product_ids().values():
        print("monthly: 1 clashing product setting ignored", file=sys.stderr)
        return ""
    return v


def monthly_info(product_id):
    """The monthly product for this id, or None (also None while the flag is off)."""
    if not monthly_on() or not isinstance(product_id, str):
        return None
    pid = monthly_product_id()
    if not pid or product_id.strip().lower() != pid:
        return None
    return {"type": "monthly", "name": "AI Visibility monthly plan", "price_usd": MONTHLY_PRICE_USD,
            "autorun": True, "manual": ()}


def monthly_link():
    v = os.environ.get("AIVIS_MONTHLY_LINK", "").strip()
    return v if _LINK.fullmatch(v) else ""


def monthly_pay_links():
    """{"payLinkMonthly": url} only with the flag on and a valid link."""
    link = monthly_link() if monthly_on() else ""
    return {MONTHLY_PAY_KEY: link} if link else {}


# R1 AI Accuracy Audit (CR-R1-ACCURACY). Behind AVC_ACCURACY: only the exact value '1' turns it on. The product id comes
# from the environment (AIVIS_ACCURACY_PRODUCT); none is invented here and no checkout link is created or served in this part.
ACCURACY_PRICE_USD = 39         # the one place the number lives
ACCURACY_NAME = "AI Accuracy Audit"


def accuracy_on():
    """AVC_ACCURACY, read at request time: only the exact string '1' turns R1 on ('0' and unset are off)."""
    return os.environ.get("AVC_ACCURACY") == "1"


def accuracy_product_id():
    """AIVIS_ACCURACY_PRODUCT: a valid UUID that is not a PRODUCTS, agency or monthly id, else "" (ignored)."""
    v = os.environ.get("AIVIS_ACCURACY_PRODUCT", "").strip().lower()
    if not _UUID.fullmatch(v):
        return ""
    if v in {k.lower() for k in PRODUCTS} or v in agency_product_ids().values() or v == monthly_product_id():
        print("accuracy: 1 clashing product setting ignored", file=sys.stderr)
        return ""
    return v


def accuracy_info(product_id):
    """The R1 product for this id, or None (also None while the flag is off: the payment is then an unknown product)."""
    if not accuracy_on() or not isinstance(product_id, str):
        return None
    pid = accuracy_product_id()
    if not pid or product_id.strip().lower() != pid:
        return None
    return {"type": "accuracy", "name": ACCURACY_NAME, "price_usd": ACCURACY_PRICE_USD, "autorun": True, "manual": ()}


ACCURACY_PAY_KEY = "payLinkAccuracy"


def accuracy_link():
    """AIVIS_ACCURACY_LINK when it is a Polar checkout URL (https://buy.polar.sh/polar_cl_...), else ""."""
    v = os.environ.get("AIVIS_ACCURACY_LINK", "").strip()
    return v if _LINK.fullmatch(v) else ""


def accuracy_link_valid():
    """True when AIVIS_ACCURACY_LINK is a Polar checkout URL (also read by /health)."""
    return bool(accuracy_link())


def accuracy_pay_links():
    """{"payLinkAccuracy": url} only with the flag on and a valid link; served only as /go/payLinkAccuracy."""
    link = accuracy_link() if accuracy_on() else ""
    return {ACCURACY_PAY_KEY: link} if link else {}


def autorun_types():
    """AUTORUN_TYPES plus 'monthly' and 'accuracy' (purchase record types), whatever the flags: such a record exists only
    if a payment was recorded, a first payment whose intake arrives after the flag was turned off must still match, and a
    paid R1 order must finish if the flag is turned off."""
    return AUTORUN_TYPES | {"monthly", "accuracy"}


def known_types():
    """TYPES plus 'monthly' and 'accuracy', whatever the flags (see autorun_types)."""
    return {**TYPES, "monthly": {"type": "monthly", "name": "AI Visibility monthly plan",
                                 "price_usd": MONTHLY_PRICE_USD, "autorun": True, "manual": ()},
            "accuracy": {"type": "accuracy", "name": ACCURACY_NAME, "price_usd": ACCURACY_PRICE_USD,
                         "autorun": True, "manual": ()}}


def subscription_id(data):
    """The Polar subscription id of an order.paid payload, or "" when missing or not a plain id."""
    v = data.get("subscription_id")
    if v is None and isinstance(data.get("subscription"), dict):
        v = data["subscription"].get("id")
    return v if isinstance(v, str) and _SUB_ID.fullmatch(v) else ""


# ---- the on-sale registry (CR-avc-agency-page-only-on-sale-2026-12-14) ---------------------------------------------------
# The one answer to "what does the site sell right now": every /go/<key> the server serves and every Buy button a page renders
# comes from on_sale(). A product not listed renders no button and its /go/ key is a 404. site/onsale.py checks each entry has
# its pay-link key, a Buy button on its page and an order.paid delivery mapping (CI and deploy/golive_check.py), and compares
# the registry with a Polar catalog passed in as data (read-only drift check).
BASE_PRODUCT_ID = "5a9d5f7a-72a6-4ea4-8ae7-e9d4ac498fde"
BASE_PAY_KEY = "payLinkCheck"


# ---- the test instance (CR-avc-e2e-customer-test-mode-2026-12-14): Polar SANDBOX checkout only ----------------------------
# AIVIS_TEST_MODE=1 runs only on the separate test host. There, every checkout link and the base product id come from the
# sandbox settings below, never from PAY_LINKS or a production id (site/testmode.py refuses to start with one). Formats:
#   AVC_POLAR_SANDBOX_LINKS          JSON object {"payLinkCheck": "<url>", "payLinkAgency1": "<url>", ...}; each url is a sandbox
#                                    checkout link: https://sandbox-api.polar.sh/v1/checkout-links/polar_cl_<id>/redirect
#   AVC_POLAR_SANDBOX_PRODUCT_CHECK  the sandbox product id (UUID) of the $149 check; the agency packs keep their own
#                                    AIVIS_AGENCY_PRODUCT_<N> names, set to the sandbox ids on the test instance.
SANDBOX_KEYS = (BASE_PAY_KEY, *AGENCY_PAY_KEYS)
SANDBOX_LINK = re.compile(r"https://sandbox-api\.polar\.sh/v1/checkout-links/polar_cl_[A-Za-z0-9_-]+/redirect")
HEADLESS_TEST_PRODUCT_ID = "00000000-0000-4000-8000-000000000149"   # the in-process walk (POST /api/test/order); not Polar's


def test_instance():
    """AIVIS_TEST_MODE, read at call time: only the exact string '1'. NEVER set on the production server."""
    return os.environ.get("AIVIS_TEST_MODE") == "1"


def sandbox_links():
    """{pay key: sandbox checkout URL} from AVC_POLAR_SANDBOX_LINKS: only on-sale keys and valid sandbox links; empty when test
    mode is off or the value is not a JSON object."""
    if not test_instance():
        return {}
    try:
        raw = json.loads(os.environ.get("AVC_POLAR_SANDBOX_LINKS", "") or "{}")
    except ValueError:
        return {}
    if not isinstance(raw, dict):
        return {}
    return {k: v.strip() for k, v in raw.items() if k in SANDBOX_KEYS and isinstance(v, str) and SANDBOX_LINK.fullmatch(v.strip())}


def sandbox_base_id():
    """The sandbox product id of the base check (AVC_POLAR_SANDBOX_PRODUCT_CHECK), or "" (test mode off, invalid, or equal to
    a production id)."""
    v = os.environ.get("AVC_POLAR_SANDBOX_PRODUCT_CHECK", "").strip().lower() if test_instance() else ""
    return v if _UUID.fullmatch(v) and v not in PRODUCTS else ""


def test_product_ids(ids):
    """Test instance only: the sandbox base id stands for the base product; a production id is refused (it becomes an unknown
    product, so nothing runs). Test mode off: `ids` unchanged."""
    if not test_instance():
        return ids
    base = {HEADLESS_TEST_PRODUCT_ID, sandbox_base_id()} - {""}
    return [BASE_PRODUCT_ID if i in base else ("production-id-refused" if i in PRODUCTS else i) for i in ids]


def checkout_url_ok(url):
    """The only checkout hosts /go/ may show: buy.polar.sh on production, the sandbox API host on the test instance."""
    if test_instance():
        return bool(SANDBOX_LINK.fullmatch(url or ""))
    parts = urllib.parse.urlsplit(url or "")
    return parts.scheme == "https" and parts.hostname == "buy.polar.sh"


def on_sale():
    """[{key, product_id, type, name, price_usd, link, page}] for each product on sale now, read at call time: the base check
    always; the monthly plan, the R1 audit and the four agency packs only with their switch on and a valid id and link.
    Test instance: the base check only with its sandbox link and id; never a production link."""
    base = PRODUCTS[BASE_PRODUCT_ID]
    if test_instance():
        link, pid = sandbox_links().get(BASE_PAY_KEY, ""), sandbox_base_id()
        out = [{"key": BASE_PAY_KEY, "product_id": pid, "type": base["type"], "name": base["name"],
                "price_usd": base["price_usd"], "link": link, "page": "/"}] if link and pid else []
    else:
        out = [{"key": BASE_PAY_KEY, "product_id": BASE_PRODUCT_ID, "type": base["type"], "name": base["name"],
                "price_usd": base["price_usd"], "link": PAY_LINKS[BASE_PAY_KEY], "page": "/"}]
    if monthly_on() and monthly_product_id() and monthly_link():
        out.append({"key": MONTHLY_PAY_KEY, "product_id": monthly_product_id(), "type": "monthly",
                    "name": "AI Visibility monthly plan", "price_usd": MONTHLY_PRICE_USD, "link": monthly_link(), "page": "/"})
    if accuracy_on() and accuracy_product_id() and accuracy_link():
        out.append({"key": ACCURACY_PAY_KEY, "product_id": accuracy_product_id(), "type": "accuracy", "name": ACCURACY_NAME,
                    "price_usd": ACCURACY_PRICE_USD, "link": accuracy_link(), "page": "/accuracy.html"})
    links, ids = agency_pay_links(), agency_product_ids()
    for key, n in AGENCY_PAY_KEYS.items():
        if key in links and n in ids:
            out.append({"key": key, "product_id": ids[n], "type": "agency_bundle", "name": f"{AGENCY_PACK_NAME} ({n})",
                        "price_usd": AGENCY_BUNDLE_PRICES_USD[n], "link": links[key], "page": "/agency.html", "reports": n})
    return out


def go_links():
    """{pay key: Polar checkout URL} of the on-sale registry: the only keys /go/<key> serves."""
    return {e["key"]: e["link"] for e in on_sale()}


def paid_info(product_id):
    """The order.paid delivery mapping of a product id (what the webhook path does with it), or None when a payment for it
    would be an unknown product. The same lookups, in the same order, as server._process_paid."""
    if not isinstance(product_id, str):
        return None
    product_id = test_product_ids([product_id])[0]
    return (PRODUCTS.get(product_id) or agency_info(product_id) or monthly_info(product_id)
            or accuracy_info(product_id))


def addons_checkout_on():
    """Always False: the add-ons (maps, listings_check, listings, content, bundle) are done by hand, so no public page,
    config.js or /go/ link offers their checkout (CR Polar compliance, 12 Dec 2026). ADDONS_CHECKOUT is no longer read:
    no env value can turn the checkout back on; selling them again is a code change. Paid orders already recorded keep
    their delivery path (PRODUCTS is unchanged)."""
    return False


def visible_pay_links():
    """Checkout URLs that may appear in a served response right now (the single hook for any page or script)."""
    if test_instance():             # the test host shows sandbox checkout links only
        return {k: u for k, u in sandbox_links().items() if k == BASE_PAY_KEY}
    on = addons_checkout_on()
    return {k: u for k, u in PAY_LINKS.items() if on or k not in ADDON_PAY_KEYS}


BILLING_REASON_PURCHASE = "purchase"     # Polar's billing_reason of a one-time purchase
AMOUNT_FIELDS = ("net_amount", "total_amount", "amount")


def paid_cents(data):
    """Paid amount in cents of an order.paid payload, or None when missing or not numeric.
    Every amount field that is present must be numeric; the lowest one counts."""
    vals = []
    for k in AMOUNT_FIELDS:
        if k not in data or data[k] is None:
            continue
        v = data[k]
        if isinstance(v, bool):
            return None
        if isinstance(v, str):
            v = v.strip()
            if not re.fullmatch(r"-?\d{1,12}", v):
                return None
            v = int(v)
        elif isinstance(v, float):
            if math.isnan(v) or v in (float("inf"), float("-inf")):
                return None
        elif not isinstance(v, int):
            return None
        vals.append(v)
    return min(vals) if vals else None


def check_payment(data, info):
    """-> (ok, reason). A payment may start anything only if it is a one-time purchase paid at list price or more.
    The monthly product instead needs a subscription payment (first or renewal) with a subscription id."""
    if info.get("type") == "monthly":
        if data.get("billing_reason") not in MONTHLY_REASONS:
            return False, "billing reason is not a subscription payment"
        if not subscription_id(data):
            return False, "subscription id missing or not valid"
    elif data.get("billing_reason") != BILLING_REASON_PURCHASE:
        return False, "billing reason is not a one-time purchase"
    cents = paid_cents(data)
    if cents is None:
        return False, "paid amount missing or not a number"
    if cents < info["price_usd"] * 100:
        return False, "paid amount is below the list price"
    return True, ""


def site_name(p):
    """The label the site shows for a product (the Polar name unless the map gives a display name)."""
    return p.get("site_name", p["name"])


def delivery_kind(order_type):
    """'auto' (paid report run), 'manual' (by hand, alert + due date) or 'auto+manual' (bundle)."""
    p = TYPES[order_type]
    return "auto+manual" if p["autorun"] and p["manual"] else "auto" if p["autorun"] else "manual"


def add_business_days(start, n=MANUAL_DELIVERY_BUSINESS_DAYS):
    """Date n business days (Mon-Fri) after `start` (a date or datetime). A weekend start counts from
    the next business day, so Fri/Sat/Sun + 3 = Wed."""
    d = start.date() if isinstance(start, datetime.datetime) else start
    while n > 0:
        d += datetime.timedelta(days=1)
        if d.weekday() < 5:
            n -= 1
    return d


def due_date(*moments):
    """ISO due date: the later of the given moments (payment, intake) + the manual-delivery days."""
    return add_business_days(max(moments)).isoformat()


def product_ids(data):
    """Every product id found in an order.paid `data` payload, in order, without repeats.
    Looks at product_id, product.id, then items[] / products[] (either as ids or objects)."""
    found = []

    def add(v):
        if isinstance(v, str) and v.strip() and v.strip() not in found:
            found.append(v.strip())

    def one(x):
        if isinstance(x, dict):
            add(x.get("product_id"))
            if isinstance(x.get("product"), dict):
                add(x["product"].get("id"))
        else:
            add(x)

    one({"product_id": data.get("product_id"), "product": data.get("product")})
    if not found:
        for key in ("items", "products"):
            for x in data.get(key) or []:
                if key == "products" and isinstance(x, dict):
                    add(x.get("id"))            # a bare product object
                one(x)
    return found
