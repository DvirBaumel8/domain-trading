"""Automatic report delivery: paid order -> background job -> private report link.

Order status: queued -> running -> ready | failed (one retry at most). The job runs only with
AIVIS_AUTORUN=1; the per-order cap is read from config at run time (AIVIS_ORDER_CAP_USD overrides its default).
An order whose projected cost is over AIVIS_HOLD_RATIO x the cap is HELD: it stays queued, one alert, no call, and is
released by a change of the cap or the ratio. A run that hits the cap with answers in hand is delivered as PARTIAL. Storage, alerts and
logging are passed in by server.py. Nothing here emails anyone unless AIVIS_BUYER_EMAIL is exactly "1" (off, and no mail transport is installed); alerts carry order id, status and
cost only (never email, keys or report content).
"""
import datetime, hashlib, hmac, html as _html, os, queue, re, secrets, sys, threading

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "engine"))
sys.path.insert(0, HERE)

TOKEN_RE = re.compile(r"[A-Za-z0-9_-]{22,100}")
import _libpath                   # noqa: E402,F401
import opslog                     # noqa: E402
import products                   # noqa: E402
from aivis import money          # noqa: E402
from site_config import SUPPORT_EMAIL   # noqa: E402

MAX_ATTEMPTS = 2
SYNC = False                      # tests set True to run jobs inline
_Q = queue.Queue()
_worker = None
_wlock = threading.Lock()
_PENDING = set()                  # order ids queued or running in this process
EVENT = lambda **kw: None         # server.py installs the structured-alert function
CHANNEL = lambda: False           # server.py installs: is any alert channel configured
RESUME_STALE_SECONDS = 20 * 60    # a running order older than this is taken as lost
STUCK_SECONDS = 2 * 3600
ALERT_REPEAT_SECONDS = 6 * 3600
HELD_REFUND_SECONDS = STUCK_SECONDS   # a paid order still held by the cost gate this long after payment gets its refund task
GATE = lambda store, o: ""        # monthly.py / agency.py install (chain_hooks): a plain note when a run must wait, else ""
SETTLE = lambda store, o: None    # monthly.py / agency.py install (chain_hooks): a run ended (ready, or failed for good)
RENDER_ARGS = lambda store, o: None   # agency.py installs: brand keywords for a pack run's report
STATUS_EXTRA = lambda store, o: ""    # monthly.py installs: an extra line for a monthly plan order's status page
OPTED_OUT = lambda store, o: False    # monthly.py installs: this order's subscription asked for no emails


def update_json(store, path, fn):
    """Store.update when the store has it (no lost update from a concurrent writer), else the plain get, change, put.
    `fn(obj)` may run more than once (keep side effects outside it) and returns SKIP to write nothing."""
    if hasattr(store, "update"):
        return store.update(path, fn)
    obj, _ = store.get(path)
    new = fn(obj)
    if new is SKIP:
        return None
    new = obj if new is None else new
    store.put(path, new, overwrite=True)
    return new


SKIP = object()          # what an update function returns to leave the file as it is (server.Store.SKIP is the same)


def chain_hooks(tag, gate, settle):
    """Install a (gate, settle) pair IN FRONT of the one already there: the new gate is asked first, the first
    non-empty note wins, and both settles run. Installing the same tag twice does nothing, so the install order of
    two modules does not matter. Each gate must answer "" for orders that are not its own."""
    global GATE, SETTLE
    if tag in getattr(GATE, "tags", ()):
        return
    prev_gate, prev_settle = GATE, SETTLE

    def g(store, o):
        return gate(store, o) or prev_gate(store, o)

    def s(store, o):
        try:
            settle(store, o)
        finally:
            prev_settle(store, o)
    g.tags = s.tags = getattr(prev_gate, "tags", ()) + (tag,)
    GATE, SETTLE = g, s


def new_token():
    return secrets.token_urlsafe(32)          # 256 bits


def _tkey(token):
    return hashlib.sha256(token.encode()).hexdigest()


def register_token(store, oid, token):
    store.put(f"tokens/{_tkey(token)}.json", {"order_id": oid})


def order_for_token(store, token):
    """-> (order_id, order) or (None, None). Constant-time compare against the stored token."""
    if not isinstance(token, str) or not TOKEN_RE.fullmatch(token):
        return None, None
    idx, _ = store.get(f"tokens/{_tkey(token)}.json")
    oid = (idx or {}).get("order_id", "")
    if not re.fullmatch(r"[A-Za-z0-9_-]{3,40}", oid):
        return None, None
    o, _ = store.get(f"orders/{oid}.json")
    if not o or not hmac.compare_digest(str(o.get("token", "")).encode(), token.encode()):
        return None, None
    return oid, o


def report_html(store, token):
    """The ready report for this token, else None. A one-order report (not an agency pack report) gets a PDF
    download button (base: after <div class='page'>; R1: after its accuracy-report marker); the stored file is not changed."""
    oid, o = order_for_token(store, token)
    if o and o.get("status") == "refunded":
        return _page("<h2>This order was refunded</h2><p>The report for this order is no longer available.</p>"
                     f'<p>Questions? Email {_mail()}.</p>')
    if not o or o.get("status") != "ready":
        return None
    page = store.get_text(f"reports/{oid}/report.html")
    if not page or o.get("bundle_id"):
        return page
    btn = (f"<style>@media print{{.dl{{display:none}}}}</style><p class='dl'><a href='/r/{token}.pdf' "
           "style='font-weight:700'>Download this report as a PDF</a></p>")
    # an R1 page has its own marker (aivis.accuracy.report.PAGE_MARKER); every other page keeps the base rule
    marker = "<div class='accuracy-report'>" if o.get("order_type") == "accuracy" else "<div class='page'>"
    if marker in page:
        page = page.replace(marker, marker + btn, 1)
    return page


