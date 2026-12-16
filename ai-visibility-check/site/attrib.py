"""CR-dist-1 (AVC attribution): which channel each real outside visitor came from. Counts only, stdlib only.

Switch AVC_ATTRIB=1, which also needs AVC_TRACK=1. Off: no table, no JS path, no header read, nothing counted.
First touch comes from the browser (`assets/attrib.js`, sessionStorage only, no cookie) as one string
`rh|us|um|lp`: referrer host (host only), utm_source, utm_medium, landing path. Each field is checked here and
dropped when it does not fit; nothing is repaired. Rows per UTC day in table `attrib` (same SQLite file as track.py,
written by the same flush), our own and robot traffic counted once per reason in table `attrib_excluded`.
Never stored: IP address, user agent, cookie, email address, business name, referrer path or query.
`record` and `exclude` never raise."""
import datetime, ipaddress, os, re, sqlite3, sys, threading

import _libpath  # noqa: F401
import opslog
import refs
import track

KINDS = track.KINDS
MAX_KEYS_PER_DAY = 3000
TABLE, EX_TABLE = "attrib", "attrib_excluded"
OTHER = ("other", "", "", "", "")           # the key past the daily cap

_FIELD = re.compile(r"[a-z0-9._-]{1,32}")
_HOST = re.compile(r"[a-z0-9.-]{1,80}")
_REF_PREFIXES = ("x-", "apify-", "ghl-", "reddit-", "dir-", "yt-", "ext-")

SELF_UAS = ("avc-smoke", "avc-qa", "github-actions", "render-health", "uptimerobot", "pingdom", "kube-probe")
REASONS = ("bot", "self_ua", "health", "internal", "self_referrer", "rate_limit")

SEARCH = ("google", "bing", "duckduckgo", "yahoo", "brave", "ecosia")
AI_HOSTS = ("chatgpt.com", "perplexity.ai", "claude.ai", "gemini.google.com", "copilot.microsoft.com")
HOST_CLASSES = (("github", ("github.com", "github.io")), ("apify", ("apify.com",)), ("rapidapi", ("rapidapi.com",)),
                ("social", ("x.com", "t.co", "linkedin.com", "reddit.com", "facebook.com")),
                ("dev_blog", ("dev.to", "hashnode.com", "medium.com")))

path_ok = lambda p: False           # noqa: E731  server.py points this at server.beacon_path_ok

_LOCK = threading.Lock()
_MEM = {}                           # (day, channel, rh, us, um, lp) -> {kind: n, "first", "last"}
_EX = {}                            # (day, reason) -> n
_KEYS = {}                          # day -> set of (channel, rh, us, um, lp) seen


def on():
    """AVC_ATTRIB=1 and AVC_TRACK=1, read at request time (exact string '1' each)."""
    return track.enabled() and os.environ.get("AVC_ATTRIB") == "1"


# ------------------------------------------------------------------ first touch
_LOOPBACK_NAMES = ("localhost", "[::1]", "::1")      # kept only so the self-referrer rule can see them


def _host_ok(h):
    return h in _LOOPBACK_NAMES or (bool(_HOST.fullmatch(h)) and "." in h and not h.startswith(".") and ".." not in h)


def parse_ft(raw):
    """'rh|us|um|lp' -> {"rh", "us", "um", "lp"} with every bad field "" (dropped, never repaired)."""
    out = {"rh": "", "us": "", "um": "", "lp": ""}
    if not isinstance(raw, str) or len(raw) > 240:
        return out
    parts = raw.split("|")
    if len(parts) != 4:
        return out
    rh, us, um, lp = (p.strip().lower() for p in parts)
    out["rh"] = rh if _host_ok(rh) else ""
    out["us"] = us if _FIELD.fullmatch(us) else ""
    out["um"] = um if _FIELD.fullmatch(um) else ""
    out["lp"] = lp if lp and len(lp) <= 80 and lp.startswith("/") else ""
    return out


