"""Customer orders: intake -> cost estimate -> capped run -> report files.

Modes
- 'free'  : the free self-check: Gemini with Google Search grounding, then OpenAI web_search as the fallback,
            one call per check, each with its own hard monthly spend cap (providers/free_search.py, free_caps.py, free_config.py).
            It reads GEMINI_API_KEY / OPENAI_API_KEY but never unlocks paid mode. Pollinations (model memory,
            no key) is an explicit option of the CLI only and is never run or used as a fallback here.
- 'paid'  : OpenAI / Gemini / Claude with live web search.
            NEVER runs unless ALL hold: env AIVIS_ALLOW_PAID=1, the engine's
            API key is in env, and the estimated cost <= the order's cap.
            Every call is charged against a BudgetGuard set to the cap, so a
            run can never spend more than the cap. Untested live (no keys yet).
- 'mock'  : simulated answers for tests and demos.

No secret is ever printed: errors carry only the exception type.
"""
import datetime as _dt
import ipaddress
import json
import os
import re
import sys
import zlib
from dataclasses import dataclass, field, asdict

from .audit import run_audit, saved_answer
from .prompts import generate_prompts
from .providers.base import ProviderError
from . import signals as _signals
from .niches import NICHES, get_niche
from .parse import match_name
from . import config
from . import free_config as fc
from .uscities import is_us_place
from .providers import REGISTRY, BudgetGuard, Business, MockProvider
from .providers.free_search import FreeSearchProvider

PAID_ENGINES = config.PAID_ENGINES
PILOT_MAX_RATIO = 1.2           # a pilot call over this x the engine's estimate aborts the order
PILOT_FILE = "pilot-answers.json"
ENV_KEYS = config.ENV_KEYS
DEFAULT_CAP_USD = config.order_cap_usd()    # 12.00; AIVIS_ORDER_CAP_USD overrides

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


def normalize_website(raw) -> str:
    """'' stays ''. Adds https:// when the scheme is missing. Raises ValueError for obviously invalid values."""
    w = str(raw or "").strip()
    if not w:
        return ""
    if not re.match(r"[A-Za-z][A-Za-z0-9+.-]*://", w):
        w = "https://" + w
    m = re.fullmatch(r"https?://([A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+)(?::\d{1,5})?(?:[/?#]\S*)?", w)
    if not m or len(w) > 200 or not _public_host(m.group(1)):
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
    engines: list = field(default_factory=lambda: list(PAID_ENGINES))
    paid_ref: str = ""           # payment reference (Polar order id), filled by the operator
    competitors: list = field(default_factory=list)
    paid: bool = False           # set by the Polar webhook (site/server.py); paid mode refuses unless true
    paid_at: str = ""
    target_reviews: int = None         # Google review counts, when the buyer gave them
    competitor_reviews: list = None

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
        if not city_is_us(self.city):
            raise OrderError("city must be a real US place written like 'Austin, TX' (US only; "
                             f"'{self.city}' is not a US city in that state)")
        try:
            self.website = normalize_website(self.website)
        except ValueError as e:
            raise OrderError(str(e))
        if self.niche not in NICHES:
            raise OrderError(f"unknown niche {self.niche!r}; choose one of {sorted(NICHES)}")
        if self.plan not in TIERS:
            raise OrderError(f"plan must be one of {sorted(TIERS)}")
        bad = [e for e in self.engines if e not in PAID_ENGINES]
        if bad:
            raise OrderError(f"unknown engines {bad}")


def estimate_cost(order: Order, engines=None) -> float:
    n, r = TIERS[order.plan]
    return round(sum(config.cost_per_call(e) * n * r for e in (engines or order.engines)), 4)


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
    if precheck and est > cap_usd + 1e-9:
        raise OrderError(f"estimated cost ${est:.2f} exceeds the order cap ${cap_usd:.2f}; nothing was called")
    guard = BudgetGuard(cap_usd)
    return [REGISTRY[e](budget=guard, allow_paid=True) for e in order.engines], guard


