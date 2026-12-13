"""CR-dist-2 (AVC shareable result and badge). Switch AVC_SHARE=1, default off: every route is the 404 of an unknown path.

A free result stays private. A share is a separate record the visitor makes on purpose, only for a `done` check that named
the business at least once. Kept in the private store as `shares/<id>.json` with exactly FIELDS; never an email, address,
header, ref, lead path, order data, the raw delete token, the answers, other names or citations.
Counting (needs AVC_TRACK=1): share_create, share_view, badge_load and the host of a badge page's Referer, per UTC day,
non-bot only, in table `share_counts` of the same SQLite file as track.py. Stdlib only."""
import datetime, hashlib, hmac, html, os, re, secrets, sqlite3, threading, unicodedata, urllib.parse

import track

FLAG = "AVC_SHARE"
ORIGIN = "https://check.answertrackerai.com"
LABEL = "AI Visibility Check — AnswerTrackerAI"
FIELDS = ("id", "business", "city", "niche_label", "named_in", "answers", "method", "data_date", "created", "delete_sha256")
ID_RE = re.compile(r"[A-Za-z0-9_-]{11}")
TEXT_RE = re.compile(r"[A-Za-z0-9 .,&'-]{2,80}")
PER_ADDRESS_DAY = 5
HOSTS_PER_DAY = 500
COUNT_KINDS = ("share_create", "share_view", "badge_load")
DENY_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "share-deny.txt")
NOTES = {"web-search": "Free quick check: AI output with web search",
         "model-memory": "Free quick check: AI output from the model's memory (no web search)"}
BOX_TEXT = "Create a public link to this result. It shows your business name, city and this result, nothing else."
PAGE_HEADERS = (("X-Robots-Tag", "noindex, nofollow"), ("Cache-Control", "public, max-age=300"),
                ("Referrer-Policy", "strict-origin-when-cross-origin"))
BADGE_HEADERS = (("Cache-Control", "public, max-age=3600"), ("X-Content-Type-Options", "nosniff"),
                 ("Content-Security-Policy", "default-src 'none'; style-src 'unsafe-inline'"))

PRIVACY_ANCHOR = b"<li><b>Free check:</b>"
PRIVACY_ITEM = ("<li><b>Public result link:</b> only if you tick the box and ask for it, we make a public page that shows the "
                "business name, city and the free result (named in X of Y answers), and a small badge without the name. "
                "Anyone who has the link, or sees the badge on a website, can view that summary; the page is marked noindex "
                "so search engines are asked not to list it. It is an automated snapshot of one check on one day, not a "
                "verification, certification or endorsement of any business. It stays until you remove it with the "
                "removal code shown once when you made it, or until the named business or you ask us to remove it through "
                "the contact below, and it expires automatically after 90 days. We keep no email, IP address or other "
                "detail with it.</li>\n").encode()
TERMS_ANCHOR = b"We label the method on the result.</p>"
TERMS_SENTENCE = (b"\n<p>If you choose to make a public link to a free result, the page shows the business name, city and that "
                  b"result to anyone who has the link or sees the badge (the page is marked noindex). A shared result or "
                  b"badge is an automated point-in-time snapshot, not a verification, certification or endorsement of any "
                  b"business. It stays until you remove it with the removal code, or the named business or you ask us to "
                  b"remove it through our support contact, and it expires automatically after 90 days. Only make a link for "
                  b"a business you are allowed to speak for.</p>")

clock = lambda: datetime.datetime.now(datetime.timezone.utc).timestamp()     # noqa: E731  tests replace it
LOCK = threading.Lock()
PUBLIC = {}         # job id -> the public fields of a done free check (memory only, dropped with the job)
MADE = {}           # client address -> times of shares made in the last day (memory only)


def on():
    """Exactly '1', read at request time."""
    return os.environ.get(FLAG) == "1"


def max_records():
    try:
        return max(0, int(os.environ.get("AVC_SHARE_MAX", "500")))
    except ValueError:
        return 500


def ttl_seconds():
    try:
        return max(1, int(os.environ.get("AVC_SHARE_TTL_DAYS", "90"))) * 86400
    except ValueError:
        return 90 * 86400


def reset():
    with LOCK:
        PUBLIC.clear(); MADE.clear()


# ------------------------------------------------------------------ memory
def sources(records):
    """Per answer of a free check: (vendor, grounded). Gemini answers always run with Google Search grounding
    (free_search.GeminiSearchProvider refuses an ungrounded one), OpenAI's web search is not Gemini grounding, and
    anything else is unknown (None), which create() treats as grounded."""
    out = []
    for rec in records or ():
        u = getattr(rec[0] if isinstance(rec, tuple) else rec, "usage", None)
        vendor = u.get("vendor") if isinstance(u, dict) else None
        out.append((str(vendor or ""), True if vendor == "gemini" else False if vendor == "openai" else None))
    return tuple(out)


