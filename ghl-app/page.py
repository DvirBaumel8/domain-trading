"""The page HighLevel shows in an iframe (Custom Page).

Routes: GET /page (shell, or full page when ?context=<encrypted> is given), POST /page/view (fragment),
POST /page/prompts, POST /page/run, GET /page/static/page.css|page.js|logo-64.png|logo-512.png.

Identity comes only from HighLevel's encrypted user context, decrypted here with GHL_SHARED_SECRET
(CryptoJS passphrase format: base64("Salted__" + salt + AES-256-CBC), key/iv by MD5 EVP_BytesToKey).
A location_id in the query string is never read.

Handlers return (status, Html). Html is a dict subclass carrying body/content_type/headers, which
app.py sends directly.
"""
import base64, hashlib, html, json, math, os, time, urllib.parse
from datetime import datetime, timedelta, timezone
import config
import store
import runs
import tiers

MAX_PROMPT_CHARS = 200
TRIAL_DAYS = tiers.TRIAL_DAYS
HERE = os.path.dirname(os.path.abspath(__file__))
STATIC = os.path.join(HERE, "static")
# User-facing labels match the listing copy; the keys stay as stored (openai, anthropic, ...).
ENGINES = (("openai", "ChatGPT"), ("gemini", "Gemini"), ("anthropic", "Claude"), ("perplexity", "Perplexity"))
COLORS = {"openai": "#0f766e", "gemini": "#2563eb", "anthropic": "#c2410c", "perplexity": "#7c3aed"}
# Chart style per engine (marker shape, dash), so equal series stay visible; plus a 1.5px offset per engine.
STYLES = {"openai": ("circle", "none"), "gemini": ("square", "6 3"), "anthropic": ("diamond", "2 3"),
          "perplexity": ("triangle", "8 3 2 3")}
OFFSET_PX = 1.5
PRODUCT = "AI Visibility Tracker"
MAX_PROMPTS, MAX_PROMPT_LEN = 10, 300
NOT_IN_HL = "Open this page from inside your CRM account."
NOT_SET_UP = "This account is not set up yet. Install the app for this business account from the platform you installed it from, then reopen this page."


def now():
    return time.time()


# ---------------------------------------------------------------- AES-256 (stdlib has none)
def _build():
    sbox, p, q = [0] * 256, 1, 1
    while True:
        p = p ^ ((p << 1) & 0xFF) ^ (0x1B if p & 0x80 else 0)
        q ^= q << 1; q ^= q << 2; q ^= q << 4; q &= 0xFF
        if q & 0x80:
            q ^= 0x09
        x = q ^ (q << 1 | q >> 7) & 0xFF ^ (q << 2 | q >> 6) & 0xFF ^ (q << 3 | q >> 5) & 0xFF ^ (q << 4 | q >> 4) & 0xFF
        sbox[p] = (x ^ 0x63) & 0xFF
        if p == 1:
            break
    sbox[0] = 0x63
    return sbox, [sbox.index(i) for i in range(256)]


SBOX, INV = _build()


def _xt(a):
    return ((a << 1) ^ 0x1B) & 0xFF if a & 0x80 else a << 1


def _mul(a, b):
    r = 0
    while b:
        if b & 1:
            r ^= a
        a, b = _xt(a), b >> 1
    return r


def _expand(key):
    w, rc = [list(key[i:i + 4]) for i in range(0, 32, 4)], 1
    for i in range(8, 60):
        t = list(w[i - 1])
        if i % 8 == 0:
            t = [SBOX[b] for b in t[1:] + t[:1]]; t[0] ^= rc; rc = _xt(rc)
        elif i % 8 == 4:
            t = [SBOX[b] for b in t]
        w.append([a ^ b for a, b in zip(w[i - 8], t)])
    return [sum(w[r * 4:r * 4 + 4], []) for r in range(15)]


