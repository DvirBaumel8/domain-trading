"""Customer orders: intake -> cost estimate -> capped run -> report files.

Modes
- 'free'  : the free self-check: Gemini with Google Search grounding, then OpenAI web_search as the fallback,
            one call per check, each with its own hard monthly spend cap (providers/free_search.py, free_caps.py, free_config.py).
            It reads GEMINI_API_KEY / OPENAI_API_KEY but never unlocks paid mode. Pollinations (model memory,
            no key) is an explicit option of the CLI only and is never run or used as a fallback here.
- 'paid'  : OpenAI / Gemini / Claude with live web search.
            NEVER runs unless ALL hold: env AIVIS_ALLOW_PAID=1, the engine's
            API key is in env, and the projected cost <= hold_ratio x the order's cap (else OrderHeld, no call).
            Every call is charged against a BudgetGuard set to the cap, so a
            run can never spend more than the cap. Two cap modes: a paid customer order (purpose="customer_order")
            takes config.order_cap_usd() (AIVIS_ORDER_CAP_USD, else the config default); every other run has a $0 cap and makes no fresh paid call
            unless approved_fresh_paid=True with an explicit cap_usd.
- 'mock'  : simulated answers for tests and demos.

No secret is ever printed: errors carry only the exception type.
"""
import datetime as _dt
import ipaddress
import json
import os
import re
import socket
import zlib
from dataclasses import dataclass, field, asdict

import opslog
from .audit import run_audit, saved_answer
from .prompts import Prompt, generate_prompts
from .providers.base import Provider, ProviderError
from . import signals as _signals
from . import sources as _sources
from . import report_parts
from .niches import NICHES, get_niche
from .parse import match_name
from .score import is_blank
from . import config, money
from . import pool as _pool
from . import free_config as fc
from .uscities import is_us_place
from .providers import REGISTRY, BudgetGuard, Business, MockProvider
from .providers.free_search import FreeSearchProvider

PAID_ENGINES = config.PAID_ENGINES
LEAN_POOL_MAX_DAYS = 14         # a monthly re-check never reuses an answer older than this, so the trend is a measurement
PILOT_MAX_RATIO = 1.2           # a pilot call over this x the engine's estimate aborts the order
PILOT_FILE = "pilot-answers.json"
ENV_KEYS = config.ENV_KEYS

FREE_FAIL_FAST_AFTER = 3        # permanent HTTP errors in one free job before the remaining questions are skipped
FREE_MIN_ANSWERS = 1            # the free check is one structured call; one good answer is a complete check
MIN_ANSWER_SHARE = 0.8          # every engine must reach this share of its expected answers
TIERS = {                        # prompts x repeats per engine
    "check": (30, 2),            # $149 report: 60 answers per engine
    "lean": (20, 1),             # cheapest useful run
    "free": (fc.QUESTIONS_PER_CHECK, 1),   # free self-check: one call
}


US_STATES = frozenset("AL AK AZ AR CA CO CT DE FL GA HI ID IL IN IA KS KY LA ME MD MA MI MN MS MO MT NE NV NH NJ NM NY "
                      "NC ND OH OK OR PA RI SC SD TN TX UT VT VA WA WV WI WY DC".split())   # 50 states + DC
US_ONLY_MSG = ("This check covers US businesses only. Enter your city as 'City, XX' with a US state code "
               "(or DC) for a real US city, for example 'Austin, TX'.")


class OrderError(RuntimeError):
    pass


class FreeUnavailable(OrderError):
    """No free-check provider can take this check (caps hit or keys missing). `reason` is a reason code only."""
    def __init__(self, reason):
        super().__init__(f"free check unavailable: {reason}")
        self.reason = reason


def build_free_provider():
    """The free check's provider chain (tests replace this)."""
    return FreeSearchProvider()


def city_is_us(city: str) -> bool:
    """True only for 'City, XX' where XX is a US state code or DC (upper case) and the city is a real
    US place in that state (offline Census Gazetteer list, case-insensitive; St./Saint, Ft./Fort handled)."""
    m = re.fullmatch(r"([^,]+),\s*([A-Z]{2})", (city or "").strip())
    return bool(m) and m.group(2) in US_STATES and is_us_place(m.group(1), m.group(2))


_LOCAL_SUFFIXES = ("localhost", "local", "localdomain", "internal", "intranet", "lan", "home", "corp", "private",
                   "arpa")


def _public_host(host: str) -> bool:
    """A public host name: not an IP address (any spelling), not a localhost-style or internal name."""
    h = host.lower()
    try:
        ipaddress.ip_address(h)
        return False
    except ValueError:
        pass
    labels = h.split(".")
    tld = labels[-1]
    if not (re.fullmatch(r"[a-z]{2,63}", tld) or re.fullmatch(r"xn--[a-z0-9-]{1,59}", tld)):
        return False            # numeric or hex last label: 127.1, 0x7f.1, 10.0.0.1 and so on
    if tld in _LOCAL_SUFFIXES:
        return False
    return all(0 < len(x) <= 63 and not x.startswith("-") and not x.endswith("-") for x in labels)


def _idna_host(w: str) -> str:
    """Internationalised host to its ASCII (punycode) form; the rest of the URL is untouched. ValueError if it cannot convert.
    Every SSRF rule still runs on the converted host (the regex and _public_host here, safe_fetch at fetch time)."""
    scheme, _, rest = w.partition("://")
    auth_end = re.search(r"[/?#]", rest)
    authority, tail = (rest[:auth_end.start()], rest[auth_end.start():]) if auth_end else (rest, "")
    if authority.isascii():
        return w
    host, sep, port = authority.partition(":")
    if "@" in authority or "[" in authority:
        return w
    try:
        host = host.rstrip(".").encode("idna").decode("ascii").lower()
    except UnicodeError:
        raise ValueError(_BAD_WEBSITE) from None
    return f"{scheme}://{host}{sep}{port}{tail}"


_BAD_WEBSITE = "That website doesn't look right. Enter it like https://www.example.com (or leave it empty)."


def _is_literal_ip_website(raw) -> bool:
    """True when the website's host is an IP address in any spelling (the fetch layer blocks these)."""
    w = str(raw or "").strip()
    w = w.split("://", 1)[1] if "://" in w else w
    host = re.split(r"[/?#]", w, maxsplit=1)[0].rpartition("@")[2]
    host = host.strip("[]") if host.startswith("[") else host.rpartition(":")[0] if host.count(":") == 1 else host
    host = host.rstrip(".")
    if not host:
        return False
    try:
        ipaddress.ip_address(host)
        return True
    except ValueError:
        pass
    try:
        socket.inet_aton(host)
        return True
    except OSError:
        return False


