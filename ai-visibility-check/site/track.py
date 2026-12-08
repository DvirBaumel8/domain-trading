"""CR-AVC-TRACK: usage counts by UTC day and source tag. Counts only, stdlib only.

Never stored: IP address, user agent, cookie, email address, business name, city, request header.
Counts live in memory under a lock, are added to SQLite (DATA/track.sqlite3) on a timer and at shutdown, and the
previous day is written once to the private orders store (analytics/<day>.json). Behind AVC_TRACK=1 (off otherwise).
`record` never raises."""
import datetime, os, re, sqlite3, sys, threading, time

import refs

KINDS = ("view_raw", "view", "check_start", "check_done", "check_done_email", "checkout_click", "paid_order", "renewal")
FLUSH_SECONDS = 30
MAX_SOURCES_PER_DAY = 2000
BEACON_PER_MINUTE = 30
DB_NAME = "track.sqlite3"

clock = time.time                 # tests replace this
data_dir = lambda: "."            # noqa: E731  server.py points this at its DATA folder

_LOCK = threading.Lock()          # the in-memory counters
_IO = threading.RLock()           # flush, restore and merged reads (so a read never sees a half-done flush)
_MEM = {}                         # (day, source) -> {kind: n, "first": s, "last": s}   (counts not yet on disk)
_SOURCES = {}                     # day -> set of distinct named sources seen that day (not "other", not "direct")
_STATE = {"last_flush": None}
WRITES = {"flushes": 0}           # tests count disk writes with this


def enabled():
    """AVC_TRACK, read at request time: only the exact string '1' turns tracking on."""
    return os.environ.get("AVC_TRACK") == "1"


def db_path():
    return os.path.join(data_dir(), DB_NAME)


def utc_day(t=None):
    return datetime.datetime.fromtimestamp(clock() if t is None else t, datetime.timezone.utc).strftime("%Y-%m-%d")


