"""CR-AVC-TRACK: usage counts by UTC day and source tag. Counts only, stdlib only.

Never stored: IP address, user agent, cookie, email address, business name, city, request header.
Counts live in memory under a lock, are added to SQLite (DATA/track.sqlite3) on a timer and at shutdown, and the
previous day is written once to the private orders store (analytics/<day>.json). Behind AVC_TRACK=1 (off otherwise).
`record` never raises.

CR-AVC-TRACK-INTERNAL (switch AVC_TRACK_INTERNAL=1, off): our own traffic goes to `internal_counts` instead of `counts`, and
each visitor event gets a coarse origin (16 hex chars of a keyed, daily-rotating HMAC of the client address; never the
address) in `origins`. With the switch off none of this runs, and no new table exists."""
import datetime, hashlib, hmac, ipaddress, os, re, sqlite3, threading, time

import _libpath  # noqa: F401
import opslog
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
_IMEM = {}                        # internal bucket: (day, source) -> row (same shape as _MEM)
_OMEM = {}                        # origins: (day, bucket, origin) -> {kind: n, "first", "last", "country"}
_SOURCES = {"human": {}, "internal": {}}     # bucket -> {day: set of distinct named sources seen that day}
_ORIGINS = {}                     # (day, bucket) -> set of distinct origins seen (not "other", not "none")
MAX_ORIGINS_PER_DAY = 1000
INTERNAL_TABLE, ORIGIN_TABLE = "internal_counts", "origins"
_STATE = {"last_flush": None}
WRITES = {"flushes": 0}           # tests count disk writes with this


def enabled():
    """AVC_TRACK, read at request time: only the exact string '1' turns tracking on."""
    return os.environ.get("AVC_TRACK") == "1"


def internal_on():
    """AVC_TRACK_INTERNAL, read at request time: only the exact string '1' (and AVC_TRACK=1) turns it on."""
    return enabled() and os.environ.get("AVC_TRACK_INTERNAL") == "1"


def origin_key():
    k = os.environ.get("AVC_TRACK_ORIGIN_KEY", "")
    return k if len(k) >= 32 else ""


def origins_on():
    return internal_on() and bool(origin_key())


def db_path():
    return os.path.join(data_dir(), DB_NAME)


def utc_day(t=None):
    return datetime.datetime.fromtimestamp(clock() if t is None else t, datetime.timezone.utc).strftime("%Y-%m-%d")


