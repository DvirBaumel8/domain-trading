"""AVC $0 test mode: walk one whole order the way a customer does (payment, intake, run, report, email) with stored answers.

ON only when AIVIS_TEST_MODE is exactly "1". NEVER set it on the production server.
- The order is a golden case (scripts/golden.py) replayed through the real delivery.on_paid -> run_job -> jobs.build_report
  path: its answers are stored for the order (answers/<oid>.json), so the run reuses them (engine_calls 0, spent $0) and a
  provider that is asked for a fresh call refuses. No paid provider is ever constructed. A test order carries `test: true`
  and a test-only plan (the case's questions x 1 repeat x its engines); only mark_order() sets them, never /api/intake.
- The email is the existing delivery.send_buyer_email; this module only supplies the transport (MAILER) for test mode:
  off -> disabled; recipient not exactly AVC_TEST_INBOX -> refused (nothing sent, one alert); SMTP vars complete -> sent;
  else a .eml in AVC_OUTBOX_DIR -> outbox. Only a sha256 of the recipient is kept; never the address or credentials.
"""
import base64, hashlib, hmac, json, os, secrets, smtplib, sys, tempfile, threading, time, uuid
from email.message import EmailMessage

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "engine"))
sys.path.insert(0, os.path.join(HERE, "..", "scripts"))
import products  # noqa: E402

DEFAULT_CASE = "synthetic-dental-often"
TOKEN_MIN = 24
SMTP_VARS = ("AVC_SMTP_HOST", "AVC_SMTP_PORT", "AVC_SMTP_USER", "AVC_SMTP_PASSWORD", "AVC_MAIL_FROM")
INTAKE_CITY = "Raleigh, NC"           # a real US place for the public intake form; the order then takes the case's city
ALERT = lambda text: None             # server.py installs the alert function
_local = threading.local()
_alerted = set()


def on():
    return os.environ.get("AIVIS_TEST_MODE") == "1"


def inbox():
    return os.environ.get("AVC_TEST_INBOX", "").strip()


def is_test(order):
    """A test order, and test mode is on. Anything else follows the normal gate."""
    return bool(order) and order.get("test") is True and on()


def outbox_dir():
    return os.environ.get("AVC_OUTBOX_DIR", "").strip() or os.path.join(tempfile.gettempdir(), "avc-outbox")


def token_ok(headers):
    """Bearer AVC_TEST_TOKEN (at least 24 chars), constant-time compare; False whenever test mode is off."""
    want = os.environ.get("AVC_TEST_TOKEN", "")
    if not on() or len(want) < TOKEN_MIN:
        return False
    h = headers.get("Authorization") or ""
    got = h[7:].strip() if h.lower().startswith("bearer ") else ""
    return bool(got) and hmac.compare_digest(got.encode(), want.encode())


# ---- the golden case behind a test order ----------------------------------------------------------------------
def _golden():
    import golden
    return golden


def get_case(case_id):
    for c in _golden().load_cases():
        if c["id"] == case_id:
            return c
    raise ValueError("unknown case: " + str(case_id)[:60])


def case_ids():
    return [c["id"] for c in _golden().load_cases()]


def _models(answers):
    out = {}
    for a in answers:
        out.setdefault(a["provider"], a["model"])
    return out


def mark_order(store, oid, case_id):
    """Turn a stored intake order into a test order for a golden case and store its answers for the reuse path.
    Refuses unless test mode is on. The only place a test plan is made."""
    if not on():
        raise RuntimeError("test mode is off")
    import delivery
    case = get_case(case_id)
    fx, answers, _ = _golden().load_answers(case)
    questions, seen = [], set()
    for a in answers:
        if a["prompt"] not in seen:
            seen.add(a["prompt"])
            questions.append({"text": a["prompt"], "intent": a["intent"]})
    o, _ = store.get(f"orders/{oid}.json")
    if o is None:
        raise RuntimeError("no such order")
    o.update({"test": True, "test_case": case["id"], "business_name": case["target"], "city": fx["city"],
              "niche": case["niche"], "engines": list(_models(answers)), "test_plan": {"questions": questions}})
    store.put(f"orders/{oid}.json", o, overwrite=True)
    kept = [{"provider": a["provider"], "model": a["model"], "mode": a["mode"], "prompt": a["prompt"],
             "intent": a["intent"], "repeat": a.get("repeat", 0), "text": a["text"], "citations": a.get("citations", []),
             "usage": {}} for a in answers]
    delivery._keep_answers(store, oid, json.dumps(kept))


