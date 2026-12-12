"""The run engine: weekly AI visibility runs per location, by plan, with scaling spend caps.

Trigger: POST /cron/tick with header X-Cron-Secret (env GHL_CRON_SECRET), called by an outside scheduler (nothing
in this process calls it). A tick does due work only and is safe to repeat: every run has a unique (location, key)
claimed before any call is made.
Run keys: "install" (right after install) and "YYYY-Www" (ISO week, UTC; the week starts Monday 00:00 UTC).
Pro and trial locations run every week (only if installed before that week started). Free locations run once
the UTC date reaches (date of the latest run, manual or scheduled) + 7 x every_weeks days (GHL_FREE_EVERY_WEEKS,
default 2); a Free location with no run yet keeps the calendar rule (Monday ordinal // 7) % every_weeks == 0.
Never a double run. Old claims such as "2026-12-01" stay in run_claims and never collide with the new keys.

What a run covers comes from tiers.py (engines and prompt count per plan); this is the only place it is enforced.
Storage: the shared Store (store.get_store()). Its run_claims table makes the (location, key) claim atomic;
every call's cost is written to the spend table, and the caps read spend back from there. Locations are dicts:
  {id, agency_id, name, category, city, plan: "free"|"pro"|"trial"|"paid", installed_at: ISO UTC, active: bool}

AI calls go through CALLERS[engine](prompt, location) -> {"text": str, "sources": [url]}; tests replace them.
Ideas reused from ai-visibility-check/engine/aivis (not imported, files untouched): list/bold candidate
extraction (parse.py), 'best X in Y' prompt phrasing (prompts.py), per-call price table (config.py).
"""
import hmac, json, re, threading, urllib.parse, urllib.request
from datetime import datetime, timedelta, timezone

import config
import store
import tiers

MAX_PROMPTS = 10
EXCERPT_CHARS = 300
ENGINES = tiers.ALL_ENGINES          # global order: openai, gemini, anthropic, perplexity

# Flat USD per call, search included. Defaults, sources and arithmetic: config.PRICE_DEFAULTS (public list prices
# checked 4 Dec 2026). Each is overridable with GHL_PRICE_<ENGINE>_USD; read them through price_of().
# Reconcile with each provider's billing after the first live week.
PRICE_PER_CALL_USD = dict(config.PRICE_DEFAULTS)
MODELS = {"openai": "gpt-4o-mini", "gemini": "gemini-3.5-flash-lite", "anthropic": "claude-haiku-5-5",
          "perplexity": "fast"}           # perplexity: Agent API effort level, not a model id

_lock = threading.RLock()


# ---------- prompts ----------
def default_prompts(location):
    cat = (location.get("category") or "").strip().lower()
    city = (location.get("city") or "").strip()
    if not cat or not city:
        return []
    t = [f"best {cat} in {city}", f"top-rated {cat} in {city}", f"who is the best {cat} in {city}?",
         f"can you recommend a good {cat} in {city}?", f"most trusted {cat} near me in {city}",
         f"{cat} in {city} with the best reviews", f"affordable {cat} in {city}",
         f"I just moved to {city}. Which {cat} should I go to?", f"compare the best {cat} in {city}",
         f"{cat} open now in {city}"]
    return t[:MAX_PROMPTS]


def prompt_items(location):
    """[(prompt_id, text)]: the location's own prompts, else the defaults with negative ids (never stored)."""
    custom = store.get_store().list_prompts(location["id"])
    if custom:
        return [(p["id"], p["text"]) for p in custom][:MAX_PROMPTS]
    return [(-i, t) for i, t in enumerate(default_prompts(location), 1)]


def prompts_for(location):
    return [t for _, t in prompt_items(location)]


# ---------- parsing ----------
_LEAD = re.compile(r"^\s*(?:\d+[.)]|[-*•–]|#{1,4})\s+")
_BOLD = re.compile(r"\*\*([^*]{2,80})\*\*")
_URL = re.compile(r"https?://[^\s)\]>\"']+")
_SUFFIX = re.compile(r"\b(llc|inc|pllc|pc|ltd|co|corp|llp|the)\b")


def _norm(s):
    s = _SUFFIX.sub(" ", s.lower().replace("&", " and "))
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9' ]+", " ", s)).strip()


