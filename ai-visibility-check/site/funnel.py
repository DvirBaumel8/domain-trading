"""CR-avc-redesign-analytics-v1 A5: page buckets and a filtered checkout-click count. Counts only, stdlib only.

Switch AVC_FUNNEL=1, which also needs AVC_TRACK=1. Off: no table, no header read, nothing counted, /api/stats unchanged.
Same SQLite file as track.py (DATA/track.sqlite3), written by the same flush; additive tables only:
  funnel_counts   (day, scope, source, name, n)  name = page_<bucket> or checkout_click_filtered; scope human/internal
  funnel_excluded (day, reason, n)               /go/ hits left out of the filtered count, once per reason
The raw `checkout_click` of track.py is never changed. The filtered count uses server-side signals only (user agent,
self user agents, prefetch headers, HEAD, bursts from one daily origin hash). A missing beacon never filters a click.
Never stored: IP address, user agent, header, cookie. The burst window keeps the daily origin hash and hit times in
memory only, and only when origins are on (track.origins_on). `page`, `click` and `hit` never raise."""
import os, sqlite3, threading

import _libpath  # noqa: F401
import opslog
import track

BUCKETS = ("home", "sample", "for", "city", "thanks", "tool", "tool_check", "other")
FILTERED = "checkout_click_filtered"
NAMES = tuple("page_" + b for b in BUCKETS) + (FILTERED,)
REASONS = ("self_ua", "bot", "head", "prefetch", "burst")
TABLE, EX_TABLE = "funnel_counts", "funnel_excluded"

BURST_WINDOW = 10          # seconds
BURST_GO = 3               # /go/ GETs from one origin inside the window (this one included) = a burst
BURST_ANY = 10             # page or /go/ GETs from one origin inside the window (this one included) = a burst
SUSPECT_MIN_RAW = 10       # suspected_bot: at least this many raw page GETs from one origin in a day, and 0 beacon views
MAX_HIT_ORIGINS = 5000

NOTE = ("checkout_clicks and checkout_clicks_filtered count clicks, not people: a reload of a /go/ page counts again. "
        "checkout_clicks_filtered leaves out self user agents, bots, HEAD, prefetch and bursts (server-side signals "
        "only; a missing beacon never filters a click). Polar checkouts and paid orders are separate sources.")

_LOCK = threading.Lock()
_MEM = {}                  # (day, scope, source, name) -> n
_EX = {}                   # (day, reason) -> n
_HITS = {}                 # origin hash -> [(time, is_go)] inside BURST_WINDOW


def on():
    """AVC_FUNNEL=1 and AVC_TRACK=1, read at request time (exact string '1' each); never on the test instance."""
    return track.enabled() and os.environ.get("AVC_FUNNEL") == "1" and os.environ.get("AIVIS_TEST_MODE") != "1"


def bucket(p):
    """The fixed page bucket of a beacon path (already checked by server.beacon_path_ok)."""
    if p == "/":
        return "home"
    if p == "/sample-report.html":
        return "sample"
    if isinstance(p, str) and p.startswith("/for/"):
        return "for"
    if p == "/city" or (isinstance(p, str) and p.startswith("/city/")):
        return "city"
    if p == "/thanks.html":
        return "thanks"
    if p in ("/tools/ai-crawler-check", "/tools/ai-crawler-check/check"):     # the free tool page and its result page
        return "tool" if p == "/tools/ai-crawler-check" else "tool_check"
    return "other"


def _scope(ref, internal):
    return "internal" if track.internal_on() and (internal or track.ref_internal(ref)) else "human"


def _add(scope, ref, name, t):
    day = track.utc_day(t)
    with track._LOCK:                           # the same source rules and daily cap as track.record
        src = track.source_for(day, ref, scope)
    with _LOCK:
        _MEM[(day, scope, src, name)] = _MEM.get((day, scope, src, name), 0) + 1