def report_pdf(store, token):
    """PDF bytes of a ready one-order report, built from its stored result (no engine call), else None."""
    oid, o = order_for_token(store, token)
    if not o or o.get("status") != "ready" or o.get("bundle_id"):
        return None
    return _pdf_of(store, oid, o)


def _pdf_of(store, oid, o):
    import json
    if o.get("order_type") == "accuracy":       # R1: built from accuracy.json alone (no engine call); base below
        from aivis.accuracy import report_pdf as apdf
        text = store.get_text(f"reports/{oid}/accuracy.json")
        return apdf.build(json.loads(text)) if text else None
    from aivis import report_pdf as rpdf, stored
    text = store.get_text(f"reports/{oid}/result.json")
    if not text:
        return None
    d = json.loads(text)
    return rpdf.build(stored.from_dict(d), d.get("date") or "", "AI Visibility Check",
                      partial_note=o.get("partial_note", ""), report_id=oid)


# The buyer email. OFF unless AIVIS_BUYER_EMAIL is exactly "1" (any other value, or unset, is off). No mail transport
# ships in this code: MAILER is a no-op until a person installs one, so turning the flag on alone sends nothing real.
MAILER = lambda **kw: False        # MAILER(to=, subject=, text=, attachments=[(name, bytes, type)]) -> bool sent
MAIL_STATUS = lambda: {}           # testmode.install: the status of the last MAILER call ({"delivery_status": ...}) or {}
LOCAL_ORIGIN = ""                  # test mode only: the link base when AIVIS_PUBLIC_BASE_URL is unset


def buyer_email_on():
    return os.environ.get("AIVIS_BUYER_EMAIL") == "1"


def _email_not_sent(store, oid, alert):
    """Flag on but nothing was sent: ONE operator alert per order (fixed words, order id only), then it is recorded."""
    fired = []

    def flag(fresh):
        fired[:] = []
        if fresh is None or fresh.get("buyer_email_alerted"):
            return SKIP
        fresh["buyer_email_alerted"] = True
        fired.append(fresh)
    update_json(store, f"orders/{oid}.json", flag)
    if not fired:
        return
    fresh = fired[0]
    if alert:
        alert(f"Order {oid}: ready email not sent; the report is on its private page")
    EVENT(kind="email_failed", oid=oid, status="ready", ptype=fresh.get("order_type", "base"))


def send_buyer_email(store, oid, alert=None):
    """Flag on and the order ready: exactly one email to the order's buyer address with the private report link and the
    PDF attached. Never twice for one order. Returns True if the mailer reported a send. A send that cannot happen
    (default mailer, False, an exception, no address) is never silent: one operator alert per order, buyer_emailed
    stays unset, the report stays on its private page."""
    o, _ = store.get(f"orders/{oid}.json")
    if not buyer_email_on() and not _test_order(o):      # a test order while test mode is on sends without the flag
        return False
    if not o or o.get("buyer_emailed") or o.get("bundle_id") or o.get("status") == "refunded":
        return False
    if o.get("subscription_id") and OPTED_OUT(store, o):     # a choice, not a failed send: no alert, flagged on the order
        if o.get("buyer_email_skipped") != "optout":
            def skipped(x):
                if x is None or x.get("buyer_email_skipped") == "optout":
                    return SKIP
                x["buyer_email_skipped"] = "optout"
            update_json(store, f"orders/{oid}.json", skipped)
        return False
    to = str(o.get("email") or "").strip()
    if not to:
        _email_not_sent(store, oid, alert)
        return False
    base = (os.environ.get("AIVIS_PUBLIC_BASE_URL") or LOCAL_ORIGIN or "").strip().rstrip("/")
    link = f"{base}/r/{o.get('token', '')}"
    ok = False
    MAIL_STATUS()                                  # forget any earlier call's status
    try:
        pdf = _pdf_of(store, oid, o)
        if o.get("order_type") == "accuracy":       # R1: its own subject and text (accuracy_copy): the link and a link to the PDF, no attachment
            import accuracy_copy
            ok = bool(MAILER(to=to, subject=accuracy_copy.EMAIL_SUBJECT, text=accuracy_copy.email_text(link, SUPPORT_EMAIL),
                             attachments=[]))
        else:
            ok = bool(MAILER(to=to, subject="Your AI Visibility report is ready",
                             text=f"Your report is ready: {link}\nThe PDF is attached. Questions? Email {SUPPORT_EMAIL}.",
                             attachments=[("ai-visibility-report.pdf", pdf, "application/pdf")] if pdf else []))
    except Exception as e:
        opslog.log("buyer_email_failed", "error", order=oid, error=type(e).__name__,
                   message=f"buyer email for {oid} failed: {type(e).__name__}")
    st = MAIL_STATUS()
    if ok or st:
        def record(fresh):
            if ok:
                fresh["buyer_emailed"] = True
            if st:      # status word, a sha256 of the recipient and the outbox file name; never the address or credentials
                fresh["delivery_status"] = st.get("delivery_status", "")
                fresh["delivery_recipient_sha256"] = st.get("recipient_sha256", "")
                if st.get("outbox_file"):
                    fresh["delivery_outbox"] = st["outbox_file"]
        update_json(store, f"orders/{oid}.json", record)
    if not ok and (st or {}).get("delivery_status") != "refused":    # "refused": the test transport already alerted once
        _email_not_sent(store, oid, alert)
    return ok