def _block(blk, rks, decrypt):
    s = [b ^ k for b, k in zip(blk, rks[14 if decrypt else 0])]
    for r in range(1, 15):
        k = rks[14 - r if decrypt else r]
        last = r == 14
        if decrypt:
            s = [s[(i - 4 * (i % 4)) % 16] for i in range(16)]   # inverse shift rows
            s = [INV[b] ^ kk for b, kk in zip(s, k)]
            if not last:
                s = sum(([_mul(c[(j) % 4], m[0]) ^ _mul(c[(j + 1) % 4], m[1]) ^ _mul(c[(j + 2) % 4], m[2]) ^ _mul(c[(j + 3) % 4], m[3])
                          for j in range(4)] for c in [s[i:i + 4] for i in range(0, 16, 4)] for m in [(14, 11, 13, 9)]), [])
        else:
            s = [SBOX[b] for b in s]
            s = [s[(i + 4 * (i % 4)) % 16] for i in range(16)]   # shift rows
            if not last:
                s = sum(([_mul(c[j], 2) ^ _mul(c[(j + 1) % 4], 3) ^ c[(j + 2) % 4] ^ c[(j + 3) % 4] for j in range(4)]
                         for c in [s[i:i + 4] for i in range(0, 16, 4)]), [])
            s = [b ^ kk for b, kk in zip(s, k)]
    return bytes(s)


def aes256_cbc(data, key, iv, decrypt=True):
    rks, out, prev = _expand(key), b"", iv
    for i in range(0, len(data), 16):
        blk = data[i:i + 16]
        if decrypt:
            out += bytes(a ^ b for a, b in zip(_block(list(blk), rks, True), prev)); prev = blk
        else:
            prev = _block([a ^ b for a, b in zip(blk, prev)], rks, False); out += prev
    return out


def _evp(secret, salt):
    d, prev = b"", b""
    while len(d) < 48:
        prev = hashlib.md5(prev + secret + salt).digest(); d += prev
    return d[:32], d[32:48]


def encrypt_context(obj, secret, salt=b"saltsalt"):
    """CryptoJS-compatible encrypt (used by tests and local tooling)."""
    raw = json.dumps(obj).encode()
    pad = 16 - len(raw) % 16
    key, iv = _evp(secret.encode(), salt)
    return base64.b64encode(b"Salted__" + salt + aes256_cbc(raw + bytes([pad]) * pad, key, iv, False)).decode()


def decrypt_context(token, secret):
    """Return the context dict, or None for anything missing, malformed or forged."""
    try:
        if not token or not secret:
            return None
        raw = base64.b64decode(token, validate=True)
        if raw[:8] != b"Salted__" or len(raw) < 32 or (len(raw) - 16) % 16:
            return None
        key, iv = _evp(secret.encode(), raw[8:16])
        plain = aes256_cbc(raw[16:], key, iv)
        n = plain[-1]
        if not 1 <= n <= 16 or plain[-n:] != bytes([n]) * n:
            return None
        ctx = json.loads(plain[:-n].decode())
        return ctx if isinstance(ctx, dict) else None
    except Exception:
        return None


def location_of(token):
    """Location id from the signed context only; None when the context is bad or has no sub-account."""
    ctx = decrypt_context(token, config.get()["GHL_SHARED_SECRET"])
    loc = ctx and ctx.get("activeLocation")
    return loc if isinstance(loc, str) and 0 < len(loc) <= 64 else None


# ---------------------------------------------------------------- Store data (shared Store; nothing is kept in this module)
def _utc_now():
    return datetime.fromtimestamp(now(), timezone.utc)


def _trial_ends(loc, plan):
    if plan != "trial":
        return None
    try:
        return (runs._parse_ts(loc["installed_at"]) + timedelta(days=TRIAL_DAYS)).isoformat()
    except ValueError:
        return None


def _engine_stats(latest):
    """Per engine, from its latest run: mention rate (0-1) and average position of the mentions."""
    out = {}
    for eng, run in latest.items():
        ans = run["answers"]
        if not ans:
            continue
        pos = [a["position"] for a in ans if a["mentioned"] and a["position"]]
        out[eng] = {"mention_rate": sum(1 for a in ans if a["mentioned"]) / len(ans),
                    "avg_position": sum(pos) / len(pos) if pos else None}
    return out