def normalize_website(raw) -> str:
    """'' stays ''. Adds https:// when the scheme is missing. Raises ValueError for obviously invalid values."""
    w = str(raw or "").strip()
    if not w:
        return ""
    sm = re.match(r"([A-Za-z][A-Za-z0-9+.-]*)://", w)
    if sm:
        w = sm.group(1).lower() + w[sm.end() - 3:]       # HTTPS:// and Https:// (phone auto-capitalise)
    else:
        w = "https://" + w
    w = _idna_host(w)
    m = re.fullmatch(r"https?://([A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+)(?::\d{1,5})?(?:[/?#]\S*)?", w)
    if not m or len(w) > 200 or not _public_host(m.group(1)):
        raise ValueError("That website doesn't look right. Enter it like https://www.example.com (or leave it empty).")
    return w


def intake_website(raw) -> str:
    """normalize_website for the two buyer-facing intake paths: also rejects a port other than 80/443 and userinfo.
    Order.validate keeps the plain normalize_website, so a stored order is never newly failed; safe_fetch enforces."""
    w = normalize_website(raw)
    if w:
        netloc = w.split("://", 1)[1].split("/", 1)[0].split("?", 1)[0].split("#", 1)[0]
        port = netloc.partition(":")[2]
        if "@" in netloc or (port and port not in ("80", "443")):
            raise ValueError("That website doesn't look right. Enter it like https://www.example.com (or leave it empty).")
    return w


@dataclass
class Order:
    order_id: str
    business_name: str
    city: str                    # "Austin, TX"
    niche: str                   # key in NICHES
    email: str = ""              # buyer email; stored locally only, never in reports
    website: str = ""
    plan: str = "check"          # check | lean | free
    engines: list = None         # unset: config.paid_engines(plan)
    paid_ref: str = ""           # payment reference (Polar order id), filled by the operator
    competitors: list = field(default_factory=list)
    paid: bool = False           # set by the Polar webhook (site/server.py); paid mode refuses unless true
    paid_at: str = ""
    target_reviews: int = None         # Google review counts, when the buyer gave them
    competitor_reviews: list = None
    test_plan: dict = None       # TEST MODE ONLY: {"questions": [{"text","intent"}]}; set by site/testmode.py, never from input

    def __post_init__(self):
        if self.engines is None:
            self.engines = list(config.paid_engines(self.plan))

    @staticmethod
    def from_dict(d):
        o = Order(**{k: d[k] for k in d if k in Order.__dataclass_fields__})
        o.validate()
        return o

    def validate(self):
        if not re.fullmatch(r"[A-Za-z0-9_-]{3,40}", self.order_id or ""):
            raise OrderError("order_id must be 3-40 letters, digits, - or _")
        if not self.business_name.strip():
            raise OrderError("business_name is required")
        if not NAME_MIN <= len(self.business_name.strip()) <= NAME_MAX:
            raise OrderError(NAME_LENGTH_MSG)
        if not self.test_plan and not city_is_us(self.city):     # a test order carries a golden case's anonymized city
            raise OrderError("city must be a real US place written like 'Austin, TX' (US only; "
                             f"'{self.city}' is not a US city in that state)")
        try:
            self.website = normalize_website(self.website)
        except ValueError as e:
            if not _is_literal_ip_website(self.website):
                raise OrderError(str(e))
            self.website = ""        # a blocked literal IP: same as the fetch layer, no website line, the order goes on
        if self.niche not in NICHES:
            raise OrderError(f"unknown niche {self.niche!r}; choose one of {sorted(NICHES)}")
        if self.plan not in TIERS:
            raise OrderError(f"plan must be one of {sorted(TIERS)}")
        bad = [e for e in self.engines if e not in config.KNOWN_ENGINES]
        if bad:
            raise OrderError(f"unknown engines {bad}")


def tier(order: Order):
    """(questions, repeats) of the order. A test order takes its questions from its test plan, 1 repeat each.
    The check tier follows AIVIS_PROMPTS (questions) and AIVIS_ROUNDS (single and adaptive: 1 round); with neither set
    it is TIERS["check"] exactly. lean is never changed."""
    if order.test_plan:
        return len(order.test_plan["questions"]), 1
    n, r = TIERS[order.plan]
    if order.plan == "check":
        n = config.prompts_override() or n
        if config.rounds_mode() != "full":
            r = 1
    return n, r


def is_adaptive(order: Order) -> bool:
    """True when this order has a confirmation round after round 1 (AIVIS_ROUNDS=adaptive, check tier, real questions)."""
    return order.plan == "check" and not order.test_plan and config.rounds_mode() == "adaptive"


def confirm_extra(order: Order, engines, per_call=None) -> float:
    """What the confirmation round adds to the projection (its full allowance at the dearest engine), else 0."""
    return config.confirm_allowance(engines, per_call) if is_adaptive(order) else 0.0


def select_confirmations(round1_records, is_customer, cap):
    """The confirmation round's questions, a pure function. round1_records: (Answer, mentions, intent) of round 1 in
    question order; is_customer(mentions) -> True when the answer named the customer's business. -> [(engine, prompt
    text, intent)]: per engine the questions whose answer named the customer (never a blank), taken round-robin across
    the engines (in the order they first appear), at most `cap` in total."""
    per, order = {}, []
    for ans, mentions, intent in round1_records:
        if is_blank(ans) or not is_customer(mentions):
            continue
        if ans.provider not in per:
            per[ans.provider] = []
            order.append(ans.provider)
        per[ans.provider].append((ans.provider, ans.prompt, intent))
    out, i = [], 0
    while len(out) < cap and any(per[e][i:] for e in order):
        for e in order:
            if i < len(per[e]) and len(out) < cap:
                out.append(per[e][i])
        i += 1
    return out


def plan_prompts(order: Order, n, seed=0):
    """The questions of a paid run: the test plan's own, else the generated ones."""
    if order.test_plan:
        return [Prompt(q["text"], q["intent"]) for q in order.test_plan["questions"]]
    return generate_prompts(get_niche(order.niche), order.city, n, seed)


def estimate_cost(order: Order, engines=None) -> float:
    """The projection of the whole order from the measured per-call prices (config.project_cost)."""
    n, r = tier(order)
    engines = engines or order.engines
    return round(money.usd(money.micros(config.project_cost(engines, n, r)) + money.micros(confirm_extra(order, engines))), 4)


NAME_MIN, NAME_MAX = 2, 120
NAME_LENGTH_MSG = f"business_name must be {NAME_MIN} to {NAME_MAX} characters"


class OrderHeld(OrderError):
    """The projected cost is over hold_ratio x the cap: nothing was called, nothing was spent. The order waits for a
    bigger cap (AIVIS_ORDER_CAP_USD) or a bigger AIVIS_HOLD_RATIO. after_pilot: the projection used the pilot's prices."""
    def __init__(self, projected, cap, ratio, engines, after_pilot=False, spent=0.0):
        self.projected, self.cap, self.ratio, self.engines = projected, cap, ratio, list(engines)
        self.after_pilot, self.spent = after_pilot, spent
        msg = f"held: projected ${projected:.2f} is over {ratio:.0%} of the ${cap:.2f} cap"
        if after_pilot:
            msg += f" (after pilot; the pilot cost ${spent:.4f}, nothing else was asked)"
        else:
            msg += "; nothing was called"
        super().__init__(msg)