# ---- the refund task: an operator task, never a refund. No payment call is made anywhere in this file.
def _paid_moment(o):
    try:
        return datetime.datetime.fromisoformat(o.get("paid_at") or "")
    except (TypeError, ValueError):
        return datetime.datetime.now()


def _refund_clock_start(o):
    """The later of payment and intake (the base order's `created_at`). A missing or unparseable `created_at`
    falls back to payment alone; an unusable `paid_at` keeps `_paid_moment`'s fallback."""
    paid = _paid_moment(o)
    try:
        intake = datetime.datetime.fromisoformat(o.get("created_at") or "")
    except (TypeError, ValueError):
        return paid
    try:
        return max(paid, intake)
    except TypeError:                       # naive vs aware
        return paid


def open_refund_task(store, oid, reason):
    """Open the one refund task of an order that failed for good or is held for review. Idempotent: a second call
    changes nothing. Returns the due date (ISO), or "" when the order is unknown. Sends nothing itself."""
    o, _ = store.get(f"orders/{oid}.json")
    if o is None or _test_order(o):         # a test order has no payment: never a refund task
        return ""
    cur, _ = store.get(f"refund_tasks/{oid}.json")
    if cur:
        return cur.get("due_by", "")
    due = products.add_business_days(_refund_clock_start(o), 5).isoformat()
    rec = {"order_id": oid, "state": "open", "reason": reason if reason in ("held_for_review", "failed", "overdue", "held") else "failed",
           "opened_at": datetime.datetime.now().isoformat(timespec="seconds"), "due_by": due}
    if not store.put(f"refund_tasks/{oid}.json", rec):
        return (store.get(f"refund_tasks/{oid}.json")[0] or {}).get("due_by", due)

    def flag(o):
        if o is None:
            return SKIP
        o["refund_task_open"], o["refund_due_by"] = True, due
    update_json(store, f"orders/{oid}.json", flag)
    return due


def set_refund_task_state(store, oid, state):
    """closed (the order became ready) or refunded. Only an open task changes."""
    cur, _ = store.get(f"refund_tasks/{oid}.json")
    if not cur or cur.get("state") != "open":
        return
    cur["state"] = state
    store.put(f"refund_tasks/{oid}.json", cur, overwrite=True)
    def close(o):
        if o is None:
            return SKIP
        o["refund_task_open"] = False
    update_json(store, f"orders/{oid}.json", close)


def _test_order(o):
    import testmode
    return testmode.is_test(o)


def set_status(store, oid, status, alert, note="", **extra):
    final_fail = status == "failed" and not note.endswith("retrying")
    state = {}

    def move(o):
        state["o"] = o
        if o is None or o.get("status") == "refunded":        # a refunded order is never moved, re-run or published
            state["moved"] = False
            return SKIP
        state["moved"] = True
        o.update({"status": status, "status_at": datetime.datetime.now().isoformat(timespec="seconds"), **extra})
        if status == "failed":
            o["retrying"] = not final_fail
    update_json(store, f"orders/{oid}.json", move)
    o = state["o"]
    if o is None or not state["moved"]:
        return o
    msg = f"Order {oid}: {status}" + (f" ({note})" if note else "") + f", spent ${float(o.get('spent_usd', 0)):.2f}"
    opslog.log("order_status", "info", order=oid, status=status, message="order status: " + msg)
    alert(msg)
    if status == "ready":
        set_refund_task_state(store, oid, "closed")
    if status == "failed":
        due = open_refund_task(store, oid, "held_for_review" if o.get("held_for_review") else "failed") if final_fail else ""
        EVENT(kind="failed", oid=oid, status=status, ptype=o.get("order_type", "base"), detail=due)
    if status == "ready" or final_fail:
        SETTLE(store, o)
    return o


def refund_base_order(store, ref):
    """order.refunded for a stored paid BASE order matched by its payment ref. Returns the order id when this call
    marked it refunded, "" when it is unknown, not a base order, or already refunded (a replay changes nothing)."""
    for o in list_orders(store):
        if (o.get("paid") is True and o.get("paid_ref") == ref and o.get("order_type", "base") == "base"
                and not o.get("bundle_id") and not o.get("subscription_id")):
            if o.get("status") == "refunded":
                return ""
            oid = o["order_id"]
            o.update({"status": "refunded", "refunded_at": datetime.datetime.now().isoformat(timespec="seconds"),
                      "status_at": datetime.datetime.now().isoformat(timespec="seconds")})
            store.put(f"orders/{oid}.json", o, overwrite=True)
            set_refund_task_state(store, oid, "refunded")
            return oid
    return ""


