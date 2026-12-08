"""One paid report job: the same pipeline as `python -m aivis order --mode paid`,
built in a temp folder and handed back only if the whole run succeeded.

A run that fails raises JobFailed and the temp folder is deleted. A projection over the hold line raises JobHeld
(nothing was called). A run that hits its spend cap with at least one valid answer returns a PARTIAL report
(out["partial"] is set); with none it fails.
No secrets or response bodies are ever put in an error message.
"""
import datetime as _dt
import json
import os
import tempfile

from . import config
from .niches import get_niche
from .order import TIERS, tier, AnswerShortfall, CapExceeded, Order, OrderError, OrderHeld, PilotFailed, run_order
from . import stored
from .report_pro import render
from .roster import from_nppes
from .score import blank_count

MAX_BLANK_SHARE = 0.10     # more empty answers than this share of the planned answers: held for review, not delivered
BLANK_ALERT_SHARE = 0.10   # one operator alert when an engine's empty answers pass this share of its planned answers
MIN_ANSWER_SHARE = 0.8     # every selected engine must deliver at least this share of its planned answers
FILES = ("report.html", "answers.json", "order-log.json")


class JobFailed(RuntimeError):
    """answers_json: text of the paid answers kept by the failed run (None when there are none). The caller keeps it
    privately and passes it back on a retry, so the retry asks only what is missing."""
    def __init__(self, reason, spent=0.0, retryable=True, answers_json=None):
        super().__init__(reason)
        self.spent, self.retryable, self.answers_json = spent, retryable, answers_json


class JobBlank(JobFailed):
    """Too many of the paid answers came back empty (or all of them): the report is not delivered, the order is held for
    an operator, the customer is told it is not ready. Never retried by itself; the paid answers are kept."""
    held_for_review = True


class JobHeld(JobFailed):
    """The projected cost is over the hold line: nothing was called, nothing was spent. Not a failure: the order stays
    queued and is released when the cap (AIVIS_ORDER_CAP_USD) or AIVIS_HOLD_RATIO changes."""
    held = True

    def __init__(self, reason):
        super().__init__(reason, spent=0.0, retryable=False)

    def with_spent(self, spent, answers_json):
        self.spent, self.answers_json = spent, answers_json
        return self


def order_cap_usd():
    """Per-order cap, read now: config.order_cap_usd() (AIVIS_ORDER_CAP_USD, else the config default). Invalid or <= 0
    fails the job."""
    try:
        cap = float(config.order_cap_usd())
    except (ValueError, TypeError):
        cap = 0.0
    if cap <= 0:
        raise JobFailed("AIVIS_ORDER_CAP_USD is not a positive number", retryable=False)
    return cap


def check_quality(res, order, plan_calls):
    """Every selected engine must have answered enough; else raise (no report)."""
    if res.score.total_answers == 0:
        raise JobFailed("no AI answers at all")
    got = {}
    for ans, _, _ in res.records:
        got[ans.provider] = got.get(ans.provider, 0) + 1
    low = [e for e in order.engines if got.get(e, 0) < MIN_ANSWER_SHARE * plan_calls]
    if low:
        raise JobFailed("engines under-answered: " + ", ".join(low))


def _logged_spent(tmp, oid):
    try:
        with open(os.path.join(tmp, oid, "order-log.json"), encoding="utf-8") as fh:
            return float(json.load(fh).get("spent_usd") or 0.0)
    except (OSError, ValueError, TypeError):
        return 0.0


def _stored_answers(tmp, oid):
    try:
        with open(os.path.join(tmp, oid, "answers.json"), encoding="utf-8") as fh:
            return fh.read()
    except OSError:
        return None


