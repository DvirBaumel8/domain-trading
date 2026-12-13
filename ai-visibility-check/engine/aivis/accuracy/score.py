"""D5: answers -> cells -> counts, re-ask selection, the correction list and the headline.
ChatGPT (openai) and Claude are COUNTED. Gemini (memory-only) is computed and shown but never enters a count, the re-ask
selection or the order of the correction list. evaluate() asks through Provider objects handed to it (nothing else)."""
import re
from dataclasses import dataclass, field

from .. import config
from ..providers.base import ProviderError
from . import matcher as M
from . import texts
from .facts import DAYS, Facts
from .parse import Parsed, parse_answer
from .plan import QUESTION_IDS, Question, build_plan, reask_prompt

ENGINES = ("openai", "claude", "gemini")          # display order
COUNTED = ("openai", "claude")
CORRECTABLE = ("phone", "address", "website") + tuple("hours_" + d for d in DAYS)


@dataclass
class AnswerRecord:
    engine: str
    qid: str
    ask: int                    # 1 or 2
    text: str
    citations: list
    parsed: Parsed
    cells: dict                 # fact -> Cell, this answer alone


@dataclass
class Result:
    engine: str
    fact: str
    cell: M.Cell
    qid: str
    confirmation: str = ""      # "confirmed" | "asked_once" | "answers_changed" | ""
    citations: list = field(default_factory=list)


@dataclass
class Evaluation:
    facts: Facts
    asked_at: str
    plan: list
    answers: dict               # (engine, qid, ask) -> AnswerRecord
    results: dict               # (engine, fact) -> Result
    counts: dict
    reasks: list                # [(engine, qid)] asked a second time
    corrections: list
    calls: int = 0

    @property
    def headline(self):
        return texts.headline(self.counts, self.asked_at)

    @property
    def notice(self):
        return texts.notice(self.asked_at)

    def table(self) -> dict:
        """{engine: {fact: status}} for tests and fixtures."""
        out = {}
        for (e, f), r in self.results.items():
            out.setdefault(e, {})[f] = r.cell.status
        return out


def facts_of(facts: Facts, q: Question) -> list:
    """The cell keys one question answers."""
    if q.id == "q1":
        return ["phone", "address"]
    if q.id == "q2":
        return ["hours_" + d for d in DAYS]
    if q.id == "q3":
        return ["hours_" + DAYS[q.weekday]]
    return (["website"] if facts.website else []) + [f"service_{i + 1}" for i in range(len(facts.services))]


def fact_order(facts: Facts) -> list:
    return ["phone", "address"] + ["hours_" + d for d in DAYS] + (["website"] if facts.website else []) + \
        [f"service_{i + 1}" for i in range(len(facts.services))]


def _uniform(keys, status, note, quote=""):
    return {k: M.Cell(status, "", note, quote) for k in keys}


def _window(text: str, pattern) -> str:
    m = re.search(pattern, text)
    return text[max(0, m.start() - 80): m.end() + 80].strip() if m else ""


def cells_for_answer(facts: Facts, q: Question, parsed) -> dict:
    """Every cell of one answer. parsed None = no answer received."""
    keys = facts_of(facts, q)
    if parsed is None:
        return _uniform(keys, M.COULD_NOT_TELL, texts.NOTE_NO_ANSWER)
    if not parsed.entity_ok:
        return _uniform(keys, M.COULD_NOT_TELL, texts.NOTE_OTHER_BUSINESS, parsed.prose[:300])
    f = parsed.facts
    out = {}
    if not parsed.has_block:                    # phone and website only, from the prose; a mismatch is never Differs
        out = _uniform(keys, M.COULD_NOT_TELL, texts.NOTE_NO_BLOCK)
        prose = parsed.prose
        if "phone" in keys:
            c = M.match_phone(facts.phone, _window(prose, M._PHONE) or prose)
            out["phone"] = c if c.status != M.DIFFERS else M.Cell(M.COULD_NOT_TELL, c.said, texts.NOTE_NO_BLOCK, c.quote)
        if "website" in keys:
            c = M.match_website(facts.website, _window(prose, M._URL) or prose)
            out["website"] = c if c.status != M.DIFFERS else M.Cell(M.COULD_NOT_TELL, c.said, texts.NOTE_NO_BLOCK, c.quote)
        return out
    for k in keys:
        if k == "phone":
            out[k] = M.match_phone(facts.phone, f.get("phone", ""))
        elif k == "address":
            out[k] = M.match_address(facts.street, facts.city, facts.zip, f.get("address", ""))
        elif k == "website":
            out[k] = M.match_website(facts.website, f.get("website", ""))
        elif k.startswith("hours_"):
            i = DAYS.index(k[6:])
            said = f.get(k, "")
            if not said and q.id == "q3" and re.match(r"\s*no\b", f.get("open_" + k[6:], ""), re.I):
                said = "closed"
            out[k] = M.match_hours(None if facts.hours[i] is None else facts.hours_text(i), said)
        else:
            i = int(k.split("_")[1]) - 1
            out[k] = M.match_service(facts.services[i], f.get("services_offered", ""))
    return out


def count_results(results: dict, counted=COUNTED) -> dict:
    c = {"R": 0, "D": 0, "N": 0, "T": 0}
    key = {M.RIGHT: "R", M.DIFFERS: "D", M.NOT_STATED: "N", M.COULD_NOT_TELL: "T"}
    for (e, _), r in results.items():
        if e in counted:
            c[key[r.cell.status]] += 1
    c["C"] = c["R"] + c["D"] + c["N"] + c["T"]
    return c


