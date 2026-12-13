"""R1 AI Accuracy Audit: the runner (CR-R1-ACCURACY part 2). Pilot (Q1 on each engine), hold, first round, re-asks, the
partial and failed rules of D7, the wall-clock stop, stored answers between attempts.

build_accuracy_report(order_dict, cap_usd, providers=None, answers_json=None, alert=None, clock=None) returns the same
dict shape as jobs.build_report: report.html, answers.json, order-log.json, accuracy.json, spent_usd, optional partial,
optional blank_alert. It raises jobs.JobFailed / jobs.JobHeld (the delivery worker already understands both).

Everything reaches an engine through one _Asker wrapper per engine:
  - a stored answer (an earlier attempt, or the pilot) is replayed, never asked again;
  - a spend-cap ProviderError (BudgetGuard) or the wall-clock limit sets a stop: no later question, re-ask or engine is
    called (score.evaluate treats every ProviderError as an unanswered question, so the wrapper is where the stop lives);
  - an empty answer is an unanswered question (never "Not stated").
The answer pool is never read or written (the questions hold the business name). Gemini is memory-only (mode="memory").
"""
import datetime as _dt
import json
import time
from types import SimpleNamespace

from .. import config, money
from ..jobs import JobFailed, JobHeld
from ..order import OrderError, paid_readiness, run_pilot
from ..providers import REGISTRY, BudgetGuard
from ..providers.base import Answer, Provider, ProviderError
from ..providers.paid import GeminiGroundedProvider
from . import report as report_mod
from . import texts
from .cost import ENGINES as _COST_ENGINES
from .cost import accuracy_cost_per_call, confirm_allowance
from .facts import validate_facts
from .plan import QUESTION_IDS, build_plan, qid_of_prompt
from .score import ENGINES, correction_list, count_results, evaluate, fact_order

STOP_SPEND_CAP, STOP_WALL_CLOCK = "spend_cap", "wall_clock"
REASON_UNAVAILABLE = "engine_unavailable"
MIN_USABLE = 2                      # D7: at least two usable assistants make a delivered (partial) report
ANSWER_FIELDS = ("provider", "model", "mode", "qid", "ask", "text", "citations", "usage", "asked_at")


def now_iso() -> str:
    """The ask time stored with the first fresh answer: ISO 8601, Asia/Jerusalem (UTC when the zone data is missing)."""
    try:
        from zoneinfo import ZoneInfo
        tz = ZoneInfo("Asia/Jerusalem")
    except Exception:
        tz = _dt.timezone.utc
    return _dt.datetime.now(tz).isoformat(timespec="seconds")


# ---- stored answers -------------------------------------------------------------------------------------------------
def load_stored(answers_json) -> dict:
    """{(engine, qid, ask): item} of the non-empty answers kept from an earlier attempt."""
    out = {}
    try:
        items = json.loads(answers_json or "[]")
    except (TypeError, ValueError):
        return out
    for x in items if isinstance(items, list) else []:
        if isinstance(x, dict) and x.get("provider") in ENGINES and x.get("qid") in QUESTION_IDS \
                and str(x.get("text", "")).strip() and x.get("ask") in (1, 2):
            out[(x["provider"], x["qid"], x["ask"])] = x
    return out


def _answer_of(item) -> Answer:
    usage = dict(item.get("usage") or {})
    return Answer(item["provider"], item.get("model", ""), "", item["text"], list(item.get("citations") or []),
                  item.get("mode", "unknown"), 0.0, int(item["ask"]) - 1, usage)


class _State:
    """What one run knows: stored answers, fresh answers, calls, the stop."""

    def __init__(self, stored, clock, max_seconds):
        self.stored, self.clock, self.max_seconds = dict(stored), clock, max_seconds
        self.start = clock()
        self.stop = ""                       # "" | spend_cap | wall_clock
        self.fresh = {}                      # (engine, qid, ask) -> item (non-empty answers asked now)
        self.empty_micros = 0                # money (micro-dollars) paid for answers that came back empty
        self.calls = {}                      # engine -> fresh calls to a paid provider made now
        self.scripted = {}                   # engine -> calls to a scripted (test mode) provider: never an engine call
        self.asked_at = now_iso()

    def check_stop(self):
        if not self.stop and self.clock() - self.start >= self.max_seconds:
            self.stop = STOP_WALL_CLOCK
        return self.stop

    def items(self):
        merged = dict(self.stored)
        merged.update(self.fresh)
        return [merged[k] for k in sorted(merged, key=lambda k: (ENGINES.index(k[0]), QUESTION_IDS.index(k[1]), k[2]))]

    def first_asked_at(self):
        times = sorted(str(i.get("asked_at") or "") for i in self.stored.values() if i.get("asked_at"))
        return times[0] if times else self.asked_at


