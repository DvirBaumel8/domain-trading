"""Scores. Position in an AI list is close to meaningless (SparkToro 2026);
we report how OFTEN a business is named across many prompts and repeats."""
import math
from collections import Counter, defaultdict
from dataclasses import dataclass, field

from .parse import normalize


def is_blank(ans) -> bool:
    """An answer with empty or whitespace-only text is not an answer: it is never counted. A saved result keeps no
    text, so it carries the flag in usage (stored=True, blank=True/False)."""
    u = getattr(ans, "usage", None) or {}
    if u.get("stored"):
        return bool(u.get("blank"))
    return not (getattr(ans, "text", "") or "").strip()


def blank_count(records) -> int:
    return sum(1 for a, _, _ in records if is_blank(a))


def wilson(k: int, n: int, z: float = 1.96):
    if n == 0:
        return (0.0, 0.0)
    p = k / n
    d = 1 + z * z / n
    c = p + z * z / (2 * n)
    m = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return (max(0.0, (c - m) / d), min(1.0, (c + m) / d))


@dataclass
class ProviderScore:
    provider: str
    mode: str
    answers: int
    target_hits: int
    rate: float
    ci: tuple
    avg_position: float
    unverified_share: float


@dataclass
class AuditScore:
    target: str
    score: int                    # 0-100
    providers: list
    competitors: list             # [(name, answers_naming_it, share_of_answers)]
    share_of_voice: float
    total_answers: int
    by_intent: dict = field(default_factory=dict)
    blank_answers: int = 0        # empty answers: shown in the report, never in any denominator


def score_audit(target: str, records) -> AuditScore:
    """records: iterable of (Answer, [Mention], intent)."""
    per = defaultdict(lambda: {"n": 0, "hits": 0, "pos": [], "mentions": 0, "unverified": 0, "mode": ""})
    intent_stats = defaultdict(lambda: [0, 0])
    total_mentions = target_mentions = total = 0
    records = list(records)
    blanks = blank_count(records)
    for ans, mentions, intent in records:
        if is_blank(ans):
            continue
        total += 1
        p = per[ans.provider]
        p["n"] += 1
        p["mode"] = ans.mode
        hit = False
        for m in mentions:
            p["mentions"] += 1
            total_mentions += 1
            if not m.verified:
                p["unverified"] += 1
                continue
            if m.roster_name == target:
                hit = True
                target_mentions += 1
                p["pos"].append(m.position)
        intent_stats[intent][1] += 1
        if hit:
            p["hits"] += 1
            intent_stats[intent][0] += 1
    providers = []
    for name, p in sorted(per.items()):
        rate = p["hits"] / p["n"] if p["n"] else 0.0
        providers.append(ProviderScore(name, p["mode"], p["n"], p["hits"], rate, wilson(p["hits"], p["n"]),
                                       (sum(p["pos"]) / len(p["pos"])) if p["pos"] else float("nan"),
                                       (p["unverified"] / p["mentions"]) if p["mentions"] else 0.0))
    score = round(100 * sum(x.rate for x in providers) / len(providers)) if providers else 0
    # one definition of "other businesses" for the KPI, the findings, the HTML table and the PDF list
    competitors = [(n, c, sh) for n, c, sh, _ in other_businesses(records, target)]
    sov = target_mentions / total_mentions if total_mentions else 0.0
    by_intent = {k: (v[0] / v[1] if v[1] else 0.0) for k, v in intent_stats.items()}
    return AuditScore(target, score, providers, competitors, sov, total, by_intent, blanks)


def _tokens(key: str) -> tuple:
    return tuple(key.split())