def iso(sec):
    return datetime.datetime.fromtimestamp(int(sec), datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


# ------------------------------------------------------------------ sources
_EMAIL = re.compile(r"email-[a-z0-9]{10}")       # the contract says a-z2-7, its own example (email-k3m9x2q7ab) has 9: both fit
_E_OLD = re.compile(r"e(0[1-9]|[1-9][0-9])")
_PREFIXES = ("x-", "apify-", "ghl-", "reddit-", "dir-", "yt-", "ext-")
_NAMES = frozenset(("x", "ghl", "ph", "reddit", "video", "site")) | refs.PV_TAGS


def allowed(ref):
    """True when a normalised, valid ref has an allowed source shape."""
    if not ref:
        return False
    if _EMAIL.fullmatch(ref) or ref in _NAMES or _E_OLD.fullmatch(ref):
        return True
    return any(ref.startswith(p) and len(ref) > len(p) for p in _PREFIXES)


def _read_sources(day, table="counts"):
    out = set()
    try:
        if os.path.isfile(db_path()):
            con = sqlite3.connect(db_path(), timeout=5)
            try:
                if con.execute("SELECT name FROM sqlite_master WHERE name=?", (table,)).fetchone():
                    out = {r[0] for r in con.execute(f"SELECT source FROM {table} WHERE day=?", (day,))}
            finally:
                con.close()
    except Exception as e:
        opslog.log("track_sources_not_read", "warning", error=type(e).__name__, message="track sources not read: " + type(e).__name__)
    return out - {"other", "direct"}


def source_for(day, ref, bucket="human"):
    """direct (no ref), other (valid but not allowed, or past the daily cap), else the ref itself. Caller holds _LOCK.
    Each bucket has its own set and its own cap, read from its own table."""
    ref = refs.clean_ref(ref)
    if not ref:
        return "direct"
    if not allowed(ref):
        return "other"
    days = _SOURCES[bucket]
    seen = days.get(day)
    if seen is None:
        for d in [d for d in days if d != day]:     # one day at a time is enough
            del days[d]
        seen = days[day] = _read_sources(day, INTERNAL_TABLE if bucket == "internal" else "counts")
    if ref in seen:
        return ref
    if len(seen) >= MAX_SOURCES_PER_DAY:
        return "other"
    seen.add(ref)
    return ref


# ------------------------------------------------------------------ internal traffic and origin
MARKER_HEADER = "X-AVC-Internal"


def marker_ok(headers):
    """The marker header equals AVC_INTERNAL_TOKEN (24+ chars), constant time, header only. Never raises."""
    try:
        tok = os.environ.get("AVC_INTERNAL_TOKEN", "")
        if len(tok) < 24:
            return False
        got = str((headers or {}).get(MARKER_HEADER) or "")
        return hmac.compare_digest(got.encode("utf-8"), tok.encode("utf-8"))
    except Exception:
        return False


def ref_internal(ref):
    """Rule (c): a valid ref starting x-test or x-deploy, or listed in AVC_INTERNAL_REFS."""
    ref = refs.clean_ref(ref)
    if not ref:
        return False
    if ref.startswith(("x-test", "x-deploy")):
        return True
    listed = {refs.clean_ref(p) for p in os.environ.get("AVC_INTERNAL_REFS", "").split(",")}
    return ref in listed - {""}


client_ip = lambda headers, peer: str(peer)   # noqa: E731  server.py points this at its client_ip


def country_of(headers):
    """CF-IPCountry (two upper-case letters, XX unknown) only when the same request has a valid CF-Connecting-IP."""
    try:
        h = headers or {}
        ipaddress.ip_address(str(h.get("CF-Connecting-IP") or "").strip())
        c = str(h.get("CF-IPCountry") or "").strip()
        return c if re.fullmatch(r"[A-Z]{2}", c) and c != "XX" else ""
    except Exception:
        return ""


def origin_of(headers, peer, day=None):
    """-> (16 hex chars, country) or None. The address is used only inside this call."""
    key = origin_key()
    if not key:
        return None
    try:
        ip = client_ip(headers, peer)
        if not ip or ip == "None":
            return None
        msg = "avc-origin|" + (day or utc_day()) + "|" + ip
        return hmac.new(key.encode("utf-8"), msg.encode("utf-8"), hashlib.sha256).hexdigest()[:16], country_of(headers)
    except Exception:
        return None


def mark(headers, peer, bypass=False):
    """-> (internal, origin) for a request that is about to be counted. Switch off: (False, None), nothing is read.
    `bypass`: the caller's own result for the free-check bypass header (POST /api/check only). Rule (c), the ref, is
    applied in `record`. Never raises."""
    if not internal_on():
        return False, None
    try:
        return bool(bypass) or marker_ok(headers), origin_of(headers, peer)
    except Exception:
        return False, None


# ------------------------------------------------------------------ recording
def _bump(row, kind, t):
    row[kind] += 1
    row["last"] = t


def _origin_slot(day, bucket, origin):
    """The origin to count under: itself, or `other` past the daily cap. Caller holds _LOCK."""
    seen = _ORIGINS.get((day, bucket))
    if seen is None:
        for k in [k for k in _ORIGINS if k[0] != day]:
            del _ORIGINS[k]
        seen = _ORIGINS[(day, bucket)] = _read_origins(day, bucket)
    if origin in seen:
        return origin
    if len(seen) >= MAX_ORIGINS_PER_DAY:
        return "other"
    seen.add(origin)
    return origin


def record(kind, ref="", internal=False, origin=None):
    """Count one event. Does nothing with the flag off. Never raises, never changes a response.
    Switch on: an internal event (`internal`, or an internal ref) goes to the internal bucket only; `origin` is
    (hash, country) from `mark`, None counts as origin `none`."""
    if not enabled() or os.environ.get("AIVIS_TEST_MODE") == "1":     # the test instance counts nothing
        return False
    try:
        if kind not in KINDS:
            return False
        t = int(clock())
        day = utc_day(t)
        on = internal_on()
        bucket = "internal" if on and (internal or ref_internal(ref)) else "human"
        mem = _IMEM if bucket == "internal" else _MEM
        with _LOCK:
            src = source_for(day, ref, bucket)
            row = mem.get((day, src))
            if row is None:
                row = mem[(day, src)] = {k: 0 for k in KINDS}
                row["first"] = t
            _bump(row, kind, t)
            if on and origin_key():
                o, country = origin if origin else ("none", "")
                if o != "none":
                    o = _origin_slot(day, bucket, o)
                orow = _OMEM.get((day, bucket, o))
                if orow is None:
                    orow = _OMEM[(day, bucket, o)] = {k: 0 for k in KINDS}
                    orow["first"], orow["country"] = t, country if o not in ("none", "other") else ""
                _bump(orow, kind, t)
        return True
    except Exception as e:
        opslog.log("track_not_recorded", "warning", error=type(e).__name__, message="track not recorded: " + type(e).__name__)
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
_KIND_DDL = ", ".join(f"{k} INTEGER NOT NULL DEFAULT 0" for k in KINDS)


def _connect(extra=False):
    """`extra`: also create the two CR-AVC-TRACK-INTERNAL tables (only callers that hold the switch on pass it)."""
    path = db_path()
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    con = sqlite3.connect(path, timeout=10)
    con.execute("CREATE TABLE IF NOT EXISTS counts (day TEXT NOT NULL, source TEXT NOT NULL, "
                + _KIND_DDL + ", first_seen INTEGER NOT NULL, last_seen INTEGER NOT NULL, PRIMARY KEY (day, source))")
    if extra:
        con.execute(f"CREATE TABLE IF NOT EXISTS {INTERNAL_TABLE} (day TEXT NOT NULL, source TEXT NOT NULL, "
                    + _KIND_DDL + ", first_seen INTEGER NOT NULL, last_seen INTEGER NOT NULL, PRIMARY KEY (day, source))")
        con.execute(f"CREATE TABLE IF NOT EXISTS {ORIGIN_TABLE} (day TEXT NOT NULL, bucket TEXT NOT NULL, origin TEXT NOT NULL, "
                    "country TEXT NOT NULL DEFAULT '', " + _KIND_DDL
                    + ", first_seen INTEGER NOT NULL, last_seen INTEGER NOT NULL, PRIMARY KEY (day, bucket, origin))")
    return con


def _add_rows(con, rows, table="counts"):
    """rows: {(day, source): {kind: n, first, last}} added to what is stored."""
    sets = ", ".join(f"{k}={k}+excluded.{k}" for k in KINDS)
    sql = (f"INSERT INTO {table} (day, source, {_COLS}, first_seen, last_seen) VALUES (?, ?, "
           + ", ".join("?" * len(KINDS)) + ", ?, ?) ON CONFLICT(day, source) DO UPDATE SET " + sets
           + ", first_seen=MIN(first_seen, excluded.first_seen), last_seen=MAX(last_seen, excluded.last_seen)")
    for (day, src), r in rows.items():
        con.execute(sql, (day, src, *[int(r.get(k, 0)) for k in KINDS], int(r["first"]), int(r["last"])))


def _add_origins(con, rows):
    """rows: {(day, bucket, origin): {kind: n, first, last, country}}."""
    sets = ", ".join(f"{k}={k}+excluded.{k}" for k in KINDS)
    sql = (f"INSERT INTO {ORIGIN_TABLE} (day, bucket, origin, country, {_COLS}, first_seen, last_seen) VALUES (?, ?, ?, ?, "
           + ", ".join("?" * len(KINDS)) + ", ?, ?) ON CONFLICT(day, bucket, origin) DO UPDATE SET " + sets
           + ", first_seen=MIN(first_seen, excluded.first_seen), last_seen=MAX(last_seen, excluded.last_seen)")
    for (day, bucket, origin), r in rows.items():
        con.execute(sql, (day, bucket, origin, str(r.get("country", ""))[:2], *[int(r.get(k, 0)) for k in KINDS],
                          int(r["first"]), int(r["last"])))


def _read_origins(day, bucket):
    out = set()
    try:
        if os.path.isfile(db_path()):
            con = sqlite3.connect(db_path(), timeout=5)
            try:
                if con.execute("SELECT name FROM sqlite_master WHERE name=?", (ORIGIN_TABLE,)).fetchone():
                    out = {r[0] for r in con.execute(f"SELECT origin FROM {ORIGIN_TABLE} WHERE day=? AND bucket=?", (day, bucket))}
            finally:
                con.close()
    except Exception as e:
        opslog.log("track_origins_not_read", "warning", error=type(e).__name__, message="track origins not read: " + type(e).__name__)
    return out - {"other", "none"}


def _fold(batch, key, r):
    cur = batch.get(key)
    if cur is None:
        batch[key] = r
    else:
        for k in KINDS:
            cur[k] += r.get(k, 0)
        cur["first"], cur["last"] = min(cur["first"], r["first"]), max(cur["last"], r["last"])


def flush():
    """Add the in-memory counts to SQLite (all tables in one transaction). Safe to call at any time; nothing to write
    means no disk access. Internal and origin counts are written only with the switch on (no new table otherwise)."""
    _attrib().flush()               # CR-dist-1: the attrib rows ride the same timer and shutdown flush (off: nothing)
    _funnel().flush()               # CR-avc-redesign-analytics-v1 A5: same flush; nothing held = no disk access
    with _IO:
        extra = internal_on()
        with _LOCK:
            batch = dict(_MEM)
            _MEM.clear()
            ibatch, obatch = {}, {}
            if extra:
                ibatch, obatch = dict(_IMEM), dict(_OMEM)
                _IMEM.clear(); _OMEM.clear()
        _STATE["last_flush"] = clock()
        if not (batch or ibatch or obatch):
            return 0
        try:
            con = _connect(extra=bool(ibatch or obatch))
            try:
                with con:
                    _add_rows(con, batch)
                    if ibatch:
                        _add_rows(con, ibatch, INTERNAL_TABLE)
                    if obatch:
                        _add_origins(con, obatch)
            finally:
                con.close()
            WRITES["flushes"] += 1
            return len(batch) + len(ibatch) + len(obatch)
        except Exception as e:                       # keep the counts for the next try
            opslog.log("track_flush_failed", "warning", error=type(e).__name__, message="track flush failed: " + type(e).__name__)
            with _LOCK:
                for mem, b in ((_MEM, batch), (_IMEM, ibatch), (_OMEM, obatch)):
                    for key, r in b.items():
                        _fold(mem, key, r)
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
                opslog.log("track_flush_step_failed", "warning", error=type(e).__name__, message="track flush step failed: " + type(e).__name__)
    threading.Thread(target=loop, daemon=True).start()


def _disk_rows(frm, to, table="counts"):
    out = {}
    if not os.path.isfile(db_path()):
        return out
    con = sqlite3.connect(db_path(), timeout=10)
    try:
        has = con.execute("SELECT name FROM sqlite_master WHERE name=?", (table,)).fetchone()
        if not has:
            return out
        for r in con.execute(f"SELECT day, source, {_COLS}, first_seen, last_seen FROM {table} WHERE day>=? AND day<=?", (frm, to)):
            out[(r[0], r[1])] = {**{k: r[2 + i] for i, k in enumerate(KINDS)}, "first": r[2 + len(KINDS)], "last": r[3 + len(KINDS)]}
    finally:
        con.close()
    return out


def _disk_origins(frm, to):
    out = {}
    if not os.path.isfile(db_path()):
        return out
    con = sqlite3.connect(db_path(), timeout=10)
    try:
        if not con.execute("SELECT name FROM sqlite_master WHERE name=?", (ORIGIN_TABLE,)).fetchone():
            return out
        for r in con.execute(f"SELECT day, bucket, origin, country, {_COLS}, first_seen, last_seen FROM {ORIGIN_TABLE} "
                             "WHERE day>=? AND day<=?", (frm, to)):
            out[(r[0], r[1], r[2])] = {**{k: r[4 + i] for i, k in enumerate(KINDS)}, "country": r[3],
                                       "first": r[4 + len(KINDS)], "last": r[5 + len(KINDS)]}
    finally:
        con.close()
    return out


def _merged(frm, to, read, mem_map):
    with _IO:
        try:
            rows = read(frm, to)
        except Exception as e:
            opslog.log("track_read_failed", "warning", error=type(e).__name__, message="track read failed: " + type(e).__name__)
            rows = {}
        with _LOCK:
            mem = {k: dict(v) for k, v in mem_map.items() if frm <= k[0] <= to}
    for key, r in mem.items():
        cur = rows.get(key)
        if cur is None:
            rows[key] = r
        else:
            for k in KINDS:
                cur[k] += r[k]
            cur["first"], cur["last"] = min(cur["first"], r["first"]), max(cur["last"], r["last"])
    return rows


def merged(frm, to):
    """{(day, source): row} from disk plus memory, no double count. Disk errors read as nothing stored."""
    return _merged(frm, to, _disk_rows, _MEM)


def merged_internal(frm, to):
    return _merged(frm, to, lambda f, t: _disk_rows(f, t, INTERNAL_TABLE), _IMEM)


def merged_origins(frm, to):
    return _merged(frm, to, _disk_origins, _OMEM)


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
    f, t = frm.isoformat(), to.isoformat()
    rows = merged(f, t)
    out, tot = _aggregate(rows, group, src, prefix)
    body = {"ok": True, "from": f, "to": t, "generated_at": iso(clock()), "rows": out, "totals": tot}
    if internal_on():           # CR-AVC-TRACK-INTERNAL: three new keys after `totals`; with the switch off none is present
        irows = merged_internal(f, t)
        allr = {}
        for key, r in list(rows.items()) + list(irows.items()):
            _fold(allr, key, dict(r))
        iout, itot = _aggregate(irows, group, src, prefix)
        aout, atot = _aggregate(allr, group, src, prefix)
        body["internal"] = {"rows": iout, "totals": itot}
        body["all"] = {"rows": aout, "totals": atot}
        body["origins"] = _origins_block(f, t)
    if _funnel().on():          # A5, AVC_FUNNEL=1: new keys after the old ones; off: none is present
        body.update(_funnel().stats_keys(f, t, group, src, prefix, rows))
    return 200, body


def _aggregate(rows, group, src, prefix):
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
    return out, tot


def _origins_block(frm, to):
    if not origin_key():
        return {"enabled": False, "rows": []}
    rows = []
    for (day, bucket, origin), r in sorted(merged_origins(frm, to).items()):
        if not any(r[k] for k in KINDS):
            continue
        row = {"day": day, "bucket": bucket, "origin": origin, "country": r.get("country", "")}
        for name, k in FIELDS:
            row[name] = r[k]
        row["first_seen"], row["last_seen"] = iso(r["first"]), iso(r["last"])
        rows.append(row)
    return {"enabled": True, "rows": rows}


# ------------------------------------------------------------------ daily snapshot (private orders store)
def snapshot_path(day):
    return f"analytics/{day}.json"


def _rows_of(items, day):
    batch = {}
    for r in items if isinstance(items, list) else []:
        try:
            batch[(day, str(r["source"]))] = {**{k: int(r.get(k, 0)) for k in KINDS},
                                              "first": int(r["first_seen"]), "last": int(r["last_seen"])}
        except (KeyError, TypeError, ValueError, AttributeError):
            continue
    return batch


def _origin_rows_of(items, day):
    batch = {}
    for r in items if isinstance(items, list) else []:
        try:
            batch[(day, str(r["bucket"]), str(r["origin"]))] = {
                **{k: int(r.get(k, 0)) for k in KINDS}, "country": str(r.get("country", ""))[:2],
                "first": int(r["first_seen"]), "last": int(r["last_seen"])}
        except (KeyError, TypeError, ValueError, AttributeError):
            continue
    return batch


def restore(store):
    """A day that has snapshot but no rows on this machine (VM lost) is read back from the private store.
    Switch on: the day is restored only when none of counts, internal_counts and origins has a row for it, and the three
    are written in one transaction. Switch off: the new snapshot keys are ignored and no new table is created."""
    extra = internal_on()
    paths = [p for p in store.list_prefix("analytics/") if re.fullmatch(r"analytics/[0-9]{4}-[0-9]{2}-[0-9]{2}\.json", p)]
    att = _attrib()
    for p in sorted(paths):
        day = p[len("analytics/"):-5]
        have = _disk_rows(day, day) or (extra and (_disk_rows(day, day, INTERNAL_TABLE) or _disk_origins(day, day)))
        if have and not (att.on() or _funnel().on()):
            continue
        obj = store.get(p)[0]
        if not isinstance(obj, dict) or obj.get("day") != day:
            continue
        att.restore_day(day, obj.get("attrib"))     # CR-dist-1: own check (no attrib row for that day); off: nothing
        _funnel().restore_day(day, obj.get("funnel"))   # A5: own check (no funnel row for that day); off: nothing
        if have:
            continue
        batch = _rows_of(obj.get("rows", []), day)
        ibatch = _rows_of(obj.get("internal_rows", []), day) if extra else {}
        obatch = _origin_rows_of(obj.get("origin_rows", []), day) if extra else {}
        if batch or ibatch or obatch:
            with _IO:
                con = _connect(extra=bool(ibatch or obatch))
                try:
                    with con:
                        _add_rows(con, batch)
                        if ibatch:
                            _add_rows(con, ibatch, INTERNAL_TABLE)
                        if obatch:
                            _add_origins(con, obatch)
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
    if internal_on():
        obj["internal_rows"] = [{"source": s, **{k: r[k] for k in KINDS}, "first_seen": r["first"], "last_seen": r["last"]}
                                for (_, s), r in sorted(_disk_rows(day, day, INTERNAL_TABLE).items())]
        obj["origin_rows"] = [{"bucket": b, "origin": o, "country": r["country"], **{k: r[k] for k in KINDS},
                               "first_seen": r["first"], "last_seen": r["last"]}
                              for (_, b, o), r in sorted(_disk_origins(day, day).items())]
    att = _attrib().snapshot_rows(day)      # CR-dist-1: key `attrib` only with AVC_ATTRIB=1 (restore above ignores it)
    if att is not None:
        obj["attrib"] = att
    fun = _funnel().snapshot_rows(day)      # A5: key `funnel` only with AVC_FUNNEL=1 (restore above ignores it when off)
    if fun is not None:
        obj["funnel"] = fun
    return bool(store.put(path, obj))


def _attrib():
    import attrib                   # late import: attrib imports this module
    return attrib


def _funnel():
    import funnel                   # late import: funnel imports this module
    return funnel


def reset():
    """Forget everything held in memory (tests only)."""
    with _LOCK:
        _MEM.clear()
        _IMEM.clear()
        _OMEM.clear()
        _SOURCES["human"].clear()
        _SOURCES["internal"].clear()
        _ORIGINS.clear()
    with _RATE_LOCK:
        _RATE.clear()
    _STATE["last_flush"] = None
    WRITES["flushes"] = 0