class FreshPaidNotApproved(OrderError):
    """A run outside a paid customer order asked for fresh paid calls without approval. Nothing was called."""
    reason = "fresh_paid_not_approved"


def paid_readiness(engines) -> dict:
    """Which engines could run right now. Reports only presence, never values."""
    allow = os.environ.get("AIVIS_ALLOW_PAID") == "1"
    return {e: {"allow_paid": allow, "key_present": bool(os.environ.get(ENV_KEYS[e]))} for e in engines}


def build_providers(order: Order, mode: str, cap_usd: float, roster=None, seed=0, precheck=True):
    if mode == "free":
        return [build_free_provider()], None
    if mode == "mock":
        names = [getattr(r, "name", r) for r in roster] if roster else [order.business_name]
        strength = {n: 1.0 + (zlib.crc32(n.encode()) % 7) for n in names}
        strength[order.business_name] = 0.5
        return [MockProvider([Business(n, strength.get(n, 1.0)) for n in names], seed=seed,
                             referees=get_niche(order.niche).referees)], None
    if mode != "paid":
        raise OrderError("mode must be free, paid or mock")
    if os.environ.get("AIVIS_ALLOW_PAID") != "1":
        raise OrderError("paid mode is locked: set AIVIS_ALLOW_PAID=1 only after Dvir approves and the order is paid")
    missing = [e for e in order.engines if not os.environ.get(ENV_KEYS[e])]
    if missing:
        raise OrderError("missing API keys for: " + ", ".join(missing) + " (names only; values never shown)")
    est = estimate_cost(order)
    if precheck and money.gt(est, cap_usd):       # backstop: run_order holds earlier, at hold_ratio x cap
        raise OrderHeld(est, cap_usd, 1.0, order.engines)
    guard = BudgetGuard(cap_usd)
    return [REGISTRY[e](budget=guard, allow_paid=True) for e in order.engines], guard


def usage_report(records, include_reused=False) -> dict:
    """Real vendor usage per call plus totals (per engine and overall). Counts and USD only.
    Answers reused from an earlier run cost nothing now and are left out unless include_reused."""
    calls, per, micros_by = [], {}, {}       # money is summed in micro-dollars (aivis/money.py), shown in USD
    for a, _, _ in records:
        u = a.usage
        if not u or (u.get("reused") and not include_reused):
            continue
        t = per.setdefault(a.provider, {"model": a.model, "calls": 0, "input_tokens": 0, "output_tokens": 0,
                                        "searches": 0, "cost_usd": 0.0})
        micros_by[a.provider] = micros_by.get(a.provider, 0)
        prior = u.get("prior") or []        # an answer asked again: the earlier call(s) first, then this one with its own share
        rows = [{k: v for k, v in p.items() if k != "prior"} for p in prior if isinstance(p, dict)]
        last = {k: v for k, v in u.items() if k != "prior"}
        if rows:
            for k in ("input_tokens", "output_tokens", "searches"):
                last[k] = last.get(k, 0) - sum(r.get(k, 0) for r in rows)
            last["cost_usd"] = money.usd(money.micros(last.get("cost_usd", 0.0)) - money.total_micros(r.get("cost_usd", 0.0) for r in rows))
        for row in rows + [last]:
            calls.append({"engine": a.provider, "model": a.model, "repeat": a.run, **row})
            t["calls"] += 1
            for k in ("input_tokens", "output_tokens", "searches"):
                t[k] += row.get(k, 0)
            micros_by[a.provider] += money.micros(row.get("cost_usd", 0.0))
            t["cost_usd"] = money.usd(micros_by[a.provider])
    total = {k: sum(t[k] for t in per.values()) for k in ("calls", "input_tokens", "output_tokens", "searches")}
    total["cost_usd"] = money.usd(sum(micros_by.values()))
    return {"calls": calls, "by_engine": per, "total": total}


def blank_by_engine(records, engines, planned):
    """{engine: {"blank": n, "planned": n, "share": 0.23}}: answers with no text, against the planned answers. Numbers only."""
    out = {}
    for e in engines:
        b = sum(1 for a, _, _ in records if a.provider == e and not (a.text or "").strip())
        out[e] = {"blank": b, "planned": planned, "share": round(b / planned, 4) if planned else 0.0}
    return out


class AnswerShortfall(OrderError):
    """The run happened but too few answers came back (vendor outage); spent = what the run cost."""
    spent = 0.0
    reasons: dict = {}
    expected = 0


class CapExceeded(OrderError):
    """The order cap ended the run (the guard refused the next call, or real usage passed it); no report;
    spent = measured spend so far; the paid answers are kept in answers.json."""
    spent = 0.0


class PilotFailed(OrderError):
    """The pilot (one real question per engine) said no-go; nothing else was asked.
    spent = pilot cost; details = {"engines": {engine: ok/measured/estimate/ratio/reason}, ...}."""
    spent = 0.0
    details: dict = {}


def run_pilot(order, providers, prompt, cap_usd, planned, reused=None, known=None, max_ratio=PILOT_MAX_RATIO,
              hold_at=None, sink=None, confirm_calls=0):
    """Ask ONE real question (`prompt`, repeat 0) on each engine that has no stored answer for it.
    -> (verdict dict, {(engine, prompt_text, 0): Answer}, spent_usd, calls). Never raises for a bad pilot: the
    caller reads verdict["go"]. planned = {engine: new calls the full run would make}. `sink` (a dict) receives each
    answer as it arrives, so an unexpected exception cannot lose a paid one. hold_at: the projection after the pilot
    (its measured prices) over this is verdict["held"] (checked only when every engine measured its call)."""
    reused, known = reused or {}, known or {}
    hold_at = cap_usd if hold_at is None else hold_at
    rows, answers, spent_m, calls = {}, ({} if sink is None else sink), 0, 0
    for p in providers:
        est = getattr(p, "est_cost_per_call", 0.0) or config.cost_per_call(p.name)
        if (p.name, prompt.text, 0) in reused:
            continue
        row = rows[p.name] = {"ok": False, "measured": None, "estimate": est, "ratio": None, "reason": ""}
        calls += 1
        try:
            ans = p.ask(prompt.text, city=order.city, run=0)
        except ProviderError as e:
            row["reason"], row["transient"] = "call failed: " + str(getattr(e, "reason", "error")), True
            continue
        u = ans.usage or {}
        spent_m += money.micros(u.get("cost_usd", 0.0))
        if (ans.text or "").strip():
            answers[(p.name, prompt.text, 0)] = ans
        if not (ans.text or "").strip():
            row["reason"], row["transient"] = "empty answer", True
        elif not u or u.get("measured") is False or not (u.get("input_tokens") or u.get("output_tokens")):
            row["reason"] = "no usage data: the cost cannot be measured"
        else:
            row["measured"] = u.get("cost_usd", 0.0)
            row["ratio"] = round(row["measured"] / est, 3) if est else None
            if est and money.over_ratio(row["measured"], est, max_ratio):
                row["reason"] = f"measured ${row['measured']:.4f} is {row['ratio']}x the estimate ${est:.4f} (max {max_ratio}x)"
            else:
                row["ok"] = True
    projected_m, dearest_m = 0, 0
    for p in providers:
        est = getattr(p, "est_cost_per_call", 0.0) or config.cost_per_call(p.name)
        row = rows.get(p.name)
        per = row["measured"] if row and row["measured"] is not None else known.get(p.name, est)
        projected_m += money.micros(per) * planned.get(p.name, 0)
        dearest_m = max(dearest_m, money.micros(per))
    projected_m += confirm_calls * dearest_m    # adaptive: the confirmation allowance at the dearest price
    projected = money.usd(projected_m)
    verdict = {"engines": rows, "projected_total_usd": round(projected, 4), "cap_usd": cap_usd, "hold_at_usd": round(hold_at, 4),
               "max_ratio": max_ratio, "spent_usd": money.usd(spent_m), "reason": "", "held": False}
    over = projected_m > money.micros(hold_at)
    bad = [e for e, r in rows.items() if not r["ok"]]
    if rows and all(r["measured"] is not None for r in rows.values()) and over:
        verdict["held"] = True          # the prices are known and the run does not fit: a hold, whatever else is wrong
        verdict["reason"] = (f"projected full run ${projected:.2f} after pilot is over {hold_at / cap_usd:.0%} of the "
                             f"${cap_usd:.2f} cap" if cap_usd else "projected full run is over the cap")
    elif bad:
        verdict["reason"] = "; ".join(f"{e}: {rows[e]['reason']}" for e in bad)
    elif over:
        verdict["reason"] = f"projected full run ${projected:.2f} is over {hold_at / cap_usd:.0%} of the cap ${cap_usd:.2f}"
    verdict["go"] = not verdict["reason"]
    # a failed or empty pilot call proves nothing about price: a retry may help. Over-ratio, no usage, over cap: never.
    verdict["retryable"] = bool(bad) and all(rows[e].get("transient") for e in bad) and not over
    return verdict, answers, money.usd(spent_m), calls