def autorun_missing(o=None):
    """Names (never values) of what an automatic run still needs. Empty = it may start. An R1 (accuracy) order does not
    read AIVIS_ORDER_CAP_USD: its own cap is checked by its own hold (run_job), so an unset cap holds it with a note."""
    from aivis import config
    miss = []
    if os.environ.get("AIVIS_ALLOW_PAID") != "1":
        miss.append("AIVIS_ALLOW_PAID")
    miss += [name for name in (config.ENV_KEYS[e] for e in config.paid_engines()) if not os.environ.get(name, "").strip()]
    if (o or {}).get("order_type") == "accuracy":
        pass
    elif cap_or_zero() <= 0:               # unset is valid (the config default); an invalid or non-positive value is not
        miss.append("AIVIS_ORDER_CAP_USD")
    if not CHANNEL():
        miss.append("alert channel")
    return miss


def autorun_state():
    if os.environ.get("AIVIS_AUTORUN") != "1":
        return "off"
    return "blocked" if autorun_missing() else "on"


def block_order(store, oid, alert, missing, send=None, note=None):
    """Keep the order queued with a plain note. Alerts once: the same note again changes nothing.
    note: a hold passes its own text (it starts with "held")."""
    note = note or "autorun blocked, missing: " + ", ".join(missing)
    o, _ = store.get(f"orders/{oid}.json")
    if o is not None and o.get("status") == "queued" and o.get("status_note") == note:
        return
    set_status(store, oid, "queued", send or alert, note, status_note=note)
    EVENT(kind="blocked", oid=oid, status="queued", ptype=(o or {}).get("order_type", "base"))


def on_paid(store, oid, alert, lead=""):
    """Called when a webhook (or a late intake) marks an order paid. Idempotent.
    `lead` is the 'paid' alert text; it is sent as one alert together with the first status."""
    o, _ = store.get(f"orders/{oid}.json")
    if o is None or o.get("status"):
        if lead:
            alert(lead)
        return
    if o.get("order_type", "base") not in products.autorun_types():     # manual products never run an engine
        if lead:
            alert(lead)
        return
    send = (lambda m: alert(lead + "; " + m)) if lead else alert
    if _test_order(o):      # test mode: no paid provider is ever built for it, so the paid gate does not apply
        set_status(store, oid, "queued", send, status_note="")
        enqueue(store, oid, alert)
        return
    if os.environ.get("AIVIS_AUTORUN") != "1":
        set_status(store, oid, "queued", send, "AIVIS_AUTORUN is off; build the report by hand")
        return
    missing = autorun_missing(o)
    if missing:
        block_order(store, oid, alert, missing, send)
        return
    set_status(store, oid, "queued", send, status_note="")
    enqueue(store, oid, alert)


def enqueue(store, oid, alert):
    """Run the job inline (tests) or hand it to the one background worker."""
    global _worker
    with _wlock:
        if oid in _PENDING:
            return False
        _PENDING.add(oid)
    if SYNC:
        try:
            run_job(store, oid, alert)
        finally:
            _PENDING.discard(oid)
        return True
    _Q.put((store, oid, alert))
    with _wlock:
        if _worker is None or not _worker.is_alive():
            _worker = threading.Thread(target=_loop, daemon=True)
            _worker.start()
    return True


def _loop():
    while True:
        store, oid, alert = _Q.get()
        try:
            run_job(store, oid, alert)
        except Exception as e:
            opslog.log("job_crashed", "error", order=oid, error=type(e).__name__, message="job crashed: " + type(e).__name__)
        finally:
            _PENDING.discard(oid)


# Paid answers of a failed run are kept here (same private store as orders/, never under reports/, never served), so a
# retry asks only what is missing. Deleted once the order is ready. A store error never fails the job.
def _answers_path(oid):
    return f"answers/{oid}.json"


def _kept_answers(store, oid):
    try:
        return store.get_text(_answers_path(oid))
    except Exception:
        return None


def _keep_answers(store, oid, text):
    if not text:
        return
    try:
        store.put_text(_answers_path(oid), text)
    except Exception as e:
        opslog.log("answers_not_kept", "error", order=oid, error=type(e).__name__, message=f"answers of {oid} not kept: {type(e).__name__}")


def _drop_answers(store, oid):
    try:
        store.delete(_answers_path(oid))
    except Exception:
        pass


PUBLISH_RETRY_NOTE = "report saved after a storage error; publishing again"