def self_referrer(rh):
    """A test or preview host: localhost, 127.*, ::1, *.onrender.com. Never a first touch."""
    if not rh:
        return False
    if rh == "localhost" or rh.endswith(".onrender.com") or rh == "onrender.com":
        return True
    try:
        ip = ipaddress.ip_address(rh.strip("[]"))
        return ip.is_loopback
    except ValueError:
        return False


def _host_in(h, names):
    return any(h == n or h.endswith("." + n) for n in names)


def host_class(rh):
    if not rh:
        return ""
    if _host_in(rh, AI_HOSTS):              # before search: gemini.google.com is an assistant, not Google search
        return "ai_assistant"
    labels = rh.split(".")
    if any(w in labels for w in SEARCH):
        return "organic_search"
    for name, hosts in HOST_CLASSES:
        if _host_in(rh, hosts):
            return name
    return "referral_other"


def channel(ft, ref=""):
    """First match wins: a valid ref with a campaign prefix, utm_source, the referrer host's class, direct."""
    r = refs.clean_ref(ref)
    if r and any(r.startswith(p) and len(r) > len(p) for p in _REF_PREFIXES):
        return r
    if ft.get("us"):
        return ft["us"]
    return host_class(ft.get("rh", "")) or "direct"


# ------------------------------------------------------------------ recording
def _slot(day, key):
    """The key to count under: itself, or OTHER past the daily cap. Caller holds _LOCK."""
    seen = _KEYS.get(day)
    if seen is None:
        for d in [d for d in _KEYS if d != day]:
            del _KEYS[d]
        seen = _KEYS[day] = _read_keys(day)
    if key in seen:
        return key
    if len(seen) >= MAX_KEYS_PER_DAY:
        return OTHER
    seen.add(key)
    return key


def record(kind, ft="", ref="", own=()):
    """Count one visitor event (the caller has already applied `reason`). `own`: our own host names (a referrer that is
    one of them is internal navigation: the visitor counts, the host is dropped). Off: nothing. Never raises."""
    if not on() or os.environ.get("AIVIS_TEST_MODE") == "1":       # the test instance counts nothing
        return False
    try:
        if kind not in KINDS:
            return False
        f = ft if isinstance(ft, dict) else parse_ft(ft)
        if f["rh"] and f["rh"] in own:     # internal navigation: a real visitor, but not a first touch
            f = {**f, "rh": ""}
        lp = f["lp"] if f["lp"] and path_ok(f["lp"]) else ("other" if f["lp"] else "")
        key = (channel(f, ref), f["rh"], f["us"], f["um"], lp)
        t = int(track.clock())
        day = track.utc_day(t)
        with _LOCK:
            key = _slot(day, key)
            row = _MEM.get((day, *key))
            if row is None:
                row = _MEM[(day, *key)] = {k: 0 for k in KINDS}
                row["first"] = t
            row[kind] += 1
            row["last"] = t
        return True
    except Exception as e:
        opslog.log("attrib_not_recorded", "warning", error=type(e).__name__, message="attrib not recorded: " + type(e).__name__)
        return False


def exclude(reason):
    """Count one excluded hit under its reason. Off: nothing. Never raises."""
    if not on():
        return False
    try:
        if reason not in REASONS:
            return False
        day = track.utc_day()
        with _LOCK:
            _EX[(day, reason)] = _EX.get((day, reason), 0) + 1
        return True
    except Exception:
        return False


def reason(user_agent, internal=False, ref="", ft=None, limited=False):
    """Why this hit is not a visitor, or "" for a visitor. Read for this check only; nothing here is stored."""
    ua = (user_agent or "").strip().lower()
    if ua and any(s in ua for s in SELF_UAS):
        return "self_ua"
    if track.is_bot(user_agent):
        return "bot"
    if internal or track.ref_internal(ref):
        return "internal"
    if limited:
        return "rate_limit"
    f = ft if isinstance(ft, dict) else parse_ft(ft or "")
    if self_referrer(f["rh"]):
        return "self_referrer"
    return ""