def _check_answers(res, order, expected, log):
    """No report from a subset: every engine must reach MIN_ANSWER_SHARE of its expected answers."""
    got = {}
    for ans, _, _ in res.records:
        got[ans.provider] = got.get(ans.provider, 0) + 1
    if not res.records:         # blank answers are records (kept and disclosed); only "none came back" is a shortfall
        raise AnswerShortfall(f"order {order.order_id}: no AI answers at all ({len(res.errors)} errors); no report written")
    if log["mode"] != "paid":
        return
    for e in order.engines:
        if got.get(e, 0) < MIN_ANSWER_SHARE * expected:
            raise AnswerShortfall(f"order {order.order_id}: engine {e} returned {got.get(e, 0)} of {expected} expected "
                             f"answers (minimum {MIN_ANSWER_SHARE:.0%}); no report written")


def _raw_answers(records):
    """answers.json items: the paid answers themselves plus counts and USD. No keys, headers or response bodies."""
    return [{"provider": a.provider, "model": a.model, "mode": a.mode, "prompt": a.prompt, "intent": i,
             "repeat": a.run, "text": a.text, "citations": a.citations,
             "usage": {k: v for k, v in (a.usage or {}).items() if k != "reused"},
             "mentions": [[m.raw, m.position, m.roster_name] for m in ms],
             **({"round": 2} if getattr(a, "round", 1) == 2 else {})} for a, ms, i in records]


def _cost_fields(log, order, mode, usage):
    """Per-engine money in every artifact: spent, the estimate, and the measured cost of one call."""
    by = usage["by_engine"]
    log["spent_by_engine"] = {e: round(t["cost_usd"], 6) for e, t in by.items()}
    log["measured_per_call_by_engine"] = {e: round(t["cost_usd"] / t["calls"], 6) for e, t in by.items() if t["calls"]}
    log["estimate_by_engine"] = {e: config.cost_per_call(e) for e in order.engines} if mode == "paid" else {}


def _write_artifacts(folder, order, log, records, report_html=None):
    """records None = leave answers.json alone (a hold before any call must not wipe stored answers)."""
    os.makedirs(folder, exist_ok=True)
    if report_html is not None:
        with open(os.path.join(folder, "report.html"), "w", encoding="utf-8") as f:
            f.write(report_html)
    if records is not None:
        with open(os.path.join(folder, "answers.json"), "w", encoding="utf-8") as f:
            json.dump(_raw_answers(records), f, indent=1)
    with open(os.path.join(folder, "order-log.json"), "w", encoding="utf-8") as f:
        json.dump({**log, "order": {k: v for k, v in asdict(order).items() if k != "email"}}, f, indent=1)


def _models_of(order, providers):
    return {p.name: getattr(p, "model", "") for p in providers} if providers else \
        {e: config.model_for(e) for e in order.engines}


GEMINI_ANSWER_MODE = {"grounded": "web-search", "memory": "model-memory"}


def _load_stored(folder, models, keep_blank=False, gemini_mode=None):
    """Answers stored by an earlier run of this order -> {(engine, prompt_text, repeat): Answer} marked reused.
    models = {engine: model id}: same engine and model only; a Gemini answer also only in the same mode
    (gemini_mode, else config.gemini_mode(); a saved answer with no mode counts as web-search). Mentions are NOT taken from the file: run_audit
    re-parses with the current parser."""
    seeded = {}
    want_mode = GEMINI_ANSWER_MODE[gemini_mode or config.gemini_mode()]
    for fname in ("answers.json", PILOT_FILE):
        try:
            with open(os.path.join(folder, fname), encoding="utf-8") as f:
                raw = json.load(f)
            items = [(x["provider"], x["prompt"], int(x.get("repeat", 0)), x) for x in raw]
        except (OSError, ValueError, KeyError, TypeError):
            continue
        for eng, prompt, rep, x in items:
            if eng not in models or x.get("model", "") != models[eng] or (not keep_blank and not str(x.get("text", "")).strip()):
                continue
            if eng == "gemini":
                if (x.get("mode") or "web-search") != want_mode:
                    continue
                x = {**x, "mode": x.get("mode") or "web-search"}
            try:
                seeded.setdefault((eng, prompt, rep), saved_answer(x, x.get("model", ""),
                                                                   {**(x.get("usage") or {}), "reused": True}))
            except KeyError:
                continue
    return seeded


def _gemini_mode_of(providers):
    """The Gemini mode of this run: the Gemini provider's own, else the environment's."""
    for p in providers or ():
        if getattr(p, "name", "") == "gemini" and getattr(p, "gemini_mode", None):
            return p.gemini_mode
    return config.gemini_mode()


def _answer_modes(engines, providers):
    """{engine: the mode its answers carry in this run}: the provider's own when it names a known mode, else the
    default (web search; Gemini by AIVIS_GEMINI_MODE)."""
    own = {p.name: getattr(p, "mode", "") for p in providers or ()}
    return {e: own[e] if own.get(e) in _pool.MODES else
            (GEMINI_ANSWER_MODE[_gemini_mode_of(providers)] if e == "gemini" else "web-search") for e in engines}


