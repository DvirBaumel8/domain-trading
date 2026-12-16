"""AVC $0 test mode: walk one whole order the way a customer does (payment, intake, run, report, email) with stored answers.

ON only when AIVIS_TEST_MODE is exactly "1". NEVER set it on the production server.
- The order is a golden case (scripts/golden.py) replayed through the real delivery.on_paid -> run_job -> jobs.build_report
  path: its answers are stored for the order (answers/<oid>.json), so the run reuses them (engine_calls 0, spent $0) and a
  provider that is asked for a fresh call refuses. No paid provider is ever constructed. A test order carries `test: true`
  and a test-only plan (the case's questions x 1 repeat x its engines); only mark_order() sets them, never /api/intake.
- The email is the existing delivery.send_buyer_email; this module only supplies the transport (MAILER) for test mode:
  off -> disabled; recipient not on the allowlist (AVC_TEST_EMAIL_ALLOWLIST, default AVC_TEST_INBOX alone) -> refused (nothing
  sent, one alert, a `refused_recipient` log line); SMTP vars complete -> sent; else a .eml in AVC_OUTBOX_DIR -> outbox. Only
  a sha256 of the recipient is kept; never the address or credentials.
- The test instance (CR-avc-e2e-customer-test-mode-2026-12-14): a second copy of the site on its own host, own volume and own
  env file. There the free check answers from stored scenarios (free_providers), a Polar SANDBOX payment turns the intake into
  a scenario order (ensure_test_order), every page carries a TEST strip and noindex, robots.txt disallows everything, nothing
  is counted, and startup_problems() refuses production settings (and refuses the test-only names on production). The free
  check scenarios and the refusals need AVC_TEST_INSTANCE=1 too (instance()); test mode alone is the in-process walk host.
"""
import base64, hashlib, hmac, json, os, random, re, secrets, smtplib, sys, tempfile, threading, time, urllib.parse, uuid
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


def instance():
    """The separate test host: AIVIS_TEST_MODE=1 and AVC_TEST_INSTANCE=1. Only there does the free check answer from stored
    scenarios and does startup refuse production settings. Test mode alone is the in-process walk (POST /api/test/order,
    scripts/testmode_order.py, the qa/ sandbox), whose free check keeps the normal engine path (fake keys in qa/)."""
    return on() and os.environ.get("AVC_TEST_INSTANCE") == "1"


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


def _answers_of(o):
    """(answers, roster) of a test order: its scenario set (test_case "scenarios:<seed>") or its golden case."""
    seed = scenario_seed(o.get("test_case"))
    if seed is not None:
        return scenario_answers(seed, o.get("business_name", ""), o.get("city", "")), []
    _, answers, roster = _golden().load_answers(get_case(o["test_case"]))
    return answers, roster


def mark_order(store, oid, case_id):
    """Turn a stored intake order into a test order for a golden case (or the scenario set "scenarios:<seed>", which keeps the
    order's own business name and city) and store its answers for the reuse path.
    Refuses unless test mode is on. The only place a test plan is made."""
    if not on():
        raise RuntimeError("test mode is off")
    import delivery
    o, _ = store.get(f"orders/{oid}.json")
    if o is None:
        raise RuntimeError("no such order")
    seed = scenario_seed(case_id)
    if seed is not None:
        answers = scenario_answers(seed, o.get("business_name", ""), o.get("city", ""))
        o.update({"test": True, "test_case": f"{SCENARIO_CASE}:{seed}", "niche": SCENARIO_NICHE})
    else:
        case = get_case(case_id)
        fx, answers, _ = _golden().load_answers(case)
        o.update({"test": True, "test_case": case["id"], "business_name": case["target"], "city": fx["city"],
                  "niche": case["niche"]})
    questions, seen = [], set()
    for a in answers:
        if a["prompt"] not in seen:
            seen.add(a["prompt"])
            questions.append({"text": a["prompt"], "intent": a["intent"]})
    o.update({"engines": list(_models(answers)), "test_plan": {"questions": questions}})
    store.put(f"orders/{oid}.json", o, overwrite=True)
    kept = [{"provider": a["provider"], "model": a["model"], "mode": a["mode"], "prompt": a["prompt"],
             "intent": a["intent"], "repeat": a.get("repeat", 0), "text": a["text"], "citations": a.get("citations", []),
             "usage": {}} for a in answers]
    delivery._keep_answers(store, oid, json.dumps(kept))


