"""The $29 monthly plan (CR-AVC-FREEMIUM-B, part B1). Behind AVC_MONTHLY (exactly '1'; off by default).

One paid payment buys exactly one light re-check (plan `lean`: 20 questions x 1 round x 3 engines). A cycle order is an
ordinary paid base order (`order_type: base`, `subscription_id`, `cycle`): it goes through delivery.run_job, the order
cap, the hold line, the pilot and the retry limits unchanged. Cancelling needs no code here: no payment, no order.

This module keeps the subscription record (private store `subscriptions/<Polar subscription id>.json`), the monthly
ceiling ledger (`monthly_spend/<YYYY-MM>.json`), the webhook effects of the subscription events and of a refund, and the
subscriber page. It calls no engine and no Polar API, sends nothing, and imports nothing from the free-check or
findings code (their budgets stay as they are). The server module is bound once with bind().
"""
import datetime, hashlib, hmac, html as _html, math, os, re, secrets, sys, threading, time, urllib.parse

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "engine"))
import _libpath   # noqa: E402,F401
import opslog   # noqa: E402
import delivery, products, monthly_copy, monthly_trend   # noqa: E402
from aivis import money   # noqa: E402
from site_config import SUPPORT_EMAIL   # noqa: E402

EVENTS = ("subscription.canceled", "subscription.uncanceled", "subscription.revoked", "subscription.past_due",
          "subscription.active")
LOCK = threading.RLock()
ALERT = lambda text: None          # server.py installs the operator alert
_S = None                          # the server module (matching, consume, alerts), bound by bind()
utcnow = lambda: datetime.datetime.now(datetime.timezone.utc)      # tests replace this
mono = time.monotonic                                              # tests replace this
SUB_TOKEN_RE = re.compile(r"[A-Za-z0-9_-]{22}")
RATE_PER_MINUTE = 30
_HITS = {}

# The public wording lives in this one place (B2 and Dvir may change it).
PLAN_TEXT = ("Your monthly plan: one light AI visibility re-check each month, $%d a month. Cancel any time: cancelling "
             "stops the next payment and this month's report stays." % products.MONTHLY_PRICE_USD)
NOT_SET_NOTE = "monthly limit not set"
REACHED_NOTE = "monthly limit reached"


def bind(server_module, alert):
    global _S, ALERT
    _S, ALERT = server_module, alert


def install(alert):
    """Install the monthly gate and settle (each answers "" / does nothing for an order that is not a monthly run)."""
    global ALERT
    ALERT = alert
    delivery.GATE, delivery.SETTLE = gate, settle
    delivery.OPTED_OUT = opted_out
    delivery.STATUS_EXTRA = status_link


def on():
    return products.monthly_on()


def plan_cap_usd():
    """AIVIS_MONTHLY_PLAN_CAP_USD: dollars per UTC month for the measured spend of monthly runs. 0 = not set or invalid."""
    try:
        v = float(os.environ.get("AIVIS_MONTHLY_PLAN_CAP_USD", "").strip())
    except ValueError:
        return 0.0
    return v if math.isfinite(v) and v > 0 else 0.0


def ready():
    """Could a monthly payment start a run right now: flag, product id, link and ceiling are all valid."""
    return bool(on() and products.monthly_product_id() and products.monthly_link() and plan_cap_usd() > 0)


def public_on():
    """May the site sell the plan: ready(), a valid AIVIS_MONTHLY_EFFECTIVE stamp, and the paid runner on (a customer who
    pays must get a run). Anything less: no card anywhere."""
    return bool(ready() and monthly_copy.effective() is not None and delivery.autorun_state() == "on")


def cancel_words():
    """The one place the cancel words live (plan page, legal text). `{{SUPPORT_EMAIL}}` is filled by render_page; the plan
    page fills it with the escaped address. Never promises the portal when portal_url() is not valid."""
    if portal_url():
        return "cancel from your plan page or by emailing {{SUPPORT_EMAIL}} from the address you ordered with"
    return ("cancel by emailing {{SUPPORT_EMAIL}} from the address you ordered with (or from the link in your Polar "
            "receipt)")