def _merge_forms(cnt_keys, verified) -> dict:
    """{key: key it merges into}. An unverified short form ('kedefen') merges into the longer unverified form that
    starts with all its tokens ('kedefen air conditioning and plumbing') when it has a distinctive token. The longer
    form that is named most often (then the longer, then the alphabetically first) wins."""
    from .parse import GENERIC_WORDS
    keys = sorted(cnt_keys)
    out = {}
    for k in keys:
        tk = _tokens(k)
        if verified.get(k) or not any(t not in GENERIC_WORDS and len(t) > 1 for t in tk):
            continue
        longer = [o for o in keys if o != k and not verified.get(o) and len(_tokens(o)) > len(tk)
                  and _tokens(o)[:len(tk)] == tk]
        if longer:
            out[k] = sorted(longer, key=lambda o: (-cnt_keys[o], -len(o), o))[0]
    for k in list(out):         # follow chains to the final form
        seen = {k}
        while out[k] in out and out[k] not in seen:
            seen.add(out[k])
            out[k] = out[out[k]]
    return out


def other_businesses(records, target) -> list:
    """The one definition of "other businesses" for the KPI, the findings text, the HTML table, the PDF list and
    score.competitors. Blank answers are not answers: they are left out of every count and of the denominator.

    Every distinct business named in the answers other than the target (after the parser's name filter),
    verified or not, de-duplicated by register name if matched else normalize(raw); a short unverified form and a
    longer one that starts with it count once.
    -> [(label, answers_naming_it, share_of_answers, verified)], most-named first, ties by label.lower() then label."""
    per_answer, label, verified, shorts = [], {}, {}, []
    total = 0
    for ans, mentions, _ in records:
        if is_blank(ans):
            continue
        total += 1
        seen = set()
        shorts.append([(normalize(r), r) for r in getattr(mentions, "short_forms", ())])
        for m in mentions:
            if m.roster_name == target:
                continue
            key = m.roster_name or normalize(m.raw) or m.raw.strip().lower()
            if not key or key in seen:
                continue
            seen.add(key)
            lab = (m.roster_name or m.raw).strip()
            if key not in label or len(lab) > len(label[key]):
                label[key] = lab
            verified[key] = verified.get(key, False) or m.verified
        per_answer.append(seen)
    # a bare form the name filter dropped ('Kedefen') still counts when another answer names the longer business that starts
    # with it ('Kedefen Air Conditioning & Plumbing'); it is then merged into that name below, never counted by itself
    longer = [_tokens(k) for k in {k for s in per_answer for k in s}]
    for seen, forms in zip(per_answer, shorts):
        for k, r in forms:
            tk = _tokens(k)
            if k and k not in seen and any(len(o) > len(tk) and o[:len(tk)] == tk for o in longer):
                seen.add(k)
                label.setdefault(k, r.strip())
                verified.setdefault(k, False)
    raw = Counter(k for s in per_answer for k in s)
    merge = _merge_forms(raw, verified)
    cnt = Counter()
    for s in per_answer:
        cnt.update({merge.get(k, k) for k in s})
    order = sorted(cnt, key=lambda k: (-cnt[k], label[k].lower(), label[k]))
    return [(label[k], cnt[k], cnt[k] / total if total else 0.0, verified[k]) for k in order]


QUESTION_LABEL = {"best": "Best", "service": "Service", "need": "Need", "attribute": "Quality", "comparison": "Compare",
                  "near": "Nearby", "cost": "Price"}


def question_rows(records, target, top=2) -> list:
    """One row per distinct question, in first-asked order:
    {"prompt", "intent", "engines": {provider: (named, answered)}, "others": [top names]}.
    Blank answers count in neither `named` nor `answered`; an engine whose answers were all blank has answered == 0."""
    rows, order = {}, []
    for ans, mentions, intent in records:
        r = rows.get(ans.prompt)
        if r is None:
            r = rows[ans.prompt] = {"prompt": ans.prompt, "intent": intent, "engines": {}, "recs": []}
            order.append(ans.prompt)
        named, answered = r["engines"].get(ans.provider, (0, 0))
        if not is_blank(ans):
            answered += 1
            named += any(m.roster_name == target for m in mentions)
            r["recs"].append((ans, mentions, intent))
        r["engines"][ans.provider] = (named, answered)
    out = []
    for q in order:
        r = rows[q]
        out.append({"prompt": q, "intent": r["intent"], "engines": r["engines"],
                    "others": [o[0] for o in other_businesses(r["recs"], target)[:top]]})
    return out