def providers_for(o):
    """Stand-ins that hold no key and refuse any fresh call (order._StoredOnly); the paid classes are never built."""
    from aivis.order import _StoredOnly
    answers, _ = _answers_of(o)
    return [_StoredOnly(e, m) for e, m in _models(answers).items()]


def roster_for(o):
    _, roster = _answers_of(o)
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


_ADDR = re.compile(r"[^@\s,*]+@[^@\s,*]+\.[A-Za-z]{2,}")


def allowlist():
    """Addresses test mode may email: AVC_TEST_EMAIL_ALLOWLIST (comma-separated exact addresses, case-insensitive; an entry with
    a wildcard or without a full address is ignored), else AVC_TEST_INBOX alone. Empty while test mode is off."""
    if not on():
        return set()
    got = {a.strip().lower() for a in os.environ.get("AVC_TEST_EMAIL_ALLOWLIST", "").split(",") if _ADDR.fullmatch(a.strip())}
    return got or ({inbox().lower()} if inbox() else set())


def allowed(to):
    return bool(to) and str(to).strip().lower() in allowlist()


def _log_refused(digest):
    try:
        import opslog
        opslog.log("refused_recipient", "warning", recipient_sha256=digest[:12],
                   message="test mode refused a recipient that is not on the allowlist; nothing was sent or written")
    except Exception:
        pass


def mailer(to="", subject="", text="", attachments=(), **_):
    """The test-mode transport (delivery.MAILER). Returns True only when a message was sent or written."""
    to = str(to or "").strip()
    _set("disabled")
    if not on():
        return False
    digest = _sha(to)
    if not allowed(to):
        _set("refused", recipient_sha256=digest)
        _log_refused(digest)
        if digest not in _alerted:
            _alerted.add(digest)
            ALERT("Test mode refused to email a recipient that is not on the test allowlist; nothing was sent or written.")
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
    """The product id of the in-process walk's signed order.paid: a fixed test-only id that the test instance maps to the base
    check (products.test_product_ids). A production id is refused there."""
    return products.HEADLESS_TEST_PRODUCT_ID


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
        "net_amount": products.PRODUCTS[products.BASE_PRODUCT_ID]["price_usd"] * 100, "metadata": {"order_id": oid},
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


# ---- the test instance (CR-avc-e2e-customer-test-mode-2026-12-14) -------------------------------------------------------------
# Scenarios: engine/tests/fixtures/golden/testmode/scenarios.json, built from real stored answers by
# scripts/build_test_scenarios.py (8 per engine: named_first, named_among, not_named, wrong_facts, outdated, refusal,
# non_english, error). A seed (AVC_TEST_SEED, else from the order id or the check's business and city) picks the mix: the same
# seed gives the same report; the paid plan asks every question once per engine and shows each scenario once per engine.
SCENARIO_FILE = os.path.join(HERE, "..", "engine", "tests", "fixtures", "golden", "testmode", "scenarios.json")
SCENARIO_CASE = "scenarios"
SCENARIO_NICHE = "dentist"          # the stored answers are about dentists
ROBOTS_TXT = "User-agent: *\nDisallow: /\n"
TEST_STRIP = ('<div class="preview-strip" role="note">TEST SITE — not the live site. Answers are stored test answers and '
              'checkout is the Polar sandbox: no real charge.</div>').encode()
TEST_META = b'<meta name="robots" content="noindex, nofollow">'
_scen_cache = {}


def scenarios():
    if "v" not in _scen_cache:
        with open(SCENARIO_FILE, encoding="utf-8") as f:
            _scen_cache["v"] = json.load(f)
    return _scen_cache["v"]


def scenario_seed(case_id):
    """The seed of a "scenarios:<seed>" case id, else None."""
    m = re.fullmatch(SCENARIO_CASE + r":(\d{1,12})", str(case_id or ""))
    return int(m.group(1)) if m else None


def seed_for(text):
    """AVC_TEST_SEED when it is a whole number, else a stable number from `text` (an order id, or business + city)."""
    v = os.environ.get("AVC_TEST_SEED", "").strip()
    if v.isdigit() and len(v) <= 12:
        return int(v)
    return int(hashlib.sha256(str(text).encode()).hexdigest()[:8], 16)