def known(store, sid):
    """A subscription whose first payment was matched to an intake: subscriptions/<sid>.json with a profile business."""
    if not valid_id(sid):
        return False
    rec = store.get(_path(sid))[0]
    return bool(isinstance(rec, dict) and (rec.get("profile") or {}).get("business"))


def off_signup(d, product_id):
    """A new sign-up (subscription_create) of the configured monthly product while AVC_MONTHLY is off."""
    pid = products.monthly_product_id()
    return bool(not on() and pid and isinstance(product_id, str) and product_id.strip().lower() == pid
                and d.get("billing_reason") == "subscription_create")


def existing_info(store, d, product_id):
    """The monthly product dict for a renewal of a known subscription while the flag is off (a paying customer is always
    served); None otherwise. Needs AIVIS_MONTHLY_PRODUCT: it is the only link between a Polar product and ours."""
    pid = products.monthly_product_id()
    if on() or not pid or not isinstance(product_id, str) or product_id.strip().lower() != pid:
        return None
    if d.get("billing_reason") != "subscription_cycle" or not known(store, products.subscription_id(d)):
        return None
    return {"type": "monthly", "name": "AI Visibility monthly plan", "price_usd": products.MONTHLY_PRICE_USD,
            "autorun": True, "manual": ()}


def _iso():
    return _S.now().isoformat(timespec="seconds")


def _when(v):
    try:
        t = datetime.datetime.fromisoformat(str(v).replace("Z", "+00:00"))
    except (TypeError, ValueError):
        return None
    return t if t.tzinfo else t.replace(tzinfo=datetime.timezone.utc)


# ---------------------------------------------------------------- the subscription record
def _path(sid):
    return f"subscriptions/{sid}.json"


def _tpath(token):
    return f"subtokens/{hashlib.sha256(token.encode()).hexdigest()}.json"


def valid_id(sid):
    return isinstance(sid, str) and bool(products._SUB_ID.fullmatch(sid))


def ensure_sub(store, sid):
    """The record of this subscription; created (create-only) the first time anything about it arrives."""
    with LOCK:
        rec = store.get(_path(sid))[0]
        if rec is None:
            now = _iso()
            rec = {"sub_id": sid, "status": "active", "cancel_at_period_end": False, "ends_at": "", "past_due": False,
                   "state_at": now, "modified_at": "", "profile": {}, "token": secrets.token_urlsafe(16), "cycles": [],
                   "contact_optout_at": "", "first_order": "", "created_at": now}
            if not store.put(_path(sid), rec):
                rec = store.get(_path(sid))[0]
        store.put(_tpath(rec["token"]), {"sub_id": sid})        # create-only; repairs a crash between the two writes
        return rec


def _save(store, rec):
    store.put(_path(rec["sub_id"]), rec, overwrite=True)


def sub_for_token(store, token):
    if not isinstance(token, str) or not SUB_TOKEN_RE.fullmatch(token):
        return None
    sid = (store.get(_tpath(token))[0] or {}).get("sub_id", "")
    rec = store.get(_path(sid))[0] if valid_id(sid) else None
    if not rec or not hmac.compare_digest(str(rec.get("token", "")).encode(), token.encode()):
        return None
    return rec


def _cycle(rec, ref):
    return next((c for c in rec.get("cycles", []) if c.get("ref") == ref), None)


def clean_competitors(v):
    """Up to 5 names, each stripped and at most 120 characters (the intake form's own cleaning). A list or a comma string."""
    items = v.split(",") if isinstance(v, str) else v if isinstance(v, list) else []
    return [str(c).strip()[:120] for c in items if str(c).strip()][:5]


def add_cycle(store, sid, ref, oid, n, reason, profile_from=None):
    with LOCK:
        rec = ensure_sub(store, sid)
        if profile_from is not None and not (rec.get("profile") or {}).get("business"):
            rec["profile"] = {"business": profile_from.get("business_name", ""), "city": profile_from.get("city", ""),
                              "niche": profile_from.get("niche", ""), "website": profile_from.get("website", ""),
                              "email_key": _S.email_key(profile_from.get("email", "")) if profile_from.get("email") else "",
                              "competitors": clean_competitors(profile_from.get("competitors"))}
            rec["first_order"] = profile_from.get("order_id", "")
        if _cycle(rec, ref) is None:
            rec["cycles"] = rec.get("cycles", []) + [{"ref": ref, "order_id": oid, "n": n, "billing_reason": reason,
                                                      "paid_at": _iso(), "state": "paid"}]
        _save(store, rec)
        return rec


