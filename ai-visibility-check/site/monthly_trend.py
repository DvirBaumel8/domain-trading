"""The trend section of the subscriber page (CR-AVC-FREEMIUM-B2, part T). Pure functions: no network, no engine call, no new
stored file. It reads `reports/<order id>/result.json` of each finished cycle (store.get_text) and keeps only numbers: the
date, the score, per assistant the counts and the stored 95% range, a hash of the question texts, the blank count, and
a set of short hashes of the business names that the answers named (so the page can count new and gone names without ever
holding or printing one). A business name from an AI answer is never shown and never stored here.
"""
import hashlib, html as _html, json, re, threading

import monthly_copy

MEMO_MAX = 500
_MEMO = {}
_LOCK = threading.Lock()
MODE_WORDS = {"web-search": "with web search", "model-memory": "from the model's memory"}
CAVEATS = ("Each re-check asks {n} questions {once} per assistant, so the ranges are wide. A change inside the range is not "
           "proof that anything changed.", "AI answers change from one ask to the next; this is a measurement, not a ranking "
                                           "and not a prediction.")


def reset():
    with _LOCK:
        _MEMO.clear()


def _name(provider):
    return monthly_copy.ENGINE_NAMES.get(provider, str(provider))


def _h(text, n):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:n]


def _parse(text):
    """result.json text -> the numbers kept, or None when anything needed is missing or odd."""
    try:
        d = json.loads(text)
        sc = d["score"]
        score = float(sc["score"])
        provs = {}
        for p in sc["providers"]:
            lo, hi = float(p["ci"][0]), float(p["ci"][1])
            provs[str(p["provider"])] = {"mode": str(p["mode"]), "answers": int(p["answers"]),
                                         "hits": int(p["target_hits"]), "lo": lo, "hi": hi}
        texts = sorted(str(p[0]) for p in d["prompts"])
        others = frozenset(_h(str(c[0]).strip().lower(), 8) for c in (sc.get("competitors") or []))
        if not provs or not 0 <= score <= 100:
            return None
        return {"date": str(d["date"])[:10], "score": score, "providers": provs, "prompts": _h("\n".join(texts), 12),
                "blank": int(sc.get("blank_answers") or 0), "others": others}
    except (ValueError, TypeError, KeyError, IndexError, AttributeError):
        return None


def numbers(store, o):
    """The kept numbers of one finished order (memoised per order in memory), or None."""
    key = (o.get("order_id"), o.get("token"))
    with _LOCK:
        if key in _MEMO:
            return _MEMO[key]
    try:
        text = store.get_text(f"reports/{o.get('order_id')}/result.json")
    except Exception:           # a store hiccup is a "not available" month, never an error page
        return None
    got = _parse(text) if text else None
    if got is not None:
        got["partial"] = bool(o.get("partial"))
        with _LOCK:
            if len(_MEMO) >= MEMO_MAX:
                _MEMO.clear()
            _MEMO[key] = got
    return got


def verdict(now, prev):
    """'more', 'less' or 'same' from the two stored ranges (touching at one point is 'same')."""
    if now["lo"] > prev["hi"]:
        return "more"
    if now["hi"] < prev["lo"]:
        return "less"
    return "same"


def not_comparable(now, prev):
    """The one plain reason the two months cannot be compared, or ""."""
    if now["partial"] or prev["partial"]:
        return "one of these months stopped early because of the spending limit"
    if set(now["providers"]) != set(prev["providers"]):
        return "the two months used different assistants"
    for k in sorted(now["providers"]):
        if now["providers"][k]["mode"] != prev["providers"][k]["mode"]:
            pair = sorted((MODE_WORDS.get(now["providers"][k]["mode"], "in another mode"),
                           MODE_WORDS.get(prev["providers"][k]["mode"], "in another mode")), key=lambda w: w != MODE_WORDS["web-search"])
            return f"{_name(k)} was answered {pair[0]} one month and {pair[1]} the other"
    if now["prompts"] != prev["prompts"]:
        n, _ = monthly_copy.lean()
        return f"the {n} questions changed, so the two months are not directly comparable"
    return ""