def providers_for(o):
    """Stand-ins that hold no key and refuse any fresh call (order._StoredOnly); the paid classes are never built."""
    from aivis.order import _StoredOnly
    _, answers, _ = _golden().load_answers(get_case(o["test_case"]))
    return [_StoredOnly(e, m) for e, m in _models(answers).items()]


def roster_for(o):
    case = get_case(o["test_case"])
    _, _, roster = _golden().load_answers(case)
    return lambda taxonomy, city, state: list(roster)


# ---- the mail transport ---------------------------------------------------------------------------------------
def _set(status, **kw):
    _local.last = {"delivery_status": status, **kw}


def last_status():
    """The result of the last MAILER call in this thread (read once)."""
    r, _local.last = getattr(_local, "last", None), None
    return r or {}


def _sha(addr):
    return hashlib.sha256(addr.strip().lower().encode()).hexdigest()


def smtp_ready():
    return all(os.environ.get(k, "").strip() for k in SMTP_VARS)


def mailer(to="", subject="", text="", attachments=(), **_):
    """The test-mode transport (delivery.MAILER). Returns True only when a message was sent or written."""
    to = str(to or "").strip()
    _set("disabled")
    if not on():
        return False
    digest = _sha(to)
    if not inbox() or to.lower() != inbox().lower():
        _set("refused", recipient_sha256=digest)
        if digest not in _alerted:
            _alerted.add(digest)
            ALERT("Test mode refused to email a recipient that is not AVC_TEST_INBOX; nothing was sent or written.")
        return False
    msg = EmailMessage()
    msg["To"], msg["Subject"] = to, subject
    msg["From"] = os.environ.get("AVC_MAIL_FROM", "").strip() or "avc-test@example.com"
    msg["Date"] = time.strftime("%a, %d %b %Y %H:%M:%S +0000", time.gmtime())
    msg["Message-ID"] = f"<{uuid.uuid4().hex}@avc-test.invalid>"
    msg.set_content(text)
    for name, data, ctype in attachments or ():
        main, _, sub = ctype.partition("/")
        msg.add_attachment(data, maintype=main, subtype=sub or "octet-stream", filename=name)
    if smtp_ready():
        with smtplib.SMTP(os.environ["AVC_SMTP_HOST"].strip(), int(os.environ["AVC_SMTP_PORT"]), timeout=20) as s:
            s.starttls()
            s.login(os.environ["AVC_SMTP_USER"], os.environ["AVC_SMTP_PASSWORD"])
            s.send_message(msg)
        _set("sent", recipient_sha256=digest)
        return True
    d = outbox_dir()
    os.makedirs(d, exist_ok=True)
    path = os.path.join(d, f"{time.strftime('%Y%m%dT%H%M%S')}-{digest[:12]}-{uuid.uuid4().hex[:6]}.eml")
    with open(path, "wb") as f:
        f.write(bytes(msg))
    _set("outbox", recipient_sha256=digest, outbox_file=path)
    return True


def install(alert):
    """server.py: MAILER becomes the test transport (inert while test mode is off) and alerts go to `alert`."""
    import delivery
    global ALERT
    ALERT = alert
    delivery.MAILER = mailer
    delivery.MAIL_STATUS = last_status


# ---- the whole path ---------------------------------------------------------------------------------------------
def sign(secret, body, mid):
    ts = str(int(time.time()))
    key = base64.b64decode(secret[len("whsec_"):])
    mac = hmac.new(key, f"{mid}.{ts}.".encode() + body, hashlib.sha256).digest()
    return {"webhook-id": mid, "webhook-timestamp": ts, "webhook-signature": "v1," + base64.b64encode(mac).decode()}