def event(kind, user_agent, ft="", ref="", internal=False, limited=False, own=()):
    """One event from a request: counted as a visitor or once as excluded. Off: nothing. Never raises."""
    if not on():
        return False
    try:
        why = reason(user_agent, internal, ref, ft, limited)
        return exclude(why) if why else record(kind, ft, ref, own)
    except Exception:
        return False


# ------------------------------------------------------------------ disk (track.flush calls flush)
_COLS = ", ".join(KINDS)
_KEY_COLS = "day, channel, referrer_host, utm_source, utm_medium, landing"


def _connect():
    con = sqlite3.connect(track.db_path(), timeout=10)
    con.execute(f"CREATE TABLE IF NOT EXISTS {TABLE} (day TEXT NOT NULL, channel TEXT NOT NULL, referrer_host TEXT NOT NULL, "
                "utm_source TEXT NOT NULL, utm_medium TEXT NOT NULL, landing TEXT NOT NULL, "
                + ", ".join(f"{k} INTEGER NOT NULL DEFAULT 0" for k in KINDS)
                + f", first_seen INTEGER NOT NULL, last_seen INTEGER NOT NULL, PRIMARY KEY ({_KEY_COLS}))")
    con.execute(f"CREATE TABLE IF NOT EXISTS {EX_TABLE} (day TEXT NOT NULL, reason TEXT NOT NULL, "
                "n INTEGER NOT NULL DEFAULT 0, PRIMARY KEY (day, reason))")
    return con


def _add(con, rows, ex):
    sets = ", ".join(f"{k}={k}+excluded.{k}" for k in KINDS)
    sql = (f"INSERT INTO {TABLE} ({_KEY_COLS}, {_COLS}, first_seen, last_seen) VALUES (?, ?, ?, ?, ?, ?, "
           + ", ".join("?" * len(KINDS)) + f", ?, ?) ON CONFLICT({_KEY_COLS}) DO UPDATE SET " + sets
           + ", first_seen=MIN(first_seen, excluded.first_seen), last_seen=MAX(last_seen, excluded.last_seen)")
    for key, r in rows.items():
        con.execute(sql, (*key, *[int(r.get(k, 0)) for k in KINDS], int(r["first"]), int(r["last"])))
    for (day, why), n in ex.items():
        con.execute(f"INSERT INTO {EX_TABLE} (day, reason, n) VALUES (?, ?, ?) "
                    "ON CONFLICT(day, reason) DO UPDATE SET n=n+excluded.n", (day, why, int(n)))


def flush():
    """Add the in-memory rows to SQLite. Off, or nothing held: no disk access and no table. Keeps the rows on error."""
    if not on():
        return 0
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
                    _add(con, rows, ex)
            finally:
                con.close()
            return len(rows) + len(ex)
        except Exception as e:
            opslog.log("attrib_flush_failed", "warning", error=type(e).__name__, message="attrib flush failed: " + type(e).__name__)
            with _LOCK:
                for key, r in rows.items():
                    cur = _MEM.get(key)
                    if cur is None:
                        _MEM[key] = r
                    else:
                        for k in KINDS:
                            cur[k] += r[k]
                        cur["first"], cur["last"] = min(cur["first"], r["first"]), max(cur["last"], r["last"])
                for key, n in ex.items():
                    _EX[key] = _EX.get(key, 0) + n
            return 0


def _has_table(con, name):
    return bool(con.execute("SELECT name FROM sqlite_master WHERE name=?", (name,)).fetchone())