def _candidates(text):
    out, seen = [], set()
    for line in text.splitlines():
        found = _BOLD.findall(line) or ([_LEAD.sub("", line)] if _LEAD.match(line) else [])
        for c in found:
            c = re.split(r"\s+[–—-]\s+|:\s|\s\(|\s\|\s", c.strip().strip("*_`\"' "), maxsplit=1)[0].strip("*_`\"'.:; ")
            n = _norm(c)
            if n and len(n) >= 3 and len(n.split()) <= 9 and n not in seen:
                seen.add(n)
                out.append(c)
    return out


def parse_answer(text, business_name, sources=()):
    """-> {mentioned, position, list_size, competitors, sources, excerpt}. Only a 300-char excerpt is kept.

    list_size: how many candidate names the answer lists (the business included when ranked), never below
    position; None when the answer lists no names."""
    text = text or ""
    me = _norm(business_name or "")
    cands = _candidates(text)
    position, comps = None, []
    for i, c in enumerate(cands, 1):
        n = _norm(c)
        if me and (n == me or me in n or (len(n) >= 5 and n in me)):
            position = position or i
        else:
            comps.append(c)
    mentioned = position is not None or bool(me and len(me) >= 3 and f" {me} " in f" {_norm(text)} ")
    urls = list(dict.fromkeys(list(sources or []) + _URL.findall(text)))[:10]
    low = text.lower()
    idx = low.find((business_name or "").lower()) if mentioned and business_name else -1
    start = max(0, idx - 100) if idx >= 0 else 0
    list_size = max(len(cands), position or 0) or None
    return {"mentioned": mentioned, "position": position, "list_size": list_size, "competitors": comps[:10], "sources": urls,
            "excerpt": text[start:start + EXCERPT_CHARS]}


# ---------- engines (real HTTP; tests replace CALLERS) ----------
def _post(url, payload, headers):
    headers = {"User-Agent": config.USER_AGENT, **headers}
    req = urllib.request.Request(url, data=json.dumps(payload).encode(), headers=headers, method="POST")
    with urllib.request.urlopen(req, timeout=60) as r:       # errors are caught by the caller, never echoed
        return json.loads(r.read().decode())


def _call_openai(prompt, loc):
    d = _post("https://api.openai.com/v1/responses",
              {"model": MODELS["openai"], "input": prompt, "max_output_tokens": 700,
               "tools": [{"type": "web_search", "search_context_size": "low",
                          "user_location": {"type": "approximate", "country": "US", "city": loc.get("city", "")}}]},
              {"Authorization": "Bearer " + config.get()["OPENAI_API_KEY"], "Content-Type": "application/json"})
    text, urls = "", []
    for item in d.get("output", []):
        for c in item.get("content", []) or []:
            if c.get("type") == "output_text":
                text += c.get("text", "")
                urls += [a["url"] for a in c.get("annotations", []) if a.get("url")]
    return {"text": text, "sources": urls}


def _call_anthropic(prompt, loc):
    d = _post("https://api.anthropic.com/v1/messages",
              {"model": MODELS["anthropic"], "max_tokens": 700, "messages": [{"role": "user", "content": prompt}],
               "tools": [{"type": "web_search_20250305", "name": "web_search", "max_uses": 1}]},
              {"x-api-key": config.get()["ANTHROPIC_API_KEY"], "anthropic-version": "2023-06-01",
               "content-type": "application/json"})
    text, urls = "", []
    for b in d.get("content", []):
        if b.get("type") == "text":
            text += b.get("text", "")
            urls += [c["url"] for c in b.get("citations", []) or [] if c.get("url")]
    return {"text": text, "sources": urls}


PERPLEXITY_URL = "https://api.perplexity.ai/v1/agent"     # Agent API (replaces Sonar chat/completions, 403 since Dec 2026)


def perplexity_request(prompt):
    """Agent API body. effort "fast" is Perplexity's documented replacement for sonar / sonar-pro; web search is
    on by default for it. max_output_tokens keeps the old 700 cap; store=false keeps the answer off their servers."""
    return {"effort": MODELS["perplexity"], "input": prompt, "max_output_tokens": 700, "store": False}


def parse_perplexity(d):
    """Agent API response -> {"text", "sources", "cost_usd"|absent}.
    Reads output[type=message].content[type=output_text].text and its url_citation annotations, plus
    output[type=search_results].results[].url, and usage.cost.total_cost (USD) when present."""
    text, urls = "", []
    for item in d.get("output") or []:
        kind = item.get("type")
        if kind == "message":
            for c in item.get("content") or []:
                if c.get("type") == "output_text":
                    text += c.get("text", "")
                    urls += [a["url"] for a in c.get("annotations") or [] if a.get("type") == "url_citation" and a.get("url")]
        elif kind == "search_results":
            urls += [r["url"] for r in item.get("results") or [] if r.get("url")]
    out = {"text": text, "sources": list(dict.fromkeys(urls))}
    total = ((d.get("usage") or {}).get("cost") or {}).get("total_cost")
    if isinstance(total, (int, float)) and not isinstance(total, bool) and total >= 0:
        out["cost_usd"] = round(float(total), 6)
    return out