def new_secret():
    return "whsec_" + base64.b64encode(secrets.token_bytes(32)).decode()


def base_product_id():
    return next(pid for pid, p in products.PRODUCTS.items() if p["type"] == "base")


def run_flow(store, case_id, origin, post_intake, post_webhook, fetch, secret, out_dir, wait=120):
    """Intake -> mark as a test order -> signed order.paid webhook -> wait -> fetch the report. Returns the result dict.
    post_intake(dict) -> dict; post_webhook(body bytes, headers) -> (code, obj); fetch(path) -> bytes or None."""
    if not on() or not inbox():
        raise RuntimeError("test mode needs AIVIS_TEST_MODE=1 and AVC_TEST_INBOX")
    case = get_case(case_id)
    got = post_intake({"business": case["target"], "city": INTAKE_CITY, "niche": case["niche"], "email": inbox(),
                       "consent": True})
    oid, token = got["order_id"], got["status_url"].rsplit("/", 1)[-1]
    mark_order(store, oid, case["id"])
    eid = "evt-test-" + secrets.token_hex(8)
    body = json.dumps({"type": "order.paid", "data": {
        "id": "pol_test_" + secrets.token_hex(8), "product_id": base_product_id(), "billing_reason": "purchase",
        "net_amount": products.PRODUCTS[base_product_id()]["price_usd"] * 100, "metadata": {"order_id": oid},
        "customer": {"email": inbox()}}}).encode()
    code, _ = post_webhook(body, sign(secret, body, eid))
    o = store.get(f"orders/{oid}.json")[0] or {}
    end = time.time() + wait
    grace = None
    while code == 200 and time.time() < end:
        if o.get("status") == "failed" or (o.get("status") == "ready" and o.get("delivery_status")):
            break
        if o.get("status") == "ready":          # the email follows the status flip by a moment
            grace = grace or time.time() + 10
            if time.time() > grace:
                break
        time.sleep(0.1)
        o = store.get(f"orders/{oid}.json")[0] or {}
    status = o.get("status") or "queued"
    if status == "failed" and o.get("held_for_review"):
        status = "held"
    res = {"order_id": oid, "status": status, "report_url": f"{origin}/r/{token}", "report_path": "", "pdf_path": "",
           "delivery_status": o.get("delivery_status") or "none", "outbox_file": o.get("delivery_outbox") or "",
           "polar_event_id": eid, "case": case["id"], "engine_calls": 0, "spent_usd": 0}
    if status == "ready":
        os.makedirs(out_dir, exist_ok=True)
        for key, name, path in (("report_path", "report.html", "/r/" + token), ("pdf_path", "report.pdf", f"/r/{token}.pdf")):
            data = fetch(path)
            if data:
                with open(os.path.join(out_dir, name), "wb") as f:
                    f.write(data)
                res[key] = os.path.join(out_dir, name)
        text = store.get_text(f"reports/{oid}/order-log.json")
        if text:
            res["engine_calls"] = int(json.loads(text).get("new_calls") or 0)
    res["spent_usd"] = float(o.get("spent_usd") or 0)
    return res


def success(res):
    return res.get("status") == "ready" and res.get("delivery_status") in ("outbox", "sent")


# ---- R1 AI Accuracy Audit test mode (CR-R1-ACCURACY): the golden answer sets of engine/tests/fixtures/accuracy/golden -------
# The order is a real R1 intake; mark_accuracy_order() turns it into a test order whose answers come from a golden set via
# ScriptedAccuracyProvider (no key, no network, $0). The scripted engines are not paid, so no cap, hold or pilot applies.
ACCURACY_DEFAULT_CASE = "cln-01"
ACCURACY_FIXTURES = os.path.join(HERE, "..", "engine", "tests", "fixtures", "accuracy", "golden")


def accuracy_case_ids():
    import glob
    return [os.path.splitext(os.path.basename(p))[0] for p in sorted(glob.glob(os.path.join(ACCURACY_FIXTURES, "*.json")))]


