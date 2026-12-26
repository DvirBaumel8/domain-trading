"""Orchestrates one audit: prompts -> providers x repeats -> parse -> score -> findings."""
from collections import Counter
from dataclasses import dataclass, field

from .money import micros, usd
from .niches import Niche
from .parse import drop_question_phrases, find_mentions, question_phrases
from .prompts import generate_prompts
from .providers.base import ProviderError
from .reasons import build_findings
from .score import other_businesses, score_audit
from .sources import build_evidence


SKIPPED = "skipped_after_permanent_errors"


class SpendCapExceeded(RuntimeError):
    """Real vendor usage so far went over the order cap; the run was stopped."""
    def __init__(self, spent, cap):
        super().__init__(f"real usage ${spent:.4f} exceeds the order cap ${cap:.2f}")
        self.spent, self.cap = spent, cap


@dataclass
class AuditResult:
    niche: Niche
    city: str
    target: str
    prompts: list
    records: list
    score: object
    findings: list
    errors: list
    cost_usd: float
    has_register: bool = False   # True only if the niche has an NPI taxonomy (buyer competitors never count)
    outcomes: list = field(default_factory=list)   # one dict per question: provider, prompt_no, run, ok, reason
    stopped: dict = None     # set when the spend cap ended the run early: reason, engine, spent_usd, cap_usd, ...
    reused: int = 0          # answers served from `seeded` that were stored by an earlier run (cost $0 now)
    calls: int = 0           # engine calls attempted by this run (ok or not)
    evidence: dict = None    # sources.build_evidence: cited hosts, quotes for the top other businesses
    register_unavailable: bool = False   # the official register could not be checked for this report (has_register is False)
    website_line: str = ""   # the plain line about the buyer's website ("" when none was given or it was read)
    run_info: dict = None    # {"questions", "rounds", "reasks"} only when the run differs from the 30 x 2 default (method sentence)
    confirmation: dict = None   # adaptive re-asks: {"asked": answered re-asks, "named": named again}; never in the headline
    pool_info: dict = None      # answer pool on: {"reused", "answers", "collected", "oldest"} for the report's date line

    def reason_counts(self) -> dict:
        """{'ok': n, '<reason>': n, ...}: reason codes only, no text."""
        return dict(Counter("ok" if o["ok"] else o["reason"] for o in self.outcomes))