def run_job(store, oid, alert, roster_fn=None, providers_fn=None):
    """Attempts and spend are kept in the order record: MAX_ATTEMPTS and the cap hold across restarts."""
    from aivis.jobs import JobBlank, JobFailed, JobHeld, build_report, order_cap_usd
    o, _ = store.get(f"orders/{oid}.json")
    if o is None or o.get("order_type", "base") not in products.autorun_types():
        return
    if o.get("order_type") == "accuracy":        # R1: its own cap, hold, build and report (the paths below stay as they were)
        return _run_accuracy(store, oid, alert, o, providers_fn)
    if o.get("test_plan") and not _test_order(o):     # a test plan runs only for a test order in test mode
        set_status(store, oid, "failed", alert, "test order outside test mode")
        return
    if _test_order(o):
        import testmode
        roster_fn, providers_fn = testmode.roster_for(o), (lambda: testmode.providers_for(o))
    spent = float(o.get("spent_usd") or 0)
    done = int(o.get("attempts") or 0)
    if may_run(o) and not (done >= MAX_ATTEMPTS):
        wait = GATE(store, o)
        if wait:
            note = "waiting: " + wait
            if o.get("status") != "queued" or o.get("status_note") != note:
                set_status(store, oid, "queued", alert, note, status_note=note)
            return
    if may_run(o) and done >= MAX_ATTEMPTS:      # the limit is reached: no provider call
        set_status(store, oid, "failed", alert, "attempt limit reached", spent_usd=round(spent, 4))
        return
    for attempt in range(done + 1, MAX_ATTEMPTS + 1):
        o, _ = store.get(f"orders/{oid}.json")
        if o is None or o.get("order_type", "base") not in products.autorun_types():
            return
        if attempt == done + 1 and not may_run(o):
            return
        note = _hold_note(store, o, spent)
        if note:                                  # over the hold line: no call, no attempt used, no "running" flip
            hold_order(store, oid, alert, note)
            return
        set_status(store, oid, "running", alert, f"attempt {attempt}", attempts=attempt, spent_usd=round(spent, 4))
        files = None
        try:
            cap = order_cap_usd()
            if money.ge(spent, cap):
                raise JobFailed("spend cap reached", retryable=False)
            args = RENDER_ARGS(store, o)
            kept = _kept_answers(store, oid)
            files = build_report({**o, "_render": args} if args else o, cap - spent, roster_fn,
                                 providers_fn() if providers_fn else None,
                                 **({"answers_json": kept} if kept else {}))
            spent = money.add(spent, files.pop("spent_usd"))
            partial = files.pop("partial", None)
            note = files.pop("blank_alert", None)      # an engine's empty answers passed 10%: one operator alert, numbers only
            if note:
                alert(note)
            _keep_answers(store, oid, files.get("answers.json"))   # the paid answers are safe before anything is published
            try:
                for name, text in files.items():       # publish only after the whole run passed
                    store.put_text(f"reports/{oid}/{name}", text)
            except Exception as e:                     # a store error here is not a failed order: the answers are kept, a retry asks nothing
                opslog.log("publish_failed", "error", order=oid, error=type(e).__name__, message=f"publish of {oid} failed: {type(e).__name__}")
                set_status(store, oid, "queued", lambda m: None, PUBLISH_RETRY_NOTE, status_note=PUBLISH_RETRY_NOTE,
                           spent_usd=round(spent, 4), attempts=attempt)
                return
        except JobHeld as e:                          # not a failure: queued with a note, one alert, released by config
            spent = money.add(spent, e.spent)
            _keep_answers(store, oid, e.answers_json)
            set_status(store, oid, "queued", lambda m: None, "", spent_usd=round(spent, 4), attempts=done)
            hold_order(store, oid, alert, str(e))
            return
        except JobBlank as e:        # empty vendor answers: not delivered, held for an operator, never retried by itself
            spent = money.add(spent, e.spent)
            _keep_answers(store, oid, e.answers_json)
            set_status(store, oid, "failed", alert, str(e)[:120], spent_usd=round(spent, 4), held_for_review=True)
            return
        except JobFailed as e:
            spent = money.add(spent, e.spent)
            _keep_answers(store, oid, e.answers_json)
            retry = e.retryable and attempt < MAX_ATTEMPTS and money.lt(spent, cap_or_zero())
            set_status(store, oid, "failed", alert, str(e)[:120] + ("; retrying" if retry else ""),
                       spent_usd=round(spent, 4))
            if retry:
                continue
            return
        except Exception as e:
            _keep_answers(store, oid, files.get("answers.json") if isinstance(files, dict) else None)
            set_status(store, oid, "failed", alert, "publish/run error " + type(e).__name__, spent_usd=round(spent, 4))
            return
        if partial:       # the cap was hit with answers in hand: delivered as ready, never retried, answers kept
            _keep_answers(store, oid, files.get("answers.json"))
            why = partial.get("reason", "spend_cap")
            set_status(store, oid, "ready", alert, f"PARTIAL, {why}", spent_usd=round(spent, 4), partial=True,
                       partial_reason=why, partial_note=_partial_note(partial))
            send_buyer_email(store, oid, alert)
            return
        _drop_answers(store, oid)
        set_status(store, oid, "ready", alert, spent_usd=round(spent, 4))
        send_buyer_email(store, oid, alert)
        return


def _cap_of(o, order_cap_usd):
    """The per-order cap of this order: R1 has its own (ValueError when unset or invalid), everything else the order cap."""
    if o.get("order_type") == "accuracy":
        from aivis import config
        return config.accuracy_cap_usd()
    return order_cap_usd()