def _read_keys(day):
    out = set()
    try:
        if os.path.isfile(track.db_path()):
            con = sqlite3.connect(track.db_path(), timeout=5)
            try:
                if _has_table(con, TABLE):
                    out = {tuple(r) for r in con.execute(
                        f"SELECT channel, referrer_host, utm_source, utm_medium, landing FROM {TABLE} WHERE day=?", (day,))}
            finally:
                con.close()
    except Exception as e:
        opslog.log("attrib_keys_not_read", "warning", error=type(e).__name__, message="attrib keys not read: " + type(e).__name__)
    return out - {OTHER}


def _disk(frm, to):
    rows, ex = {}, {}
    if not os.path.isfile(track.db_path()):
        return rows, ex
    con = sqlite3.connect(track.db_path(), timeout=10)
    try:
        if _has_table(con, TABLE):
            for r in con.execute(f"SELECT {_KEY_COLS}, {_COLS}, first_seen, last_seen FROM {TABLE} WHERE day>=? AND day<=?",
                                 (frm, to)):
                rows[tuple(r[:6])] = {**{k: r[6 + i] for i, k in enumerate(KINDS)}, "first": r[6 + len(KINDS)],
                                      "last": r[7 + len(KINDS)]}
        if _has_table(con, EX_TABLE):
            for day, why, n in con.execute(f"SELECT day, reason, n FROM {EX_TABLE} WHERE day>=? AND day<=?", (frm, to)):
                ex[(day, why)] = n
    finally:
        con.close()
    return rows, ex


def merged(frm, to):
    """(rows, excluded) from disk plus memory, no double count. A disk error reads as nothing stored."""
    with track._IO:
        try:
            rows, ex = _disk(frm, to)
        except Exception as e:
            opslog.log("attrib_read_failed", "warning", error=type(e).__name__, message="attrib read failed: " + type(e).__name__)
            rows, ex = {}, {}
        with _LOCK:
            mem = {k: dict(v) for k, v in _MEM.items() if frm <= k[0] <= to}
            mex = {k: v for k, v in _EX.items() if frm <= k[0] <= to}
    for key, r in mem.items():
        cur = rows.get(key)
        if cur is None:
            rows[key] = r
        else:
            for k in KINDS:
                cur[k] += r[k]
            cur["first"], cur["last"] = min(cur["first"], r["first"]), max(cur["last"], r["last"])
    for key, n in mex.items():
        ex[key] = ex.get(key, 0) + n
    return rows, ex


# ------------------------------------------------------------------ GET /api/stats?by=...
BY = {"channel": ("channel",), "referrer": ("referrer_host",), "utm": ("utm_source", "utm_medium"), "landing": ("landing",)}
_IDX = {"channel": 1, "referrer_host": 2, "utm_source": 3, "utm_medium": 4, "landing": 5}
FIELDS = tuple((n, k) for n, k in track.FIELDS if n in ("page_views", "free_check_starts", "checkout_clicks", "paid_orders"))