def _fill(text, target, city):
    return text.replace("{TARGET}", target or "Your business").replace("{CITY}", city or "your city")


def scenario_plan(seed):
    """[(engine, question index, scenario row)]: for engine k, question q < 8 gets scenario perm[(q + k) % 8] (each scenario
    once per engine); the remaining questions get a seeded non-error scenario, so one empty answer per engine stays inside the
    10% blank line (aivis/jobs.py MAX_BLANK_SHARE) and the report is delivered with it disclosed."""
    sc = scenarios()
    engines, nq = list(sc["engines"]), len(sc["questions"])
    rng = random.Random(seed)
    out = []
    for k, e in enumerate(engines):
        rows = sc["engines"][e]["scenarios"]
        perm = list(range(len(rows)))
        rng.shuffle(perm)
        spare = [i for i in perm if not rows[i].get("error")]
        for q in range(nq):
            out.append((e, q, rows[perm[(q + k) % len(rows)]] if q < len(rows) else rows[spare[(q + k) % len(spare)]]))
    return out


def scenario_answers(seed, target, city):
    """The stored answers of a scenario order (the golden answer shape). An error scenario is an empty answer."""
    sc = scenarios()
    out = []
    for e, q, row in scenario_plan(seed):
        meta, qu = sc["engines"][e], sc["questions"][q]
        out.append({"provider": e, "model": meta["model"], "mode": meta["mode"], "prompt": _fill(qu["text"], target, city),
                    "intent": qu["intent"], "repeat": 0, "text": _fill(row["text"], target, city),
                    "citations": list(row.get("citations") or []), "scenario": row["scenario"]})
    return out


def ensure_test_order(store, oid):
    """Test instance: a base order paid by a Polar SANDBOX payment (its purchase record says `sandbox`) that is not yet a test
    order becomes a scenario order (seed from the order id or AVC_TEST_SEED). Anything else is left alone (an order paid any
    other way keeps today's gate). -> True when the order was marked now."""
    if not on():
        return False
    o, _ = store.get(f"orders/{oid}.json")
    if not o or o.get("test") is True or o.get("order_type", "base") != "base" or not o.get("paid_ref"):
        return False
    ref = re.sub(r"[^A-Za-z0-9_-]", "", str(o["paid_ref"]))[:60]
    rec = store.get(f"purchases/{ref}.json")[0] if ref else None
    if not (rec or {}).get("sandbox"):
        return False
    mark_order(store, oid, f"{SCENARIO_CASE}:{seed_for(oid)}")
    return True


def free_pick(seed, scenario=None):
    """(engine, row) for one free check: the named scenario of the first engine that has it, else row seed % 24."""
    sc = scenarios()
    rows = [(e, r) for e in sc["engines"] for r in sc["engines"][e]["scenarios"]]
    if scenario:
        return next((e, r) for e, r in rows if r["scenario"] == scenario)
    return rows[seed % len(rows)]


def free_providers(req, scenario=None):
    """The free check's provider on the test instance: one stored scenario answer, no key, no network."""
    from aivis.providers.base import Answer, Provider, ProviderError
    target, city = req.get("business", ""), req.get("city", "")
    engine, row = free_pick(seed_for(f"{target}|{city}"), scenario or req.get("_scenario"))   # _scenario: tests only
    model = scenarios()["engines"][engine]["model"]

    class ScenarioFree(Provider):
        name, mode, paid = "free", "web-search", False

        def ask(self, prompt, city="", run=0):
            if row.get("error"):
                raise ProviderError("test scenario: " + row["error"], row["error"])
            return Answer(provider=self.name, model=model, prompt=prompt, text=_fill(row["text"], target, city or req.get("city")),
                          citations=list(row.get("citations") or []), mode="web-search", usage={"cost_usd": 0.0})
    return [ScenarioFree()]


_PROD_HREF = re.compile(rb'href="https://buy\.polar\.sh/[^"]*"')
_PAY_KEY = re.compile(rb'data-pay="([A-Za-z0-9]{1,40})"')


def _sandbox_href(m):
    tag = m.group(0)
    key = _PAY_KEY.search(tag)
    return _PROD_HREF.sub(b'href="/go/' + key.group(1) + b'"' if key else b'href="/"', tag)


