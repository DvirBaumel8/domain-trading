"""CR-AVC-FINDING (flag AVC_FINDINGS, off): outreach only with a real finding.

Lead intake -> one OpenAI web-search check per lead (never Gemini: Google's grounding terms) -> a stored finding with
one fixed-template sentence -> a lead page and a list for the outreach routine. A lead without a usable finding is
never returned. No email address, person name, phone or IP is accepted or stored. Nothing here sends anything.

Records live in the private store: findings/<lead_id>.json, findings/key/<sha256>.json (same business, city and niche
-> same lead id), findings/tok/<token>.json (page token -> lead id), findings/lane/ (the lane's counters, written by
the cap ledger). The record cache is in memory and written through; `reset()` clears it (tests).
"""
import datetime
import hashlib
import hmac
import html as _html
import json
import os
import re
import secrets
import shutil
import sys
import tempfile
import threading
import time
import urllib.parse

from aivis import free_caps, free_config as fc
from aivis import names as names_mod
from aivis.niches import NICHES, get_niche
from aivis.parse import normalize
from site_config import BUSINESS_ADDRESS
import products
import track

FLAG = "AVC_FINDINGS"
TOKEN_ENV = "AVC_FINDINGS_TOKEN"
MAX_LEADS = 50
MAX_BODY = 16 * 1024
MAX_EXTERNAL_ID = 40
LIMIT_MAX = 200
KEEP_DAYS = 365
SUPPRESS_RETENTION_FLAG = "AVC_SUPPRESS_RETENTION"
BOUNCED_KEEP_DAYS = 365         # only a `bounced` mark expires; unsubscribed, manual and replied marks are never deleted
ALPHABET = "abcdefghijklmnopqrstuvwxyz234567"
LEAD_ID = re.compile(r"[a-z2-7]{10}")
PAGE_TOKEN = re.compile(r"[A-Za-z0-9_-]{22}")
SUPPRESS_REASONS = ("replied", "bounced", "manual")
MIN_OTHER_NAMES = 3
MAX_NAMES = 5
MAX_CITES = 5
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
_EMAIL_LIKE = re.compile(r"[^\s@]+@[^\s@]+")
_DOMAIN_LIKE = re.compile(r"[a-z0-9-]\.[a-z]{2,}\b", re.I)
_DIRECTORY_WORDS = ("directory", "list of", "near me", "best ")

clock = time.time
OPENER = None               # tests inject a fake urlopen for the OpenAI provider
_LOCK = threading.RLock()
_CACHE = None               # lead_id -> record


def enabled():
    """Exactly '1' turns the feature on."""
    return os.environ.get(FLAG) == "1"


def reset():
    global _CACHE
    with _LOCK:
        _CACHE = None


def token_ok(headers):
    """Bearer AVC_FINDINGS_TOKEN (24+ characters), constant-time compare. Unset, short or wrong: False."""
    want = os.environ.get(TOKEN_ENV, "")
    if len(want) < 24:
        return False
    h = headers.get("Authorization") or ""
    got = h[7:].strip() if h.lower().startswith("bearer ") else ""
    return bool(got) and hmac.compare_digest(got.encode(), want.encode())