def attach(store, oid, sid, n, ref, reason):
    """The matched intake order becomes cycle n of the subscription: lean plan, subscription id, cycle number."""
    o, _ = store.get(f"orders/{oid}.json")
    if o is None or (o.get("paid") and o.get("paid_ref") != ref):
        return False
    if (o.get("plan"), o.get("subscription_id"), o.get("cycle")) != ("lean", sid, n):
        o.update({"plan": "lean", "subscription_id": sid, "cycle": n})
        store.put(f"orders/{oid}.json", o, overwrite=True)
    add_cycle(store, sid, ref, oid, n, reason, profile_from=o if n == 1 else None)
    return True


def attach_late(store, oid, r):
    """A late intake meets an unmatched first payment (server.new_order): same effect as a matched one."""
    if valid_id(r.get("subscription_id")):
        attach(store, oid, r["subscription_id"], 1, r["ref"], r.get("billing_reason", "subscription_create"))


def cycle_payment(r):
    """A purchase record of a renewal: never matched to a later intake by email or typed reference."""
    return r.get("type") == "monthly" and r.get("billing_reason") == "subscription_cycle"


# ---------------------------------------------------------------- one payment, one order
def _order_date(d, rec):
    """yymmdd of the new order id: the Polar order's created_at (Asia/Jerusalem date), else the purchase record's first
    write time, else None. Never the clock, so a retry on the next day finds the same order."""
    t = _when(d.get("created_at"))
    if t is not None:
        try:
            import zoneinfo
            t = t.astimezone(zoneinfo.ZoneInfo("Asia/Jerusalem"))
        except Exception:
            t = t.astimezone(datetime.timezone.utc)
        return t.strftime("%y%m%d")
    t = _when(rec.get("paid_at"))
    return t.strftime("%y%m%d") if t else None


def cycle_order_id(d, rec, ref):
    """The new cycle order id, or "" when the payment has no usable date (it is then not matched)."""
    day = _order_date(d, rec)
    return "ORD-" + day + "-" + hashlib.sha256(ref.encode()).hexdigest()[:6] if day else ""


def paid(store, d, rec, ref, meta_oid):
    """A valid monthly payment (check_payment passed). -> the result of server._process_paid. Idempotent at every step."""
    S = _S
    sid = products.subscription_id(d)
    reason = d.get("billing_reason")
    sub = ensure_sub(store, sid)
    late = "; it arrived after the subscription ended" if sub.get("status") == "ended" else ""
    oid, why, n = "", "", 1
    if reason == "subscription_create":
        oid = S.consumer(store, ref)
        if not oid:
            oid, why = S.find_intake(store, rec, meta_oid)
            if oid and not S.consume(store, ref, oid):
                oid, why = "", "payment already used by another order"
        if oid and store.get(f"orders/{oid}.json")[0] is not None and not attach(store, oid, sid, 1, ref, reason):
            oid, why = "", "order already paid"
    else:
        n, oid, why = _next_cycle(store, d, rec, ref, sub, reason)
    if oid:
        lead = f"Order {oid} PAID (Polar {ref}), monthly plan cycle {n}{late}"
        res = {"status": "paid", "order_id": oid} if S.pay_report(store, oid, ref, lead, "monthly") else None
    else:
        res = None
    if res is None:
        S.alert(f"UNMATCHED Polar payment {ref}: monthly plan " + ("cycle 1, the report waits for the intake form"
                if reason == "subscription_create" else "cycle for a subscription with no saved profile, nothing was run")
                + (f" ({why})" if why else "") + late + ". Match it by hand.")
        S.notify_event("unmatched", ref=ref, ptype="monthly")
        res = {"status": "unmatched"}
    rec["order_id"] = res.get("order_id", "")
    rec["done"] = True
    store.put(f"purchases/{ref}.json", rec, overwrite=True)
    return res