def _pool_seed(pool, models, modes, prompts, runs, have):
    """Pool answers for (engine, question, repeat) slots not already in `have`: {(engine, text, repeat): Answer}."""
    out = {}
    for e, model in models.items():
        for p in prompts:
            for run in runs:
                if (e, p.text, run) in have:
                    continue
                a = pool.get(e, model, modes.get(e, ""), p.text, run)
                if a is not None:
                    out[(e, p.text, run)] = a
    return out


def _pilot_records(answers, prompt, names, city):
    from .parse import find_mentions
    return [(a, find_mentions(a.text, names, city=city), prompt.intent) for a in answers.values()]


def _kept_records(records, seeded, prompts, names, city):
    """What answers.json must hold after a run that ended early: the records made so far plus every stored or pilot
    answer the run had not reached yet. A paid answer is never dropped from the file."""
    from .parse import find_mentions
    intent = {p.text: p.intent for p in prompts}
    out, have = list(records), {(a.provider, a.prompt, a.run) for a, _, _ in records}
    for (eng, text, rep), a in seeded.items():
        if (eng, text, rep) not in have and (a.text or "").strip():
            out.append((a, find_mentions(a.text, names, city=city), intent.get(text, "")))
    return out


def _probe_read(site_probe, url) -> bool:
    """True only when the injected probe says it read the website; no probe, a False or an error all mean not read."""
    if site_probe is None:
        return False
    try:
        return site_probe(url) is True
    except Exception:
        return False


def _tracked_names(order, roster):
    names = list(roster or [])
    for c in order.competitors:         # competitors the buyer watches are tracked by name
        c = c.strip()
        if not c or match_name(c, [order.business_name], city=order.city) or match_name(c, names, city=order.city):
            continue                    # empty, the target itself, or already tracked
        names.append(c)
    return names


def _known_per_call(seeded):
    known = {}
    for (eng, _, _), a in seeded.items():
        u = a.usage or {}
        if u.get("measured") is not False:
            known[eng] = max(known.get(eng, 0.0), u.get("cost_usd", 0.0))
    return known


class _StoredOnly(Provider):
    """Stands in for an engine when every answer of the run is stored: no key, no call. Asking is a bug."""
    paid = True
    mode = "web-search"

    def __init__(self, name, model):
        self.name, self.model = name, model

    def ask(self, prompt, city="", run=0):
        raise FreshPaidNotApproved("a stored-answer run asked for a fresh paid call; refused")


def _per_call(p):
    return getattr(p, "est_cost_per_call", 0.0) or config.cost_per_call(p.name)


def _resolve_cap(mode, purpose, cap_usd, approved, dry_run):
    """The cap of this run. Paid customer order: the explicit cap, else config.order_cap_usd().
    Anything else: $0, unless the run is approved (approved_fresh_paid=True) with an explicit cap > 0.
    Raises OrderError for an invalid cap or for an approval without a cap (fails closed)."""
    if mode != "paid":
        return cap_usd
    if purpose not in ("customer_order", "operator"):
        raise OrderError("purpose must be customer_order or operator")
    if purpose == "customer_order":
        try:
            cap = config.order_cap_usd() if cap_usd is None else float(cap_usd)
        except ValueError:
            cap = 0.0
        if cap <= 0:
            raise OrderError("the order cap is not a positive number (AIVIS_ORDER_CAP_USD); nothing was called")
        return cap
    if approved:
        if cap_usd is None or not float(cap_usd) > 0:
            raise OrderError("--approve-fresh-paid needs an explicit --cap above 0 (cap_usd); there is no default for it; "
                             "nothing was called")
        return float(cap_usd)
    return float(cap_usd) if (dry_run and cap_usd is not None) else 0.0


def _held_log(log, err, folder, order):
    log["held"] = {"projected_usd": err.projected, "cap_usd": err.cap, "hold_at_usd": round(err.cap * err.ratio, 4),
                   "ratio": err.ratio, "reason": str(err), "after_pilot": err.after_pilot}
    return log


def _make_pool(order, clock):
    """The answer pool of this run (None when off). A `lean` (monthly) order caps the reuse window at LEAN_POOL_MAX_DAYS;
    every other plan is Pool.from_env."""
    if order.plan != "lean":
        return _pool.Pool.from_env(config, clock)
    folder, days = config.pool_dir(), min(config.pool_days(), LEAN_POOL_MAX_DAYS)
    return _pool.Pool(folder, days, clock) if folder and days > 0 else None