def iso(sec):
    return datetime.datetime.fromtimestamp(int(sec), datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


# ------------------------------------------------------------------ sources
_EMAIL = re.compile(r"email-[a-z0-9]{10}")       # the contract says a-z2-7, its own example (email-k3m9x2q7ab) has 9: both fit
_E_OLD = re.compile(r"e(0[1-9]|[1-9][0-9])")
_PREFIXES = ("x-", "apify-", "ghl-", "reddit-", "dir-", "yt-")
_NAMES = frozenset(("x", "ghl", "ph", "reddit", "video", "site")) | refs.PV_TAGS


def allowed(ref):
    """True when a normalised, valid ref has an allowed source shape."""
    if not ref:
        return False
    if _EMAIL.fullmatch(ref) or ref in _NAMES or _E_OLD.fullmatch(ref):
        return True
    return any(ref.startswith(p) and len(ref) > len(p) for p in _PREFIXES)


def _read_sources(day):
    out = set()
    try:
        if os.path.isfile(db_path()):
            con = sqlite3.connect(db_path(), timeout=5)
            try:
                out = {r[0] for r in con.execute("SELECT source FROM counts WHERE day=?", (day,))}
            finally:
                con.close()
    except Exception as e:
        print("track sources not read:", type(e).__name__, file=sys.stderr)
    return out - {"other", "direct"}


def source_for(day, ref):
    """direct (no ref), other (valid but not allowed, or past the daily cap), else the ref itself. Caller holds _LOCK."""
    ref = refs.clean_ref(ref)
    if not ref:
        return "direct"
    if not allowed(ref):
        return "other"
    seen = _SOURCES.get(day)
    if seen is None:
        for d in [d for d in _SOURCES if d != day]:     # one day at a time is enough
            del _SOURCES[d]
        seen = _SOURCES[day] = _read_sources(day)
    if ref in seen:
        return ref
    if len(seen) >= MAX_SOURCES_PER_DAY:
        return "other"
    seen.add(ref)
    return ref


# ------------------------------------------------------------------ recording
def record(kind, ref=""):
    """Count one event. Does nothing with the flag off. Never raises, never changes a response."""
    if not enabled():
        return False
    try:
        if kind not in KINDS:
            return False
        t = int(clock())
        day = utc_day(t)
        with _LOCK:
            src = source_for(day, ref)
            row = _MEM.get((day, src))
            if row is None:
                row = _MEM[(day, src)] = {k: 0 for k in KINDS}
                row["first"] = t
            row[kind] += 1
            row["last"] = t
        return True
    except Exception as e:
        print("track not recorded:", type(e).__name__, file=sys.stderr)
        return False


# ------------------------------------------------------------------ bots and the beacon limit
BOT_WORDS = ("bot", "crawl", "spider", "slurp", "headless", "preview", "scan", "curl", "wget", "python", "java",
             "go-http", "okhttp", "libwww", "facebookexternalhit", "slackbot", "twitterbot", "linkedinbot", "whatsapp",
             "telegram", "discord", "bytespider", "gptbot", "claudebot", "perplexity", "ahrefs", "semrush", "safelinks",
             "proofpoint", "mimecast", "barracuda")


def is_bot(user_agent):
    """Read for this check only; never stored."""
    ua = (user_agent or "").strip().lower()
    return not ua or any(w in ua for w in BOT_WORDS)


_RATE = {}
_RATE_LOCK = threading.Lock()


def beacon_limited(ip):
    """True when this client address already sent BEACON_PER_MINUTE beacons in the last minute. Memory only."""
    now = clock()
    with _RATE_LOCK:
        if len(_RATE) > 5000:
            for k in [k for k, v in _RATE.items() if not v or now - v[-1] > 60]:
                del _RATE[k]
        hits = [t for t in _RATE.get(ip, ()) if now - t < 60]
        if len(hits) >= BEACON_PER_MINUTE:
            _RATE[ip] = hits
            return True
        hits.append(now)
        _RATE[ip] = hits
        return False


# ------------------------------------------------------------------ disk
_COLS = ", ".join(KINDS)


def _connect():
    path = db_path()
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    con = sqlite3.connect(path, timeout=10)
    con.execute("CREATE TABLE IF NOT EXISTS counts (day TEXT NOT NULL, source TEXT NOT NULL, "
                + ", ".join(f"{k} INTEGER NOT NULL DEFAULT 0" for k in KINDS)
                + ", first_seen INTEGER NOT NULL, last_seen INTEGER NOT NULL, PRIMARY KEY (day, source))")
    return con


def _add_rows(con, rows):
    """rows: {(day, source): {kind: n, first, last}} added to what is stored."""
    sets = ", ".join(f"{k}={k}+excluded.{k}" for k in KINDS)
    sql = (f"INSERT INTO counts (day, source, {_COLS}, first_seen, last_seen) VALUES (?, ?, "
           + ", ".join("?" * len(KINDS)) + ", ?, ?) ON CONFLICT(day, source) DO UPDATE SET " + sets
           + ", first_seen=MIN(first_seen, excluded.first_seen), last_seen=MAX(last_seen, excluded.last_seen)")
    for (day, src), r in rows.items():
        con.execute(sql, (day, src, *[int(r.get(k, 0)) for k in KINDS], int(r["first"]), int(r["last"])))


def flush():
    """Add the in-memory counts to SQLite. Safe to call at any time; nothing to write means no disk access."""
    with _IO:
        with _LOCK:
            batch = dict(_MEM)
            _MEM.clear()
        _STATE["last_flush"] = clock()
        if not batch:
            return 0
        try:
            con = _connect()
            try:
                with con:
                    _add_rows(con, batch)
            finally:
                con.close()
            WRITES["flushes"] += 1
            return len(batch)
        except Exception as e:                       # keep the counts for the next try
            print("track flush failed:", type(e).__name__, file=sys.stderr)
            with _LOCK:
                for key, r in batch.items():
                    cur = _MEM.get(key)
                    if cur is None:
                        _MEM[key] = r
                    else:
                        for k in KINDS:
                            cur[k] += r.get(k, 0)
                        cur["first"], cur["last"] = min(cur["first"], r["first"]), max(cur["last"], r["last"])
            return 0


def flush_due():
    """Called by the timer thread: flush when FLUSH_SECONDS have passed since the last flush."""
    last = _STATE["last_flush"]
    now = clock()
    if last is None:
        _STATE["last_flush"] = now
        return 0
    if now - last >= FLUSH_SECONDS:
        return flush()
    return 0


def start_flusher():
    def loop():
        while True:
            time.sleep(5)
            try:
                if enabled():
                    flush_due()
            except Exception as e:
                print("track flush step failed:", type(e).__name__, file=sys.stderr)
    threading.Thread(target=loop, daemon=True).start()


def _disk_rows(frm, to):
    out = {}
    if not os.path.isfile(db_path()):
        return out
    con = sqlite3.connect(db_path(), timeout=10)
    try:
        has = con.execute("SELECT name FROM sqlite_master WHERE name='counts'").fetchone()
        if not has:
            return out
        for r in con.execute(f"SELECT day, source, {_COLS}, first_seen, last_seen FROM counts WHERE day>=? AND day<=?", (frm, to)):
            out[(r[0], r[1])] = {**{k: r[2 + i] for i, k in enumerate(KINDS)}, "first": r[2 + len(KINDS)], "last": r[3 + len(KINDS)]}
    finally:
        con.close()
    return out


def merged(frm, to):
    """{(day, source): row} from disk plus memory, no double count. Disk errors read as nothing stored."""
    with _IO:
        try:
            rows = _disk_rows(frm, to)
        except Exception as e:
            print("track read failed:", type(e).__name__, file=sys.stderr)
            rows = {}
        with _LOCK:
            mem = {k: dict(v) for k, v in _MEM.items() if frm <= k[0] <= to}
    for key, r in mem.items():
        cur = rows.get(key)
        if cur is None:
            rows[key] = r
        else:
            for k in KINDS:
                cur[k] += r[k]
            cur["first"], cur["last"] = min(cur["first"], r["first"]), max(cur["last"], r["last"])
    return rows


# ------------------------------------------------------------------ /api/stats
FIELDS = (("page_views", "view"), ("page_views_raw", "view_raw"), ("free_check_starts", "check_start"),
          ("free_check_completions", "check_done"), ("free_check_completions_with_email", "check_done_email"),
          ("checkout_clicks", "checkout_click"), ("paid_orders", "paid_order"), ("renewals", "renewal"))
MAX_RANGE_DAYS = 92
_DAY = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}")