def page(p, ref="", mark=(False, None)):
    """One beacon view (the caller has already counted it in track) under its page bucket. Off: nothing."""
    if not on():
        return False
    try:
        _add(_scope(ref, mark[0]), ref, "page_" + bucket(p), int(track.clock()))
        return True
    except Exception as e:
        opslog.log("funnel_not_recorded", "warning", error=type(e).__name__, message="funnel not recorded: " + type(e).__name__)
        return False


def hit(origin, go=False):
    """Remember one raw GET (a public page, or /go/ when `go`) of this origin for the burst rule. Origins off: nothing.
    -> (page-or-go GETs, /go/ GETs) of this origin inside the window, this one included."""
    if not on() or not track.origins_on() or not origin or origin[0] in ("none", "other"):
        return 0, 0
    try:
        now = track.clock()
        with _LOCK:
            if len(_HITS) > MAX_HIT_ORIGINS:
                for k in [k for k, v in _HITS.items() if not v or now - v[-1][0] > BURST_WINDOW]:
                    del _HITS[k]
            hits = [h for h in _HITS.get(origin[0], ()) if now - h[0] < BURST_WINDOW]
            hits.append((now, bool(go)))
            _HITS[origin[0]] = hits
            return len(hits), sum(1 for h in hits if h[1])
    except Exception:
        return 0, 0


def prefetch(headers):
    """A browser prefetch or link preview: Purpose / Sec-Purpose / X-Purpose / X-Moz naming prefetch or preview."""
    for name in ("Purpose", "Sec-Purpose", "X-Purpose", "X-Moz"):
        v = str((headers or {}).get(name) or "").lower()
        if "prefetch" in v or "preview" in v:
            return True
    return False


def reason(method, headers, burst=(0, 0)):
    """Why this /go/ hit is left out of the filtered count, or "" when it counts. Read for this check only."""
    import attrib                               # late import: attrib imports track
    ua = str((headers or {}).get("User-Agent") or "").strip().lower()
    if ua and any(s in ua for s in attrib.SELF_UAS):
        return "self_ua"
    if track.is_bot(ua):
        return "bot"
    if method == "HEAD":
        return "head"
    if prefetch(headers):
        return "prefetch"
    if burst[0] >= BURST_ANY or burst[1] >= BURST_GO:
        return "burst"
    return ""


def click(method, headers, ref="", mark=(False, None)):
    """One request to a valid /go/<key> (GET or HEAD): counted as filtered, or once under its reason. The raw
    checkout_click of track.py is not touched here. Off: nothing. Never raises."""
    if not on():
        return False
    try:
        burst = hit(mark[1], go=True) if method == "GET" else (0, 0)
        why = reason(method, headers, burst)
        t = int(track.clock())
        if why:
            with _LOCK:
                key = (track.utc_day(t), why)
                _EX[key] = _EX.get(key, 0) + 1
            return why
        _add(_scope(ref, mark[0]), ref, FILTERED, t)
        return ""
    except Exception as e:
        opslog.log("funnel_not_recorded", "warning", error=type(e).__name__, message="funnel not recorded: " + type(e).__name__)
        return False


# ------------------------------------------------------------------ disk (track.flush calls flush)
def _connect():
    con = sqlite3.connect(track.db_path(), timeout=10)
    con.execute(f"CREATE TABLE IF NOT EXISTS {TABLE} (day TEXT NOT NULL, scope TEXT NOT NULL, source TEXT NOT NULL, "
                "name TEXT NOT NULL, n INTEGER NOT NULL DEFAULT 0, PRIMARY KEY (day, scope, source, name))")
    con.execute(f"CREATE TABLE IF NOT EXISTS {EX_TABLE} (day TEXT NOT NULL, reason TEXT NOT NULL, "
                "n INTEGER NOT NULL DEFAULT 0, PRIMARY KEY (day, reason))")
    return con


def _write(con, rows, ex):
    for key, n in rows.items():
        con.execute(f"INSERT INTO {TABLE} (day, scope, source, name, n) VALUES (?, ?, ?, ?, ?) "
                    "ON CONFLICT(day, scope, source, name) DO UPDATE SET n=n+excluded.n", (*key, int(n)))
    for key, n in ex.items():
        con.execute(f"INSERT INTO {EX_TABLE} (day, reason, n) VALUES (?, ?, ?) "
                    "ON CONFLICT(day, reason) DO UPDATE SET n=n+excluded.n", (*key, int(n)))