def run_audit(niche, city, target, roster_names, providers, n_prompts=30, repeats=3, seed=0,
              signals=None, target_reviews=None, competitor_reviews=None, max_errors=10, real_cap_usd=None,
              fail_fast_after=None, seeded=None, records_out=None, citation_opener=None, prompts=None,
              register_unavailable=False):
    """fail_fast_after: after this many permanent provider errors in the run, remaining questions are not asked
    and are recorded as ok=False with reason SKIPPED.
    seeded: {(engine, prompt_text, repeat): Answer} served instead of asking. An answer whose usage has
    "reused": True was stored by an earlier run (costs nothing now); any other seeded answer (a pilot answer) was
    paid for in this run and counts as spend.
    A spend_cap ProviderError (the guard refusing the next call) or real usage over real_cap_usd ends the whole
    run at once and sets result.stopped; the answers so far are kept.
    records_out: a list that receives every record as it is made, so a caller still has the answers collected so far
    when an unexpected exception ends the run."""
    has_register = bool(niche.npi_taxonomy) and not register_unavailable
    roster_names = list(roster_names)        # names (str) or RosterEntry objects
    if target not in [getattr(r, "name", r) for r in roster_names]:
        roster_names.append(target)
    prompts = list(prompts) if prompts else generate_prompts(niche, city, n_prompts, seed)   # prompts: test mode only
    asked = question_phrases(prompts)       # a "name" that is a phrase of our own questions is left out (parse.py)
    records = records_out if records_out is not None else []
    errors, cost_m, real_m, outcomes = [], 0, 0, []        # money in whole micro-dollars (aicore.meter.micros)
    stopped_info, reused, calls = None, 0, 0
    seeded = seeded or {}
    done = set()
    # Round-robin: for each repeat, for each question, for each engine. A spend-cap stop then leaves every engine with
    # about the same number of answers instead of the later engines with only their pilot answer.
    st = {prov.name: {"errors": 0, "stopped": False, "permanent": 0} for prov in providers}
    for r in range(repeats):
        for pi, p in enumerate(prompts, 1):
            for prov in providers:
                ps = st[prov.name]
                if ps["stopped"]:
                    continue
                if fail_fast_after and ps["permanent"] >= fail_fast_after:
                    outcomes.append({"provider": prov.name, "prompt_no": pi, "run": r, "ok": False,
                                     "reason": SKIPPED, "category": SKIPPED})
                    continue
                ans = seeded.get((prov.name, p.text, r))
                if ans is None:
                    calls += 1
                    try:
                        ans = prov.ask(p.text, city=city, run=r)
                    except ProviderError as e:
                        if getattr(e, "reason", "") == "spend_cap":
                            d = getattr(e, "details", None) or {}
                            stopped_info = {"reason": "spend_cap", "engine": prov.name, "spent_usd": d.get("spent", usd(real_m)),
                                            "cap_usd": d.get("cap", real_cap_usd), "next_call_usd": d.get("next"),
                                            "answers_kept": len(records)}
                            errors.append(f"{prov.name}: spend_cap")
                            break
                        errors.append(f"{prov.name}: {e}")
                        outcomes.append({"provider": prov.name, "prompt_no": pi, "run": r, "ok": False,
                                         "reason": getattr(e, "reason", "error"),
                                         "category": getattr(e, "category", getattr(e, "reason", "error"))})
                        ps["permanent"] += bool(getattr(e, "permanent", False))
                        ps["errors"] += 1
                        if ps["errors"] >= max_errors:    # stop this provider entirely
                            ps["stopped"] = True
                        continue
                if (ans.usage or {}).get("reused"):
                    reused += 1
                else:
                    cost_m += micros(ans.cost_usd)
                    real_m += micros((ans.usage or {}).get("cost_usd", 0.0))
                try:
                    mentions = drop_question_phrases(find_mentions(ans.text, roster_names, city=city), asked)
                except Exception:       # a malformed answer must not stop the run
                    errors.append(f"{prov.name}: parse_error")
                    outcomes.append({"provider": prov.name, "prompt_no": pi, "run": r, "ok": False,
                                     "reason": "parse_error"})
                    mentions = None
                if mentions is not None:
                    outcomes.append({"provider": prov.name, "prompt_no": pi, "run": r, "ok": True, "reason": ""})
                    records.append((ans, mentions, p.intent))
                    done.add((prov.name, p.text, r))
                if real_cap_usd is not None and real_m > micros(real_cap_usd):   # backstop: the guard should stop first
                    stopped_info = {"reason": "spend_cap", "engine": prov.name, "spent_usd": usd(real_m),
                                    "cap_usd": real_cap_usd, "next_call_usd": None, "answers_kept": len(records),
                                    "backstop": True}
                    break
            if stopped_info:
                break
        if stopped_info:
            break
    if stopped_info:
        # a stop before an engine was reached: its pilot answer (paid for, valid) still counts toward the partial report's N
        intents = {q.text: q.intent for q in prompts}
        for (eng, text, r), ans in seeded.items():
            if (eng, text, r) in done or text not in intents or (ans.usage or {}).get("reused") or not (ans.text or "").strip():
                continue
            try:
                records.append((ans, drop_question_phrases(find_mentions(ans.text, roster_names, city=city), asked), intents[text]))
            except Exception:
                errors.append(f"{eng}: parse_error")
    sc = score_audit(target, records)
    evidence = build_evidence(records, target, citation_opener)
    findings = build_findings(sc, niche, signals, target_reviews, competitor_reviews,
                              others=other_businesses(records, target), evidence=evidence,
                              records=records, target=target, city=city)
    return AuditResult(niche, city, target, prompts, records, sc, findings, errors, usd(cost_m), has_register, outcomes,
                       stopped_info, reused, calls, evidence, register_unavailable)


def saved_answer(x, model="", usage=None):
    """One saved answer dict (answers.json item) -> Answer. Mentions are NOT stored here: callers re-parse."""
    from .providers.base import Answer
    ans = Answer(x["provider"], model, x["prompt"], x["text"], x.get("citations", []), x["mode"], 0.0,
                 x.get("repeat", 0), usage or {})
    if x.get("round") == 2:         # an adaptive confirmation answer: kept in answers.json, never in the headline
        ans.round = 2
    return ans


def result_from_saved(niche, city, target, raw_answers, roster_names, citation_opener=None, run_findings=True):
    """Rebuild an AuditResult from saved answers (no new queries). Blank answers stay in `records` (they are
    disclosed) and are left out of every count."""
    from .prompts import Prompt
    names = list(roster_names)               # names (str) or RosterEntry objects
    has_register = bool(niche.npi_taxonomy)
    if target not in [getattr(r, "name", r) for r in names]:
        names.append(target)
    records = []
    asked = question_phrases({x["prompt"] for x in raw_answers})
    for x in raw_answers:
        ans = saved_answer(x)
        records.append((ans, drop_question_phrases(find_mentions(ans.text, names, city=city), asked), x["intent"]))
    sc = score_audit(target, records)
    prompts = []
    for x in raw_answers:
        p = Prompt(x["prompt"], x["intent"])
        if p not in prompts:
            prompts.append(p)
    evidence = build_evidence(records, target, citation_opener)
    return AuditResult(niche, city, target, prompts, records, sc,
                       build_findings(sc, niche, others=other_businesses(records, target), evidence=evidence,
                                      records=records if run_findings else None, target=target,
                                      site_note=run_findings), [], 0.0,
                       has_register, evidence=evidence)
