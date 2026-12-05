"""Workflow events (Pro v1.1), computed from stored run history only: no AI call.

evaluate(location_id, now) compares each engine's latest completed run with that engine's previous completed run
and stores an event once per change (events table, unique event_key = type + engine + question + the two run ids), so
evaluating the same history again fires nothing. Three event types:
  share_drop        named share (named answers / answers) fell by at least GHL_EVENT_DROP_POINTS points (default 20)
  competitor_ahead  for one question and engine, a watched competitor, or one never seen in earlier answers, is now
                    listed ahead of the business (or the business is not listed) and was not ahead in the previous run
  first_named       the business is named for the first time (once per business, ever)
Only a latest check from the last 8 days is considered, so switching the flag on never replays old history.
Delivery: deliver_pending() posts each stored event to the target URLs a workflow trigger subscribed
(trigger_subscriptions); the exact HighLevel wire format is deferred (see docs in the PR), so DELIVER is injectable.
"""
import hashlib, hmac, json, threading, urllib.parse, urllib.request
from datetime import timedelta

import config
import report
import runs
import store

FRESH_DAYS = 8
TYPES = ("share_drop", "competitor_ahead", "first_named")
TRIGGER_KEYS = {"share_drop": "ai_share_dropped", "competitor_ahead": "ai_competitor_ahead", "first_named": "ai_first_named"}
ALLOWED_HOSTS = ("leadconnectorhq.com", "gohighlevel.com")


def target_allowed(url):
    p = urllib.parse.urlsplit(str(url))
    h = (p.hostname or "").lower()
    return p.scheme == "https" and not p.username and any(h == d or h.endswith("." + d) for d in ALLOWED_HOSTS)


def _post(url, body):
    raw = json.dumps(body).encode()
    headers = {"Content-Type": "application/json", "User-Agent": config.USER_AGENT}
    secret = config.get()["GHL_EVENT_SIGNING_SECRET"]
    if secret:                  # optional: HMAC-SHA256 of the exact body bytes, hex
        headers["X-Event-Signature"] = "sha256=" + hmac.new(secret.encode(), raw, hashlib.sha256).hexdigest()
    req = urllib.request.Request(url, data=raw, method="POST", headers=headers)
    with urllib.request.urlopen(req, timeout=15) as r:
        return r.status


DELIVER = _post             # tests replace this


def _full_position(answer, j):
    """1-based position in the whole list of the competitor at index j of answer["competitors"]."""
    pos = answer.get("position")
    return j + 1 if not pos or j + 1 < pos else j + 2


def _ahead(answer):
    """{normalized competitor: its position} for competitors listed ahead of the business (all, if it is not listed)."""
    pos = answer.get("position")
    out = {}
    for j, c in enumerate(answer.get("competitors") or []):
        p = _full_position(answer, j)
        if not pos or p < pos:
            out.setdefault(runs._norm(c), (c, p))
    return out


def _done(runs_):
    return [r for r in runs_ if r["status"] == "done" and r["answers"]]


def _rate(run):
    return sum(1 for a in run["answers"] if a["mentioned"]) / len(run["answers"])