def _call_perplexity(prompt, loc):
    d = _post(PERPLEXITY_URL, perplexity_request(prompt),
              {"Authorization": "Bearer " + config.get()["PERPLEXITY_API_KEY"], "Content-Type": "application/json"})
    return parse_perplexity(d)


def gemini_request(prompt):
    """The request body for Gemini. Plain generateContent: NO tools, never Google Search or Maps grounding
    (grounded results may not be stored or tracked, see store.BLOCKED_ENGINES). Thinking is left at the model's
    default, which for gemini-3.5-flash-lite is minimal."""
    return {"contents": [{"role": "user", "parts": [{"text": prompt}]}],
            "generationConfig": {"maxOutputTokens": 700}}


def _call_gemini(prompt, loc):
    cfg = config.get()
    model = urllib.parse.quote(cfg["GHL_GEMINI_MODEL"], safe="-._")
    d = _post(f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
              gemini_request(prompt), {"x-goog-api-key": cfg["GEMINI_API_KEY"], "Content-Type": "application/json"})
    text = ""
    for cand in (d.get("candidates") or [])[:1]:
        for part in (cand.get("content") or {}).get("parts") or []:
            if not part.get("thought"):
                text += part.get("text", "")
    return {"text": text, "sources": []}


CALLERS = {"openai": _call_openai, "gemini": _call_gemini, "anthropic": _call_anthropic, "perplexity": _call_perplexity}


# ---------- time, caps ----------
def _utc(now=None):
    return (now or datetime.now(timezone.utc)).astimezone(timezone.utc)


def _parse_ts(s):
    d = datetime.fromisoformat(str(s).replace("Z", "+00:00"))
    return d if d.tzinfo else d.replace(tzinfo=timezone.utc)


def week_key(now):
    """The ISO week containing now (UTC) -> ("YYYY-Www", Monday 00:00 UTC of that week)."""
    start = (now - timedelta(days=now.weekday())).replace(hour=0, minute=0, second=0, microsecond=0)
    iso = start.isocalendar()
    return f"{iso[0]}-W{iso[1]:02d}", start