class _Asker(Provider):
    """The only door to an engine. See the module docstring."""

    def __init__(self, inner, state):
        self.inner, self.state = inner, state
        self.name = inner.name
        self.paid = bool(getattr(inner, "paid", True))
        self.mode = getattr(inner, "mode", "unknown")
        self.model = getattr(inner, "model", "")
        self.est_cost_per_call = getattr(inner, "est_cost_per_call", 0.0) or accuracy_cost_per_call(inner.name)

    def ask(self, prompt, city="", run=0):
        st, qid, n = self.state, qid_of_prompt(prompt), run + 1
        key = (self.name, qid, n)
        item = st.stored.get(key) or st.fresh.get(key)
        if item is not None:                                    # paid for earlier (or by the pilot): never asked again
            return _answer_of(item)
        if st.stop or st.check_stop():                          # no further question once a stop is set
            raise ProviderError(f"{self.name}: run stopped ({st.stop}); not asked", reason="stopped", permanent=True)
        bucket = st.calls if self.paid else st.scripted
        bucket[self.name] = bucket.get(self.name, 0) + 1
        try:
            a = self.inner.ask(prompt, city=city, run=run)
        except ProviderError as e:
            if getattr(e, "reason", "") == "spend_cap":
                st.stop = STOP_SPEND_CAP
            raise
        cost = float((a.usage or {}).get("cost_usd") or 0.0)
        if not (a.text or "").strip():                          # an empty answer is an unanswered question
            st.empty_micros += money.micros(cost)
            raise ProviderError(f"{self.name}: empty answer", reason="empty_answer")
        st.fresh[key] = {"provider": self.name, "model": a.model, "mode": a.mode, "qid": qid, "ask": n, "text": a.text,
                         "citations": list(a.citations or []), "usage": dict(a.usage or {}), "asked_at": st.asked_at}
        return a


# ---- projection and hold --------------------------------------------------------------------------------------------
def _facts_and_plan(order_dict):
    try:
        facts = validate_facts(order_dict)
    except OrderError:
        raise JobFailed("invalid order: facts", retryable=False) from None
    # plan_id: set only by test mode (so a scripted golden set keeps its weekday); a real intake never carries it
    return facts, build_plan(facts, str(order_dict.get("plan_id") or order_dict.get("order_id") or ""))


def _remaining(plan, engines, stored) -> dict:
    """New first-round calls still to make per engine (answers kept from an earlier attempt are not asked again)."""
    return {e: sum(1 for q in plan if (e, q.id, 1) not in stored) for e in engines}


def projected_cost(plan, engines, stored, per_call=None) -> float:
    per_call = per_call or {}
    rem = _remaining(plan, engines, stored)
    base_m = sum(money.micros(per_call.get(e, accuracy_cost_per_call(e))) * rem[e] for e in engines)
    return round(money.usd(base_m + money.micros(confirm_allowance(engines))), 4)


def cap_message() -> str:
    return ("held: AIVIS_ACCURACY_CAP_USD is not set to a number above 0; nothing was called "
            "(set AIVIS_ACCURACY_CAP_USD to release)")


def hold_message(order_dict, cap_usd, answers_json=None) -> str:
    """"" when the order may start, else the hold note: the R1 projection of the calls still to make (answers kept from an
    earlier attempt are not asked again) over hold_ratio x cap. The base hold_message is never consulted for R1."""
    try:
        if cap_usd is None or not float(cap_usd) > 0:
            return cap_message()
        _, plan = _facts_and_plan(order_dict)
        projected = projected_cost(plan, list(_COST_ENGINES), load_stored(answers_json))
        ratio = config.hold_ratio()
    except (JobFailed, OrderError, TypeError, ValueError, KeyError, AttributeError):
        return ""
    if money.gt(projected, cap_usd * ratio):
        return (f"held: projected ${projected:.2f} is over {ratio:.0%} of the ${cap_usd:.2f} cap "
                "(raise AIVIS_ACCURACY_CAP_USD or AIVIS_HOLD_RATIO to release)")
    return ""