def hold_message(order_dict, cap_usd, answers_json=None):
    """"" when the order may start, else the hold note: projected cost of the calls still to make (answers kept from an
    earlier run are not asked again) over hold_ratio x cap. Same arithmetic as order.run_order's gate."""
    try:
        order = Order.from_dict(order_dict)
        if order.test_plan:         # test mode: every answer is stored, nothing is projected
            return ""
        n, r = TIERS[order.plan]
        reused = {}
        for x in json.loads(answers_json or "[]"):
            if x.get("provider") in order.engines and str(x.get("text", "")).strip():
                reused[x["provider"]] = reused.get(x["provider"], 0) + 1
        projected = config.project_cost(order.engines, n, r, reused)
        ratio = config.hold_ratio()
    except (OrderError, TypeError, ValueError, KeyError, AttributeError):
        return ""
    if projected > cap_usd * ratio + 1e-9:
        return (f"held: projected ${projected:.2f} is over {ratio:.0%} of the ${cap_usd:.2f} cap "
                "(raise AIVIS_ORDER_CAP_USD or AIVIS_HOLD_RATIO to release)")
    return ""


def check_blanks(res, planned, order_id="", alert=None):
    """Raise JobBlank when every answer is empty, or more than MAX_BLANK_SHARE of the planned answers are. A smaller
    number of empty answers is excluded from the report and disclosed there."""
    blank = blank_count(res.records)
    if not blank:
        return
    if blank >= len(res.records) or blank > MAX_BLANK_SHARE * planned + 1e-9:
        msg = (f"held for review: {blank} of {planned} planned answers came back empty"
               + (" (all of them)" if blank >= len(res.records) else ""))
        if alert:
            alert(f"Order {order_id}: {msg}")
        raise JobBlank(msg, retryable=False)


def blank_alert_text(order_id, blank_by_engine):
    """"" or one line: order id, engine names and numbers only."""
    bad = [f"{e} {v['blank']} of {v['planned']} ({round(100 * v['share'])}%)"
           for e, v in sorted((blank_by_engine or {}).items()) if v.get("share", 0) > BLANK_ALERT_SHARE + 1e-9]
    return f"Order {order_id}: empty answers over {round(100 * BLANK_ALERT_SHARE)}%: " + ", ".join(bad) if bad else ""


def notify_blanks(order_id, blank_by_engine, alert):
    """One operator alert when an engine's empty answers pass BLANK_ALERT_SHARE (numbers only). A safety net: it does not
    change whether the order is held or delivered. True when the alert was sent."""
    msg = blank_alert_text(order_id, blank_by_engine)
    if not (msg and alert):
        return False
    try:
        alert(msg)
    except Exception:
        return False
    return True