def _rows(loc, latest):
    """Prompts table: one row per current prompt that has an answer in a latest run."""
    rows = []
    for pid, text in runs.prompt_items(loc):
        by = {eng: a for eng, run in latest.items() for a in run["answers"] if a["prompt_id"] == pid}
        if not by:
            rows.append({"prompt": text, "mentioned": {}, "competitors": [], "sources": [], "checked": False})
            continue
        comps, srcs = [], []
        for a in by.values():
            comps += [c for c in a["competitors"] if c not in comps]
            srcs += [u for u in a["sources"] if u not in srcs]
        rows.append({"prompt": text,
                     "mentioned": {e: {"mentioned": bool(a["mentioned"]), "position": a.get("position"),
                                       "list_size": a.get("list_size")} for e, a in by.items()},
                     "competitors": comps[:5], "sources": srcs[:3]})
    return rows


def _trend(st, location_id):
    """[{started_at, rates: {engine: rate}}], oldest first (one point per run time)."""
    pts = {}
    for t in st.trend(location_id):
        pts.setdefault(t["started_at"], {})[t["engine"]] = t["rate"]
    return [{"started_at": k, "rates": v} for k, v in sorted(pts.items())]


def page_view(location_id):
    """Everything the page shows for one location, or None if it is not installed."""
    st = store.get_store()
    loc = st.get_location(location_id)
    if not loc or not loc["active"]:
        return None
    custom = st.list_prompts(location_id)
    t = _utc_now()
    latest = {eng: rs[0] for eng, rs in st.history(location_id, 1).items() if rs}
    started = sorted(r["started_at"] for r in latest.values())
    plan = tiers.effective_plan(loc, t)
    ent = tiers.entitlements(plan)
    reason = runs.limit_reason(loc, [l for l in st.list_locations() if l["active"]], t)
    trial_limited, free_limited = reason == "trial_limit", reason == "free_limit"
    return {
        "location_id": location_id,
        "business": {"name": loc["name"], "website": loc["website"], "category": loc["category"], "city": loc["city"]},
        "plan": plan,
        "entitlements": ent,
        "upgrade": plan == "free",
        "prompts": [p["text"] for p in custom] if custom else runs.default_prompts(loc),
        "custom_prompts": bool(custom),
        "trend": _trend(st, location_id),
        "latest": latest,
        "engines": _engine_stats(latest),
        "rows": _rows(loc, latest),
        "last_run": started[-1][:10] if started else None,
        "next_run": None if trial_limited or free_limited else runs.next_run(loc, t),
        "trial_ends": _trial_ends(loc, plan),
        "trial_limited": trial_limited,
        "free_limited": free_limited,
    }


def save_prompts(location_id, prompts):
    """Replace the location's prompts (at most 10, trimmed, blanks dropped; [] restores the defaults)."""
    st = store.get_store()
    if not st.get_location(location_id):
        raise store.StoreError("not_installed", "location is not installed")
    clean = [str(p).strip()[:MAX_PROMPT_CHARS] for p in prompts or [] if str(p).strip()]
    return [p["text"] for p in st.replace_prompts(location_id, clean)]


def run_now(location_id, now=None):
    """Start an on-demand run (one per UTC day); see runs.run_now."""
    return runs.run_now(location_id, now)


# ---------------------------------------------------------------- responses
class Html(dict):
    def __init__(self, body, content_type="text/html; charset=utf-8", headers=None):
        super().__init__()
        self.body = body.encode() if isinstance(body, str) else body
        self.content_type = content_type
        self.headers = {"Content-Security-Policy": f"default-src 'none'; script-src 'self'; style-src 'self'; "
                        f"connect-src 'self'; img-src 'self' data:; base-uri 'none'; form-action 'self'; "
                        f"frame-ancestors {config.frame_ancestors()}",
                        "Cache-Control": "no-store", "X-Content-Type-Options": "nosniff",
                        "Referrer-Policy": "no-referrer", **(headers or {})}


def _msg(code, message, status):
    return status, Html(json.dumps({"error": {"code": code, "message": message, "details": {}}}), "application/json")


def _e(x):
    return html.escape(str(x), quote=True)