# ---- engines --------------------------------------------------------------------------------------------------------
def build_real_providers(cap_usd):
    """The three paid engines on one BudgetGuard. Gemini is built memory-only whatever AIVIS_GEMINI_MODE says."""
    ready = paid_readiness(ENGINES)                 # presence only, never a value
    if not all(r["allow_paid"] for r in ready.values()):
        raise JobFailed("refused: paid mode is locked (AIVIS_ALLOW_PAID)", retryable=False)
    missing = [e for e, r in ready.items() if not r["key_present"]]
    if missing:
        raise JobFailed("refused: missing keys for: " + ", ".join(missing), retryable=False)
    guard = BudgetGuard(cap_usd)
    out = {"openai": REGISTRY["openai"](budget=guard, allow_paid=True),
           "claude": REGISTRY["claude"](budget=guard, allow_paid=True),
           "gemini": GeminiGroundedProvider(budget=guard, allow_paid=True, mode="memory")}
    return out, guard


def _unit_usable(rec) -> bool:
    return rec is not None and rec.parsed is not None and bool(str(rec.text).strip())


def usable_engines(plan, answers) -> list:
    """An engine is usable when at least 3 of its 4 questions returned a non-empty answer (len(plan) - 1 for a 3-question plan)."""
    need = max(1, len(plan) - 1)
    return [e for e in ENGINES if sum(1 for q in plan if _unit_usable(answers.get((e, q.id, 1)))) >= need]


def _items_json(state) -> str:
    return json.dumps(state.items(), indent=1)


# ---- the run --------------------------------------------------------------------------------------------------------
def build_accuracy_report(order_dict, cap_usd=None, providers=None, answers_json=None, alert=None, clock=None):
    """-> {filename: text, 'spent_usd': float, optional 'partial', optional 'blank_alert'}. Raises JobFailed / JobHeld.
    cap_usd None: read config.accuracy_cap_usd() (unset or invalid: held, nothing called). providers: {engine: Provider}
    for tests and test mode; None builds the three paid engines. clock() -> seconds, for the wall-clock stop only.
    order_dict["attempts"] is the number of this attempt (1 when missing)."""
    if order_dict.get("paid") is not True:
        raise JobFailed("order is not paid", retryable=False)
    if order_dict.get("order_type") != "accuracy":
        raise JobFailed("not an accuracy order", retryable=False)
    facts, plan = _facts_and_plan(order_dict)
    oid = str(order_dict.get("order_id") or "")
    # providers that are not paid (scripted answers, test mode) spend nothing: no cap, hold or pilot applies to them
    free_run = providers is not None and all(not getattr(p, "paid", True) for p in providers.values())
    try:
        cap = config.accuracy_cap_usd() if cap_usd is None else float(cap_usd)
        if not cap > 0:
            raise ValueError
    except (TypeError, ValueError):
        if not free_run:
            raise JobHeld(cap_message()) from None
        cap = 1.0
    attempt = max(1, int(order_dict.get("attempts") or 1))
    engines = list(ENGINES)
    stored = load_stored(answers_json)
    held = "" if free_run else hold_message(order_dict, cap, answers_json)
    if held:                                      # nothing was called, nothing was spent
        raise JobHeld(held)
    state = _State(stored, clock or time.monotonic, config.accuracy_max_seconds())
    guard = None
    if providers is None:
        providers, guard = build_real_providers(cap)
    askers = {e: _Asker(providers[e], state) for e in engines if e in providers}
    if set(askers) != set(engines):
        raise JobFailed("refused: an engine is missing", retryable=False)

    def spent_now():
        return guard.spent if guard is not None else money.usd(
            money.total_micros(float((i.get("usage") or {}).get("cost_usd") or 0.0) for i in state.fresh.values())
            + state.empty_micros)

    def fail(reason, retryable=True):
        raise JobFailed(reason, spent=spent_now(), retryable=retryable, answers_json=_items_json(state) if state.items() else None)

    # pilot: Q1 on each paid engine that has no stored Q1; scripted/stored engines (paid False) have nothing to measure
    paid_askers = [a for a in askers.values() if a.paid]
    pilot_log = {}
    if paid_askers and plan:
        q1 = plan[0]
        reused = {(e, q1.text, 0): True for e in engines if (e, q1.id, 1) in stored}
        planned = _remaining(plan, engines, stored)
        verdict, _, pspent, _calls = run_pilot(SimpleNamespace(city=facts.city), paid_askers, q1, cap, planned, reused=reused,
                                               hold_at=config.hold_at(cap), confirm_calls=config.ACCURACY_CONFIRM_MAX)
        pilot_log = {"go": verdict["go"], "held": verdict["held"], "projected_total_usd": verdict["projected_total_usd"],
                     "reason": verdict["reason"], "engines": {e: {k: v for k, v in r.items() if k != "transient"}
                                                              for e, r in verdict["engines"].items()}}
        if not verdict["go"]:
            if verdict["held"]:
                raise JobHeld(f"held: projected ${verdict['projected_total_usd']:.2f} after pilot is over "
                              f"{config.hold_ratio():.0%} of the ${cap:.2f} cap (raise AIVIS_ACCURACY_CAP_USD or "
                              "AIVIS_HOLD_RATIO to release)").with_spent(spent_now(), _items_json(state) if state.items() else None)
            raise JobFailed("pilot failed: " + str(verdict["reason"])[:140], spent=spent_now(),
                            retryable=bool(verdict["retryable"]) and money.lt(spent_now(), cap),
                            answers_json=_items_json(state) if state.items() else None)
    ev = evaluate(facts, oid, askers, state.first_asked_at(), plan=plan)
    usable = usable_engines(plan, ev.answers)
    stopped = state.stop
    spent = spent_now()
    missing = [e for e in ENGINES if e not in usable]
    partial = None
    if len(usable) < MIN_USABLE:
        fail(f"fewer than two assistants answered ({len(usable)} usable)" + (f"; stopped: {stopped}" if stopped else ""),
             retryable=stopped != STOP_SPEND_CAP and attempt < 2)
    if missing and (attempt >= 2 or stopped):               # D7: after the second attempt, or at once after a stop
        partial = {"reason": stopped or REASON_UNAVAILABLE, "missing": missing, "usable": usable,
                   "answers": sum(1 for q in plan for e in usable if _unit_usable(ev.answers.get((e, q.id, 1)))),
                   "expected": len(plan) * len(ENGINES)}
        partial["note"] = report_mod.partial_note(partial)
        ev.counts, ev.corrections = recount(ev, usable)
    elif missing:                                           # attempt 1: ask only what is missing again
        fail("an assistant did not answer enough questions; retrying", retryable=True)
    return _result(order_dict, facts, plan, ev, state, spent, partial, usable, stopped, pilot_log, attempt)