def _run_accuracy(store, oid, alert, o, providers_fn=None):
    """run_job for an R1 (accuracy) order: its own cap (AIVIS_ACCURACY_CAP_USD, never AIVIS_ORDER_CAP_USD), its own hold
    message, its own build (aivis.accuracy.job) and report. Attempts and spend are kept in the order record, like run_job.
    A missing or invalid cap holds the order (queued, one alert, no call). A test order runs on stored answers only."""
    from aivis import config
    from aivis.accuracy import job as ajob
    from aivis.jobs import JobFailed, JobHeld
    test = _test_order(o)
    if o.get("test_script") and not test:         # a test script runs only for a test order in test mode
        set_status(store, oid, "failed", alert, "test order outside test mode")
        return
    if test:
        import testmode
        providers_fn = lambda: testmode.accuracy_providers_for(o)
    spent = float(o.get("spent_usd") or 0)
    done = int(o.get("attempts") or 0)
    if may_run(o) and done >= MAX_ATTEMPTS:
        set_status(store, oid, "failed", alert, "attempt limit reached", spent_usd=round(spent, 4))
        return
    for attempt in range(done + 1, MAX_ATTEMPTS + 1):
        o, _ = store.get(f"orders/{oid}.json")
        if o is None or o.get("order_type") != "accuracy":
            return
        if attempt == done + 1 and not may_run(o):
            return
        try:
            cap = 1.0 if test else config.accuracy_cap_usd()      # a test order spends nothing: its cap is never used
        except ValueError:
            hold_order(store, oid, alert, ajob.cap_message())
            return
        note = _hold_note(store, o, spent)
        if note:
            hold_order(store, oid, alert, note)
            return
        set_status(store, oid, "running", alert, f"attempt {attempt}", attempts=attempt, spent_usd=round(spent, 4))
        files = None
        try:
            if money.ge(spent, cap):
                raise JobFailed("spend cap reached", retryable=False)
            kept = _kept_answers(store, oid)
            files = ajob.build_accuracy_report({**o, "attempts": attempt}, cap - spent,
                                               providers_fn() if providers_fn else None, answers_json=kept, alert=alert)
            spent = money.add(spent, files.pop("spent_usd"))
            partial = files.pop("partial", None)
            note = files.pop("blank_alert", None)
            if note:
                alert(note)
            _keep_answers(store, oid, files.get("answers.json"))
            try:
                for name, text in files.items():
                    store.put_text(f"reports/{oid}/{name}", text)
            except Exception as e:
                opslog.log("publish_failed", "error", order=oid, error=type(e).__name__, message=f"publish of {oid} failed: {type(e).__name__}")
                set_status(store, oid, "queued", lambda m: None, PUBLISH_RETRY_NOTE, status_note=PUBLISH_RETRY_NOTE,
                           spent_usd=round(spent, 4), attempts=attempt)
                return
        except JobHeld as e:
            spent = money.add(spent, e.spent)
            _keep_answers(store, oid, e.answers_json)
            set_status(store, oid, "queued", lambda m: None, "", spent_usd=round(spent, 4), attempts=done)
            hold_order(store, oid, alert, str(e))
            return
        except JobFailed as e:
            spent = money.add(spent, e.spent)
            _keep_answers(store, oid, e.answers_json)
            retry = e.retryable and attempt < MAX_ATTEMPTS and money.lt(spent, cap)
            set_status(store, oid, "failed", alert, str(e)[:120] + ("; retrying" if retry else ""), spent_usd=round(spent, 4))
            if retry:
                continue
            return
        except Exception as e:
            _keep_answers(store, oid, files.get("answers.json") if isinstance(files, dict) else None)
            set_status(store, oid, "failed", alert, "publish/run error " + type(e).__name__, spent_usd=round(spent, 4))
            return
        if partial:       # at least two assistants answered: delivered as ready, the first page names the missing ones
            why = partial.get("reason", "engine_unavailable")
            set_status(store, oid, "ready", alert, f"PARTIAL, {why}", spent_usd=round(spent, 4), partial=True,
                       partial_reason=why, partial_note=str(partial.get("note", "")))
            send_buyer_email(store, oid, alert)
            return
        _drop_answers(store, oid)
        set_status(store, oid, "ready", alert, spent_usd=round(spent, 4))
        send_buyer_email(store, oid, alert)
        return


def _partial_note(partial):
    return (f"Partial report: we stopped after {partial['answers']} of {partial['expected']} answers because the "
            f"spending limit for this report was reached. Numbers below use only those {partial['answers']} answers.")


def _hold_note(store, o, spent):
    """The hold note when this order's projection is over the hold line now, else "". Never raises."""
    try:
        if o.get("order_type") == "accuracy":    # R1: its own cap and its own projection; a test order has no cost
            from aivis import config
            from aivis.accuracy import job as ajob
            if _test_order(o):
                return ""
            try:
                cap = config.accuracy_cap_usd()
            except ValueError:
                return ajob.cap_message()
            return ajob.hold_message(o, cap - spent, _kept_answers(store, o["order_id"]))
        from aivis.jobs import hold_message, order_cap_usd
        return hold_message(o, order_cap_usd() - spent, _kept_answers(store, o["order_id"]))
    except Exception:
        return ""


def hold_order(store, oid, alert, note):
    """Held, not failed: the order stays queued with the note; one alert (the same note again changes nothing); the
    note names the numbers and the two env names that release it (names only)."""
    note = note if note.startswith("held") else "held: " + note
    if "AIVIS_ORDER_CAP_USD" not in note and "AIVIS_ACCURACY_CAP_USD" not in note:
        note += " (raise AIVIS_ORDER_CAP_USD or AIVIS_HOLD_RATIO to release)"
    block_order(store, oid, alert, [], note=note)