def remember(job, business, city, niche_label, named_in, answers, method, data_date, sources=()):
    """A free check ended `done`: keep only what a share may show, and which provider gave each answer (never stored
    in a share). Switch off: nothing."""
    if not on():
        return
    with LOCK:
        PUBLIC[job] = {"business": str(business), "city": str(city), "niche_label": str(niche_label),
                       "named_in": int(named_in), "answers": int(answers), "method": str(method), "data_date": str(data_date),
                       "sources": tuple(sources or ())}


def shareable_source(pub):
    """Gemini API Grounding terms: Grounded Results are shown only to the person who asked. So a share needs at least one
    answer, and every answer known to be ungrounded; a grounded or unknown answer refuses (fail closed)."""
    src = pub.get("sources") or ()
    return bool(src) and all(g is False for _, g in src)


def prune(alive):
    """Drop the entries whose job is gone (`alive`: the job ids still kept)."""
    with LOCK:
        for j in [j for j in PUBLIC if j not in alive]:
            PUBLIC.pop(j, None)


def norm(text):
    """Lowercase ASCII words separated by one space: accents dropped, every other character a word break."""
    t = unicodedata.normalize("NFKD", str(text)).encode("ascii", "ignore").decode().lower()
    return " ".join(re.split(r"[^a-z0-9]+", t)).strip()


def denied(*texts):
    """True when a line of share-deny.txt appears as whole words in any of the texts (business, city). Matching is on
    word boundaries after norm(), so "Scunthorpe" or "Essex" never match a shorter blocked word. # starts a comment."""
    try:
        with open(DENY_FILE, encoding="utf-8") as fh:
            lines = [norm(ln.split("#", 1)[0]) for ln in fh]
    except OSError:
        return False
    hay = [f" {norm(t)} " for t in texts]
    return any(ln and f" {ln} " in h for ln in lines for h in hay)


