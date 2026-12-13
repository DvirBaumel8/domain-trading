"""One scan, start to finish. Order matters:
limits checked and the row reserved (no work yet) -> scan -> deliver to the installer -> charge once -> fire the event once.
A blocked, failed or undelivered scan never reaches the charge or the event."""
import datetime, json, os, re, secrets, time

import config, scan, store as st, texts
import netguard
from crm import CRMError

EMAIL = re.compile(r"^[^@\s<>]+@[^@\s<>]+\.[^@\s<>]+$")


class Outcome(dict):
    """ok, code, message, status (HTTP), plus scan_id, score, per_question, report_url on success."""


def _fail(code, status, scan_id=None):
    return Outcome(ok=False, code=code, message=texts.MSG[code], status=status, scan_id=scan_id)


def limits_for(inst, cfg):
    return {"ip": cfg["IP_DAILY"], "visitor": cfg["VISITOR_DAILY"],
            "day": min(inst.get("day_cap") or cfg["DEFAULT_DAY_CAP"], cfg["MAX_DAY_CAP"]),
            "month": min(inst.get("month_cap") or cfg["DEFAULT_MONTH_CAP"], cfg["MAX_MONTH_CAP"]),
            "spend_micro": round(cfg["GLOBAL_SPEND_CAP_USD"] * 1e6)}


_KEEP = set(" &'-.,/")


def clean_text(s):
    """Visitor text that goes into an AI prompt: letters (any script), digits, space and & ' - . , / only, at most 60 characters."""
    s = re.sub(r"\s+", " ", s or "")
    s = "".join(c for c in s if c.isalnum() or c in _KEEP)
    return re.sub(r" +", " ", s).strip()[:60]


def _booked(scanner, cfg):
    """Micro-dollars to book: the scanner's own cost when it is a finite number >= 0, else the reservation."""
    c = getattr(scanner, "cost_usd", None)
    if isinstance(c, bool) or not isinstance(c, (int, float)) or c != c or c < 0 or c == float("inf"):
        c = cfg["COST_PER_SCAN_USD"]
    return round(c * 1e6)


def _paused(cfg):
    return bool(cfg["LIVE_AI"] and (cfg["AI_PAUSE"] or (cfg["KILL_FILE"] and os.path.exists(cfg["KILL_FILE"]))))


def usage(store, installer_id, t=None):
    inst, cfg, t = store.installer(installer_id), config.get(), t or st.now()
    lim, used = limits_for(inst, cfg), store.usage(installer_id, t)
    return {"day": {"used": used["day"], "cap": lim["day"]}, "month": {"used": used["month"], "cap": lim["month"]}}


def _webhook_usable(url):
    try:
        netguard.parse_url(url)
        return True
    except netguard.NetError:
        return False


def _active(store, crm, inst, source):
    """Connected through HighLevel, or (rows written by hand, never through the install flow) a usable webhook for a form lead.
    Once a location has gone through the install flow, a reconnect or uninstall closes both paths."""
    if crm.installed(inst["id"]):
        return True
    return store.install_status(inst["id"]) is None and source == "form" and bool(inst.get("webhook_url")) and _webhook_usable(inst["webhook_url"])


def _deliver(store, crm, inst, source, lead, contact_id, per, score, report_url, live=False):
    """True when the installer has the lead. A note on the contact or a webhook delivery counts; a lone tag does not."""
    iid, delivered, note = inst["id"], False, texts.crm_note(lead["business"], score, per, report_url, live)
    payload = {"event": "audit.completed", "name": lead.get("name", ""), "email": lead["email"], "business": lead["business"],
               "website": lead.get("website", ""), "score": score, "report_url": report_url,
               "summary": [{"question": p["question"], "named": p["named"], "answered": p.get("answered", True)} for p in per],
               "sample": not live,
               "note": texts.VARY_NOTE + (" " + texts.SOURCE_NOTE if live else "")}
    try:
        cid = contact_id or crm.upsert_contact(iid, iid, lead)      # the installer id is the HighLevel location id
        crm.add_note(iid, cid, note)
        delivered = True
        crm.add_tag(iid, cid, inst.get("tag") or texts.DEFAULT_TAG)
        if inst.get("field_id"):
            crm.set_field(iid, cid, inst["field_id"], f"{score} | {report_url}")
        payload["contact_id"] = cid
    except CRMError:
        pass
    if source == "form" and inst.get("webhook_url") and store.install_status(iid) in (None, "connected"):    # nothing leaves after an uninstall
        try:
            crm.send_webhook(inst["webhook_url"], payload)
            delivered = True
        except CRMError:
            pass
    return delivered, payload


def _billing_on(cfg):
    return bool(cfg["LIVE_BILLING"] and cfg["APP_ID"] and cfg["METER_ID"])


def _charge(store, crm, inst, scan_id, cfg):
    if not _billing_on(cfg):
        return store.update(scan_id, charge_status="disabled")
    body = {"appId": cfg["APP_ID"], "meterId": cfg["METER_ID"], "eventId": scan_id, "locationId": inst["id"],
            "companyId": inst.get("company_id") or "", "description": "Completed prospect audit", "units": 1}
    if cfg["PRICE_USD"]:
        body["price"] = cfg["PRICE_USD"]
    try:
        crm.charge(inst["id"], body)
        store.update(scan_id, charge_status="posted")
    except CRMError:
        store.update(scan_id, charge_status="pending")      # retried by retry_pending_charges; eventId keeps it to one charge


