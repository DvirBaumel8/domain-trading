"""Workflow action "Check AI visibility" (Pro v1.1). Behind GHL_PRO_V11_ENABLED; not registered in the live listing.

check(location_id, data, now) asks the plan's configured engines 1-3 customer questions through runs.CALLERS (tests
replace them, so no live engine is ever called) and returns the fields a workflow can use:
  named, position, top_competitor, named_share (percent), share_basis ("history_average" | "this_run"),
  watched_competitors_named, answers_checked, link.
Caps are the existing Pro ones: one action run takes the same one-per-UTC-day slot as "Run now" (claim key
manual-YYYY-MM-DD, so a second call that day is rejected with already_ran_today), and every call is checked against the
spend caps (runs.over_cap) before it is made and recorded in the spend table. The full answers are kept in
action_results, behind a signed link; nothing is written to the run history, so the page and report are unchanged.
"""
import re

import config
import report
import runs
import store
import tiers

MAX_QUESTIONS, MAX_QUESTION_CHARS = 3, 300


class ActionError(Exception):
    def __init__(self, code, message, status):
        super().__init__(message)
        self.code, self.status = code, status


def _list(v):
    if isinstance(v, str):
        v = re.split(r"[\n,]", v)
    return [" ".join(str(x).split()) for x in (v or []) if str(x).strip()]


def parse_input(data, loc):
    """-> (name, city, website, questions, watch) from the workflow's field values; blanks fall back to the stored business."""
    d = data if isinstance(data, dict) else {}
    qs = _list(d.get("questions")) if d.get("questions") else []
    qs += [str(d[k]).strip() for k in ("question_1", "question_2", "question_3") if str(d.get(k) or "").strip()]
    qs = list(dict.fromkeys(q for q in qs if q))
    if not 1 <= len(qs) <= MAX_QUESTIONS:
        raise ActionError("invalid_questions", "Give between 1 and 3 customer questions.", 400)
    if any(len(q) > MAX_QUESTION_CHARS for q in qs):
        raise ActionError("invalid_questions", f"Each question is at most {MAX_QUESTION_CHARS} characters.", 400)
    name = " ".join(str(d.get("business_name") or loc["name"] or "").split())[:120]
    if not name:
        raise ActionError("invalid_business", "A business name is required.", 400)
    return (name, " ".join(str(d.get("city") or loc["city"] or "").split())[:80],
            str(d.get("website") or loc["website"] or "").strip()[:200], qs, _list(d.get("competitors"))[:10])


def check(location_id, data, now):
    st = store.get_store()
    loc = st.get_location(location_id)
    if not loc or not loc["active"]:
        raise ActionError("not_installed", "This business account is not set up.", 404)
    plan = tiers.effective_plan(loc, now)
    if not tiers.v11_features(plan)["workflow"]:
        raise ActionError("pro_required", "This workflow action is part of the Pro plan.", 403)
    name, city, website, questions, watch = parse_input(data, loc)
    ent = tiers.entitlements(plan)
    engines = [e for e in ent["engines"] if config.status(e) == config.CONFIGURED]
    if not engines:
        raise ActionError("no_engines", "No engine is enabled.", 409)
    if runs.over_cap(loc, now, min(runs.price_of(e) for e in engines)):
        raise ActionError("cap_reached", "The usage limit is reached; try again next month.", 429)
    if not st.claim_run(location_id, "manual-" + now.strftime("%Y-%m-%d")):
        raise ActionError("already_ran_today", "Already ran today. One check is available per day (UTC).", 429)
    target = {**loc, "name": name, "city": city, "website": website}
    rows, day = [], now.strftime("%Y-%m-%d")
    for eng in engines:
        for q in questions:
            price = runs.price_of(eng)
            if runs.over_cap(loc, now, price):
                break
            try:
                ans = runs.CALLERS[eng](q, target)
            except Exception as e:
                print(f"engine {eng} failed: {type(e).__name__}", flush=True)
                break
            parsed = runs.parse_answer(ans.get("text", ""), name, ans.get("sources", ()))
            real = ans.get("cost_usd")
            spent = real if isinstance(real, (int, float)) and not isinstance(real, bool) and real >= 0 else price
            if spent:
                st.add_spend(day, eng, spent, location_id)
            rows.append({"engine": eng, "question": q, **parsed})
    if not rows:
        raise ActionError("no_answers", "No answers could be collected. Try again later.", 503)
    named = [r for r in rows if r["mentioned"]]
    comps = {}
    for r in rows:
        for c in dict.fromkeys(r["competitors"]):
            comps.setdefault(runs._norm(c), [c, 0])[1] += 1
    top = max(comps.values(), key=lambda x: x[1])[0] if comps else ""        # a tie keeps the first name listed
    seen = {runs._norm(w): w for w in watch}
    hit = [seen[n] for n in seen if n and n in comps]
    hist = report.build(location_id)
    this_run = len(named) / len(rows)
    share = hist["share_pct"] if hist else round(100 * this_run)
    result = {"business": name, "city": city, "website": website, "questions": questions,
              "named": bool(named), "position": min((r["position"] for r in named if r["position"]), default=None),
              "top_competitor": top, "named_share": share, "share_basis": "history_average" if hist else "this_run",
              "watched_competitors_named": hit, "answers_checked": len(rows),
              "answers": [{"engine": r["engine"], "question": r["question"], "named": r["mentioned"],
                           "position": r["position"], "list_size": r["list_size"], "competitors": r["competitors"][:5]}
                          for r in rows]}
    rid = st.add_action_result(location_id, result)
    return {**{k: v for k, v in result.items() if k not in ("answers", "questions", "website")},
            "link": report.link("/result", "result", location_id, id=rid), "result_id": rid}
