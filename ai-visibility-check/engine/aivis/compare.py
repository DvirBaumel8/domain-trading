"""Offline comparison of two stored answer sets (`python -m aivis compare --baseline A.json --candidate B.json`).

No network, no keys, no model call. It measures how close a candidate run (a cheaper model, Gemini without search, fewer
questions) is to a baseline: over the businesses named in 5% or more of the counted answers, the mean and worst absolute
difference in share (percentage points), the agreement of the two top-10 lists, and the counted answers per engine.
It reports; a person decides (the exit code is 0).

Input: the anonymised baseline format (`records`: engine, prompt, repeat, blank, named) or an order's answers.json
(provider, prompt, repeat, text, mentions).
"""
import json

SHARE_MIN = 0.05        # a business counts when it is named in this share of the counted answers
TOP = 10


def _rows(data):
    """-> [(engine, prompt key, repeat, named set)] of the COUNTED answers (blank ones are dropped)."""
    if isinstance(data, dict) and "records" in data:
        return [(r["engine"], r["prompt"], int(r.get("repeat", 0)), frozenset(r.get("named") or ()))
                for r in data["records"] if not r.get("blank")]
    if isinstance(data, (list, tuple)):
        out = []
        for x in data:
            if isinstance(x, tuple) and len(x) == 4:        # already a row
                out.append(x)
            elif isinstance(x, dict) and str(x.get("text", "")).strip():
                named = frozenset((m[2] or m[0]).strip().lower() for m in x.get("mentions") or () if (m[2] or m[0]))
                out.append((x["provider"], x["prompt"], int(x.get("repeat", 0)), named))
        return out
    raise ValueError("unknown answer-set format")


def load(path):
    with open(path, encoding="utf-8") as f:
        return _rows(json.load(f))


def shares(rows):
    """{business: share of the counted answers naming it}."""
    total = len(rows)
    cnt = {}
    for _, _, _, named in rows:
        for b in named:
            cnt[b] = cnt.get(b, 0) + 1
    return {b: c / total for b, c in cnt.items()} if total else {}


def businesses(rows, min_share=SHARE_MIN):
    """Businesses named in `min_share` or more of the counted answers of `rows`, sorted by id."""
    return sorted(b for b, s in shares(rows).items() if s >= min_share - 1e-12)


def _top(share, keys, n=TOP):
    return [b for b in sorted(keys, key=lambda b: (-share.get(b, 0.0), b))[:n]]


def counted_by_engine(rows):
    out = {}
    for e, _, _, _ in rows:
        out[e] = out.get(e, 0) + 1
    return dict(sorted(out.items()))


def compare(baseline, candidate, keys_from=None):
    """-> dict. The business set is the baseline's counted answers unless `keys_from` (an answer set) says otherwise,
    so the set comes from the answers being compared as one whole, never from one side by accident. Ties in the top 10
    are ranked by share, then by id. Gaps are in percentage points."""
    base, cand = _rows(baseline), _rows(candidate)
    keys = businesses(_rows(keys_from) if keys_from is not None else base)
    sb, sc = shares(base), shares(cand)
    gaps = [abs(sb.get(b, 0.0) - sc.get(b, 0.0)) * 100 for b in keys]
    topb, topc = _top(sb, keys), _top(sc, keys)
    return {"businesses": len(keys),
            "mean_gap_points": round(sum(gaps) / len(gaps), 2) if gaps else 0.0,
            "worst_gap_points": round(max(gaps), 2) if gaps else 0.0,
            "top10_agreement": len(set(topb) & set(topc)), "top10_of": min(TOP, len(keys)),
            "counted_answers": {"baseline": counted_by_engine(base), "candidate": counted_by_engine(cand)}}


def format_compare(r) -> str:
    c = r["counted_answers"]
    fmt = lambda d: ", ".join(f"{e} {n}" for e, n in d.items()) or "none"
    return "\n".join([
        f"businesses named in {SHARE_MIN:.0%} or more of the baseline's counted answers: {r['businesses']}",
        f"mean absolute difference in share: {r['mean_gap_points']:.2f} points",
        f"worst absolute difference in share: {r['worst_gap_points']:.2f} points",
        f"top-10 agreement: {r['top10_agreement']} of {r['top10_of']}",
        f"counted answers, baseline: {fmt(c['baseline'])}",
        f"counted answers, candidate: {fmt(c['candidate'])}"])