def week_runs(start, every_weeks):
    """True if a location that runs every `every_weeks` weeks gets the week starting at `start`."""
    return (start.toordinal() // 7) % max(1, every_weeks) == 0


def next_run_date(now, every_weeks):
    """Monday (YYYY-MM-DD) of the next eligible week after now's week."""
    _, start = week_key(now)
    for _ in range(max(1, every_weeks)):
        start += timedelta(days=7)
        if week_runs(start, every_weeks):
            break
    return start.strftime("%Y-%m-%d")


def last_run_at(location_id):
    """Start time (UTC) of the location's latest stored run, manual or scheduled, any engine; None if none."""
    ts = [rs[0]["started_at"] for rs in store.get_store().history(location_id, 1).values() if rs]
    return max(_parse_ts(t) for t in ts) if ts else None


def free_due_date(last, every_weeks):
    """Free cadence: the UTC date of the latest run + 7 x every_weeks days."""
    return _utc(last).date() + timedelta(days=7 * max(1, every_weeks))


def next_run(loc, now):
    """The date (YYYY-MM-DD) the scheduler next runs this location, by the same rule tick() uses."""
    now = _utc(now)
    ent = tiers.entitlements(tiers.effective_plan(loc, now))
    last = last_run_at(loc["id"]) if ent["plan"] == "free" else None
    if last is None:
        return next_run_date(now, ent["every_weeks"])
    return max(free_due_date(last, ent["every_weeks"]), now.date()).strftime("%Y-%m-%d")


def month_spend(now, location_id=None):
    """Spend so far in now's UTC month, read from the Store (one location, or the whole app)."""
    return round(store.get_store().spend_total(now.strftime("%Y-%m"), location_id), 6)


def price_of(engine):
    return config.get()["GHL_PRICE_" + engine.upper() + "_USD"]


def caps(loc, now):
    """Budget picture for one location this UTC month, computed fresh from the Store:
    app_cap = min(GHL_MONTHLY_CAP_USD, GHL_FREE_POOL_USD + GHL_PER_LOCATION_CAP_USD x active paid locations)
    where paid = effective plan pro or trial. Free locations also have their own cap and a shared pool."""
    cfg, st = config.get(), store.get_store()
    month = now.strftime("%Y-%m")
    active = [l for l in st.list_locations() if l["active"]]
    plans = {l["id"]: tiers.effective_plan(l, now) for l in active}
    paid = sum(1 for p in plans.values() if p != "free")
    by_loc = st.spend_by_location(month)
    free = tiers.effective_plan(loc, now) == "free"
    return {"plan": "free" if free else "paid",
            "location_cap": cfg["GHL_FREE_LOCATION_CAP_USD" if free else "GHL_PER_LOCATION_CAP_USD"],
            "location_spend": by_loc.get(loc["id"], 0.0),
            "pool_cap": cfg["GHL_FREE_POOL_USD"] if free else None,
            "pool_spend": sum(v for k, v in by_loc.items() if plans.get(k) == "free"),
            "app_cap": min(cfg["GHL_MONTHLY_CAP_USD"], cfg["GHL_FREE_POOL_USD"] + cfg["GHL_PER_LOCATION_CAP_USD"] * paid),
            "app_spend": st.spend_total(month)}


def over_cap(loc, now, cost):
    """True if one more call costing `cost` would cross the location cap, the Free pool (Free only) or the app cap."""
    c, eps = caps(loc, now), 1e-9
    return (c["location_spend"] + cost > c["location_cap"] + eps
            or (c["pool_cap"] is not None and c["pool_spend"] + cost > c["pool_cap"] + eps)
            or c["app_spend"] + cost > c["app_cap"] + eps)


def cost_of_full_run(n_prompts, engine):
    return round(n_prompts * price_of(engine), 6)


# ---------- the run ----------
def execute_run(loc, key, now):
    """Claim (location, key) atomically, then call each configured engine. None if nothing was started."""
    st = store.get_store()
    ent = tiers.entitlements(tiers.effective_plan(loc, now))
    items = prompt_items(loc)[:ent["max_prompts"]]          # the rest stay saved for an upgrade
    if not items or not st.claim_run(loc["id"], key):
        return None
    cfg = config.get()
    run = {"location_id": loc["id"], "key": key, "started_at": now.isoformat(), "status": "running", "engines": {}}
    day, capped, total = now.strftime("%Y-%m-%d"), False, 0.0
    for eng in ent["engines"]:
        if not cfg[eng.upper() + "_API_KEY"]:
            run["engines"][eng] = {"status": config.NOT_CONFIGURED}
            continue
        status, answers, cost = "ok", [], 0.0
        for pid, p in items:
            price = price_of(eng)
            if over_cap(loc, now, price):              # checked BEFORE the call
                capped = True
                status = "cap_reached"
                break
            try:
                ans = CALLERS[eng](p, loc)
                parsed = parse_answer(ans.get("text", ""), loc.get("name", ""), ans.get("sources", ()))
                answers.append({"prompt_id": pid, **parsed})   # parsed has no full text: only a 300-char excerpt
                real = ans.get("cost_usd")             # the provider's own figure, when the response carries one
                spent = real if isinstance(real, (int, float)) and not isinstance(real, bool) and real >= 0 else price
            except Exception as e:                      # never echo the message: it could carry request details
                code = getattr(e, "code", None)
                print(f"engine {eng} failed: {type(e).__name__}" + (f" http {code}" if isinstance(code, int) else ""), flush=True)
                status = "failed"                       # this engine stops for the run; the others carry on
                break
            if spent:
                st.add_spend(day, eng, spent, loc["id"])
                cost += spent
        if answers or cost:
            st.add_run(loc["id"], eng, status="done" if status == "ok" else status, cost_usd=cost,
                       started_at=now.isoformat(), answers=answers)
        run["engines"][eng] = {"status": status, "answers": len(answers)}
        total += cost
        if capped:
            break
    if not any(e.get("answers") for e in run["engines"].values()) and not total:
        st.release_run(loc["id"], key)                  # nothing was written: the week's (or install) run is not lost
    run["status"] = "cap_reached" if capped else "complete"
    run["cost_usd"] = round(total, 6)
    return run


def _allowed(locs, now, plan, limit):
    """Ids of locations with this effective plan inside the per-agency limit (oldest installs first)."""
    allowed, per_agency = set(), {}
    for l in sorted(locs, key=lambda x: (str(x.get("installed_at", "")), str(x["id"]))):
        if tiers.effective_plan(l, now) == plan:
            n = per_agency.get(l.get("agency_id"), 0)
            if n < limit:
                per_agency[l.get("agency_id")] = n + 1
                allowed.add(l["id"])
    return allowed


def _trial_allowed(locs, now=None):
    """Ids of effective-trial locations inside GHL_TRIAL_MAX_LOCATIONS per agency (oldest installs first)."""
    return _allowed(locs, _utc(now), "trial", config.get()["GHL_TRIAL_MAX_LOCATIONS"])


def _free_allowed(locs, now=None):
    """Ids of effective-free locations inside GHL_FREE_MAX_LOCATIONS per agency (oldest installs first)."""
    return _allowed(locs, _utc(now), "free", config.get()["GHL_FREE_MAX_LOCATIONS"])


def limit_reason(loc, locs, now):
    """"trial_limit" / "free_limit" if this location is outside its plan's per-agency limit, else None."""
    plan = tiers.effective_plan(loc, now)
    if plan == "trial" and loc["id"] not in _trial_allowed(locs, now):
        return "trial_limit"
    if plan == "free" and loc["id"] not in _free_allowed(locs, now):
        return "free_limit"
    return None


def run_now(location_id, now=None):
    """On-demand run for one location, at most one per UTC day. -> {"started": bool, "reason"?, "status"?}."""
    now = _utc(now)
    st = store.get_store()
    loc = st.get_location(location_id)
    if not loc or not loc["active"]:
        return {"started": False, "reason": "not_installed"}
    with _lock:
        reason = limit_reason(loc, [l for l in st.list_locations() if l["active"]], now)
        if reason:
            return {"started": False, "reason": reason}
        if not prompt_items(loc):
            return {"started": False, "reason": "no_prompts"}
        run = execute_run(loc, "manual-" + now.strftime("%Y-%m-%d"), now)
    if run is None:
        return {"started": False, "reason": "already_ran_today"}
    return {"started": True, "status": run["status"], "cost_usd": run["cost_usd"]}


def tick(now=None):
    """Do due work only. Returns a summary; repeating it within the same week starts nothing new.
    Each active location gets one "install" run, then one run per ISO week (Free: when free_due_date is reached), as its plan allows."""
    now = _utc(now)
    out = {"enabled": config.get()["GHL_APP_ENABLED"], "started": [], "skipped_trial": [], "skipped_free": []}
    if not out["enabled"]:
        return out
    st = store.get_store()
    with _lock:
        locs = [l for l in st.list_locations() if l["active"]]
        wkey, wstart = week_key(now)
        for l in locs:
            reason = limit_reason(l, locs, now)
            if reason:
                out["skipped_trial" if reason == "trial_limit" else "skipped_free"].append(l["id"])
                continue
            ent = tiers.entitlements(tiers.effective_plan(l, now))
            last = last_run_at(l["id"]) if ent["plan"] == "free" else None
            if not st.has_run(l["id"], "install"):
                key = "install"
            elif last is not None:                     # Free: latest run + every_weeks weeks
                if now.date() < free_due_date(last, ent["every_weeks"]) or st.has_run(l["id"], wkey):
                    continue
                key = wkey
            elif (_parse_ts(l["installed_at"]) < wstart and week_runs(wstart, ent["every_weeks"])
                  and not st.has_run(l["id"], wkey)):
                key = wkey
            else:
                continue
            run = execute_run(l, key, now)
            if run:
                out["started"].append({"location_id": l["id"], "key": key, "status": run["status"],
                                       "cost_usd": run["cost_usd"]})
    if tiers.v11_enabled():                            # Pro v1.1: events and monthly reports; absent when the flag is off
        import v11
        out["v11"] = v11.after_tick(now)
    return out


# ---------- route ----------
def handle_tick(req):
    secret = config.get()["GHL_CRON_SECRET"]
    given = req.headers.get("X-Cron-Secret", "") if req.headers else ""
    if not secret or not hmac.compare_digest(secret.encode(), given.encode()):
        return 401, {"error": {"code": "unauthorized", "message": "Missing or wrong cron secret", "details": {}}}
    return 200, tick()


def register(routes):
    """routes maps (METHOD, path) -> handler(req) -> (status, json-able dict)."""
    routes[("POST", "/cron/tick")] = handle_tick