def recount(ev, usable):
    """A partial report counts the ChatGPT and Claude answers that exist: a missing assistant's cells leave the headline
    counts and the correction list (they stay in the table, with their notes)."""
    kept = {k: v for k, v in ev.results.items() if k[0] in usable}
    counts = count_results(kept)
    return counts, (correction_list(ev.facts, kept) if counts["D"] > 0 else [])


def _result(order_dict, facts, plan, ev, state, spent, partial, usable, stopped, pilot_log, attempt):
    oid = str(order_dict.get("order_id") or "")
    accuracy = structured(ev, oid, partial)
    html = report_mod.render(ev, partial=partial)
    new_calls = sum(state.calls.values())
    log = {"order_id": oid, "order_type": "accuracy", "attempt": attempt, "questions": len(plan), "new_calls": new_calls,
           "calls_by_engine": dict(state.calls), "scripted_calls": sum(state.scripted.values()), "reused_answers": len(state.stored), "reasks": [list(r) for r in ev.reasks],
           "spent_usd": spent, "usable": usable, "stopped": stopped, "pilot": pilot_log, "counts": ev.counts,
           "asked_at": ev.asked_at, "gemini_mode": "memory", "finished": now_iso()}
    out = {"report.html": html, "answers.json": _items_json(state), "order-log.json": json.dumps(log, indent=1),
           "accuracy.json": json.dumps(accuracy, indent=1), "spent_usd": spent}
    if partial:
        out["partial"] = partial
    return out


def structured(ev, order_id, partial=None) -> dict:
    """accuracy.json: the whole result without a single engine call (the later PDF reads it). No email address."""
    f = ev.facts.to_record()
    f.pop("email", None)
    cells = []
    for e in ENGINES:
        for fact in fact_order(ev.facts):
            r = ev.results.get((e, fact))
            if r is None:
                continue
            cells.append({"engine": e, "fact": fact, "status": r.cell.status, "said": r.cell.said, "note": r.cell.note,
                          "quote": r.cell.quote, "confirmation": r.confirmation, "citations": list(r.citations),
                          "counted": e != "gemini" and (not partial or e in partial["usable"])})
    answers = [{"engine": a.engine, "qid": a.qid, "ask": a.ask, "text": a.text, "citations": list(a.citations)}
               for a in ev.answers.values() if a.parsed is not None]
    return {"order_id": order_id, "asked_at": ev.asked_at, "facts": f, "counts": ev.counts, "headline": ev.headline,
            "notice": ev.notice, "cells": cells, "answers": answers, "corrections": ev.corrections,
            "reasks": [list(r) for r in ev.reasks], "partial": partial or None,
            "gemini": {"header": texts.GEMINI_HEADER, "note": texts.GEMINI_NOTE}}