def usage_report(records, include_reused=False) -> dict:
    """Real vendor usage per call plus totals (per engine and overall). Counts and USD only.
    Answers reused from an earlier run cost nothing now and are left out unless include_reused."""
    calls, per = [], {}
    for a, _, _ in records:
        u = a.usage
        if not u or (u.get("reused") and not include_reused):
            continue
        calls.append({"engine": a.provider, "model": a.model, "repeat": a.run, **u})
        t = per.setdefault(a.provider, {"model": a.model, "calls": 0, "input_tokens": 0, "output_tokens": 0,
                                        "searches": 0, "cost_usd": 0.0})
        t["calls"] += 1
        for k in ("input_tokens", "output_tokens", "searches"):
            t[k] += u.get(k, 0)
        t["cost_usd"] = round(t["cost_usd"] + u.get("cost_usd", 0.0), 6)
    total = {k: sum(t[k] for t in per.values()) for k in ("calls", "input_tokens", "output_tokens", "searches")}
    total["cost_usd"] = round(sum(t["cost_usd"] for t in per.values()), 6)
    return {"calls": calls, "by_engine": per, "total": total}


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


def run_pilot(order, providers, prompt, cap_usd, planned, reused=None, known=None, max_ratio=PILOT_MAX_RATIO):
    """Ask ONE real question (`prompt`, repeat 0) on each engine that has no stored answer for it.
    -> (verdict dict, {(engine, prompt_text, 0): Answer}, spent_usd, calls). Never raises for a bad pilot: the
    caller reads verdict["go"]. planned = {engine: new calls the full run would make}."""
    reused, known = reused or {}, known or {}
    rows, answers, spent, calls = {}, {}, 0.0, 0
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
        spent += u.get("cost_usd", 0.0)
        if (ans.text or "").strip():
            answers[(p.name, prompt.text, 0)] = ans
        if not (ans.text or "").strip():
            row["reason"], row["transient"] = "empty answer", True
        elif not u or u.get("measured") is False or not (u.get("input_tokens") or u.get("output_tokens")):
            row["reason"] = "no usage data: the cost cannot be measured"
        else:
            row["measured"] = u.get("cost_usd", 0.0)
            row["ratio"] = round(row["measured"] / est, 3) if est else None
            if est and row["measured"] > max_ratio * est + 1e-9:
                row["reason"] = f"measured ${row['measured']:.4f} is {row['ratio']}x the estimate ${est:.4f} (max {max_ratio}x)"
            else:
                row["ok"] = True
    projected = 0.0
    for p in providers:
        est = getattr(p, "est_cost_per_call", 0.0) or config.cost_per_call(p.name)
        row = rows.get(p.name)
        per = row["measured"] if row and row["measured"] is not None else known.get(p.name, est)
        projected += per * planned.get(p.name, 0)
    verdict = {"engines": rows, "projected_total_usd": round(projected, 4), "cap_usd": cap_usd,
               "max_ratio": max_ratio, "spent_usd": round(spent, 6), "reason": ""}
    bad = [e for e, r in rows.items() if not r["ok"]]
    if bad:
        verdict["reason"] = "; ".join(f"{e}: {rows[e]['reason']}" for e in bad)
    elif projected > cap_usd + 1e-9:
        verdict["reason"] = f"projected full run ${projected:.2f} is over the cap ${cap_usd:.2f}"
    verdict["go"] = not verdict["reason"]
    # a failed or empty pilot call proves nothing about price: a retry may help. Over-ratio, no usage, over cap: never.
    verdict["retryable"] = bool(bad) and all(rows[e].get("transient") for e in bad) and projected <= cap_usd + 1e-9
    return verdict, answers, round(spent, 6), calls


def _check_answers(res, order, expected, log):
    """No report from a subset: every engine must reach MIN_ANSWER_SHARE of its expected answers."""
    got = {}
    for ans, _, _ in res.records:
        got[ans.provider] = got.get(ans.provider, 0) + 1
    if res.score.total_answers == 0:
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
             "mentions": [[m.raw, m.position, m.roster_name] for m in ms]} for a, ms, i in records]


def _cost_fields(log, order, mode, usage):
    """Per-engine money in every artifact: spent, the estimate, and the measured cost of one call."""
    by = usage["by_engine"]
    log["spent_by_engine"] = {e: round(t["cost_usd"], 6) for e, t in by.items()}
    log["measured_per_call_by_engine"] = {e: round(t["cost_usd"] / t["calls"], 6) for e, t in by.items() if t["calls"]}
    log["estimate_by_engine"] = {e: config.cost_per_call(e) for e in order.engines} if mode == "paid" else {}


def _write_artifacts(folder, order, log, records, report_html=None):
    os.makedirs(folder, exist_ok=True)
    if report_html is not None:
        with open(os.path.join(folder, "report.html"), "w", encoding="utf-8") as f:
            f.write(report_html)
    with open(os.path.join(folder, "answers.json"), "w", encoding="utf-8") as f:
        json.dump(_raw_answers(records), f, indent=1)
    with open(os.path.join(folder, "order-log.json"), "w", encoding="utf-8") as f:
        json.dump({**log, "order": {k: v for k, v in asdict(order).items() if k != "email"}}, f, indent=1)