def _next_cycle(store, d, rec, ref, sub, reason):
    """Cycle 2 and later: one new order from the saved profile. -> (n, order id or "", why not)."""
    S = _S
    prof = sub.get("profile") or {}
    if not (prof.get("business") and prof.get("city") and prof.get("niche")):
        return 0, "", ""
    oid = S.consumer(store, ref) or cycle_order_id(d, rec, ref)
    if not oid:
        return 0, "", "payment has no date; not matched"
    if not S.consume(store, ref, oid):
        return 0, "", "payment already used by another order"
    o, _ = store.get(f"orders/{oid}.json")
    if o is None:
        first = store.get(f"orders/{sub.get('first_order')}.json")[0] if sub.get("first_order") else None
        email = str((first or {}).get("email") or (d.get("customer") or {}).get("email") or "").strip().lower()
        n = max([int(c.get("n") or 0) for c in sub.get("cycles", [])] + [1]) + 1
        store.put(f"orders/{oid}.json", {
            "order_id": oid, "business_name": prof["business"], "city": prof["city"], "niche": prof["niche"],
            "website": prof.get("website", ""), "email": email, "token": delivery.new_token(), "plan": "lean",
            "order_type": "base", "ref": "", "paid_ref": "", "paid": False, "created_at": _iso(),
            "competitors": clean_competitors(prof.get("competitors")),
            "subscription_id": sub["sub_id"], "cycle": n})
        o, _ = store.get(f"orders/{oid}.json")
    delivery.register_token(store, oid, o["token"])         # create-only; repairs a crash after the order write
    n = int(o.get("cycle") or 2)
    add_cycle(store, sub["sub_id"], ref, oid, n, reason)
    return n, oid, ""


# ---------------------------------------------------------------- subscription events and refunds
def run(store, d, etype):
    """The monthly effect of a webhook event, or None when the event is not a monthly one (the caller goes on as on main)."""
    if etype in EVENTS and isinstance(d, dict):
        return subscription_event(store, d, etype)
    if etype == "order.refunded" and isinstance(d, dict):
        return refund(store, d)
    return None


def subscription_event(store, d, etype):
    """Only the subscription record changes: no run is started or stopped, nothing is refunded, Polar is never called."""
    sid = d.get("id")
    if not valid_id(sid):
        opslog.log("monthly_event_unusable_id", "warning", message="monthly: subscription event with an unusable id ignored")
        return {"status": "ignored"}
    with LOCK:
        if not on() and not known(store, sid):      # flag off: only an existing subscription is updated; none is created
            return {"status": "ignored"}
        rec = ensure_sub(store, sid)
        mod, seen = _when(d.get("modified_at")), _when(rec.get("modified_at"))
        if mod and seen and mod < seen:
            return {"status": "stale"}              # an older event never overwrites a newer one
        new = dict(rec)
        ends = re.sub(r"[^0-9A-Za-z:.+ -]", "", str(d.get("ends_at") or d.get("current_period_end") or ""))[:40]
        if etype == "subscription.canceled":
            new.update(cancel_at_period_end=True, ends_at=ends or rec.get("ends_at", ""))
        elif etype == "subscription.uncanceled":
            new.update(cancel_at_period_end=False, ends_at="")
        elif etype == "subscription.revoked":
            new.update(status="ended", ended_at=rec.get("ended_at") or ends or _iso())
        elif etype == "subscription.past_due":
            new["past_due"] = True
        elif etype == "subscription.active":
            new["past_due"] = False
        if mod:
            new["modified_at"] = str(d.get("modified_at"))[:40]
        if new != rec:                              # a replay changes nothing
            new["state_at"] = str(d.get("modified_at") or _iso())[:40]
            _save(store, new)
    return {"status": "subscription", "event": etype.split(".", 1)[1]}