def select_reasks(unit_cells: dict, unit_sure: dict, limit=None) -> list:
    """The units (engine, question id) to ask again: ChatGPT and Claude only, at least one DIFFERS cell, a sure parse; the
    most Differs first (ties by engine order, then question id); at most `limit` (ACCURACY_CONFIRM_MAX)."""
    limit = config.ACCURACY_CONFIRM_MAX if limit is None else limit
    cand = []
    for (e, qid), cells in unit_cells.items():
        n = sum(c.status == M.DIFFERS for c in cells.values())
        if e in COUNTED and n and unit_sure.get((e, qid)):
            cand.append((-n, ENGINES.index(e), QUESTION_IDS.index(qid), e, qid))
    return [(e, qid) for _, _, _, e, qid in sorted(cand)[:limit]]


def resolve_pair(first: M.Cell, second):
    """(cell, confirmation) for one fact of one unit after the confirmation round. second None = not asked again."""
    if first.status != M.DIFFERS:
        return first, ""
    if second is None:
        return M.Cell(M.DIFFERS, first.said, texts.NOTE_ASKED_ONCE, first.quote), "asked_once"
    if second.status == M.DIFFERS:
        return M.Cell(M.DIFFERS, first.said, texts.NOTE_CONFIRMED, first.quote), "confirmed"
    quotes = " | ".join(q for q in (first.quote, second.quote or second.said) if q)
    return M.Cell(M.COULD_NOT_TELL, first.said, texts.NOTE_CHANGED, quotes), "answers_changed"


def correction_list(facts: Facts, results: dict) -> list:
    """'Where to correct it': one entry per fact that Differs on a counted engine; none when D = 0. Ordered by the number of
    counted-engine Differs answers that cite a page, then the number of counted engines that Differ, then fact order."""
    order = fact_order(facts)
    out = []
    for fact in order:
        if fact not in CORRECTABLE:
            continue
        hits = [r for e in COUNTED if (r := results.get((e, fact))) and r.cell.status == M.DIFFERS]
        if not hits:
            continue
        pages = []
        for r in hits:
            pages += [u for u in r.citations if u not in pages]
        out.append({"fact": fact, "engines": [r.engine for r in hits], "citing": sum(bool(r.citations) for r in hits),
                    "pages": pages, "text": texts.CORRECT_ITEM, "links": list(texts.OFFICIAL_PAGES)})
    out.sort(key=lambda x: (-x["citing"], -len(x["engines"]), order.index(x["fact"])))
    return out


def evaluate(facts: Facts, order_id: str, providers: dict, asked_at: str, plan=None, reask_max=None) -> Evaluation:
    """Ask every question once on every provider, re-ask per select_reasks, and build the cells. A ProviderError is an
    unanswered question (never 'Not stated'). `asked_at` is the stored ask time (ISO 8601), never the render clock."""
    plan = plan or build_plan(facts, order_id)
    engines = [e for e in ENGINES if e in providers]
    answers, calls = {}, 0

    def ask(engine, q, n):
        nonlocal calls
        calls += 1
        try:
            a = providers[engine].ask(q.text if n == 1 else reask_prompt(q), city=facts.city, run=n - 1)
        except ProviderError:
            return None
        cites = [] if engine == "gemini" else a.citations
        parsed = parse_answer(a.text, cites, facts.business_name, facts.city_name)
        rec = AnswerRecord(engine, q.id, n, a.text, parsed.citations, parsed, cells_for_answer(facts, q, parsed))
        answers[(engine, q.id, n)] = rec
        return rec

    by_id = {q.id: q for q in plan}
    for e in engines:
        for q in plan:
            if ask(e, q, 1) is None:
                answers[(e, q.id, 1)] = AnswerRecord(e, q.id, 1, "", [], None, cells_for_answer(facts, q, None))
    unit_cells = {(e, q.id): answers[(e, q.id, 1)].cells for e in engines for q in plan}
    unit_sure = {k: bool(answers[(k[0], k[1], 1)].parsed and answers[(k[0], k[1], 1)].parsed.sure) for k in unit_cells}
    reasks = select_reasks(unit_cells, unit_sure, reask_max)
    asked_twice = []
    for e, qid in reasks:
        if ask(e, by_id[qid], 2) is not None:
            asked_twice.append((e, qid))

    per_q = {}
    for e in engines:
        for q in plan:
            first = answers[(e, q.id, 1)]
            second = answers.get((e, q.id, 2))
            for fact, c1 in first.cells.items():
                c2 = second.cells.get(fact) if second else None
                cell, conf = resolve_pair(c1, c2)
                cites = list(first.citations)
                if second:
                    cites += [u for u in second.citations if u not in cites]
                per_q[(e, q.id, fact)] = Result(e, fact, cell, q.id, conf, cites[:8])
    results = {}
    for e in engines:
        for fact in fact_order(facts):
            mine = [per_q[(e, q.id, fact)] for q in plan if (e, q.id, fact) in per_q]
            if len(mine) == 2:                 # the open-check weekday: Q2 and Q3 read the same fact
                a, b = mine
                cell = M.reconcile_open_check(a.cell, b.cell)
                conf = "asked_once" if "asked_once" in (a.confirmation, b.confirmation) else (a.confirmation or b.confirmation)
                if cell.status == M.DIFFERS:
                    cell = M.Cell(M.DIFFERS, cell.said, texts.NOTE_CONFIRMED if conf == "confirmed" else texts.NOTE_ASKED_ONCE, cell.quote)
                results[(e, fact)] = Result(e, fact, cell, "q2+q3", conf, list(dict.fromkeys(a.citations + b.citations))[:8])
            elif mine:
                results[(e, fact)] = mine[0]
    counts = count_results(results)
    corrections = correction_list(facts, results) if counts["D"] > 0 else []
    return Evaluation(facts, asked_at, plan, answers, results, counts, asked_twice, corrections, calls)