def _load_stored(folder, providers):
    """Answers stored by an earlier run of this order -> {(engine, prompt_text, repeat): Answer} marked reused.
    Same engine and model only. Mentions are NOT taken from the file: run_audit re-parses with the current parser."""
    models = {p.name: getattr(p, "model", "") for p in providers}
    seeded = {}
    for fname in ("answers.json", PILOT_FILE):
        try:
            with open(os.path.join(folder, fname), encoding="utf-8") as f:
                raw = json.load(f)
            items = [(x["provider"], x["prompt"], int(x.get("repeat", 0)), x) for x in raw]
        except (OSError, ValueError, KeyError, TypeError):
            continue
        for eng, prompt, rep, x in items:
            if eng not in models or x.get("model", "") != models[eng] or not str(x.get("text", "")).strip():
                continue
            try:
                seeded.setdefault((eng, prompt, rep), saved_answer(x, x.get("model", ""),
                                                                   {**(x.get("usage") or {}), "reused": True}))
            except KeyError:
                continue
    return seeded


def _pilot_records(answers, prompt, names, city):
    from .parse import find_mentions
    return [(a, find_mentions(a.text, names, city=city), prompt.intent) for a in answers.values()]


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


def run_order(order: Order, mode: str = "free", cap_usd: float = DEFAULT_CAP_USD, roster=None,
              out_dir="orders", seed=0, render=None, dry_run=False, providers=None,
              unpaid_override=False, fresh=False, pilot=True):
    """Run one order. Returns (result, log dict). `providers` lets tests inject fakes.
    Paid mode: stored answers of this order (<out_dir>/<order_id>/answers.json) are reused unless fresh=True; one
    real question per engine is asked first (the pilot) and a bad pilot raises PilotFailed; paid answers are
    written to answers.json whatever happens afterwards (cap stop, pilot abort, shortfall)."""
    order.validate()
    if mode == "paid" and not dry_run and order.paid is not True and not unpaid_override:
        raise OrderError(f"order {order.order_id} is not marked paid (paid:true); paid mode refuses it")
    n, r = TIERS["free"] if mode == "free" else TIERS[order.plan]
    est = 0.0 if mode in ("free", "mock") else estimate_cost(order)
    log = {"order_id": order.order_id, "mode": mode, "plan": order.plan, "prompts": n, "repeats": r,
           "engines": order.engines if mode == "paid" else [mode], "estimated_usd": est, "cap_usd": cap_usd,
           "started": _dt.datetime.now().isoformat(timespec="seconds"), "dry_run": dry_run,
           "paid": bool(order.paid), "unpaid_override": bool(unpaid_override)}
    if dry_run:
        log["readiness"] = paid_readiness(order.engines)
        return None, log
    guard = None
    if providers is None:
        providers, guard = build_providers(order, mode, cap_usd, roster, seed)
    site = None
    if order.website.strip():
        url = order.website.strip()
        if not re.match(r"https?://", url, re.I):
            url = "https://" + url
        site = _signals.fetch_and_analyze(url, order.city)
        if getattr(site, "error", ""):
            log["site_error"] = site.error
            print(f"[operator] order {order.order_id}: website check failed ({site.error}); "
                  f"site findings skipped", file=sys.stderr)
    if mode == "free":
        for p in providers:
            why = getattr(p, "preflight", lambda: None)()
            if why:
                raise FreeUnavailable(why)
    names = _tracked_names(order, roster)
    folder = os.path.join(out_dir, order.order_id)
    seeded, pilot_calls = {}, 0
    if mode == "paid":
        niche = get_niche(order.niche)
        prompts = generate_prompts(niche, order.city, n, seed)
        texts = {p.text for p in prompts}
        if not fresh:
            seeded = {k: a for k, a in _load_stored(folder, providers).items() if k[1] in texts and k[2] < r}
        planned = {p.name: len(prompts) * r - sum(1 for k in seeded if k[0] == p.name) for p in providers}
        if pilot and prompts and sum(planned.values()) > 0:
            verdict, pans, pspent, pilot_calls = run_pilot(order, providers, prompts[0], cap_usd, planned,
                                                           reused=seeded, known=_known_per_call(seeded))
            log["pilot"] = verdict
            if not verdict["go"]:
                recs = _pilot_records(pans, prompts[0], names, order.city)
                usage = usage_report(recs)
                log.update(usage=usage, spent_usd=round(pspent, 4), new_calls=pilot_calls, reused_answers=0,
                           finished=_dt.datetime.now().isoformat(timespec="seconds"))
                _cost_fields(log, order, mode, usage)
                if recs:
                    _write_artifacts(folder, order, log, recs)
                print(f"[operator] ALERT order {order.order_id}: pilot failed ({verdict['reason']}); "
                      f"nothing else was asked, ${pspent:.4f} spent", file=sys.stderr)
                err = PilotFailed(f"order {order.order_id}: pilot failed: {verdict['reason']}; "
                                  f"nothing else was asked; pilot cost ${pspent:.4f}")
                err.spent, err.details = pspent, verdict
                raise err
            seeded.update(pans)
    try:
        res = run_audit(get_niche(order.niche), order.city, order.business_name, names, providers,
                        n_prompts=n, repeats=r, seed=seed, signals=site,
                        target_reviews=order.target_reviews, competitor_reviews=order.competitor_reviews,
                        real_cap_usd=cap_usd if mode == "paid" else None,
                        fail_fast_after=FREE_FAIL_FAST_AFTER if mode == "free" else None,
                        seeded=seeded or None)
    finally:
        for p in providers:             # free check: write the monthly counters once per check
            getattr(p, "finish", lambda: None)()
    log["usage"] = usage_report(res.records)
    _cost_fields(log, order, mode, log["usage"])
    log["reasons"], log["expected"] = res.reason_counts(), n * r
    if mode == "paid":
        log["reused_answers"], log["new_calls"] = res.reused, res.calls + pilot_calls
    masked = {}
    for p in providers:
        for vendor, rs in (getattr(p, "failures", None) or {}).items():
            masked.update({f"{vendor}:{k}": v for k, v in rs.items()})
    if masked:
        log["provider_failures"] = masked      # reason codes per provider, including ones a fallback hid
    real_spent = log["usage"]["total"]["cost_usd"] if log["usage"]["calls"] else (guard.spent if guard else res.cost_usd)
    if res.stopped:
        st = res.stopped
        log.update(stopped=st, finished=_dt.datetime.now().isoformat(timespec="seconds"),
                   answers=res.score.total_answers, errors=len(res.errors), spent_usd=round(real_spent, 4))
        if res.records:
            _write_artifacts(folder, order, log, res.records)
        nxt = st.get("next_call_usd")
        print(f"[operator] ALERT order {order.order_id}: spend cap ${st['cap_usd']:.2f} reached on {st['engine']} "
              f"(spent ${real_spent:.4f}); run stopped, {len(res.records)} answers kept, no report", file=sys.stderr)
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
            _write_artifacts(folder, order, log, res.records)
        raise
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
    _write_artifacts(folder, order, log, res.records, render(res) if render else None)
    return res, log