# ---------------------------------------------------------------- rendering
def _days_left(ts):
    try:
        end = datetime.fromisoformat(ts).astimezone(timezone.utc) if ts else None
    except ValueError:
        return None
    return None if end is None else max(0, -(-int((end.timestamp() - now())) // 86400))


def _date_label(ts):
    try:
        d = datetime.fromisoformat(str(ts).replace("Z", "+00:00"))
    except ValueError:
        return str(ts)[:10]
    return f"{d.day} {d.strftime('%b')}"


def _marker(shape, cx, cy, c, cls, title=""):
    """One marker: circle, square (rect), diamond or triangle (polygon), white fill, engine colour."""
    t = f"<title>{title}</title>" if title else ""
    a = f'class="{cls}" fill="#fff" stroke="{c}" stroke-width="2"'
    if shape == "square":
        return f'<rect {a} x="{cx - 3.5:.1f}" y="{cy - 3.5:.1f}" width="7" height="7">{t}</rect>'
    if shape == "diamond":
        return f'<polygon {a} points="{cx:.1f},{cy - 5:.1f} {cx + 5:.1f},{cy:.1f} {cx:.1f},{cy + 5:.1f} {cx - 5:.1f},{cy:.1f}">{t}</polygon>'
    if shape == "triangle":
        return f'<polygon {a} points="{cx:.1f},{cy - 5:.1f} {cx + 4.5:.1f},{cy + 3.5:.1f} {cx - 4.5:.1f},{cy + 3.5:.1f}">{t}</polygon>'
    return f'<circle {a} cx="{cx:.1f}" cy="{cy:.1f}" r="4">{t}</circle>'


# One spec per chart variant; all three come from _svg(), so they cannot drift. Desktop is the original 720x260.
# Card inner width = viewport - 50 (<=480) or - 70 (481-600), minus up to 15px of classic scrollbar. Narrow
# variant (268 wide) up to 440px, mid variant (390 wide) from 441px: 12px labels stay 11.3-18 CSS px at every
# width 320-600 (see tests/test_page_polish_r3.py, which loops over all of them).
CHART_VARIANTS = (
    dict(cls="chart-d", w=720, h=260, left=48, right=704, top=44, bottom=220, fs=12, lfs=13, legend=None),
    dict(cls="chart-m", w=268, h=236, left=40, right=244, top=62, bottom=198, fs=12, lfs=12, legend=(8, 136, 20)),
    dict(cls="chart-t", w=390, h=240, left=44, right=366, top=62, bottom=200, fs=12, lfs=12, legend=(8, 200, 20)),
)
LABEL_GAP = 12      # viewBox units between two x labels, on top of the estimated label width


def _label_w(text, fs):
    return len(text) * 0.6 * fs


def _label_idx(labels, step, fs):
    """Indices of the x labels to print: all when they fit, else an even subset with first and last kept and
    every neighbouring pair at least (widest label + LABEL_GAP) apart."""
    n = len(labels)
    need = max(_label_w(t, fs) for t in labels) + LABEL_GAP
    for m in range(n, 1, -1):
        idx = sorted({round(j * (n - 1) / (m - 1)) for j in range(m)})
        if all((b - a) * step >= need for a, b in zip(idx, idx[1:])):
            return idx
    return [0, n - 1]


def _svg(pts, shown, v):
    w, h, left, right, top, bottom, fs = v["w"], v["h"], v["left"], v["right"], v["top"], v["bottom"], v["fs"]
    n = len(pts)
    x = lambda i: left + i * (right - left) / (n - 1)
    y = lambda r: bottom - r * (bottom - top)
    out = []
    for q in (0, 25, 50, 75, 100):
        yy = y(q / 100)
        out.append(f'<line x1="{left}" y1="{yy:.1f}" x2="{right}" y2="{yy:.1f}" stroke="#e5e7eb" stroke-width="1"/>'
                   f'<text x="{left - 8}" y="{yy + fs / 3:.1f}" font-size="{fs}" fill="#6b7280" text-anchor="end">{q}%</text>')
    labels = [_date_label(p.get("started_at")) for p in pts]
    for i in _label_idx(labels, (right - left) / (n - 1), fs):
        out.append(f'<text x="{x(i):.1f}" y="{bottom + fs + 10}" font-size="{fs}" fill="#6b7280" text-anchor="middle">'
                   f'{_e(labels[i])}</text>')
    for n_eng, (key, label) in enumerate(shown):
        c, (shape, dash) = COLORS[key], STYLES[key]
        off = (n_eng - (len(shown) - 1) / 2) * OFFSET_PX
        rates = [max(0.0, min(1.0, float((p.get("rates") or {}).get(key) or 0))) for p in pts]
        out.append(f'<polyline fill="none" stroke="{c}" stroke-width="2.5" stroke-dasharray="{dash}" stroke-linejoin="round" '
                   f'points="{" ".join(f"{x(i):.1f},{y(r) + off:.1f}" for i, r in enumerate(rates))}"/>')
        for i, r in enumerate(rates):
            out.append(_marker(shape, x(i), y(r) + off, c, "mk",
                               f'{_e(label)}, {_e(labels[i])}: {r * 100:.0f}%'))
        if v["legend"] is None:
            lx, ly = left + n_eng * 150, 16
        else:                                    # 2 x 2, wraps instead of overflowing
            c0, c1, dy = v["legend"]
            lx, ly = (c0, c1)[n_eng % 2], 16 + (n_eng // 2) * (dy + 4)
        out.append(f'<line class="lg-line" x1="{lx}" y1="{ly}" x2="{lx + 28}" y2="{ly}" stroke="{c}" stroke-width="2.5" '
                   f'stroke-dasharray="{dash}"/>' + _marker(shape, lx + 14, ly, c, "lg")
                   + f'<text x="{lx + 36}" y="{ly + 4}" font-size="{v["lfs"]}" fill="#374151">{_e(label)}</text>')
    return f'<svg viewBox="0 0 {w} {h}" aria-hidden="true" class="chart {v["cls"]}">{"".join(out)}</svg>'


def _chart(trend, enabled):
    """Mention rate per engine over runs: % y-axis with grid, date x-axis, a marker per point, a legend.
    Each engine has its own marker shape and dash, and a small vertical offset, so equal series stay visible.
    Three SVG variants (desktop, <=440px, 441-600px) are printed; the stylesheet shows exactly one."""
    pts = [t for t in trend if isinstance(t, dict)]
    if len(pts) < 2:
        return '<p class="muted">Not enough runs yet for a trend.</p>'
    shown = [(k, l) for k, l in ENGINES if k in enabled]
    label = f'Mention rate over time for {_e(", ".join(l for _, l in shown))}'
    return (f'<div class="chart-wrap" role="img" aria-label="{label}">'
            + "".join(_svg(pts, shown, v) for v in CHART_VARIANTS) + '</div>')


def _upgrade_copy(ent):
    n, w = ent.get("max_prompts"), ent.get("every_weeks")
    extra = tiers.words([e for e in tiers.listed_engines() if e not in tiers.FREE_ENGINES])
    return (f"Free plan: ChatGPT and Gemini, {n} prompts, checked every {w} week{'' if w == 1 else 's'}. "
            f"Pro adds {extra}, up to {tiers.MAX_PROMPTS} prompts and weekly checks. "
            "To upgrade, change this app's plan in your account's app settings.")


TRIAL_ENDING_DAYS = 3
MISSING_DETAILS = "Add your business name, website and city in your business account details so checks match the right business."


def _trial_end_copy():
    """Shown in the last TRIAL_ENDING_DAYS of the trial (CR-pass2 G3). No price: the price is shown where Pro is chosen."""
    free = tiers.entitlements("free")
    n, w = free["max_prompts"], free["every_weeks"]
    return (f"After the trial this account moves to the Free plan (ChatGPT and Gemini, {n} question{'' if n == 1 else 's'}, "
            f"every {w} week{'' if w == 1 else 's'}). To keep Pro, change this app's plan in your account's app settings.")


def _first_run(v, limit):
    """No run stored yet: say so, say what will appear and list the tracked questions, never a table of dashes (CR-pass2 G3)."""
    if config.get()["GHL_APP_ENABLED"]:
        lead = ("When it runs, you will see for each AI assistant whether your business was named, at which position, "
                "which competitors were named instead and which sources were cited.")
    else:
        lead = "Checks are paused right now. Once they resume, the first check runs and its results appear here."
    qs = "".join(f"<li>{_e(p)}</li>" for p in (v.get("prompts") or [])[:limit])     # the ones the plan checks
    return ('<section class="panel first-run"><h2>Your first check hasn\'t run yet</h2>'
            f'<p>{_e(lead)}</p>' + (f'<p class="muted">Questions tracked:</p><ul class="questions">{qs}</ul>' if qs else "")
            + '</section>')


def _cell(d, label=""):
    """Engine cell in the prompts table: '#2 of 5', '#2', 'Mentioned' or 'Not mentioned'.
    data-label carries the engine name for the stacked (narrow) layout."""
    d = d if isinstance(d, dict) else {"mentioned": bool(d)}
    pos, size = d.get("position"), d.get("list_size")
    if d.get("mentioned") and pos:
        txt = f"#{int(pos)} of {int(size)}" if size and int(size) >= int(pos) else f"#{int(pos)}"
    else:
        txt = "Mentioned" if d.get("mentioned") else ""
    lab = f' data-label="{_e(label)}"' if label else ""
    if txt:
        return f'<td class="pos"{lab}>{txt}</td>'
    return f'<td class="pos none"{lab}>Not mentioned</td>'


def _source(u):
    """A source as a link showing only its domain; anything not http(s) is escaped text."""
    u = str(u)
    try:
        parts = urllib.parse.urlsplit(u)
        host = (parts.hostname or "") if parts.scheme.lower() in ("http", "https") else ""
    except ValueError:
        host = ""
    if not host:
        return f'<span class="src">{_e(u)}</span>'
    host = host[4:] if host.startswith("www.") else host
    return f'<a class="src" href="{_e(u)}" title="{_e(u)}" target="_blank" rel="noopener noreferrer">{_e(host)}</a>'


def _plan_prompt_limit(location_id):
    """The prompt limit of the location's current plan (tiers.entitlements, the same source as the banner)."""
    loc = store.get_store().get_location(location_id)
    ent = tiers.entitlements(tiers.effective_plan(loc, _utc_now()))
    return int(ent.get("max_prompts") or MAX_PROMPTS)


def _editor_rows(v):
    """Editor height in lines: never below MAX_PROMPTS, the plan's maximum or the saved prompt count."""
    return max(MAX_PROMPTS, int((v.get("entitlements") or {}).get("max_prompts") or 0), len(v.get("prompts") or []))


def _business_line(b):
    b = b or {}
    name = str(b.get("name") or "").strip() or "Your business"
    city = str(b.get("city") or "").strip()
    return f'<p class="business" id="business">{_e(name)}{" &middot; " + _e(city) if city else ""}</p>'


def render_body(loc):
    v = page_view(loc)
    if v is None:
        return f'<p class="notice" id="notice">{_e(NOT_SET_UP)}</p>'
    on = {k for k, _ in ENGINES if config.status(k) == config.CONFIGURED}
    h = [_business_line(v.get("business"))]
    left = _days_left(v.get("trial_ends"))
    if left is not None:
        ending = f" {_e(_trial_end_copy())}" if left <= TRIAL_ENDING_DAYS else ""
        h.append(f'<div class="banner">Trial: {left} day{"" if left == 1 else "s"} left, then the Free plan.{ending}</div>')
    b = v.get("business") or {}
    if not all(str(b.get(k) or "").strip() for k in ("name", "website", "city")):
        h.append(f'<p class="banner details">{_e(MISSING_DETAILS)}</p>')
    if v.get("trial_limited"):
        h.append('<div class="banner">The free-trial limit for your company is reached, so runs are paused for this account.</div>')
    if v.get("free_limited"):
        h.append(f'<div class="banner">{_e(RUN_MESSAGES["free_limit"][1])}</div>')
    h.append(f'<p class="runs">Last run: <b>{_e(v.get("last_run") or "none yet")}</b> &middot; Next run: <b>{_e(v.get("next_run") or "not scheduled")}</b></p>')
    ent = v.get("entitlements") or {}
    first = not v.get("last_run")
    h.append('<div class="cards">')
    for k, label in ENGINES:
        if k not in (ent.get("engines") or ()):
            h.append(f'<div class="card off"><h3>{_e(label)}</h3><p class="muted">Pro only</p></div>')
            continue
        if k not in on:
            h.append(f'<div class="card off"><h3>{_e(label)}</h3><p class="muted">not enabled</p></div>')
            continue
        note = '<p class="muted small note">Gemini answers without live web search.</p>' if k == "gemini" else ""
        if first:
            h.append(f'<div class="card"><h3>{_e(label)}</h3><p class="muted">Not checked yet</p>{note}</div>')
            continue
        s = (v.get("engines") or {}).get(k) or {}
        rate, pos = s.get("mention_rate"), s.get("avg_position")
        h.append(f'<div class="card"><h3>{_e(label)}</h3>'
                 f'<p class="big">{"-" if rate is None else f"{float(rate) * 100:.0f}%"}</p><p class="muted small">Mention rate</p>'
                 f'<p class="avg">Average position: <b>{"-" if pos is None else f"{float(pos):.1f}"}</b></p>'
                 + note + '</div>')
    h.append('</div>')
    if v.get("upgrade"):
        h.append(f'<p class="banner upgrade">{_e(_upgrade_copy(ent))}</p>')
    if first:
        h.append(_first_run(v, int(ent.get("max_prompts") or MAX_PROMPTS)))
        h.append(_editor(v, ent))
        return "".join(h)
    shown = {k for k in on if k in (ent.get("engines") or ())}
    h.append('<section class="panel"><h2>Trend</h2>' + _chart(v.get("trend") or [], shown) + '</section>')
    cols = [(k, l) for k, l in ENGINES if k in shown]
    h.append('<section class="panel"><h2>Prompts</h2><div class="scroll"><table><thead><tr><th>Prompt</th>'
             + "".join(f"<th>{_e(l)}</th>" for _, l in cols) + '<th>Top competitors</th><th>Sources</th></tr></thead><tbody>')
    for r in v.get("rows") or []:
        m = r.get("mentioned") or {}
        comps = "".join(f'<span class="chip">{_e(c)}</span>' for c in r.get("competitors") or []) or "-"
        srcs = "".join(_source(u) for u in r.get("sources") or []) or "-"
        unchecked = r.get("checked") is False
        cells = "".join(f'<td class="pos none" data-label="{_e(l)}">Not checked yet</td>' if unchecked else _cell(m.get(k), l) for k, l in cols)
        h.append(f'<tr><td class="prompt">{_e(r.get("prompt", ""))}</td>' + cells
                 + f'<td class="comps" data-label="Top competitors"><div class="vals">{comps}</div></td>'
                 f'<td class="srcs" data-label="Sources"><div class="vals">{srcs}</div></td></tr>')
    h.append('</tbody></table></div></section>')
    h.append(_editor(v, ent))
    return "".join(h)


def _editor(v, ent):
    import legal                                    # legal imports page; import here to avoid a cycle
    plan_limit = int(ent.get("max_prompts") or MAX_PROMPTS)
    return (f'<section class="panel"><h2>Edit prompts</h2><p class="muted">One per line, up to {plan_limit}.</p>'
             f'<textarea id="prompts" rows="{_editor_rows(v)}" data-max-prompts="{plan_limit}" maxlength="{MAX_PROMPTS * (MAX_PROMPT_LEN + 1)}">{_e(chr(10).join(v.get("prompts") or []))}</textarea>'
             '<p class="actions"><button id="save" type="button">Save prompts</button> '
             '<button id="run" type="button" class="secondary">Run now</button> <span id="status" role="status"></span></p>'
             '<p class="muted">Run now is available once per day (UTC) and while usage is within limits.</p></section>'
             f'<p class="muted small footer">{_e(legal.DISCLAIMER)}</p>')


def _shell(inner):
    return ('<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            '<title>AI Visibility Tracker</title><link rel="stylesheet" href="/page/static/page.css"></head><body>'
            f'<main><header class="top"><img class="logo" src="/page/static/logo-64.png" width="40" height="40" alt="{PRODUCT}">'
            f'<div><p class="product">{PRODUCT}</p><h1>How AI assistants mention your business</h1></div></header>'
            f'<div id="app">{inner}</div></main>'
            '<script src="/page/static/page.js"></script></body></html>')


# ---------------------------------------------------------------- handlers
def _q(req, name):
    return (req.query.get(name) or [""])[0]


def _json_body(req):
    try:
        b = json.loads(req.body or b"{}")
        return b if isinstance(b, dict) else {}
    except ValueError:
        return {}


def handle_page(req):
    token = _q(req, "context")
    loc = location_of(token) if token else None
    inner = render_body(loc) if loc else f'<p class="notice" id="notice">{_e(NOT_IN_HL)}</p>'
    return 200, Html(_shell(inner))


def handle_view(req):
    loc = location_of(_json_body(req).get("context"))
    if not loc:
        return 401, Html(f'<p class="notice">{_e(NOT_IN_HL)}</p>')
    return 200, Html(render_body(loc))


def handle_prompts(req):
    b = _json_body(req)
    loc = location_of(b.get("context"))
    if not loc:
        return _msg("not_embedded", NOT_IN_HL, 401)
    raw = b.get("prompts")
    if not isinstance(raw, list) or not all(isinstance(p, str) for p in raw):
        return _msg("invalid_prompts", "prompts must be a list of text", 400)
    prompts = [p.strip() for p in raw if p.strip()]
    limit = _plan_prompt_limit(loc)
    if len(prompts) > limit:
        return _msg("too_many_prompts", f"Your plan allows up to {limit} prompts.", 400)
    if any(len(p) > MAX_PROMPT_LEN for p in prompts):
        return _msg("prompt_too_long", f"Each prompt is at most {MAX_PROMPT_LEN} characters.", 400)
    try:
        save_prompts(loc, prompts)
    except store.StoreError as e:
        return _msg(e.code, NOT_SET_UP if e.code == "not_installed" else str(e), 404 if e.code == "not_installed" else 400)
    return 200, Html(json.dumps({"ok": True, "count": len(prompts)}), "application/json")


RUN_MESSAGES = {
    "not_installed": ("not_set_up", NOT_SET_UP, 404),
    "trial_limit": ("trial_limit", "The free-trial limit for your company is reached, so runs are paused.", 403),
    "no_prompts": ("no_prompts", "Save at least one prompt first.", 409),
    "free_limit": ("free_limit", "The Free plan covers one business account per company, so runs are paused for this account.", 403),
    "already_ran_today": ("run_limit", "Already ran today. Run now is available once per day (UTC).", 429),
    "paused": ("paused", "Checks are paused right now. Please try again later.", 503),
}


def handle_run(req):
    loc = location_of(_json_body(req).get("context"))
    if not loc:
        return _msg("not_embedded", NOT_IN_HL, 401)
    v = page_view(loc)
    if v is None:
        return _msg(*RUN_MESSAGES["not_installed"])
    if not config.get()["GHL_APP_ENABLED"]:
        return _msg(*RUN_MESSAGES["paused"])
    engines = v["entitlements"]["engines"]
    if not any(config.status(k) == config.CONFIGURED for k in engines):
        return _msg("no_engines", "No engine is enabled.", 409)
    t = _utc_now()
    cheapest = min(runs.price_of(k) for k in engines if config.status(k) == config.CONFIGURED)
    if runs.over_cap(store.get_store().get_location(loc), t, cheapest):
        return _msg("cap_reached", "The usage limit is reached; try again next month.", 429)
    r = run_now(loc, t)
    if not r["started"]:
        return _msg(*RUN_MESSAGES.get(r["reason"], ("not_started", "The run did not start.", 409)))
    if r["status"] == "cap_reached":
        return _msg("cap_reached", "The usage limit is reached; the run stopped early.", 429)
    return 202, Html(json.dumps({"ok": True}), "application/json")


def _static(name, ctype):
    def h(req):
        with open(os.path.join(STATIC, name), "rb") as f:
            return 200, Html(f.read(), ctype)
    return h


def register(routes):
    """routes maps (METHOD, path) -> handler(req) -> (status, json-able dict)."""
    routes[("GET", "/page")] = handle_page
    routes[("POST", "/page/view")] = handle_view
    routes[("POST", "/page/prompts")] = handle_prompts
    routes[("POST", "/page/run")] = handle_run
    routes[("GET", "/page/static/page.css")] = _static("page.css", "text/css; charset=utf-8")
    routes[("GET", "/page/static/page.js")] = _static("page.js", "application/javascript; charset=utf-8")
    routes[("GET", "/page/static/logo-64.png")] = _static("logo-64.png", "image/png")
    routes[("GET", "/page/static/sample.png")] = _static("sample.png", "image/png")
    routes[("GET", "/page/static/logo-512.png")] = _static("logo-512.png", "image/png")