def may_run(o):
    """No second run: never for a ready or refunded order, nor for one still running with a fresh status time."""
    if o.get("status") in ("ready", "refunded"):
        return False
    if o.get("status") == "running":
        try:
            age = (datetime.datetime.now() - datetime.datetime.fromisoformat(o["status_at"])).total_seconds()
        except (KeyError, ValueError, TypeError):
            return False
        return age >= RESUME_STALE_SECONDS
    return True


def cap_or_zero():
    try:
        from aivis import config
        return float(config.order_cap_usd())
    except (ValueError, TypeError):
        return 0.0


def _age(iso, default=None):
    try:
        return (datetime.datetime.now() - datetime.datetime.fromisoformat(iso)).total_seconds()
    except (TypeError, ValueError):
        return default


def list_orders(store, open_only=False):
    """Every order record (autorun and manual), read one by one. open_only: just the paid orders still to be worked on
    (store.list_open, one indexed query on SQLite); a store without list_open is scanned in full, and the callers filter as before."""
    lo = getattr(store, "list_open", None) if open_only else None
    if lo:
        for path, o in lo("orders/"):
            if path.endswith(".json") and isinstance(o, dict) and o.get("order_id"):
                yield o
        return
    for path in store.list_prefix("orders/"):
        if path.endswith(".json"):
            o, _ = store.get(path)
            if isinstance(o, dict) and o.get("order_id"):
                yield o


def resume_orders(store, alert):
    """Boot and every 10 minutes: re-queue paid orders that are `queued`, or `running` with a stale status.
    Attempts and spend stay in the record, so the limits hold across restarts. Returns the ids acted on."""
    if os.environ.get("AIVIS_AUTORUN") != "1":
        return []
    from aivis.jobs import order_cap_usd
    acted = []
    for o in list_orders(store, open_only=True):
        oid, st = o["order_id"], o.get("status")
        if (o.get("order_type", "base") not in products.autorun_types() or o.get("paid") is not True
                or o.get("delivery") == "manual_delivery" or st not in ("queued", "running")):
            continue
        if st == "running" and not may_run(o):
            continue
        if oid in _PENDING:
            continue
        missing = autorun_missing(o)
        if missing:
            block_order(store, oid, alert, missing)
            acted.append(oid)
            continue
        if str(o.get("status_note", "")).startswith("held"):
            note = _hold_note(store, o, float(o.get("spent_usd") or 0))
            if note:                  # still over the hold line: stay queued, no call, no new alert
                hold_order(store, oid, alert, note)
                continue
        try:
            over = money.ge(float(o.get("spent_usd") or 0), _cap_of(o, order_cap_usd))
        except ValueError:
            over = o.get("order_type") != "accuracy"     # R1 with no valid cap is held (above), never failed for it
        except Exception:
            over = True
        if int(o.get("attempts") or 0) >= MAX_ATTEMPTS or over:
            set_status(store, oid, "failed", alert, "attempt or spend limit reached", status_note="")
        elif GATE(store, o):
            continue                  # waits for the daily cap; it stays queued with its note
        else:
            set_status(store, oid, "queued", alert, "resumed", status_note="")
            enqueue(store, oid, alert)
        acted.append(oid)
    return acted


def sweep_orders(store, notify):
    """Every 10 minutes: one alert per order per 6 hours for a paid autorun order that is failed or not
    ready after 2 hours, and for a manual order past its due date. `notify(**event)` sends it."""
    sent = []
    for o in list_orders(store, open_only=True):
        oid, st = o["order_id"], o.get("status") or ("queued" if o.get("paid") else "")
        if o.get("paid") is not True or st in ("ready", "held", "done", "delivered", "completed", "refunded"):
            continue
        manual = o.get("order_type", "base") not in products.autorun_types()
        if manual:
            due = o.get("due_at", "")
            try:
                late = datetime.date.fromisoformat(due[:10]) < datetime.date.today()
            except ValueError:
                late = False
            kind = "overdue"
            if not late:
                continue
        else:
            kind = "stuck"
            age = _age(o.get("paid_at") or o.get("status_at"), 0) or 0
            if st != "failed" and age <= STUCK_SECONDS:
                continue
            if (st == "queued" and _held(o) and age > HELD_REFUND_SECONDS and not o.get("refund_task_open")
                    and open_refund_task(store, oid, "held")):
                opslog.log("held_refund_task", "warning", order=oid, message=f"order {oid}: still held by the cost gate, refund task opened")
        last = _age(o.get("last_alert_at"))
        if last is not None and last < ALERT_REPEAT_SECONDS:
            continue
        notify(kind=kind, oid=oid, status=st, ptype=o.get("order_type", "base"),
               unique=str(int(o.get("alert_n") or 0) + 1), webhook=True)
        def bump(fresh):
            if fresh is None:
                return SKIP
            fresh["alert_n"] = int(fresh.get("alert_n") or 0) + 1
            fresh["last_alert_at"] = datetime.datetime.now().isoformat(timespec="seconds")
        update_json(store, f"orders/{oid}.json", bump)
        sent.append(oid)
    return sent


def _held(o):
    """Waiting on a setting, not on a run: held by the cost gate, or autorun blocked by a missing setting."""
    return str(o.get("status_note", "")).startswith(("held", "autorun blocked"))