def flush():
    """Add the in-memory counts to SQLite. Nothing held: no disk access and no table. Keeps the counts on error."""
    with track._IO:
        with _LOCK:
            rows, ex = dict(_MEM), dict(_EX)
            _MEM.clear(); _EX.clear()
        if not (rows or ex):
            return 0
        try:
            os.makedirs(os.path.dirname(track.db_path()) or ".", exist_ok=True)
            con = _connect()
            try:
                with con:
                    _write(con, rows, ex)
            finally:
                con.close()
            return len(rows) + len(ex)
        except Exception as e:
            opslog.log("funnel_flush_failed", "warning", error=type(e).__name__, message="funnel flush failed: " + type(e).__name__)
            with _LOCK:
                for mem, b in ((_MEM, rows), (_EX, ex)):
                    for key, n in b.items():
                        mem[key] = mem.get(key, 0) + n
            return 0


def _disk(frm, to):
    rows, ex = {}, {}
    if not os.path.isfile(track.db_path()):
        return rows, ex
    con = sqlite3.connect(track.db_path(), timeout=10)
    try:
        names = {r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        if TABLE in names:
            for d, sc, s, name, n in con.execute(f"SELECT day, scope, source, name, n FROM {TABLE} WHERE day>=? AND day<=?",
                                                 (frm, to)):
                rows[(d, sc, s, name)] = n
        if EX_TABLE in names:
            for d, why, n in con.execute(f"SELECT day, reason, n FROM {EX_TABLE} WHERE day>=? AND day<=?", (frm, to)):
                ex[(d, why)] = n
    finally:
        con.close()
    return rows, ex


def merged(frm, to):
    """(rows, excluded) from disk plus memory, no double count. A disk error reads as nothing stored."""
    with track._IO:
        try:
            rows, ex = _disk(frm, to)
        except Exception as e:
            opslog.log("funnel_read_failed", "warning", error=type(e).__name__, message="funnel read failed: " + type(e).__name__)
            rows, ex = {}, {}
        with _LOCK:
            for mem, out in ((_MEM, rows), (_EX, ex)):
                for key, n in mem.items():
                    if frm <= key[0] <= to:
                        out[key] = out.get(key, 0) + n
    return rows, ex


# ------------------------------------------------------------------ /api/stats (new keys only)
def _group(rows, scope, group, src, prefix, names):
    acc = {}
    for (day, sc, s, name), n in rows.items():
        if sc != scope or name not in names or (src and not (s.startswith(src) if prefix else s == src)):
            continue
        key = (day if group != "source" else "", s if group != "day" else "")
        a = acc.setdefault(key, {k: 0 for k in names})
        a[name] += n
    return acc


def _key(key, group):
    return {**({"day": key[0]} if group != "source" else {}), **({"source": key[1]} if group != "day" else {})}


def suspected(frm, to):
    """Origins with SUSPECT_MIN_RAW+ raw page GETs and 0 beacon views on one day (a flag, never a deletion)."""
    if not track.origins_on():
        return {"enabled": False, "rows": []}
    out = []
    for (day, b, o), r in sorted(track.merged_origins(frm, to).items()):
        if b == "human" and o not in ("none", "other") and r["view_raw"] >= SUSPECT_MIN_RAW and r["view"] == 0:
            out.append({"day": day, "origin": o, "page_views_raw": r["view_raw"], "page_views": 0,
                        "checkout_clicks": r["checkout_click"], "reason": "view_raw_without_beacon"})
    return {"enabled": True, "min_page_views_raw": SUSPECT_MIN_RAW, "rows": out}


def stats_keys(frm, to, group, src, prefix, raw_rows):
    """The new /api/stats keys (human scope; `funnel_internal` only with AVC_TRACK_INTERNAL on). `raw_rows`: track's
    merged human rows, so the raw checkout_click sits beside the filtered one. Every old key is left as it is."""
    rows, ex = merged(frm, to)
    pnames = tuple("page_" + b for b in BUCKETS)
    pages, ptot = [], {b: 0 for b in BUCKETS}
    for key, a in sorted(_group(rows, "human", group, src, prefix, pnames).items()):
        if any(a.values()):
            pages.append({**_key(key, group), **{b: a["page_" + b] for b in BUCKETS}})
            for b in BUCKETS:
                ptot[b] += a["page_" + b]
    raw = {}
    for (day, s), r in raw_rows.items():
        if src and not (s.startswith(src) if prefix else s == src):
            continue
        key = (day if group != "source" else "", s if group != "day" else "")
        raw[key] = raw.get(key, 0) + r["checkout_click"]
    filt = {k: a[FILTERED] for k, a in _group(rows, "human", group, src, prefix, (FILTERED,)).items()}
    crow = [{**_key(k, group), "checkout_clicks": raw.get(k, 0), "checkout_clicks_filtered": filt.get(k, 0)}
            for k in sorted(set(raw) | set(filt)) if raw.get(k, 0) or filt.get(k, 0)]
    by_reason = {}
    for (_, why), n in sorted(ex.items()):
        by_reason[why] = by_reason.get(why, 0) + n
    body = {"pages": {"rows": pages, "totals": ptot},
            "checkout_click_filtered": {"rows": crow, "totals": {"checkout_clicks": sum(raw.values()),
                                                                 "checkout_clicks_filtered": sum(filt.values())}},
            "checkout_excluded_by_reason": by_reason,
            "suspected_bot": suspected(frm, to),
            "funnel_note": {"text": NOTE, "internal_excluded": track.internal_on(), "source": "GET /api/stats",
                            "generated_at": track.iso(track.clock())}}
    if track.internal_on():
        itot = {b: 0 for b in BUCKETS}
        for a in _group(rows, "internal", "both", src, prefix, pnames).values():
            for b in BUCKETS:
                itot[b] += a["page_" + b]
        ifilt = sum(a[FILTERED] for a in _group(rows, "internal", "both", src, prefix, (FILTERED,)).values())
        body["funnel_internal"] = {"pages": itot, "checkout_clicks_filtered": ifilt}
    return body


# ------------------------------------------------------------------ daily snapshot (called by track.snapshot / restore)
def snapshot_rows(day):
    """The day's rows for analytics/<day>.json key `funnel`, or None when off."""
    if not on():
        return None
    flush()
    rows, ex = _disk(day, day)
    return {"rows": [{"scope": k[1], "source": k[2], "name": k[3], "n": n} for k, n in sorted(rows.items())],
            "excluded": [{"reason": k[1], "n": n} for k, n in sorted(ex.items())]}


def restore_day(day, obj):
    """Read the `funnel` key of a snapshot back when this machine has no funnel row for that day. Off: nothing."""
    if not on() or not isinstance(obj, dict):
        return False
    try:
        if any(_disk(day, day)):
            return False
        rows, ex = {}, {}
        for r in obj.get("rows") or []:
            try:
                if r["name"] in NAMES and r["scope"] in ("human", "internal"):
                    rows[(day, r["scope"], str(r["source"]), r["name"])] = int(r["n"])
            except (KeyError, TypeError, ValueError):
                continue
        for r in obj.get("excluded") or []:
            try:
                if r["reason"] in REASONS:
                    ex[(day, r["reason"])] = int(r["n"])
            except (KeyError, TypeError, ValueError):
                continue
        if not (rows or ex):
            return False
        with track._IO:
            con = _connect()
            try:
                with con:
                    _write(con, rows, ex)
            finally:
                con.close()
        return True
    except Exception as e:
        opslog.log("funnel_restore_failed", "warning", error=type(e).__name__, message="funnel restore failed: " + type(e).__name__)
        return False


def reset():
    """Forget everything held in memory (tests only)."""
    with _LOCK:
        _MEM.clear(); _EX.clear(); _HITS.clear()