def refund(store, d):
    """order.refunded of a monthly payment: that cycle's order is marked refunded (no re-run, no report shown), the
    subscription stays (only Polar cancels). None when the payment is not a monthly one."""
    S = _S
    ref = S.clean_ref(d.get("id"))
    rec = store.get(f"purchases/{ref}.json")[0] if ref else None
    if not rec or rec.get("type") != "monthly":
        return None
    oid = S.consumer(store, ref)
    o = store.get(f"orders/{oid}.json")[0] if oid else None
    if o is None:           # no order yet: the payment is never used by a later intake
        if rec.get("status") == "refunded":
            return {"status": "duplicate"}
        rec["status"] = "refunded"
        store.put(f"purchases/{ref}.json", rec, overwrite=True)
        S.alert(f"Polar order {ref}: monthly payment refunded before any order existed; it will not be matched.")
        S.notify_event("refunded", ref=ref, ptype="monthly")
        return {"status": "refunded", "order_id": ""}
    if o.get("status") == "refunded":
        return {"status": "duplicate"}
    now = _iso()
    o.update({"status": "refunded", "refunded_at": now, "status_at": now})
    store.put(f"orders/{oid}.json", o, overwrite=True)
    delivery.set_refund_task_state(store, oid, "refunded")
    settle(store, o)
    sid = o.get("subscription_id") or rec.get("subscription_id")
    if valid_id(sid):
        with LOCK:
            sub = ensure_sub(store, sid)
            c = _cycle(sub, ref)
            if c is not None and c.get("state") != "refunded":
                c["state"] = "refunded"
                _save(store, sub)
    S.alert(f"Order {oid}: refunded (monthly plan payment); the subscription is not cancelled, cancel it in Polar if needed")
    S.notify_event("refunded", oid=oid, status="refunded", ptype="monthly")
    return {"status": "refunded", "order_id": oid}


# ---------------------------------------------------------------- overdue months: a refund task, never a refund
def _today():
    """The date in Asia/Jerusalem from the server clock (a naive server clock is already local time)."""
    t = _S.now()
    if t.tzinfo is not None:
        try:
            import zoneinfo
            t = t.astimezone(zoneinfo.ZoneInfo("Asia/Jerusalem"))
        except Exception:
            pass
    return t.date()


def overdue(store, alert):
    """maintenance_tick step (own step, no flag read): a paid subscription order that is not ready and not refunded 5
    business days after the refund clock starts gets the existing refund task (reason overdue) and one alert. It acts
    only when the order has no refund task yet, never refunds, never changes the order's status, never calls Polar."""
    today, opened = _today(), []
    for o in delivery.list_orders(store):
        oid = o.get("order_id")
        if (not valid_id(o.get("subscription_id")) or o.get("paid") is not True
                or o.get("status") in ("ready", "refunded")):
            continue
        try:
            datetime.datetime.fromisoformat(o.get("paid_at") or "")
        except (TypeError, ValueError):
            opslog.log("monthly_unusable_paid_at", "warning", message="monthly: an order with an unusable paid_at was skipped by the overdue step")
            continue
        try:
            if products.add_business_days(delivery._refund_clock_start(o), monthly_copy.REFUND_BUSINESS_DAYS) > today:
                continue
            if store.get(f"refund_tasks/{oid}.json")[0] is not None:
                continue
            due = delivery.open_refund_task(store, oid, "overdue")
        except Exception as e:      # one order never stops the others
            opslog.log("monthly_overdue_step_failed", "error", error=type(e).__name__, message="monthly: overdue step failed for one order: " + type(e).__name__)
            continue
        if due:
            alert(f"Order {oid}: the monthly re-check was not delivered {monthly_copy.REFUND_BUSINESS_DAYS} business days "
                  f"after payment. A refund of that payment is due under the refund policy; a refund task is open (due "
                  f"{due}). Nothing was refunded.")
            opened.append(oid)
    return opened


# ---------------------------------------------------------------- the monthly ceiling: gate and settle
def _month(offset=0):
    t = utcnow()
    y, m = t.year, t.month - offset
    if m < 1:
        y, m = y - 1, 12
    return f"{y:04d}-{m:02d}"


def _lpath(month):
    return f"monthly_spend/{month}.json"


def _estimate(o):
    from aivis.order import Order, estimate_cost
    return estimate_cost(Order.from_dict(o))


def gate(store, o):
    """delivery.GATE: "" when the run may start (its estimate is reserved for this UTC month), else a plain note.
    One order reserves once; a retry or a resume of the same order passes. Orders without a subscription id are not ours."""
    if not o.get("subscription_id"):
        return ""
    cap = plan_cap_usd()
    if cap <= 0:
        return NOT_SET_NOTE
    month, oid = _month(), o["order_id"]
    with LOCK:
        for m in (month, _month(1)):
            if oid in (store.get(_lpath(m))[0] or {}).get("orders", {}):
                return ""
        ent = (store.get(_lpath(month))[0] or {}).get("orders", {})
        est = _estimate(o)
        if money.total_micros(ent.values()) + money.micros(est) > money.micros(cap):
            return REACHED_NOTE
        ent[oid] = round(est, 4)
        store.put(_lpath(month), {"orders": ent}, overwrite=True)
        total = money.usd(money.total_micros(ent.values()))
        if money.ge(total, 0.8 * cap) and store.put(f"monthly_marks/{month}-80.json", {"at": _iso()}):
            ALERT(f"Monthly plan spend for {month}: ${total:.2f} reserved or spent of the ${cap:.2f} ceiling (80%).")
    return ""