def run_order(order: Order, mode: str = "free", cap_usd: float = None, roster=None,
              out_dir="orders", seed=0, render=None, dry_run=False, providers=None,
              unpaid_override=False, fresh=False, pilot=True, purpose="operator", approved_fresh_paid=False,
              register_unavailable=False, site_probe=None, pool_clock=None):
    """Run one order. register_unavailable: the official register could not be checked, the report says so and shows no
    register data (the order log records it). site_probe(url) -> bool: True when a caller has read the buyer's website;
    with none (the default) the report says the website was not read unless the signals check below did read it. Returns (result, log dict). `providers` lets tests inject fakes.
    Paid mode, in this order: (1) the cap: a paid customer order (purpose="customer_order", needs order.paid) takes
    cap_usd or config.order_cap_usd(); any other run has a $0 cap unless approved_fresh_paid=True with an explicit
    cap_usd, and needs that approval for any fresh call (FreshPaidNotApproved); (2) stored answers of this order
    (<out_dir>/<order_id>/answers.json) are reused unless fresh=True; (3) the hold gate: projected cost of the calls
    still to make over hold_ratio x cap raises OrderHeld before any call; (4) one real question per engine is asked
    (the pilot); a bad pilot raises PilotFailed, a projection over the hold line after it raises OrderHeld; (5) the
    run, under a hard cap. Paid answers are written to answers.json whatever happens (cap stop, pilot abort,
    shortfall, any exception). A run that hits the cap with at least one valid answer returns a partial report."""
    order.validate()
    customer = purpose == "customer_order"
    if mode == "paid" and not dry_run and order.paid is not True and (customer or not unpaid_override):
        raise OrderError(f"order {order.order_id} is not marked paid (paid:true); paid mode refuses it")
    cap_usd = _resolve_cap(mode, purpose, cap_usd, approved_fresh_paid, dry_run)
    if mode == "paid":
        try:
            gemini_mode = config.gemini_mode()      # a bad AIVIS_GEMINI_MODE stops the order before any estimate or call
            config.rounds_mode()                    # so does a bad AIVIS_ROUNDS
        except ValueError as e:
            raise OrderError(str(e))
    n, r = TIERS["free"] if mode == "free" else tier(order)
    est = 0.0 if mode in ("free", "mock") else estimate_cost(order)
    log = {"order_id": order.order_id, "mode": mode, "plan": order.plan, "prompts": n, "repeats": r,
           "engines": order.engines if mode == "paid" else [mode], "estimated_usd": est, "cap_usd": cap_usd,
           "started": _dt.datetime.now().isoformat(timespec="seconds"), "dry_run": dry_run,
           "paid": bool(order.paid), "unpaid_override": bool(unpaid_override)}
    if register_unavailable:
        log["register_unavailable"] = True
    if mode == "paid":
        log["purpose"] = purpose
        log["gemini_mode"] = gemini_mode
        log["rounds"] = config.rounds_mode()
        if is_adaptive(order):
            log["confirm_max"] = config.confirm_max()
        try:
            ratio = config.hold_ratio()
        except ValueError as e:
            raise OrderError(str(e))
        log.update(projected_usd=est, hold_ratio=ratio, hold_at_usd=round(cap_usd * ratio, 4))
    if dry_run:
        log["readiness"] = paid_readiness(order.engines)
        if mode == "paid":
            log["hold"] = money.gt(est, log["hold_at_usd"])
        return None, log
    guard = None
    names = _tracked_names(order, roster)
    folder = os.path.join(out_dir, order.order_id)
    seeded, pilot_calls, prompts, seeded_confirm = {}, 0, [], {}
    pool = _make_pool(order, pool_clock) if mode == "paid" and not order.test_plan else None
    if mode == "paid":
        prompts = plan_prompts(order, n, seed)
        texts = {p.text for p in prompts}
        if not fresh:
            seeded = {k: a for k, a in _load_stored(folder, _models_of(order, providers), keep_blank=bool(order.test_plan),
                                                  gemini_mode=_gemini_mode_of(providers)).items()
                      if k[1] in texts and k[2] < r}
            if is_adaptive(order):       # confirmation answers of an earlier run of this order are reused, not paid twice
                seeded_confirm = {k: a for k, a in _load_stored(folder, _models_of(order, providers),
                                                                gemini_mode=_gemini_mode_of(providers)).items()
                                  if k[1] in texts and k[2] == 1 and getattr(a, "round", 1) == 2}
        engines = [p.name for p in providers] if providers else list(order.engines)
        if pool:        # the shared answer pool: reused answers cost $0 and leave the projection (a pool hit is a stored answer)
            models, modes = _models_of(order, providers), _answer_modes(engines, providers)
            if not fresh:
                seeded.update(_pool_seed(pool, models, modes, prompts, range(r), seeded))
                if is_adaptive(order):
                    seeded_confirm.update(_pool_seed(pool, models, modes, prompts, (1,), seeded_confirm))
        planned = {e: len(prompts) * r - sum(1 for k in seeded if k[0] == e) for e in engines}
        per_call = {p.name: _per_call(p) for p in providers} if providers else None
        projected = config.project_cost(engines, len(prompts), r, {e: len(prompts) * r - planned[e] for e in engines}, per_call)
        projected = round(money.usd(money.micros(projected) + money.micros(confirm_extra(order, engines, per_call))), 4)     # adaptive: the full allowance is in the gate
        log["projected_usd"] = projected
        if sum(planned.values()) > 0:
            if not customer and not approved_fresh_paid:
                raise FreshPaidNotApproved(
                    f"order {order.order_id}: fresh paid calls are not approved for this run (cap $0.00; "
                    f"{sum(planned.values())} calls would be needed, none was made). Re-run with --approve-fresh-paid "
                    "and an explicit --cap, or reuse stored answers.")
            hold_at = log["hold_at_usd"]
            if money.gt(projected, hold_at):
                err = OrderHeld(projected, cap_usd, ratio, engines)
                log.update(spent_usd=0.0, new_calls=0, finished=_dt.datetime.now().isoformat(timespec="seconds"))
                _held_log(log, err, folder, order)
                _write_artifacts(folder, order, log, None)
                opslog.alert("order_held", f"[operator] ALERT order {order.order_id}: {err}", order=order.order_id)
                raise err
    if providers is None:
        if mode == "paid" and sum(planned.values()) == 0 and not (pool and is_adaptive(order)):   # all stored: no key, no call
            providers = [_StoredOnly(e, config.model_for(e)) for e in order.engines]
        else:
            providers, guard = build_providers(order, mode, cap_usd, roster, seed, precheck=False)
    if pool:                        # every new paid answer goes to the pool as it arrives
        modes = _answer_modes([p.name for p in providers], providers)
        for p in providers:
            pool.watch(p, getattr(p, "model", "") or config.model_for(p.name), modes[p.name])
    if mode == "paid":
        for p in providers:         # an empty Claude max_tokens answer may be asked again, at most 10% of the planned answers
            if hasattr(p, "retry_budget"):
                p.retry_budget = int(config.CLAUDE_RETRY_SHARE * n * r + 1e-9)
    site = None
    if order.website.strip():
        url = order.website.strip()
        if not re.match(r"https?://", url, re.I):
            url = "https://" + url
        try:
            site = _signals.fetch_and_analyze(url, order.city)
        except Exception:                       # the website never fails an order
            site = _signals.SiteSignals(url=url, error="error:unexpected")
        if getattr(site, "error", ""):
            log["site_error"] = site.error
            opslog.log("website_check_failed", "warning", order=order.order_id, reason=site.error,
                       message=f"[operator] order {order.order_id}: website check failed ({site.error}); site findings skipped")
    if mode == "free":
        for p in providers:
            why = getattr(p, "preflight", lambda: None)()
            if why:
                raise FreeUnavailable(why)
    sink, psink, csink = [], {}, []

    def save_early(extra):
        """Write what the run has paid for so far (best effort; never hides the real error)."""
        try:
            recs = _kept_records(sink, {**seeded, **psink}, prompts, names, order.city) + csink
            usage = usage_report(recs)
            log.update(extra, usage=usage, spent_usd=round(usage["total"]["cost_usd"], 4),
                       finished=_dt.datetime.now().isoformat(timespec="seconds"))
            _cost_fields(log, order, mode, usage)
            if pool:
                log.update(_pool.summary([r for r in recs], pool))
            if recs:
                _write_artifacts(folder, order, log, recs)
        except Exception:
            pass

    if mode == "paid":
        planned_total = sum(planned.values())
        if pilot and prompts and planned_total > 0:
            try:
                verdict, pans, pspent, pilot_calls = run_pilot(order, providers, prompts[0], cap_usd, planned,
                                                               reused=seeded, known=_known_per_call(seeded),
                                                               hold_at=log["hold_at_usd"], sink=psink,
                                                               confirm_calls=config.confirm_max() if is_adaptive(order) else 0)
            except BaseException as e:
                save_early({"error": type(e).__name__})
                raise
            log["pilot"] = verdict
            if not verdict["go"]:
                recs = _kept_records([], {**seeded, **pans}, prompts, names, order.city)
                usage = usage_report(recs)
                log.update(usage=usage, spent_usd=round(pspent, 4), new_calls=pilot_calls, reused_answers=0,
                           finished=_dt.datetime.now().isoformat(timespec="seconds"))
                _cost_fields(log, order, mode, usage)
                if verdict["held"]:
                    err = OrderHeld(verdict["projected_total_usd"], cap_usd, ratio, engines, after_pilot=True, spent=pspent)
                    _held_log(log, err, folder, order)
                    if recs:
                        _write_artifacts(folder, order, log, recs)
                    else:
                        _write_artifacts(folder, order, log, None)
                    opslog.alert("order_held", f"[operator] ALERT order {order.order_id}: {err}", order=order.order_id)
                    raise err
                if recs:
                    _write_artifacts(folder, order, log, recs)
                opslog.alert("order_pilot_failed", f"[operator] ALERT order {order.order_id}: pilot failed ({verdict['reason']}); "
                             f"nothing else was asked, ${pspent:.4f} spent", order=order.order_id, reason=verdict["reason"])
                err = PilotFailed(f"order {order.order_id}: pilot failed: {verdict['reason']}; "
                                  f"nothing else was asked; pilot cost ${pspent:.4f}")
                err.spent, err.details = pspent, verdict
                raise err
            seeded.update(pans)
    try:
        res = run_audit(get_niche(order.niche), order.city, order.business_name, names, providers,
                        n_prompts=n, repeats=r, seed=seed, signals=site,
                        prompts=prompts if order.test_plan else None,
                        target_reviews=order.target_reviews, competitor_reviews=order.competitor_reviews,
                        real_cap_usd=cap_usd if mode == "paid" else None,
                        fail_fast_after=FREE_FAIL_FAST_AFTER if mode == "free" else None,
                        seeded=seeded or None, records_out=sink,
                        citation_opener=_sources.default_opener if mode == "paid" and not order.test_plan else None,
                        register_unavailable=register_unavailable)
    except BaseException as e:      # any unexpected failure: the answers paid for so far are saved first
        if mode == "paid":
            save_early({"error": type(e).__name__})
        raise
    finally:
        for p in providers:             # free check: write the monthly counters once per check
            getattr(p, "finish", lambda: None)()
    if order.website.strip() and not (getattr(site, "fetched", False) or _probe_read(site_probe, order.website)):
        res.website_line = report_parts.WEBSITE_NOT_READ
    log["usage"] = usage_report(res.records)
    _cost_fields(log, order, mode, log["usage"])
    round1_spent = log["usage"]["total"]["cost_usd"]
    log["reasons"], log["expected"] = res.reason_counts(), n * r
    if mode == "paid":
        retried = sum(len((a.usage or {}).get("prior") or []) for a, _, _ in res.records if not (a.usage or {}).get("reused"))
        log["reused_answers"], log["new_calls"] = res.reused, res.calls + pilot_calls + retried
        log["blank_by_engine"] = blank_by_engine(res.records, order.engines, n * r)
        log["dropped_candidates"] = sum(getattr(ms, "dropped", 0) for _, ms, _ in res.records)    # a number: the name filter's drops
    masked = {}
    for p in providers:
        for vendor, rs in (getattr(p, "failures", None) or {}).items():
            masked.update({f"{vendor}:{k}": v for k, v in rs.items()})
    if masked:
        log["provider_failures"] = masked      # reason codes per provider, including ones a fallback hid
    real_spent = log["usage"]["total"]["cost_usd"] if log["usage"]["calls"] else (guard.spent if guard else res.cost_usd)
    if guard:       # calls that were billed but gave no answer (timeouts, discarded answers) are on the guard only
        real_spent = max(real_spent, guard.spent)
    if pool:
        log.update(_pool.summary(res.records, pool))
    if res.stopped:
        st = res.stopped
        kept = _kept_records(res.records, seeded, prompts, names, order.city)
        log.update(stopped=st, finished=_dt.datetime.now().isoformat(timespec="seconds"),
                   answers=res.score.total_answers, errors=len(res.errors), spent_usd=round(real_spent, 4))
        nxt = st.get("next_call_usd")
        valid = sum(1 for a, _, _ in res.records if (a.text or "").strip())
        per_engine = {}
        for a, _, _ in res.records:
            if (a.text or "").strip():
                per_engine[a.provider] = per_engine.get(a.provider, 0) + 1
        # a partial report needs at least 20% of ALL planned answers and one engine with at least 20% of its own share
        usable = any(c >= 0.2 * n * r for c in per_engine.values())
        if mode == "paid" and valid >= 1 and valid >= 0.2 * n * r * len(order.engines) and usable:
            # a cap stop with at least one valid answer still delivers: a partial report from what was collected
            expected_all = n * r * len(order.engines)
            note = (f"Partial report: we stopped after {res.score.total_answers} of {expected_all} answers because the "
                    f"spending limit for this report was reached. Numbers below use only those "
                    f"{res.score.total_answers} answers.")
            log["partial"] = {"reason": "spend_cap", "engine": st["engine"], "answers": res.score.total_answers,
                              "expected": expected_all, "spent_usd": round(real_spent, 4), "cap_usd": cap_usd}
            html = render(res, partial_note=note) if render else None
            _write_artifacts(folder, order, log, kept, html)
            opslog.alert("order_spend_cap_partial", f"[operator] ALERT order {order.order_id}: spend cap ${st['cap_usd']:.2f} reached on {st['engine']} "
                         f"(spent ${real_spent:.4f}); PARTIAL report from {res.score.total_answers} of {expected_all} answers",
                         order=order.order_id, engine=st["engine"])
            return res, log
        _write_artifacts(folder, order, log, kept or None)       # the log is always saved; answers.json only if there are some
        opslog.alert("order_spend_cap_stopped", f"[operator] ALERT order {order.order_id}: spend cap ${st['cap_usd']:.2f} reached on {st['engine']} "
                     f"(spent ${real_spent:.4f}); run stopped, {len(res.records)} answers kept, no report", order=order.order_id, engine=st["engine"])
        err = CapExceeded(f"order {order.order_id}: engine {st['engine']} stopped at the spend cap "
                          f"(spent ${real_spent:.4f} of ${st['cap_usd']:.2f}"
                          + (f", next call ~${nxt:.4f}" if nxt else "") + f"); {len(res.records)} answers kept; "
                          "run stopped, no report written")
        err.spent = real_spent
        raise err
    try:
        _check_answers(res, order, n * r, log)
    except AnswerShortfall as e:
        e.spent = real_spent
        e.reasons, e.expected = res.reason_counts(), n * r
        if mode == "paid" and res.records:      # paid answers are never thrown away
            log.update(shortfall=str(e)[:200], spent_usd=round(real_spent, 4), answers=res.score.total_answers,
                       errors=len(res.errors), finished=_dt.datetime.now().isoformat(timespec="seconds"))
            _write_artifacts(folder, order, log, _kept_records(res.records, seeded, prompts, names, order.city))
        raise
    confirm_recs = []
    if mode == "paid":
        log["round1_calls"] = res.calls + pilot_calls
    if mode == "paid" and is_adaptive(order):
        confirm_recs = _confirm_round(order, res, providers, names, log, round1_spent, cap_usd, seeded_confirm, csink,
                                      lambda e: save_early({"error": type(e).__name__}))
        if confirm_recs:
            log["usage"] = usage_report(res.records + confirm_recs)
            _cost_fields(log, order, mode, log["usage"])
            real_spent = max(log["usage"]["total"]["cost_usd"], guard.spent if guard else 0.0)
        log["new_calls"] += log.get("confirm_calls", 0)
    if pool:
        pooled = res.records + confirm_recs
        log.update(_pool.summary(pooled, pool))
        res.pool_info = {"reused": log["pool_hits"], "answers": len(pooled), "collected": pool.now().date().isoformat(),
                         "oldest": (pool.now() - _dt.timedelta(days=log["pool_oldest_days"])).date().isoformat()}
    if mode == "paid" and (n, r) != tuple(TIERS["check"]) and order.plan == "check" and not order.test_plan:
        res.run_info = {"questions": n, "rounds": r, "reasks": log.get("confirm_calls", 0)}   # the report's method sentence
    log.update({"finished": _dt.datetime.now().isoformat(timespec="seconds"),
                "answers": res.score.total_answers, "errors": len(res.errors),
                "spent_usd": round(real_spent, 4), "score": res.score.score})
    if mode == "free":      # grounded text and citations are never written, not even to the scratch folder
        os.makedirs(folder, exist_ok=True)
        if render:
            with open(os.path.join(folder, "report.html"), "w", encoding="utf-8") as f:
                f.write(render(res))
        with open(os.path.join(folder, "order-log.json"), "w", encoding="utf-8") as f:
            json.dump({k: v for k, v in log.items() if k != "usage"}, f, indent=1)
        return res, log
    _write_artifacts(folder, order, log, res.records + confirm_recs, render(res) if render else None)
    return res, log