def retry_charges(store, crm, now=None):
    """Bounded retry of unposted charges -> (tried, posted). Only completed scans younger than AUDIT_CHARGE_RETRY_DAYS, one try per
    AUDIT_CHARGE_RETRY_MIN minutes, at most AUDIT_CHARGE_MAX_TRIES tries. The try counter lives in SQLite, and the charge keeps
    eventId = scan id, so a restart or a repeated tick can never make a second charge. A location that is not connected is skipped."""
    cfg = config.get()
    now = time.time() if now is None else now
    tried = posted = 0
    for r in store.pending_charges():
        try:
            age = now - datetime.datetime.fromisoformat(r["created"]).timestamp()
        except ValueError:
            continue
        if age > cfg["CHARGE_RETRY_DAYS"] * 86400 or r["charge_tries"] >= cfg["CHARGE_MAX_TRIES"]:
            continue
        if r["charge_last_try"] is not None and now - r["charge_last_try"] < cfg["CHARGE_RETRY_MIN"] * 60:
            continue
        inst = store.installer(r["installer_id"])
        if not inst or not crm.installed(inst["id"]):
            continue                                    # not connected: nothing is charged
        store.note_charge_try(r["id"], now)
        tried += 1
        _charge(store, crm, inst, r["id"], cfg)
        posted += store.scan(r["id"])["charge_status"] == "posted"
    return tried, posted


def exhausted_charges(store, now=None):
    """Scan ids still pending after the retry window (or the try limit) with no alert claimed yet; each is claimed here, so each is returned once."""
    cfg = config.get()
    now = time.time() if now is None else now
    out = []
    for r in store.unalerted_charges():
        try:
            age = now - datetime.datetime.fromisoformat(r["created"]).timestamp()
        except ValueError:
            continue
        if (age > cfg["CHARGE_RETRY_DAYS"] * 86400 or r["charge_tries"] >= cfg["CHARGE_MAX_TRIES"]) and store.claim_charge_alert(r["id"]):
            out.append((r["id"], r["installer_id"]))
    return out


def retry_pending_charges(store, crm, now=None):
    return retry_charges(store, crm, now)[1]


def _event(store, crm, inst, scan_id, cfg, payload):
    if not store.claim_event(scan_id):
        return
    for target in store.targets(inst["id"]):        # one post per workflow that added the trigger; one failure never blocks the rest
        try:
            crm.fire_report_ready(inst["id"], target, {**payload, "event": "report_ready", "scan_id": scan_id})
        except CRMError:
            pass


def run_scan(store, crm, installer_id, source, fields, ip=None, scanner=None, t=None):
    cfg, t = config.get(), t or st.now()
    inst = store.installer(installer_id)
    if not inst:
        return _fail("unknown_form", 404)
    if _paused(cfg):
        return _fail("paused", 503)                 # right after the installer lookup: no CRM call, row, scanner or cost
    fields = {k: (v or "").strip()[:200] for k, v in fields.items() if isinstance(v, str) or v is None}
    contact_id = fields.get("contact_id") or None
    if not _active(store, crm, inst, source):
        return _fail("not_installed", 503)          # before any reservation, scan, charge or event
    if source == "action":
        if not contact_id:
            return _fail("invalid", 422)
        try:                                    # contacts.readonly; nothing is reserved or charged yet
            c = crm.get_contact(installer_id, contact_id)
        except CRMError:
            return _fail("failed", 502)
        fields = {**{k: c[k] for k in ("email", "business", "website", "city", "name") if c.get(k)}, **{k: v for k, v in fields.items() if v}}
    business, website = fields.get("business", ""), fields.get("website", "")
    email = fields.get("email", "").lower()
    if not (business or website) or (source == "form" and not EMAIL.match(email)):
        return _fail("invalid", 422)
    if not business:
        business = scan.host_of(website)
    category, city = clean_text(fields.get("category")), clean_text(fields.get("city"))
    questions = [q[:300] for q in inst["questions"]] or texts.default_questions(category, city)
    scan_id = secrets.token_hex(16)
    visitor = st.h(email or contact_id)
    code = store.begin(scan_id, installer_id, source, st.h(ip) if ip else None, visitor,
                       round(cfg["COST_PER_SCAN_USD"] * 1e6), t, limits_for(inst, cfg))
    if code:
        return _fail(code, 429)
    try:
        scanner = scanner or scan.make_scanner()
        score, per = scan.run(scanner, business, website, city, category, questions)
    except Exception:                           # ScanError or anything unexpected: no charge, no event, no result
        store.update(scan_id, status="failed", cost_micro=_booked(scanner, cfg) if scanner is not None else 0)     # what it really spent, so the cap fails closed
        return _fail("failed", 502, scan_id)
    cost, live = _booked(scanner, cfg), bool(getattr(scanner, "live", False))
    token = secrets.token_urlsafe(24)
    report_url = f'{cfg["BASE_URL"]}/r/{scan_id}?k={token}'
    lead = {"name": fields.get("name", ""), "email": email, "business": business, "website": website}
    delivered, payload = _deliver(store, crm, inst, source, lead, contact_id, per, score, report_url, live)
    if not delivered:
        store.update(scan_id, status="failed", cost_micro=cost)     # the work was paid for, so the spend stays counted
        return _fail("delivery", 502, scan_id)
    store.update(scan_id, status="done", cost_micro=cost, score=score, report_token=token,        # 'pending' in the same write: a crash before _charge still gets retried
                 result=json.dumps({"business": business, "per": per, "live": live}), **({"charge_status": "pending"} if _billing_on(cfg) else {}))
    _charge(store, crm, inst, scan_id, cfg)
    _event(store, crm, inst, scan_id, cfg, payload)
    return Outcome(ok=True, status=200, scan_id=scan_id, score=score, per_question=per, business=business, report_url=report_url, live=live)