def settle(store, o):
    """delivery.SETTLE: a monthly run ended. Replace its reservation by the real spend, in the month it was made."""
    if not o.get("subscription_id"):
        return
    with LOCK:
        for m in (_month(), _month(1)):
            led = store.get(_lpath(m))[0]
            if led and o["order_id"] in led.get("orders", {}):
                led["orders"][o["order_id"]] = round(float(o.get("spent_usd") or 0), 4)
                store.put(_lpath(m), led, overwrite=True)
                return


def opted_out(store, o):
    sub = store.get(_path(o["subscription_id"]))[0] if valid_id(o.get("subscription_id")) else None
    return bool(sub and sub.get("contact_optout_at"))


def status_link(store, o):
    """The extra line on a cycle order's status page: a link to the subscriber page (a known subscription, whatever the flag)."""
    if not valid_id(o.get("subscription_id")):
        return ""
    sub = store.get(_path(o["subscription_id"]))[0]
    if not sub or not SUB_TOKEN_RE.fullmatch(str(sub.get("token", ""))):
        return ""
    return f'<p><a href="/sub/{sub["token"]}">Your monthly plan page</a></p>'


# ---------------------------------------------------------------- the subscriber page
def limit_ok(ip):
    """At most RATE_PER_MINUTE requests a minute per client address for /sub/ (in memory; the address is not stored on disk)."""
    t = mono()
    with LOCK:
        if len(_HITS) > 5000:       # trim: drop expired addresses first, then the oldest; never everyone at once
            for k in [k for k, v in _HITS.items() if not v or t - v[-1] >= 60]:
                del _HITS[k]
            if len(_HITS) > 5000:
                for k in sorted(_HITS, key=lambda k: _HITS[k][-1])[:len(_HITS) - 4000]:
                    del _HITS[k]
        hits = [x for x in _HITS.get(ip, []) if t - x < 60]
        ok = len(hits) < RATE_PER_MINUTE
        if ok:
            hits.append(t)
        _HITS[ip] = hits
        return ok


def reset_limits():
    with LOCK:
        _HITS.clear()


def portal_url():
    """AIVIS_MONTHLY_PORTAL_URL when it is an https URL on polar.sh or a subdomain of it, else ""."""
    v = os.environ.get("AIVIS_MONTHLY_PORTAL_URL", "").strip()
    if not re.fullmatch(r"https://[A-Za-z0-9.-]+(/[^\s\"'<>\\]*)?", v):
        return ""
    host = (urllib.parse.urlsplit(v).hostname or "").lower()
    return v if host == "polar.sh" or host.endswith(".polar.sh") else ""


def _state_words(sub):
    if sub.get("status") == "ended":
        return "This plan has ended. No further payment will be taken."
    end = _html.escape(str(sub.get("ends_at") or "")[:10])
    words = ("This plan ends on %s, no further payment." % end if end else
             "This plan ends at the end of the paid month, no further payment.") if sub.get("cancel_at_period_end") \
        else "This plan is active."
    if sub.get("past_due"):
        words += " Your last payment failed: payment failed, please update your payment method in Polar."
    return words


def _order_of(store, c):
    return store.get(f"orders/{c.get('order_id')}.json")[0] if re.fullmatch(r"[A-Za-z0-9_-]{3,40}", str(c.get("order_id"))) else None