def _confirm_round(order, res, providers, names, log, round1_spent, cap_usd, stored, csink, on_error):
    """Adaptive: re-ask once (repeat 1, round 2) where round 1 named the customer, at most AIVIS_CONFIRM_MAX calls.
    Runs only when the ACTUAL round-1 spend plus the full allowance (at the dearest engine) fits the hold line and the cap;
    else log confirm_skipped = "hold". Never changes `res`: the headline is round 1 only. -> the confirmation records
    (also appended to csink as they arrive); log gets round1_calls, confirm_calls, confirm_max, confirm_skipped, and
    res.confirmation = {"asked": answered re-asks, "named": of those, named again}."""
    cmax = config.confirm_max()
    per = {p.name: _per_call(p) for p in providers}
    log.update(confirm_max=cmax, confirm_calls=0)
    target = order.business_name
    pairs = select_confirmations(res.records, lambda ms: any(m.roster_name == target and m.verified for m in ms), cmax)
    if not pairs:
        return []
    allowance = config.confirm_allowance([p.name for p in providers], per)
    if money.micros(round1_spent) + money.micros(allowance) > money.micros(min(log["hold_at_usd"], cap_usd)):
        log["confirm_skipped"] = "hold"
        return []
    from .parse import find_mentions
    roster = list(names)
    if target not in [getattr(x, "name", x) for x in roster]:
        roster.append(target)
    by_name = {p.name: p for p in providers}
    out, asked = [], 0
    for eng, text, intent in pairs:
        ans = stored.get((eng, text, 1))
        if ans is None:
            try:
                ans = by_name[eng].ask(text, city=order.city, run=1)
            except ProviderError as e:
                if getattr(e, "reason", "") == "spend_cap":
                    log["confirm_skipped"] = "cap"
                    break
                continue
            except FreshPaidNotApproved:    # a re-run whose round 1 was all stored: no key, no call, no new confirmations
                log["confirm_skipped"] = "stored"
                break
            except BaseException as e:
                on_error(e)
                raise
            asked += 1
        ans.round = 2
        try:
            ms = find_mentions(ans.text, roster, city=order.city)
        except Exception:
            continue
        out.append((ans, ms, intent))
        csink.append((ans, ms, intent))
    log["confirm_calls"] = asked
    answered = [(a, ms) for a, ms, _ in out if not is_blank(a)]
    res.confirmation = {"asked": len(answered), "named": sum(1 for _, ms in answered if any(m.roster_name == target and m.verified for m in ms))}
    return out