def get_accuracy_case(case_id):
    if case_id not in accuracy_case_ids():
        raise ValueError("unknown case: " + str(case_id)[:60])
    with open(os.path.join(ACCURACY_FIXTURES, case_id + ".json"), encoding="utf-8") as f:
        return json.load(f)


def mark_accuracy_order(store, oid, case_id):
    """Turn a stored R1 intake into a test order for a golden set. Refuses unless test mode is on."""
    if not on():
        raise RuntimeError("test mode is off")
    g = get_accuracy_case(case_id)
    o, _ = store.get(f"orders/{oid}.json")
    if o is None or o.get("order_type") != "accuracy":
        raise RuntimeError("no such accuracy order")
    o.update({"test": True, "test_case": "accuracy:" + g["id"], "plan_id": g["order_id"],
              "test_script": {"answers": g["answers"], "citations": g.get("citations", {})}})
    store.put(f"orders/{oid}.json", o, overwrite=True)


def accuracy_providers_for(o):
    """{engine: ScriptedAccuracyProvider} from the order's golden set. Never a paid provider."""
    from aivis.accuracy.scripted import ScriptedAccuracyProvider
    script = o.get("test_script") or {}
    return {e: ScriptedAccuracyProvider(e, (script.get("answers") or {}).get(e, {}), (script.get("citations") or {}).get(e))
            for e in ("openai", "claude", "gemini")}


def accuracy_product_id():
    return products.accuracy_product_id()


def run_accuracy_flow(store, case_id, origin, post_intake, post_webhook, fetch, secret, out_dir, wait=120):
    """R1: intake (POST /api/intake-accuracy) -> mark as a test order -> signed order.paid at the list price -> wait ->
    fetch the report page. Needs AVC_ACCURACY=1 and a valid AIVIS_ACCURACY_PRODUCT in this process (the script sets both)."""
    if not on() or not inbox():
        raise RuntimeError("test mode needs AIVIS_TEST_MODE=1 and AVC_TEST_INBOX")
    g = get_accuracy_case(case_id)
    pid = accuracy_product_id()
    if not pid:
        raise RuntimeError("AVC_ACCURACY=1 and a valid AIVIS_ACCURACY_PRODUCT are needed")
    got = post_intake({**g["facts"], "email": inbox(), "consent": True})
    oid, token = got["order_id"], got["status_url"].rsplit("/", 1)[-1]
    mark_accuracy_order(store, oid, g["id"])
    eid = "evt-test-" + secrets.token_hex(8)
    body = json.dumps({"type": "order.paid", "data": {
        "id": "pol_test_" + secrets.token_hex(8), "product_id": pid, "billing_reason": "purchase",
        "net_amount": products.ACCURACY_PRICE_USD * 100, "metadata": {"order_id": oid},
        "customer": {"email": inbox()}}}).encode()
    code, _ = post_webhook(body, sign(secret, body, eid))
    o = store.get(f"orders/{oid}.json")[0] or {}
    end, grace = time.time() + wait, None
    while code == 200 and time.time() < end:
        if o.get("status") == "failed" or (o.get("status") == "ready" and o.get("delivery_status")):
            break
        if o.get("status") == "ready":
            grace = grace or time.time() + 10
            if time.time() > grace:
                break
        time.sleep(0.1)
        o = store.get(f"orders/{oid}.json")[0] or {}
    res = {"order_id": oid, "status": o.get("status") or "queued", "report_url": f"{origin}/r/{token}", "report_path": "",
           "pdf_path": "", "delivery_status": o.get("delivery_status") or "none", "outbox_file": o.get("delivery_outbox") or "",
           "polar_event_id": eid, "case": "accuracy:" + g["id"], "engine_calls": 0, "spent_usd": float(o.get("spent_usd") or 0)}
    if res["status"] == "ready":
        os.makedirs(out_dir, exist_ok=True)
        data = fetch("/r/" + token)
        if data:
            with open(os.path.join(out_dir, "report.html"), "wb") as f:
                f.write(data)
            res["report_path"] = os.path.join(out_dir, "report.html")
        text = store.get_text(f"reports/{oid}/order-log.json")
        if text:
            res["engine_calls"] = int(json.loads(text).get("new_calls") or 0)
    return res