def _cycle_row(store, c, o=...):
    if o is ...:
        o = _order_of(store, c)
    st = (o or {}).get("status") or "queued"
    if c.get("state") == "refunded" or st == "refunded":
        word, link = "refunded", ""
    elif st == "ready":
        word = "ready"
        tok = str((o or {}).get("token", ""))
        link = f' <a href="/r/{_html.escape(tok)}">Open the report</a>' if re.fullmatch(r"[A-Za-z0-9_-]{22,100}", tok) else ""
    elif st == "failed":
        word, link = "a person is looking at it", ""
    elif st == "running":
        word, link = "being prepared", ""
    else:
        word, link = "waiting to start", ""
    return f"<li>{_html.escape(str(c.get('paid_at', ''))[:10])}: {_html.escape(word)}{link}</li>"


def _page(body):
    return delivery._page(body).replace("<title>Your report</title>", "<title>Your monthly plan</title>", 1)


REFUND_NOTE = ("A refund covers that month only. It does not cancel the plan; to stop the next payment, cancel (see below).")


def sub_page(store, sub):
    orders = {c.get("order_id"): _order_of(store, c) for c in sub.get("cycles", [])}
    cycles = "".join(_cycle_row(store, c, orders.get(c.get("order_id"))) for c in reversed(sub.get("cycles", []))) \
        or "<li>No payment yet.</li>"
    refunded = any(c.get("state") == "refunded" or (orders.get(c.get("order_id")) or {}).get("status") == "refunded"
                   for c in sub.get("cycles", []))
    refund_note = f"<p>{_html.escape(REFUND_NOTE)}</p>" if refunded and sub.get("status") != "ended" else ""
    words = cancel_words().replace("{{SUPPORT_EMAIL}}", _html.escape(SUPPORT_EMAIL))
    url = portal_url()
    cancel = (f'<p><a href="{_html.escape(url, quote=True)}">Cancel or manage your plan in Polar</a></p>' if url else
              "<p>Cancel from the link in your Polar receipt.</p>")
    tok = _html.escape(sub["token"])
    return _page(f"<h2>Your monthly plan</h2><p>{_html.escape(PLAN_TEXT)}</p><p>{_state_words(sub)}</p>{refund_note}"
                 f"{monthly_trend.section(store, sub, orders)}"
                 f"<h3>Your monthly re-checks</h3><ul>{cycles}</ul>{cancel}<p>To stop the next payment, you can {words}.</p>"
                 f'<p><a href="/sub/{tok}/unsubscribe">Stop emails about this plan</a></p>')


def unsub_page(sub, done=False):
    tok = _html.escape(sub["token"])
    note = ("<p><b>This does not cancel the plan; cancelling stops the next payment.</b> You can cancel from "
            f'<a href="/sub/{tok}">your plan page</a>.</p>')
    if done:
        return _page("<h2>No more emails about this plan</h2>" + note)
    return _page("<h2>Stop emails about this plan?</h2>" + note +
                 f'<form method="post" action="/sub/{tok}/unsubscribe"><button type="submit">Stop emails</button></form>')


def token_known(store, path):
    """True when `path` is /sub/<token>[/unsubscribe] with a valid token (used while the flag is off, so any other
    path keeps main's answer)."""
    m = re.fullmatch(r"/sub/([^/]{1,100})(/unsubscribe)?", path)
    return bool(m and sub_for_token(store, m.group(1)) is not None)


def route(method, path, store, read_body):
    """-> (status, content type, body bytes) for /sub/<token> and /sub/<token>/unsubscribe, or None for any other path."""
    m = re.fullmatch(r"/sub/([^/]{1,100})(/unsubscribe)?", path)
    if not m:
        return None
    not_found = (404, "application/json", b'{"error": "not found"}')
    sub = sub_for_token(store, m.group(1))
    if sub is None:
        return not_found
    html = "text/html; charset=utf-8"
    if not m.group(2):
        return (200, html, sub_page(store, sub).encode()) if method in ("GET", "HEAD") else not_found
    if method == "POST":
        read_body()                                  # the form or the one-click body; nothing in it is used
        with LOCK:
            sub = store.get(_path(sub["sub_id"]))[0] or sub
            if not sub.get("contact_optout_at"):
                sub["contact_optout_at"] = _iso()
                _save(store, sub)
        return 200, html, unsub_page(sub, done=True).encode()
    if method in ("GET", "HEAD"):                    # a mail scanner opening the link changes nothing
        return 200, html, unsub_page(sub, done=bool(sub.get("contact_optout_at"))).encode()
    return not_found