def run_pilot_only(order: Order, cap_usd: float = DEFAULT_CAP_USD, roster=None, out_dir="orders", seed=0,
                   providers=None, fresh=False):
    """`order --dry-run --pilot`: ONE real question per engine, nothing else. Writes <out>/<order_id>/pilot-answers.json
    (a later full run in that folder reuses it). -> (verdict, spent_usd, calls). Costs about one call per engine."""
    order.validate()
    n, r = TIERS[order.plan]
    if providers is None:
        providers, _ = build_providers(order, "paid", cap_usd, roster, seed, precheck=False)
    prompts = generate_prompts(get_niche(order.niche), order.city, n, seed)
    folder = os.path.join(out_dir, order.order_id)
    seeded = {} if fresh else {k: a for k, a in _load_stored(folder, providers).items()
                               if k[1] in {p.text for p in prompts} and k[2] < r}
    planned = {p.name: len(prompts) * r - sum(1 for k in seeded if k[0] == p.name) for p in providers}
    verdict, pans, spent, calls = run_pilot(order, providers, prompts[0], cap_usd, planned, reused=seeded,
                                            known=_known_per_call(seeded))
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
    out.append(f"projected full run ${verdict['projected_total_usd']:.2f} vs cap ${verdict['cap_usd']:.2f}")
    out.append("verdict: " + ("GO" if verdict["go"] else "NO-GO (" + verdict["reason"] + ")"))
    out.append(f"pilot spent ${spent:.4f}; the full run was NOT started")
    return "\n".join(out)