def run_pilot_only(order: Order, cap_usd: float = None, roster=None, out_dir="orders", seed=0,
                   providers=None, fresh=False, approved_fresh_paid=False):
    """`order --dry-run --pilot`: ONE real question per engine, nothing else. A fresh paid call, so it needs
    approved_fresh_paid=True and an explicit cap_usd. Writes <out>/<order_id>/pilot-answers.json (a later full run in
    that folder reuses it). -> (verdict, spent_usd, calls). Costs about one call per engine."""
    order.validate()
    if not approved_fresh_paid:
        raise FreshPaidNotApproved("the pilot is a fresh paid call: it needs --approve-fresh-paid and an explicit --cap; "
                                   "nothing was called")
    cap_usd = _resolve_cap("paid", "operator", cap_usd, True, False)
    n, r = tier(order)
    try:
        config.gemini_mode()
    except ValueError as e:
        raise OrderError(str(e))
    ratio = config.hold_ratio()
    if providers is None:
        providers, _ = build_providers(order, "paid", cap_usd, roster, seed, precheck=False)
    prompts = generate_prompts(get_niche(order.niche), order.city, n, seed)
    folder = os.path.join(out_dir, order.order_id)
    seeded = {} if fresh else {k: a for k, a in _load_stored(folder, _models_of(order, providers), gemini_mode=_gemini_mode_of(providers)).items()
                               if k[1] in {p.text for p in prompts} and k[2] < r}
    planned = {p.name: len(prompts) * r - sum(1 for k in seeded if k[0] == p.name) for p in providers}
    verdict, pans, spent, calls = run_pilot(order, providers, prompts[0], cap_usd, planned, reused=seeded,
                                            known=_known_per_call(seeded), hold_at=cap_usd * ratio)
    if pans:
        os.makedirs(folder, exist_ok=True)
        with open(os.path.join(folder, PILOT_FILE), "w", encoding="utf-8") as f:
            json.dump(_raw_answers(_pilot_records(pans, prompts[0], _tracked_names(order, roster), order.city)), f, indent=1)
    return verdict, spent, calls


def format_pilot(order, verdict, spent) -> str:
    out = [f"pilot for order {order.order_id}: one real question per engine"]
    for e, row in verdict["engines"].items():
        m = "-" if row["measured"] is None else f"${row['measured']:.4f}"
        ratio = "-" if row["ratio"] is None else f"{row['ratio']}x"
        out.append(f"  {e:8s} estimate ${row['estimate']:.4f}  measured {m:9s} ratio {ratio:6s} "
                   + ("go" if row["ok"] else "NO-GO: " + row["reason"]))
    out.append(f"projected full run ${verdict['projected_total_usd']:.2f} vs cap ${verdict['cap_usd']:.2f} "
               f"(hold at ${verdict['hold_at_usd']:.2f})")
    out.append("verdict: " + ("GO" if verdict["go"] else "NO-GO (" + verdict["reason"] + ")"))
    out.append(f"pilot spent ${spent:.4f}; the full run was NOT started")
    return "\n".join(out)