# ------------------------------------------------------------------ create / read / delete
def _iso(t):
    return datetime.datetime.fromtimestamp(t, datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _age(rec, now):
    try:
        made = datetime.datetime.strptime(rec["created"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=datetime.timezone.utc)
        return now - made.timestamp()
    except (KeyError, TypeError, ValueError):
        return float("inf")


def snippets(sid, named_in, answers):
    alt = f"{LABEL}: named in {int(named_in)} of {int(answers)} AI answers"
    link = ORIGIN + "/?utm_source=badge&utm_medium=embed"
    img = f"{ORIGIN}/s/{sid}/badge.svg"
    return (f'<a href="{link}" rel="nofollow noopener"><img src="{img}" alt="{alt}" width="260" height="28"></a>', f"[![{alt}]({img})]({link})")


def create(job, body, ip, store, job_status):
    """POST /api/share. `job_status(job)` -> the job's status or None when gone. -> (code, json)."""
    if not isinstance(body, dict) or body.get("confirm") is not True or not isinstance(body.get("id"), str):
        return 400, {"error": "Tick the box to confirm, then try again."}
    st = job_status(job)
    with LOCK:
        pub = dict(PUBLIC.get(job) or {})
    if st is None or not pub:
        return 404, {"error": "This check expired. Run it again."}
    if st != "done" or pub["named_in"] < 1:
        return 409, {"error": "Only a finished check that named your business can be shared."}
    if not TEXT_RE.fullmatch(pub["business"]) or not TEXT_RE.fullmatch(pub["city"]) or denied(pub["business"], pub["city"]):
        return 422, {"error": "This result cannot be shared."}
    if not shareable_source(pub):
        return 422, {"error": "Results from this AI source cannot be shared as a public link.",
                     "code": "sharing_unavailable_for_source"}
    now = clock()
    with LOCK:
        recent = [t for t in MADE.get(ip, ()) if now - t < 86400]
        MADE[ip] = recent
        if len(recent) >= PER_ADDRESS_DAY:
            return 429, {"error": "You have made the most public links for today."}
    if len(store.list_prefix("shares/")) >= max_records():
        return 429, {"error": "Public links are not available right now."}
    token = secrets.token_urlsafe(24)
    for _ in range(5):
        sid = secrets.token_urlsafe(8)
        rec = {"id": sid, **{k: pub[k] for k in FIELDS[1:8]}, "created": _iso(now),
               "delete_sha256": hashlib.sha256(token.encode()).hexdigest()}
        if store.put(f"shares/{sid}.json", rec):
            break
    else:
        return 500, {"error": "Something went wrong."}
    with LOCK:
        MADE.setdefault(ip, []).append(now)
    html_, md = snippets(sid, pub["named_in"], pub["answers"])
    return 200, {"url": f"{ORIGIN}/s/{sid}", "badge_html": html_, "badge_md": md, "delete_token": token}


def load(store, sid):
    """-> (code, record): 200 with the record, 404 unknown, 410 past its lifetime."""
    if not ID_RE.fullmatch(sid or ""):
        return 404, None
    rec, _ = store.get(f"shares/{sid}.json")
    if not isinstance(rec, dict):
        return 404, None
    if _age(rec, clock()) > ttl_seconds():
        return 410, None
    return 200, rec


def delete(store, sid, headers, operator):
    """DELETE /api/share/<id>: the record's own removal code (hash compared in constant time) or the operator bearer."""
    if not ID_RE.fullmatch(sid or ""):
        return 404, {"error": "not found"}
    rec, _ = store.get(f"shares/{sid}.json")
    if not isinstance(rec, dict):
        return 404, {"error": "not found"}
    h = (headers.get("Authorization") or "")
    got = h[7:].strip() if h.lower().startswith("bearer ") else ""
    want = str(rec.get("delete_sha256") or "")
    mine = bool(got) and hmac.compare_digest(hashlib.sha256(got.encode()).hexdigest().encode(), want.encode())
    if not (mine or operator):
        return 404, {"error": "not found"}
    store.delete(f"shares/{sid}.json")
    return 200, {"ok": True}


def purge(store):
    """maintenance_tick: remove every record past its lifetime. -> how many were removed."""
    n, now, ttl = 0, clock(), ttl_seconds()
    for p in store.list_prefix("shares/"):
        rec, _ = store.get(p)
        if not isinstance(rec, dict) or _age(rec, now) > ttl:
            n += bool(store.delete(p))
    return n


# ------------------------------------------------------------------ page and badge
def page(rec, support_email):
    E = html.escape
    n, m = int(rec["named_in"]), int(rec["answers"])
    note = NOTES.get(rec.get("method"), NOTES["model-memory"])
    mail = (f'at <a href="mailto:{E(support_email)}">{E(support_email)}</a>' if support_email
            else "through the contact on our <a href='/privacy.html'>Privacy page</a>")
    return ("<!doctype html><html lang='en'><head><meta charset='utf-8'>"
            "<meta name='viewport' content='width=device-width,initial-scale=1'><meta name='robots' content='noindex, nofollow'>"
            f"<title>{E(LABEL)}</title></head><body style='font-family:system-ui,sans-serif;max-width:640px;margin:2em auto;"
            f"padding:0 1em'><p><small>{E(LABEL)}</small></p>"
            f"<h1>{E(rec['business'])}, {E(rec['city'])}: named in {n} of {m} AI answers to local "
            f"{E(rec['niche_label'])} questions on {E(rec['data_date'])}.</h1>"
            f"<p>{E(note)}. AI output, not verified, and not an endorsement.</p>"
            "<p><a href='/?utm_source=shared_result&amp;utm_medium=page'>Check your own business free.</a></p>"
            f"<footer><p><small>To ask for this page to be removed, write to us {mail}.</small></p>{REMOVE_FORM}</footer>"
            "</body></html>").encode()


REMOVE_FORM = ("<details><summary><small>Remove this shared page</small></summary><form id='rm'><label>Removal code "
               "<input name='code' autocomplete='off' required></label> <button type='submit'>Remove</button>"
               "<p id='rm-out' role='status'></p></form><script>document.getElementById('rm').addEventListener('submit',"
               "async e=>{e.preventDefault();const o=document.getElementById('rm-out');try{const r=await fetch("
               "'/api/share/'+location.pathname.split('/')[2],{method:'DELETE',headers:{Authorization:'Bearer '+"
               "e.target.code.value.trim()}});o.textContent=r.ok?'Removed.':'That code did not match.';}catch(x)"
               "{o.textContent='Could not remove it. Try again.';}});</script></details>")


def badge(named_in, answers):
    """260x28 SVG from fixed text and two integers. No business name."""
    right = f"named in {int(named_in)} of {int(answers)}"
    return ('<svg xmlns="http://www.w3.org/2000/svg" width="260" height="28" viewBox="0 0 260 28" role="img" '
            f'aria-label="{LABEL}: {right}"><title>{LABEL}: {right}</title>'
            '<rect width="260" height="28" rx="4" fill="#334155"/><rect x="172" width="88" height="28" rx="4" fill="#059669"/>'
            '<rect x="172" width="6" height="28" fill="#059669"/>'
            '<g fill="#fff" font-family="Verdana,DejaVu Sans,sans-serif" font-size="10">'
            f'<text x="7" y="18" textLength="158" lengthAdjust="spacingAndGlyphs">{LABEL}</text>'
            f'<text x="216" y="18" text-anchor="middle" textLength="78" lengthAdjust="spacingAndGlyphs">{right}</text>'
            '</g></svg>').encode()


# ------------------------------------------------------------------ counting
_HOST = re.compile(r"[a-z0-9.-]{1,80}")
_DB_LOCK = threading.Lock()


def _db():
    con = sqlite3.connect(track.db_path(), timeout=10)
    con.execute("CREATE TABLE IF NOT EXISTS share_counts (day TEXT NOT NULL, kind TEXT NOT NULL, host TEXT NOT NULL, "
                "n INTEGER NOT NULL, PRIMARY KEY (day, kind, host))")
    return con


def host_of(referer, own=()):
    """The embedding host of a Referer (host only), "" for none, ours or a bad value."""
    try:
        h = (urllib.parse.urlsplit(str(referer or "")).hostname or "").lower()
    except ValueError:
        return ""
    if not _HOST.fullmatch(h) or "." not in h or h in own:
        return ""
    return h


def count(kind, user_agent, referer_host=""):
    """One event; AVC_TRACK=1 and a non-bot user agent only. Never raises."""
    try:
        if not on() or not track.enabled() or kind not in COUNT_KINDS or track.is_bot(user_agent):
            return
        day = datetime.datetime.fromtimestamp(track.clock(), datetime.timezone.utc).strftime("%Y-%m-%d")
        with _DB_LOCK:
            con = _db()
            try:
                rows = [(kind, "")]
                if kind == "badge_load" and referer_host:
                    known = con.execute("SELECT 1 FROM share_counts WHERE day=? AND kind='host' AND host=?",
                                        (day, referer_host)).fetchone()
                    many = con.execute("SELECT COUNT(*) FROM share_counts WHERE day=? AND kind='host'", (day,)).fetchone()[0]
                    rows.append(("host", referer_host if known or many < HOSTS_PER_DAY else "other"))
                for k, h in rows:
                    con.execute("INSERT INTO share_counts VALUES (?, ?, ?, 1) ON CONFLICT(day, kind, host) DO UPDATE "
                                "SET n = n + 1", (day, k, h))
                con.commit()
            finally:
                con.close()
    except Exception:
        pass


def stats(query):
    """GET /api/stats?by=share[&from=&to=]: per day the three counts and the embedding hosts. -> (code, json)."""
    today = datetime.datetime.fromtimestamp(track.clock(), datetime.timezone.utc).date()
    try:
        frm = datetime.date.fromisoformat(query.get("from") or (today - datetime.timedelta(days=6)).isoformat())
        to = datetime.date.fromisoformat(query.get("to") or today.isoformat())
    except ValueError:
        return 400, {"error": "bad date"}
    if frm > to or (to - frm).days > 92:
        return 400, {"error": "bad range"}
    days = {}
    with _DB_LOCK:
        con = _db()
        try:
            for day, kind, host, n in con.execute("SELECT day, kind, host, n FROM share_counts WHERE day BETWEEN ? AND ? "
                                                  "ORDER BY day", (frm.isoformat(), to.isoformat())):
                d = days.setdefault(day, {"day": day, **{k: 0 for k in COUNT_KINDS}, "hosts": {}})
                if kind == "host":
                    d["hosts"][host] = n
                else:
                    d[kind] = n
        finally:
            con.close()
    return 200, {"from": frm.isoformat(), "to": to.isoformat(), "days": list(days.values()),
                 "note": "Badge loads are an upper bound (no visitor identity); badge clicks are the landings with "
                         "utm_source=badge in the attribution rows."}


# ------------------------------------------------------------------ legal pages
def legal_page(raw):
    """Switch on: one item on privacy.html, one paragraph on terms.html (other pages have no anchor)."""
    if not on():
        return raw
    i = raw.find(PRIVACY_ANCHOR)
    j = raw.find(b"</ul>", i) if i >= 0 else -1
    if j >= 0:
        raw = raw[:j] + PRIVACY_ITEM + raw[j:]
    return raw.replace(TERMS_ANCHOR, TERMS_ANCHOR + TERMS_SENTENCE, 1)