def _pct(x):
    return f"{round(max(0.0, min(1.0, x)) * 100)}%"


def _assistants(nums):
    out = []
    for k in sorted(nums["providers"]):
        p = nums["providers"][k]
        out.append(f"{_html.escape(_name(k))}: named in {p['hits']} of {p['answers']} answers "
                   f"(range {_pct(p['lo'])} to {_pct(p['hi'])})")
    return "; ".join(out)


def _row(c, o, nums):
    day = _html.escape((nums or {}).get("date") or str(c.get("paid_at", ""))[:10])
    tok = str(o.get("token", ""))
    link = f' <a href="/r/{_html.escape(tok)}">The report for this month</a>' if re.fullmatch(r"[A-Za-z0-9_-]{22,100}", tok) else ""
    if not nums:
        return f"<tr><td>{day}</td><td colspan=\"2\">numbers not available{link}</td></tr>"
    s = int(round(nums["score"]))
    bar = (f'<div style="background:#e5e7eb;width:120px;height:8px"><div style="background:#2563eb;width:{s * 120 // 100}px;'
           'height:8px"></div></div>')
    return (f"<tr><td>{day}</td><td>Score {s} out of 100{bar}</td><td>{_assistants(nums)}{link}</td></tr>")


def _changes(now, prev):
    n, r = monthly_copy.lean()
    why = not_comparable(now, prev)
    if why:
        return f"<p>These two months cannot be compared: {_html.escape(why)}. The numbers of both are listed above.</p>"
    lines, moved = [], False
    for k in sorted(now["providers"]):
        v, nm = verdict(now["providers"][k], prev["providers"][k]), _html.escape(_name(k))
        if v == "more":
            moved = True; lines.append(f"<li>{nm}: named more often than last month (the ranges do not overlap).</li>")
        elif v == "less":
            moved = True; lines.append(f"<li>{nm}: named less often than last month (the ranges do not overlap).</li>")
        else:
            lines.append(f"<li>{nm}: within normal variation.</li>")
    a, b = now["others"], prev["others"]
    out = ("<h4>What changed since last month</h4><ul>" + "".join(lines) + "</ul>"
           + ("" if moved else "<p>Nothing changed beyond normal variation this month.</p>")
           + f"<p>Other businesses named: {len(a)} this month, {len(b)} last month; {len(a - b)} are new and "
             f"{len(b - a)} no longer appear. The names are in each report.</p>")
    return out + "".join(f'<p class="small">{_html.escape(t.format(n=n, once=monthly_copy.times_text(r)))}</p>' for t in CAVEATS)


def section(store, sub, orders):
    """The 'How your score moved' section. `orders` maps order id -> order record for the cycles of `sub`. Never raises on
    odd stored data: a bad month is a row 'numbers not available'."""
    rows = []
    for c in sub.get("cycles", []):
        o = orders.get(c.get("order_id"))
        if o is None or c.get("state") == "refunded" or o.get("status") != "ready":
            continue
        rows.append((c, o, numbers(store, o)))
    head = "<h3>How your score moved</h3>"
    if not rows:
        return head + "<p>Your first re-check is not finished yet. The first numbers will appear here when it is.</p>"
    if len(rows) == 1:
        c, o, nums = rows[0]
        return (head + "<p>This is your starting point. The next re-check will show what changed.</p>"
                "<table>" + _row(c, o, nums) + "</table>")
    newest = list(reversed(rows))
    shown = newest[:12]
    body = head + "<table>" + "".join(_row(c, o, n) for c, o, n in shown) + "</table>"
    if len(newest) > 12:
        body += f"<p>and {len(newest) - 12} earlier months</p>"
    now, prev = newest[0][2], newest[1][2]
    if now and prev:
        body += _changes(now, prev)
    else:
        body += "<p>The last two months cannot be compared: numbers for one of them are not available.</p>"
    return body