def evaluate(location_id, now):
    """Store new events for one location; returns the list of events that were new (empty when nothing changed)."""
    st = store.get_store()
    loc = st.get_location(location_id)
    if not loc or not loc["active"]:
        return []
    full = {e: _done(rs) for e, rs in st.history(location_id, store.KEEP_RUNS).items()}
    hist = {e: rs for e, rs in full.items() if len(rs) >= 2}
    if not hist:
        return []
    latest_at = max(rs[0]["started_at"] for rs in hist.values())
    try:
        if now - runs._parse_ts(latest_at) > timedelta(days=FRESH_DAYS):
            return []
    except ValueError:
        return []
    texts = dict(runs.prompt_items(loc))
    brand = st.get_brand(location_id) or {}
    watched = {runs._norm(w) for w in brand.get("watch") or []} - {""}
    drop = config.get()["GHL_EVENT_DROP_POINTS"]
    link = report.report_link(location_id)
    base = {"business": {"name": loc["name"], "city": loc["city"], "website": loc["website"]}, "link": link,
            "detected_at": now.isoformat()}
    new = []

    def fire(type_, key, detail):
        payload = {**base, "type": type_, "trigger": TRIGGER_KEYS[type_], **detail}
        if st.add_event(location_id, f"{type_}|{key}", type_, payload):
            new.append({"type": type_, **payload})

    seen_before = {}
    for e, rs in hist.items():
        for r in rs[1:]:
            for a in r["answers"]:
                for c in a["competitors"]:
                    seen_before.setdefault(runs._norm(c), r["started_at"])
    for eng, rs in hist.items():
        cur, prev = rs[0], rs[1]
        q = lambda a: texts.get(a["prompt_id"], f"Question {abs(a['prompt_id'])}")  # noqa: E731
        # (a) named share fell
        before, after = _rate(prev) * 100, _rate(cur) * 100
        if before - after >= drop:
            lost = [q(a) for a in cur["answers"] if not a["mentioned"] and any(
                b["prompt_id"] == a["prompt_id"] and b["mentioned"] for b in prev["answers"])]
            fire("share_drop", f"{eng}|{prev['run_id']}|{cur['run_id']}",
                 {"engine": eng, "engine_label": report.LABELS.get(eng, eng), "question": lost[0] if lost else "",
                  "questions_lost": lost[:5], "previous": {"named_share_pct": round(before), "run_at": prev["started_at"]},
                  "new": {"named_share_pct": round(after), "run_at": cur["started_at"]}, "drop_points": round(before - after),
                  "threshold_points": drop})
        # (b) a watched or newly seen competitor is now ahead
        old = {a["prompt_id"]: a for a in prev["answers"]}
        for a in cur["answers"]:
            was = _ahead(old[a["prompt_id"]]) if a["prompt_id"] in old else {}
            for n, (name, pos) in _ahead(a).items():
                if n in was or not n:
                    continue
                is_watched, is_new = n in watched, n not in seen_before
                if not (is_watched or is_new):
                    continue
                fire("competitor_ahead", f"{eng}|{a['prompt_id']}|{n}|{prev['run_id']}|{cur['run_id']}",
                     {"engine": eng, "engine_label": report.LABELS.get(eng, eng), "question": q(a), "competitor": name,
                      "competitor_watched": is_watched, "competitor_newly_seen": is_new and not is_watched,
                      "previous": {"business_position": old[a["prompt_id"]].get("position") if a["prompt_id"] in old else None,
                                   "competitor_ahead": False},
                      "new": {"business_position": a.get("position"), "competitor_position": pos, "competitor_ahead": True}})
    # (c) named for the first time (only while no history has been pruned)
    if all(len(rs) < store.KEEP_RUNS for rs in full.values()):
        latest_named = [(eng, a, rs[0]) for eng, rs in hist.items() for a in rs[0]["answers"] if a["mentioned"]]
        earlier = any(a["mentioned"] for rs in hist.values() for r in rs[1:] for a in r["answers"])
        if latest_named and not earlier:
            eng, a, run = latest_named[0]
            fire("first_named", "once",
                 {"engine": eng, "engine_label": report.LABELS.get(eng, eng), "question": texts.get(a["prompt_id"], ""),
                  "engines_naming": sorted({x[0] for x in latest_named}), "previous": {"named": False},
                  "new": {"named": True, "position": a.get("position"), "run_at": run["started_at"]}})
    return new


_deliver_lock = threading.Lock()


def deliver_pending(now):
    """Post stored events (at most 7 days old) to the subscribed workflow targets. Returns the number completed.
    One caller at a time (overlapping ticks queue up and then find nothing pending), and each target is remembered per
    event, so a target that already got an event is never posted to again; a failed target is retried on a later tick."""
    with _deliver_lock:
        st, n = store.get_store(), 0
        for ev in st.list_events(pending=True):
            try:
                if now - runs._parse_ts(ev["created_at"]) > timedelta(days=7):
                    continue
            except ValueError:
                continue
            key = TRIGGER_KEYS[ev["type"]]
            urls = list(dict.fromkeys(s["target_url"] for s in st.list_subscriptions(ev["location_id"])
                                      if s["trigger_key"] == key and target_allowed(s["target_url"])))
            got = set(ev["delivered_to"])
            for u in urls:
                if u in got:
                    continue
                try:
                    DELIVER(u, {"event_id": ev["id"], **ev["payload"]})
                except Exception as e:
                    print(f"event delivery failed: {type(e).__name__}", flush=True)
                    continue
                st.mark_target_delivered(ev["id"], u)
                got.add(u)
            if urls and all(u in got for u in urls):
                st.mark_delivered(ev["id"])
                n += 1
        return n