def build_report(order_dict, cap_usd, roster_fn=None, providers=None, answers_json=None, alert=None, site_probe=None,
                 quality_alert=None):
    """-> {filename: text, 'spent_usd': float}. Raises JobFailed. `providers` is for tests. `alert` (optional) is told
    when the report is held for review because of empty answers. `quality_alert` (optional) is told once when an engine's empty answers
    pass BLANK_ALERT_SHARE of its planned answers; nothing else changes. A roster_fn failure is not a failure of the order: the
    report is built without register data and says so (order log: register_unavailable). site_probe(url) -> bool is
    for a later change that reads websites; with none the report says the website was not read."""
    if order_dict.get("paid") is not True:
        raise JobFailed("order is not paid", retryable=False)
    if order_dict.get("test") is not True and order_dict.get("test_plan"):
        order_dict = {k: v for k, v in order_dict.items() if k != "test_plan"}      # a test plan is honoured on a test order only
    try:
        order = Order.from_dict(order_dict)
    except (OrderError, TypeError) as e:
        raise JobFailed("invalid order: " + type(e).__name__, retryable=False) from None
    niche = get_niche(order.niche)
    names, register_down = [], False
    if niche.npi_taxonomy:
        city, state = [x.strip() for x in order.city.split(",")]
        try:
            names = (roster_fn or (lambda t, c, s: from_nppes(t, c, s, limit=1000, individuals=True)))(
                niche.npi_taxonomy, city, state)
        except Exception:           # a free public registry being down must not fail a paid order
            names, register_down = [], True
    n, r = tier(order) if order.test_plan else TIERS[order.plan]
    rk = order_dict.get("_render")      # agency bundle run: brand options of the report (render keywords)
    seen = []

    def paint(x, partial_note=""):
        seen.append(x)
        kw = {"partial_note": partial_note} if partial_note else {}
        if not rk:
            kw["report_id"] = order.order_id
        return render(x, sample=False, **rk, **kw) if rk else render(x, sample=False, **kw)
    with tempfile.TemporaryDirectory(prefix="aivis-job-") as tmp:
        if answers_json:        # a retry: answers paid for earlier are reused, only the missing ones are asked
            os.makedirs(os.path.join(tmp, order.order_id))
            with open(os.path.join(tmp, order.order_id, "answers.json"), "w", encoding="utf-8") as fh:
                fh.write(answers_json)
        try:
            extra = {k: v for k, v in (("register_unavailable", register_down), ("site_probe", site_probe)) if v}
            res, log = run_order(order, mode="paid", cap_usd=cap_usd, roster=names, out_dir=tmp,
                                 providers=providers, render=paint, purpose="customer_order", **extra)
        except AnswerShortfall as e:     # vendors answered too little: retryable, and it cost money
            raise JobFailed("engines under-answered: " + str(e)[:100], spent=e.spent,
                            retryable=e.spent < cap_usd - 1e-9, answers_json=_stored_answers(tmp, order.order_id)) from None
        except CapExceeded as e:         # the cap ended the run: it cost money, never retried
            raise JobFailed("spend cap exceeded: " + str(e)[:100], spent=e.spent, retryable=False,
                            answers_json=_stored_answers(tmp, order.order_id)) from None
        except PilotFailed as e:         # the pilot said no-go: one call per engine was paid, never retried
            raise JobFailed("pilot failed: " + str(e)[:140], spent=e.spent,
                            retryable=bool(e.details.get("retryable")) and e.spent < cap_usd - 1e-9,
                            answers_json=_stored_answers(tmp, order.order_id)) from None
        except OrderHeld as e:           # projected over the hold line: nothing was called, the order waits
            if e.after_pilot:            # the pilot's calls were paid; their answers stay for the release
                raise JobHeld(str(e)[:160]).with_spent(e.spent, _stored_answers(tmp, order.order_id)) from None
            raise JobHeld(str(e)[:160]) from None
        except OrderError as e:          # locked / missing keys / invalid cap: nothing was called
            raise JobFailed("refused: " + str(e), retryable=False) from None
        except JobFailed:
            raise
        except Exception as e:           # unexpected: run_order saved the answers paid for so far; keep them
            raise JobFailed("run failed: " + type(e).__name__, spent=_logged_spent(tmp, order.order_id),
                            answers_json=_stored_answers(tmp, order.order_id)) from None
        spent = log.get("spent_usd", 0.0)
        partial = log.get("partial")
        notify_blanks(order.order_id, log.get("blank_by_engine"), quality_alert)
        if not partial:
            try:
                check_blanks(res, n * r * len(order.engines), order.order_id, alert)
                check_quality(res, order, n * r)
            except JobFailed as e:
                e.spent = spent
                if spent >= cap_usd - 1e-9:
                    e.retryable = False
                e.answers_json = _stored_answers(tmp, order.order_id)
                raise
        out = {"spent_usd": spent}
        if partial:
            out["partial"] = partial
        if seen:        # kept: a re-brand re-renders from it, and the PDF is built from it (no engine call)
            out["result.json"] = stored.dumps(stored.to_dict(
                seen[-1], (rk or {}).get("date") or _dt.date.today().isoformat()))
        folder = os.path.join(tmp, order.order_id)
        for name in FILES:
            with open(os.path.join(folder, name), encoding="utf-8") as fh:
                out[name] = fh.read()
        return out