def token_ok(headers):
    """The stats token: Bearer, at least 24 characters, constant-time compare."""
    import hmac
    want = os.environ.get("AVC_STATS_TOKEN", "")
    if len(want) < 24:
        return False
    h = headers.get("Authorization") or ""
    got = h[7:].strip() if h.lower().startswith("bearer ") else ""
    return bool(got) and hmac.compare_digest(got.encode(), want.encode())


def _date(v):
    if not _DAY.fullmatch(v or ""):
        raise ValueError("bad date")
    return datetime.date.fromisoformat(v)


def stats(query):
    """query: {name: first value}. -> (status, object). 400 for a bad date, a range over 92 days or a bad group."""
    today = datetime.datetime.fromtimestamp(clock(), datetime.timezone.utc).date()
    try:
        to = _date(query["to"]) if "to" in query else today
        frm = _date(query["from"]) if "from" in query else to - datetime.timedelta(days=6)
    except ValueError:
        return 400, {"ok": False, "error": "from and to must be dates like 2026-12-08"}
    if frm > to or (to - frm).days + 1 > MAX_RANGE_DAYS:
        return 400, {"ok": False, "error": f"the range must be 1 to {MAX_RANGE_DAYS} days"}
    group = query.get("group", "both")
    if group not in ("day", "source", "both"):
        return 400, {"ok": False, "error": "group must be day, source or both"}
    src = query.get("source", "")
    prefix = src.endswith("*")
    src = src[:-1] if prefix else src
    rows = merged(frm.isoformat(), to.isoformat())
    acc = {}
    for (day, s), r in rows.items():
        if src and not (s.startswith(src) if prefix else s == src):
            continue
        key = (day if group != "source" else "", s if group != "day" else "")
        a = acc.get(key)
        if a is None:
            acc[key] = dict(r)
        else:
            for k in KINDS:
                a[k] += r[k]
            a["first"], a["last"] = min(a["first"], r["first"]), max(a["last"], r["last"])
    out, tot = [], {name: 0 for name, _ in FIELDS}
    for key in sorted(acc):
        r = acc[key]
        if not any(r[k] for k in KINDS):
            continue
        row = {}
        if group != "source":
            row["day"] = key[0]
        if group != "day":
            row["source"] = key[1]
        for name, k in FIELDS:
            row[name] = r[k]
            tot[name] += r[k]
        row["first_seen"], row["last_seen"] = iso(r["first"]), iso(r["last"])
        out.append(row)
    return 200, {"ok": True, "from": frm.isoformat(), "to": to.isoformat(), "generated_at": iso(clock()),
                 "rows": out, "totals": tot}


# ------------------------------------------------------------------ daily snapshot (private orders store)
def snapshot_path(day):
    return f"analytics/{day}.json"


def restore(store):
    """A day that has snapshot but no rows on this machine (VM lost) is read back from the private store."""
    paths = [p for p in store.list_prefix("analytics/") if re.fullmatch(r"analytics/[0-9]{4}-[0-9]{2}-[0-9]{2}\.json", p)]
    for p in sorted(paths):
        day = p[len("analytics/"):-5]
        if _disk_rows(day, day):
            continue
        obj = store.get(p)[0]
        if not isinstance(obj, dict) or obj.get("day") != day:
            continue
        batch = {}
        for r in obj.get("rows", []):
            try:
                batch[(day, str(r["source"]))] = {**{k: int(r.get(k, 0)) for k in KINDS},
                                                  "first": int(r["first_seen"]), "last": int(r["last_seen"])}
            except (KeyError, TypeError, ValueError):
                continue
        if batch:
            with _IO:
                con = _connect()
                try:
                    with con:
                        _add_rows(con, batch)
                finally:
                    con.close()


def snapshot(store):
    """Maintenance step: write the previous UTC day's counts once (create-only). Counts only."""
    if not enabled():
        return False
    restore(store)
    flush()
    day = (datetime.datetime.fromtimestamp(clock(), datetime.timezone.utc).date() - datetime.timedelta(days=1)).isoformat()
    path = snapshot_path(day)
    if store.get(path)[0] is not None:
        return False
    rows = _disk_rows(day, day)
    obj = {"day": day, "rows": [{"source": s, **{k: r[k] for k in KINDS}, "first_seen": r["first"], "last_seen": r["last"]}
                                for (_, s), r in sorted(rows.items())]}
    return bool(store.put(path, obj))


def reset():
    """Forget everything held in memory (tests only)."""
    with _LOCK:
        _MEM.clear()
        _SOURCES.clear()
    with _RATE_LOCK:
        _RATE.clear()
    _STATE["last_flush"] = None
    WRITES["flushes"] = 0