def test_page(raw):
    """Every page of the test host: the TEST strip at the top of the body, noindex, nofollow in the head, and every production
    checkout link turned into the same-site /go/<key> page (which shows the Polar sandbox link only)."""
    raw = re.sub(rb"<a [^>]*buy\.polar\.sh[^>]*>", _sandbox_href, raw)
    raw = re.sub(rb"(<body[^>]*>)", lambda m: m.group(1) + TEST_STRIP, raw, count=1)
    return raw.replace(b"</head>", TEST_META + b"</head>", 1)


# ---- startup refusals: the test instance never holds a production setting, production never a test-only one ----------------
PRODUCTION_HOSTS = ("check.answertrackerai.com", "answertrackerai.com", "www.answertrackerai.com")
# Production Polar product ids (public identifiers, not secrets): the base check is products.BASE_PRODUCT_ID; the four Agency
# Report Packs are from CR-avc-agency-page-only-on-sale-2026-12-14, Amendment 3. Used only to refuse them on the test instance.
PRODUCTION_PACK_IDS = ("a3f28570-ea53-4569-b5f0-d6bb99fb8770", "9d884ffa-3bd1-4d69-a22d-49f566f2a328",
                       "950d6ba2-e629-4048-bba9-0660e9bb2d34", "73803293-df7e-47c1-8764-1a9ba197104d")
PRODUCTION_ONLY = ("ORDERS_GITHUB_TOKEN", "ORDERS_REPO", "POLAR_ACCESS_TOKEN", "POLAR_TOKEN", "POLAR_API_TOKEN",
                   "OPENAI_API_KEY", "ANTHROPIC_API_KEY", "GEMINI_API_KEY", "ALERT_GITHUB_TOKEN")
TEST_ONLY = ("AVC_TEST_INSTANCE", "AVC_TEST_EMAIL_ALLOWLIST", "AVC_POLAR_SANDBOX_LINKS", "AVC_POLAR_SANDBOX_PRODUCT_CHECK", "POLAR_SANDBOX_TOKEN")
_PROD_POLAR = re.compile(r"(?<![a-z0-9-])(?:buy\.polar\.sh|api\.polar\.sh|polar\.sh/checkout)", re.I)


def startup_problems(env=None):
    """Why this process must not start, as fixed sentences that name settings only (never a value). [] = fine.
    Test instance (AIVIS_TEST_MODE=1 and AVC_TEST_INSTANCE=1): no production-only setting, no production product id or Polar
    link/API host in any value, AIVIS_ALLOW_PAID not 1, and AIVIS_PUBLIC_BASE_URL not a production host. Test mode alone:
    nothing refused. Test mode off: no test-only setting at all."""
    env = os.environ if env is None else env
    val = lambda k: str(env.get(k, "") or "").strip()
    if val("AIVIS_TEST_MODE") != "1":
        return [f"{k} is set but AIVIS_TEST_MODE is not 1" for k in TEST_ONLY if val(k)]
    if val("AVC_TEST_INSTANCE") != "1":
        return []           # test mode alone: the in-process walk host (qa/ sandbox, stub order), no refusal list
    out = [f"{k} is a production setting; the test instance refuses it" for k in PRODUCTION_ONLY if val(k)]
    prod_ids = {i.lower() for i in (*products.PRODUCTS, *PRODUCTION_PACK_IDS)}
    for k in sorted(env):
        v = val(k).lower()
        if v and any(i in v for i in prod_ids):
            out.append(f"{k} holds a production Polar product id")
        elif v and _PROD_POLAR.search(v):
            out.append(f"{k} holds a production Polar link or API host")
    if val("AIVIS_ALLOW_PAID") == "1":
        out.append("AIVIS_ALLOW_PAID is 1; the test instance never runs a paid engine")
    host = (urllib.parse.urlsplit(val("AIVIS_PUBLIC_BASE_URL")).hostname or "").lower()
    if host in PRODUCTION_HOSTS:
        out.append("AIVIS_PUBLIC_BASE_URL is the production host")
    raw = val("AVC_POLAR_SANDBOX_LINKS")
    if raw:
        try:
            ok = isinstance(json.loads(raw), dict)
        except ValueError:
            ok = False
        if not ok:
            out.append("AVC_POLAR_SANDBOX_LINKS is not a JSON object")
    return out