def status_page(store, token):
    """-> (html str) or None for unknown token."""
    oid, o = order_for_token(store, token)
    if not o:
        return None
    st = o.get("status") or ("queued" if o.get("paid") else "awaiting payment")
    manual = [m for m in (store.get(f"orders/{mid}.json")[0] for mid in o.get("manual_orders", [])
                          if re.fullmatch(r"[A-Za-z0-9_-]{3,40}", str(mid))) if m]
    body = ""
    if st == "ready":
        body = f'<h2>Your report is ready</h2><p><a href="/r/{token}">Open your report</a></p>'
        if o.get("partial"):
            body += ("<p><b>This is a partial report.</b> " + _html.escape(o.get("partial_note") or "") +
                     " Questions? Email " + f'<a href="mailto:{_html.escape(SUPPORT_EMAIL)}">{_html.escape(SUPPORT_EMAIL)}</a>.</p>')
        if o.get("order_type") == "accuracy":       # R1: the A.11 notice, with the stored ask time (never the render clock)
            body += _accuracy_notice(store, oid)
    elif st == "refunded":
        body = f"<h2>This order was refunded</h2><p>The report for this order is no longer available. Questions? Email {_mail()}.</p>"
    elif st == "failed":
        refund = ('<p>If we cannot deliver it within 5 business days of your payment and completed details, you get a full refund '
                  '(see our <a href="/refunds.html">refund policy</a>).</p>' if o.get("refund_task_open") else
                  '<p>See our <a href="/refunds.html">refund policy</a>.</p>')
        support = f"<p>Questions? Email {_mail()}.</p>"
        if o.get("held_for_review"):
            body = ("<h2>Your report is being checked by a person</h2><p>Some of the answers we collected came back empty, "
                    "so we are checking your report before sending it. It will appear on this page, normally within "
                    "2 business days of your payment and details.</p>" + refund + support)
        elif o.get("retrying"):
            body = ("<h2>Your report is taking longer than expected</h2><p>We are trying again. This page updates when "
                    "it is ready.</p>" + support)
        else:
            body = ("<h2>We could not build your report automatically</h2><p>A person will look at your order. It will "
                    "appear on this page, normally within 2 business days of your payment and details.</p>" + refund + support)
    elif st == "awaiting payment":
        if not manual:
            body = ("<h2>Waiting for your payment</h2><p>This page updates once the payment is received.</p>"
                    "<p>If you already paid, check that the email on your payment receipt matches the one you gave in "
                    f"your details. If it does not, email {_mail()} with your order number and we will match them by hand.</p>")
    elif os.environ.get("AIVIS_AUTORUN") == "1" and not (_held(o) or o.get("refund_task_open")):
        body = "<h2>Your report is being prepared</h2><p>Refresh this page in a few minutes.</p>"
    elif os.environ.get("AIVIS_AUTORUN") == "1":    # waiting on a setting: no "minutes" promise; the stated days and the refund rule
        body = ("<h2>Your report is being prepared</h2><p>Your report will be ready within 2 business days. "
                "We'll publish it on this page.</p>"
                '<p>If we cannot deliver it within 5 business days of your payment and completed details, you get a full refund '
                f'(see our <a href="/refunds.html">refund policy</a>).</p><p>Questions? Email {_mail()}.</p>')
    else:       # order-hold: a person builds the report, so promise the stated 2 business days, not minutes
        mail = _html.escape(SUPPORT_EMAIL)
        body = ("<h2>Your report is being prepared</h2><p>Your report will be ready within 2 business days. "
                "We'll publish it on this page.</p>"
                f'<p>Questions? Email <a href="mailto:{mail}">{mail}</a>.</p>')
    body += STATUS_EXTRA(store, o) if o.get("subscription_id") else ""
    if manual:      # prepared by a person; there is never a link here until a human publishes the result
        items = "".join(f"<li><b>{_html.escape(m.get('product_name', ''))}</b>: being prepared, due by "
                        f"{_html.escape(m.get('due_at', ''))}</li>" for m in manual)
        body += ("<h2>Your add-on items</h2><p>These items are delivered as ready-to-paste packs and reports "
                 f"within the number of business days shown ({products.MANUAL_DELIVERY_BUSINESS_DAYS}), counted from "
                 f"your payment and your details.</p><ul>{items}</ul>")
    return _page(body)


def _accuracy_notice(store, oid):
    """The A.11 notice of a ready R1 order, character for character, dated from the stored ask time. "" if that is missing."""
    import json
    from aivis.accuracy import texts as atexts
    try:
        asked = json.loads(store.get_text(f"reports/{oid}/accuracy.json") or "{}").get("asked_at") or ""
        return f'<p class="notice">{_html.escape(atexts.notice(asked), quote=False)}</p>' if asked else ""
    except ValueError:
        return ""


def _mail():
    m = _html.escape(SUPPORT_EMAIL)
    return f'<a href="mailto:{m}">{m}</a>'


def _page(body):
    return ('<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="robots" content="noindex,nofollow">'
            '<meta name="viewport" content="width=device-width,initial-scale=1"><title>Your report</title>'
            '<link rel="stylesheet" href="/assets/style.css"></head><body><section><div class="wrap" style="max-width:720px">'
            f'{body}</div></section></body></html>')