def now_iso(t=None):
    return datetime.datetime.fromtimestamp(clock() if t is None else t, datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


# -- records ---------------------------------------------------------------------------------------
def _load_all(store):
    global _CACHE
    with _LOCK:
        if _CACHE is None:
            cache = {}
            for p in store.list_prefix("findings/"):
                name = p.rsplit("/", 1)[-1]
                if not name.endswith(".json") or not LEAD_ID.fullmatch(name[:-5]):
                    continue
                rec = store.get(p)[0]
                if isinstance(rec, dict) and rec.get("lead_id") == name[:-5]:
                    cache[name[:-5]] = rec
            _CACHE = cache
        return _CACHE


def _save(store, rec):
    with _LOCK:
        cache = _load_all(store)
        store.put(f"findings/{rec['lead_id']}.json", rec, overwrite=True)
        cache[rec["lead_id"]] = rec


def record_for(store, lead_id):
    return _load_all(store).get(lead_id)


def _by_token(store, token):
    if not PAGE_TOKEN.fullmatch(token or ""):
        return None
    ptr = store.get(f"findings/tok/{token}.json")[0]
    if not isinstance(ptr, dict):
        return None
    rec = _load_all(store).get(ptr.get("lead_id"))
    return rec if rec and hmac.compare_digest(str(rec.get("token", "")).encode(), token.encode()) else None


def _key(business, city, niche):
    s = "|".join(" ".join(re.sub(r"[^a-z0-9]+", " ", str(x).casefold()).split()) for x in (business, city, niche))
    return hashlib.sha256(s.encode()).hexdigest()


def _unusable(rec):
    return bool(rec.get("unsubscribed_at") or rec.get("suppressed_at"))


# -- 1. intake ---------------------------------------------------------------------------------------
def _clean_lead(d, clean):
    if not isinstance(d, dict):
        raise ValueError("lead must be an object")
    biz = str(d.get("business", ""))
    ext = d.get("external_id")
    ext = "" if ext is None else str(ext).strip()
    if len(ext) > MAX_EXTERNAL_ID:
        raise ValueError("external_id is longer than 40 characters")
    if _EMAIL_LIKE.search(biz) or _EMAIL_LIKE.search(ext) or _EMAIL_LIKE.search(str(d.get("website", ""))):
        raise ValueError("no email address is accepted")
    niche = d.get("niche", d.get("category", ""))
    c = clean({"business": biz, "city": d.get("city", ""), "niche": niche, "website": d.get("website", "")})
    site = c["website"].split("#", 1)[0].split("?", 1)[0] if c["website"] else ""
    return {"business": c["business"], "city": c["city"], "niche": c["niche"], "website": site, "external_id": ext}


def _new_id(store):
    for _ in range(20):
        lead_id = "".join(secrets.choice(ALPHABET) for _ in range(10))
        if store.get(f"findings/{lead_id}.json")[0] is None:
            return lead_id
    raise RuntimeError("no free lead id")


def intake(store, leads, clean):
    """-> one result per input lead, in order: {lead_id, ref, status} or {index, status:'rejected', reason}."""
    out = []
    with _LOCK:
        cache = _load_all(store)
        for i, d in enumerate(leads):
            try:
                c = _clean_lead(d, clean)
            except ValueError as e:
                out.append({"index": i, "status": "rejected", "reason": str(e)})
                continue
            kpath = f"findings/key/{_key(c['business'], c['city'], c['niche'])}.json"
            ptr = store.get(kpath)[0]
            rec = cache.get(ptr.get("lead_id")) if isinstance(ptr, dict) else None
            if rec is None:
                lead_id, token = _new_id(store), secrets.token_urlsafe(16)
                ts = now_iso()
                rec = {"lead_id": lead_id, "token": token, **c, "status": "queued", "reason": "", "type": "",
                       "competitors": [], "citations": [], "checked_on": "", "found_at": "", "provider": "",
                       "cost_usd": 0.0, "created_at": ts, "unsubscribed_at": "", "suppressed_at": "",
                       "suppressed_reason": "", "last_activity": ts}
                mark = store.get(f"findings/supp/{_key(c['business'], c['city'], c['niche'])}.json")[0]
                if isinstance(mark, dict):          # the same business was unsubscribed or suppressed before it was deleted
                    rec["suppressed_at"], rec["suppressed_reason"] = ts, str(mark.get("reason") or "manual")
                store.put(f"findings/tok/{token}.json", {"lead_id": lead_id}, overwrite=True)
                _save(store, rec)
                store.put(kpath, {"lead_id": lead_id}, overwrite=True)
            out.append({"lead_id": rec["lead_id"], "ref": "email-" + rec["lead_id"], "status": rec["status"]})
    return out


# -- 3. decide the finding -----------------------------------------------------------------------------
def _directory_like(name):
    low = name.lower()
    return len(name.strip()) < 2 or any(w in low for w in _DIRECTORY_WORDS) or bool(_DOMAIN_LIKE.search(name))


def _ambiguous(target, others):
    """A name that nearly matches the target without being matched: too close to call, so no email."""
    from difflib import SequenceMatcher
    t = normalize(target)
    if not t:
        return False
    for n in others:
        c = normalize(n)
        if c and (SequenceMatcher(None, t, c).ratio() >= 0.75 or (len(t) >= 5 and len(c) >= 5 and (t in c or c in t))):
            return True
    return False


def decide(summary, business, citations):
    """-> dict of record fields from the names summary of one OpenAI answer (status, reason, type, competitors, citations)."""
    cites = [{"url": c["url"], "title": str(c.get("title") or "")[:200]} for c in citations
             if isinstance(c, dict) and str(c.get("url", "")).startswith(("http://", "https://"))][:MAX_CITES]
    out = {"citations": cites}
    if summary.get("named_in"):
        return {**out, "status": "named", "reason": "", "type": "named", "competitors": []}
    names = [r["name"] for r in summary.get("names", []) if not _directory_like(r["name"])]
    if len(names) < MIN_OTHER_NAMES:
        return {**out, "status": "no_finding", "reason": "too_few_names", "type": "", "competitors": []}
    if _ambiguous(business, names):
        return {**out, "status": "no_finding", "reason": "ambiguous_match", "type": "", "competitors": []}
    return {**out, "status": "ready", "reason": "", "type": "not_named", "competitors": names[:MAX_NAMES]}


# -- 4. the line ---------------------------------------------------------------------------------------
def _date(day):
    return f"{int(day[8:10])} {MONTHS[int(day[5:7]) - 1]}"


def line(rec):
    """The one fixed-template sentence; every value HTML-escaped. Empty for a lead without a usable finding."""
    E = _html.escape
    if rec.get("status") not in ("ready", "named") or not rec.get("checked_on"):
        return ""
    plural = NICHES[rec["niche"]].plural
    head = f"When we asked AI for the best {E(plural)} in {E(rec['city'])} on {_date(rec['checked_on'])}, {E(rec['business'])}"
    if rec["status"] == "named":
        return head + " was named."
    n = [E(x) for x in rec["competitors"][:3]]
    return head + f" was not named. It named {n[0]}, {n[1]} and {n[2]} instead."


# -- 2. the lane --------------------------------------------------------------------------------------
def make_provider(view):
    """The one provider of this path: OpenAI web search only. Gemini is never constructed here."""
    from aivis.providers.free_search import OpenAISearchProvider
    return OpenAISearchProvider(ledger=view, **({"opener": OPENER} if OPENER else {}))


def lane_usd():
    return fc.check_usd("openai")


def lane_open():
    """The lane could take one more lead right now (flag, key, daily maximum, monthly budget, shared floor)."""
    try:
        return (enabled() and bool(os.environ.get(fc.OPENAI_KEY_ENV, "").strip())
                and free_caps.LEDGER.lane_check("openai", lane_usd(), fc.findings_monthly_usd(),
                                                fc.findings_daily_max(), fc.FINDINGS_FLOOR_USD) is None)
    except Exception:
        return False


def _next_queued(store):
    q = [r for r in _load_all(store).values() if r.get("status") == "queued"]
    return min(q, key=lambda r: (r.get("created_at", ""), r["lead_id"])) if q else None


def _check(rec, view, roster_fn):
    """One free-check-engine run on the OpenAI provider -> (records, register, cost). Raises on any provider failure."""
    from aivis.order import Order, run_order
    o = Order(order_id="FIND-" + rec["lead_id"], business_name=rec["business"], city=rec["city"], niche=rec["niche"], plan="free")
    register, roster = roster_fn(get_niche(rec["niche"]), rec["city"])
    tmp = tempfile.mkdtemp(prefix="find-")
    try:
        res, lg = run_order(o, mode="free", out_dir=tmp, providers=[make_provider(view)], **({"roster": roster} if roster else {}))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    try:
        cost = float(lg["usage"]["total"]["cost_usd"])
    except (KeyError, TypeError, ValueError):
        cost = 0.0
    return res.records, register, cost


def work_once(store, roster_fn):
    """Process the oldest queued lead if the lane has room. -> 'off' | 'idle' | 'capped' | 'processed'."""
    if not enabled() or not os.environ.get(fc.OPENAI_KEY_ENV, "").strip():
        return "off"
    rec = _next_queued(store)
    if rec is None:
        return "idle"
    led = free_caps.LEDGER
    why = led.lane_begin("openai", lane_usd(), fc.findings_monthly_usd(), fc.findings_daily_max(), fc.FINDINGS_FLOOR_USD)
    if why:
        if rec.get("reason") != "cap_reached":
            rec["reason"] = "cap_reached"
            _save(store, rec)
        return "capped"
    view = free_caps.LaneLedger()
    records, register, cost, failed = None, "none", 0.0, False
    try:
        records, register, cost = _check(rec, view, roster_fn)
    except Exception as e:
        failed = True
        print("findings check failed: " + type(e).__name__, file=sys.stderr)
    finally:
        led.flush()
    if failed and view.refused:             # the lane's own limit stopped the call: stay queued, retry later
        led.lane_end()
        rec["reason"] = "cap_reached"
        _save(store, rec)
        led.flush()
        return "capped"
    day = now_iso()[:10]
    if failed or not records:
        upd = {"status": "no_finding", "reason": "provider_failed", "type": "", "competitors": [], "citations": []}
    else:
        summary = names_mod.from_records(records, rec["business"], rec["city"], register, asked=1, min_answers=1)
        cites = []
        for ans, _, _ in records:
            cites += ((getattr(ans, "live", None) or {}).get("citations") or [])
        upd = decide(summary, rec["business"], cites)
    ts = now_iso()
    rec.update(upd, checked_on=day, found_at=ts, provider="openai", cost_usd=round(cost, 6), last_activity=ts)
    _save(store, rec)
    return "processed"


_worker_started = False


def start_worker(store_fn, roster_fn, idle_s=30):
    """One daemon thread, one lead at a time. Starts only with the flag on and an OpenAI key; else nothing runs."""
    global _worker_started
    if _worker_started or not enabled() or not os.environ.get(fc.OPENAI_KEY_ENV, "").strip():
        return False
    _worker_started = True

    def loop():
        while True:
            try:
                r = work_once(store_fn(), roster_fn)
            except Exception as e:
                print("findings worker failed: " + type(e).__name__, file=sys.stderr)
                r = "idle"
            if r != "processed":
                time.sleep(idle_s)
    threading.Thread(target=loop, daemon=True).start()
    return True


def purge(store):
    """Maintenance: delete records 12 months after their last activity."""
    if not enabled():
        return 0
    cut = now_iso(clock() - KEEP_DAYS * 86400)
    n = 0
    for rec in list(_load_all(store).values()):
        if str(rec.get("last_activity", "")) < cut:
            delete(store, rec["lead_id"])
            n += 1
    purge_marks(store)
    return n


def retention_on():
    """Exactly '1' turns the bounced-mark expiry on (AVC_SUPPRESS_RETENTION, off by default)."""
    return os.environ.get(SUPPRESS_RETENTION_FLAG) == "1"


def purge_marks(store):
    """Delete `bounced` do-not-contact marks 12 months after `suppressed_at`. Never any other reason; a mark with no
    parsable date is kept. The switch is read once, before the first mark. Logs counts only. -> number deleted."""
    if not retention_on():
        return 0
    limit = clock() - BOUNCED_KEEP_DAYS * 86400
    gone = kept_undated = 0
    for path in store.list_prefix("findings/supp/"):
        mark = store.get(path)[0]
        if not isinstance(mark, dict) or mark.get("reason") != "bounced":
            continue
        try:
            at = datetime.datetime.strptime(str(mark.get("suppressed_at")), "%Y-%m-%dT%H:%M:%SZ").replace(
                tzinfo=datetime.timezone.utc).timestamp()
        except ValueError:
            kept_undated += 1
            continue
        if at < limit:
            store.delete(path)
            gone += 1
    if gone or kept_undated:
        print(f"findings: suppression retention deleted {gone} bounced marks, kept {kept_undated} without a date", file=sys.stderr)
    return gone


def delete(store, lead_id):
    with _LOCK:
        rec = _load_all(store).pop(lead_id, None)
        if rec is None:
            return False
        store.delete(f"findings/{lead_id}.json")
        store.delete(f"findings/tok/{rec['token']}.json")
        key = _key(rec['business'], rec['city'], rec['niche'])
        if _unusable(rec):              # keep the do-not-contact mark (the hash and a reason only), so a re-added lead stays suppressed
            store.put(f"findings/supp/{key}.json", {"suppressed_at": rec.get("suppressed_at") or rec.get("unsubscribed_at"),
                                                    "reason": rec.get("suppressed_reason") or "unsubscribed"}, overwrite=True)
        store.delete(f"findings/key/{key}.json")
        return True


# -- 8. unsubscribe and suppression ---------------------------------------------------------------------
def unsubscribe(store, rec):
    if not rec.get("unsubscribed_at"):
        ts = now_iso()
        rec["unsubscribed_at"] = ts
        rec["last_activity"] = ts
        _save(store, rec)


def suppress(store, lead_id, reason):
    rec = _load_all(store).get(lead_id)
    if rec is None:
        return False
    if not rec.get("suppressed_at"):
        ts = now_iso()
        rec["suppressed_at"], rec["suppressed_reason"], rec["last_activity"] = ts, reason, ts
        _save(store, rec)
    return True


# -- 6. outputs ------------------------------------------------------------------------------------
def link(rec, origin):
    return f"{origin}/f/{rec['token']}?ref=email-{rec['lead_id']}"


def listing(store, query, origin):
    """GET /api/findings -> (code, obj)."""
    status = query.get("status", "ready")
    if status != "ready":
        return 400, {"error": "status must be ready"}
    since = query.get("since", "")
    if since:
        try:
            t = datetime.datetime.fromisoformat(since.replace("Z", "+00:00"))
            since = now_iso(t.timestamp() if t.tzinfo else t.replace(tzinfo=datetime.timezone.utc).timestamp())
        except ValueError:
            return 400, {"error": "since must be an ISO 8601 time"}
    try:
        limit = int(query.get("limit", "100"))
    except ValueError:
        return 400, {"error": "limit must be a number"}
    if not 1 <= limit <= LIMIT_MAX:
        return 400, {"error": "limit must be 1 to 200"}
    want = ("ready", "named") if query.get("include") == "named" else ("ready",)
    rows = sorted((r for r in _load_all(store).values()
                   if r.get("status") in want and not _unusable(r) and r.get("found_at", "") >= since),
                  key=lambda r: (r["found_at"], r["lead_id"]))
    return 200, [{"lead_id": r["lead_id"], "ref": "email-" + r["lead_id"], "status": r["status"], "line": line(r),
                  "link": link(r, origin), "found_at": r["found_at"]} for r in rows[:limit]]


def suppressed(store):
    return {"lead_ids": sorted(r["lead_id"] for r in _load_all(store).values() if _unusable(r))}


# -- 7. pages ------------------------------------------------------------------------------------
_HEAD = ("<!doctype html><html lang='en'><head><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'>"
         "<meta name='robots' content='noindex, nofollow'><title>{t}</title></head>"
         "<body style='font-family:system-ui,sans-serif;max-width:640px;margin:2em auto;padding:0 1em'>")


def _page(title, body):
    return (_HEAD.format(t=_html.escape(title)) + body + "</body></html>").encode()


def lead_page(rec):
    E = _html.escape
    ref = urllib.parse.quote("email-" + rec["lead_id"], safe="")
    if rec.get("unsubscribed_at") or rec.get("suppressed_at"):
        return _page("Unsubscribed", "<p>You are unsubscribed.</p>")
    day = _date(rec["checked_on"])
    items = "".join(f"<li>{E(n)}</li>" for n in rec["competitors"][:MAX_NAMES])
    cites = "".join(f"<li><a href=\"{E(c['url'], quote=True)}\" rel=\"noopener noreferrer\">{E(c['title'] or c['url'])}</a></li>"
                    for c in rec["citations"][:MAX_CITES] if str(c.get("url", "")).startswith(("http://", "https://")))
    pay = ""
    if track.enabled():
        pay = f"/go/payLinkCheck?ref={ref}"
    else:
        url = products.visible_pay_links().get("payLinkCheck", "")
        if url.startswith("https://"):
            pay = url + ("&" if "?" in url else "?") + "reference_id=" + ref
    body = (f"<h1>What AI answered</h1><p>{line(rec)}</p>"
            + (f"<h2>Names it gave</h2><ul>{items}</ul>" if items else "")
            + (f"<h2>Sources it used</h2><ul>{cites}</ul>" if cites else "")
            + f"<p><small>One AI model, one web search, one question, on {E(day)}; AI output, not verified; answers vary between runs.</small></p>"
            + f"<p><a href=\"/?ref={ref}\"><button type=\"button\">Run your own free check</button></a></p>"
            + (f"<p><a href=\"{E(pay, quote=True)}\" rel=\"nofollow noopener\">Get the full $149 report</a></p>" if pay else "")
            + f"<hr><p><small>{E(BUSINESS_ADDRESS)}<br><a href=\"/u/{E(rec['token'])}\">Unsubscribe</a></small></p>")
    return _page("What AI answered", body)


def unsub_page(rec, done=False):
    if done or _unusable(rec):
        return _page("Unsubscribed", "<p>You are unsubscribed.</p>")
    return _page("Unsubscribe", f"<h1>Unsubscribe</h1><p>Stop emails about this check?</p>"
                 f"<form method=\"post\" action=\"/u/{_html.escape(rec['token'])}\"><button type=\"submit\">Unsubscribe</button></form>")


# -- routes ------------------------------------------------------------------------------------
NOT_FOUND = (404, "application/json", b'{"error": "not found"}')


def _json(code, obj):
    return code, "application/json", json.dumps(obj).encode()


def route(method, path, query, headers, body_fn, store, origin, clean, roster_fn=None, peer=""):
    """-> (code, content type, bytes) for a findings route, or None when `path` is not one. Flag off: always 404."""
    m_tok = re.fullmatch(r"/([fu])/([^/]*)", path)
    m_id = re.fullmatch(r"/api/leads/([^/]*)(/suppress)?", path)
    if not (m_tok or m_id or path in ("/api/leads", "/api/findings", "/api/suppressed")):
        return None
    if not enabled():
        return NOT_FOUND
    q = {k: v[0] for k, v in urllib.parse.parse_qs(query or "", max_num_fields=20).items()}
    if m_tok:
        rec = _by_token(store, m_tok.group(2))
        kind = m_tok.group(1)
        if rec is None or method not in ("GET", "HEAD", "POST") or (kind == "f" and method == "POST"):
            return NOT_FOUND
        if kind == "f":
            if rec.get("status") not in ("ready", "named") and not _unusable(rec):
                return NOT_FOUND
            if method in ("GET", "HEAD") and not track.is_bot(headers.get("User-Agent")) and not _unusable(rec) \
                    and q.get("ref") == "email-" + rec["lead_id"]:
                track.record("view", q["ref"], *track.mark(headers, peer))
            return 200, "text/html; charset=utf-8", lead_page(rec)
        if method == "POST":
            try:
                body_fn(1024)           # the one-click body (List-Unsubscribe=One-Click) or the form: read, not needed
            except ValueError:
                pass
            unsubscribe(store, rec)
            return 200, "text/html; charset=utf-8", unsub_page(rec, done=True)
        return 200, "text/html; charset=utf-8", unsub_page(rec)
    if not token_ok(headers):
        return NOT_FOUND
    if path == "/api/leads" and method == "POST":
        try:
            d = json.loads(body_fn(MAX_BODY).decode("utf-8"))
        except ValueError:
            return _json(400, {"error": "send a JSON body"})
        leads = d.get("leads") if isinstance(d, dict) else None
        if not isinstance(leads, list) or not 1 <= len(leads) <= MAX_LEADS:
            return _json(400, {"error": "leads must be a list of 1 to 50"})
        return _json(200, intake(store, leads, clean))
    if path == "/api/findings" and method in ("GET", "HEAD"):
        return _json(*listing(store, q, origin))
    if path == "/api/suppressed" and method in ("GET", "HEAD"):
        return _json(200, suppressed(store))
    if m_id and LEAD_ID.fullmatch(m_id.group(1)):
        lead_id = m_id.group(1)
        if m_id.group(2) and method == "POST":
            try:
                d = json.loads(body_fn(1024).decode("utf-8"))
            except ValueError:
                d = None
            reason = d.get("reason") if isinstance(d, dict) else None
            if reason not in SUPPRESS_REASONS:
                return _json(400, {"error": "reason must be replied, bounced or manual"})
            return _json(200, {"ok": True}) if suppress(store, lead_id, reason) else NOT_FOUND
        if not m_id.group(2) and method == "DELETE":
            return _json(200, {"ok": True}) if delete(store, lead_id) else NOT_FOUND
    return NOT_FOUND