def stats(query):
    """-> (status, object). Same dates, 92-day cap and `source` filter (on the channel) as track.stats."""
    by = query.get("by", "")
    if by not in BY:
        return 400, {"ok": False, "error": "by must be channel, referrer, utm or landing"}
    today = datetime.datetime.fromtimestamp(track.clock(), datetime.timezone.utc).date()
    try:
        to = track._date(query["to"]) if "to" in query else today
        frm = track._date(query["from"]) if "from" in query else to - datetime.timedelta(days=6)
    except ValueError:
        return 400, {"ok": False, "error": "from and to must be dates like 2026-12-08"}
    if frm > to or (to - frm).days + 1 > track.MAX_RANGE_DAYS:
        return 400, {"ok": False, "error": f"the range must be 1 to {track.MAX_RANGE_DAYS} days"}
    src = query.get("source", "")
    prefix = src.endswith("*")
    src = src[:-1] if prefix else src
    f, t = frm.isoformat(), to.isoformat()
    rows, ex = merged(f, t)
    cols = BY[by]
    acc, events, attributed = {}, 0, 0
    for key, r in rows.items():
        ch = key[1]
        if src and not (ch.startswith(src) if prefix else ch == src):
            continue
        n = sum(r[k] for _, k in FIELDS)
        events += n
        if ch not in ("direct", "other"):
            attributed += n
        g = tuple(key[_IDX[c]] for c in cols)
        a = acc.setdefault(g, {k: 0 for _, k in FIELDS})
        for _, k in FIELDS:
            a[k] += r[k]
    out = []
    for g in sorted(acc):
        a = acc[g]
        if not any(a.values()):
            continue
        row = dict(zip(cols, g))
        for name, k in FIELDS:
            row[name] = a[k]
        out.append(row)
    by_reason = {}
    for (_, why), n in sorted(ex.items()):
        by_reason[why] = by_reason.get(why, 0) + n
    return 200, {"ok": True, "by": by, "from": f, "to": t, "generated_at": track.iso(track.clock()), "rows": out,
                 "excluded_total": sum(by_reason.values()), "excluded_by_reason": by_reason,
                 "attributed_share": round(attributed / events, 4) if events else 0.0}


# ------------------------------------------------------------------ daily snapshot (called by track.snapshot / restore)
def snapshot_rows(day):
    """The day's rows for analytics/<day>.json key `attrib`, or None when off."""
    if not on():
        return None
    flush()
    rows, ex = _disk(day, day)
    return {"rows": [{"channel": k[1], "referrer_host": k[2], "utm_source": k[3], "utm_medium": k[4], "landing": k[5],
                      **{kk: r[kk] for kk in KINDS}, "first_seen": r["first"], "last_seen": r["last"]}
                     for k, r in sorted(rows.items())],
            "excluded": [{"reason": why, "n": n} for (_, why), n in sorted(ex.items())]}


def restore_day(day, obj):
    """Read the `attrib` key of a snapshot back when this machine has no attrib row for that day. Off: nothing."""
    if not on() or not isinstance(obj, dict):
        return False
    try:
        if any(_disk(day, day)):
            return False
        rows, ex = {}, {}
        for r in obj.get("rows") or []:
            try:
                key = (day, str(r["channel"]), str(r["referrer_host"]), str(r["utm_source"]), str(r["utm_medium"]),
                       str(r["landing"]))
                rows[key] = {**{k: int(r.get(k, 0)) for k in KINDS}, "first": int(r["first_seen"]), "last": int(r["last_seen"])}
            except (KeyError, TypeError, ValueError, AttributeError):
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
                    _add(con, rows, ex)
            finally:
                con.close()
        return True
    except Exception as e:
        opslog.log("attrib_restore_failed", "warning", error=type(e).__name__, message="attrib restore failed: " + type(e).__name__)
        return False


# ------------------------------------------------------------------ Search Console readiness (Part C)
_GSC = re.compile(r"[A-Za-z0-9_-]{20,100}")
_GSC_WARNED = {"done": False}


def gsc_meta(raw):
    """AVC_GSC_VERIFICATION_TOKEN valid: the verification meta in <head> of the page given (the caller passes `/` only).
    Empty: the page unchanged. Bad value: unchanged and one stderr line per process, never the value."""
    tok = os.environ.get("AVC_GSC_VERIFICATION_TOKEN", "")
    if not tok:
        return raw
    if not _GSC.fullmatch(tok):
        if not _GSC_WARNED["done"]:
            _GSC_WARNED["done"] = True
            print("AVC_GSC_VERIFICATION_TOKEN ignored: bad format", file=sys.stderr)
        return raw
    return raw.replace(b"</head>", b'<meta name="google-site-verification" content="' + tok.encode() + b'"></head>', 1)


def reset():
    """Forget everything held in memory (tests only)."""
    with _LOCK:
        _MEM.clear(); _EX.clear(); _KEYS.clear()
    _GSC_WARNED["done"] = False
