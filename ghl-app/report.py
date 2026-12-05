"""White-label monthly client report (Pro v1.1). Built only from stored run history: no AI call, ever.

A "check" is one scheduled or manual run time; its engines share the same started_at. Only runs with status "done"
and at least one answer count. build(location_id) needs at least 2 checks and uses the latest WINDOW (6):
  share_pct   mean of the per-check mention share (named answers / answers, all engines and questions), as a percent
  trend       per-check points, oldest first, and a direction: mean of the newer half minus mean of the older half
              (up or down at 3 points or more, else steady)
  competitors names that appeared in the answers, by share of answers
Branding is only the installer's name and logo. Copy says answers vary and what the numbers mean; it promises nothing.
Links are signed (HMAC with GHL_TOKEN_KEY), so a client can open the page and stop the email without signing in.
"""
import hashlib, hmac, html, re, smtplib
from email.message import EmailMessage
from email.utils import formatdate, make_msgid

import config
import runs
import store

WINDOW = 6
STEADY_POINTS = 3
LABELS = {"openai": "ChatGPT", "gemini": "Gemini", "anthropic": "Claude", "perplexity": "Perplexity"}
MAX_BRAND, MAX_LOGO, MAX_POSTAL = 60, 300, 200
_EMAIL = re.compile(r"^[^@\s<>,;]{1,64}@[A-Za-z0-9.-]{1,190}\.[A-Za-z]{2,}$")


# ---------------------------------------------------------------- signed links
def sign(purpose, *parts):
    """Hex HMAC for a link, or None when GHL_TOKEN_KEY is not set (links are then not offered)."""
    key = config.get()["GHL_TOKEN_KEY"]
    if not key:
        return None
    return hmac.new(key.encode(), "|".join((purpose, *map(str, parts))).encode(), hashlib.sha256).hexdigest()[:40]


def verify(purpose, token, *parts):
    good = sign(purpose, *parts)
    return bool(good and token) and hmac.compare_digest(good, str(token))


def link(path, purpose, location_id, **extra):
    """Absolute signed link ('' when GHL_PUBLIC_URL or the key is missing)."""
    base, t = config.get()["GHL_PUBLIC_URL"], sign(purpose, location_id, *extra.values())
    if not base or not t:
        return ""
    q = "&".join(f"{k}={v}" for k, v in {"l": location_id, **extra, "t": t}.items())
    return f"{base}{path}?{q}"


def report_link(location_id):
    return link("/report", "report", location_id)


def unsubscribe_link(location_id):
    return link("/report/unsubscribe", "unsub", location_id)


# ---------------------------------------------------------------- validation of installer input
def clean_brand(form):
    """-> (fields, error). Name and logo are the installer's own; the recipient is one address they typed."""
    name = " ".join(str(form.get("brand_name") or "").split())[:MAX_BRAND]
    logo = str(form.get("logo_url") or "").strip()
    rec = str(form.get("recipient") or "").strip()
    if logo and (len(logo) > MAX_LOGO or not logo.lower().startswith("https://") or re.search(r"[\s<>\"']", logo)):
        return None, "The logo must be a web address that starts with https://."
    if rec and not _EMAIL.match(rec):
        return None, "Enter one valid email address for the report, or leave it empty."
    try:
        day = int(form.get("send_day") or 1)
    except (TypeError, ValueError):
        day = 0
    if not 1 <= day <= 28:
        return None, "The send day must be between 1 and 28."
    watch = form.get("watch") or []
    if isinstance(watch, str):
        watch = re.split(r"[,\n]", watch)
    watch = [" ".join(str(w).split())[:80] for w in watch if str(w).strip()][:10]
    opt = bool(form.get("send_opt_in"))
    if opt and not rec:
        return None, "Add a recipient email address before turning on the monthly email."
    postal = " ".join(re.sub(r"[\x00-\x1f<>]", " ", str(form.get("postal_address") or "")).split())[:MAX_POSTAL]
    return {"brand_name": name, "logo_url": logo, "recipient": rec, "send_opt_in": opt, "send_day": day,
            "watch": watch, "postal_address": postal}, None


# ---------------------------------------------------------------- data
def checks_of(location_id):
    """[{at, answers: [(engine, answer)]}], oldest first, from stored runs that finished with answers."""
    by = {}
    for eng, rs in store.get_store().history(location_id, store.KEEP_RUNS).items():
        for r in rs:
            if r["status"] == "done" and r["answers"]:
                by.setdefault(r["started_at"], []).extend((eng, a) for a in r["answers"])
    return [{"at": k, "answers": v} for k, v in sorted(by.items())]


def _share(answers):
    return sum(1 for _, a in answers if a["mentioned"]) / len(answers)


def build(location_id):
    """The report data, or None with fewer than 2 completed checks (or an unknown business)."""
    st = store.get_store()
    loc = st.get_location(location_id)
    chk = checks_of(location_id)[-WINDOW:]
    if not loc or len(chk) < 2:
        return None
    shares = [_share(c["answers"]) for c in chk]
    half = len(shares) // 2
    delta = (sum(shares[half:]) / len(shares[half:]) - sum(shares[:half]) / half) * 100
    direction = "up" if delta >= STEADY_POINTS else "down" if delta <= -STEADY_POINTS else "steady"
    flat = [x for c in chk for x in c["answers"]]
    total = len(flat)
    counts, names = {}, {}
    for _, a in flat:
        for c in dict.fromkeys(a["competitors"]):
            n = runs._norm(c)
            if n:
                counts[n] = counts.get(n, 0) + 1
                names.setdefault(n, c)
    comps = [{"name": names[n], "answers": k, "pct": round(100 * k / total)}
             for n, k in sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))[:8]]
    engines = []
    for eng in LABELS:
        mine = [x for x in flat if x[0] == eng]
        if mine:
            engines.append({"engine": eng, "label": LABELS[eng], "pct": round(100 * _share(mine))})
    share_pct = round(100 * sum(shares) / len(shares))
    return {"business": loc["name"] or "Your business", "city": loc["city"], "checks": len(chk), "answers": total,
            "share_pct": share_pct,
            "trend": [{"at": c["at"], "pct": round(100 * s)} for c, s in zip(chk, shares)],
            "direction": direction, "delta_points": round(delta), "competitors": comps, "engines": engines,
            "questions": runs.prompts_for(loc), "period": chk[-1]["at"][:10],
            "summary": summary(loc["name"] or "Your business", share_pct, len(chk), direction, round(delta), comps)}


def summary(name, pct, n, direction, delta, comps):
    s = (f"Across the last {n} checks, {name} was named in about {pct}% of the AI answers we collected."
         if pct else f"Across the last {n} checks, {name} was not named in the AI answers we collected.")
    s += {"up": f" That is about {abs(delta)} points higher than in the earlier checks.",
          "down": f" That is about {abs(delta)} points lower than in the earlier checks.",
          "steady": " That is about the same as in the earlier checks."}[direction]
    if comps:
        s += " The names that appeared most often were " + ", ".join(c["name"] for c in comps[:3]) + "."
    return s


def explain(data):
    """The wording every report and email carries."""
    return (f"AI answers vary from one run to the next, even for the same question. These numbers come from the "
            f"questions and AI engines we asked, averaged across {data['checks']} checks. Mention share is the "
            f"percentage of answers that named {data['business']}. It describes what AI assistants said at those "
            "times. It is not a prediction, and it does not promise any result.")


# ---------------------------------------------------------------- rendering
def _e(x):
    return html.escape(str(x), quote=True)


def _brand_header(brand, business):
    brand = brand or {}
    name, logo = brand.get("brand_name") or "", brand.get("logo_url") or ""
    img = f'<img class="brand-logo" src="{_e(logo)}" alt="{_e(name or business)}" height="48">' if logo else ""
    return f'<header class="brand">{img}<p class="brand-name">{_e(name)}</p></header>'


def _rows(data):
    me = f'<tr class="me"><td>{_e(data["business"])} (this business)</td><td>{data["share_pct"]}%</td></tr>'
    return me + "".join(f'<tr><td>{_e(c["name"])}</td><td>{c["pct"]}%</td></tr>' for c in data["competitors"])


def render_page(data, brand):
    arrow = {"up": "Up", "down": "Down", "steady": "Steady"}[data["direction"]]
    trend = "".join(f'<tr><td>{_e(p["at"][:10])}</td><td>{p["pct"]}%</td></tr>' for p in data["trend"])
    eng = "".join(f'<li>{_e(e["label"])}: {e["pct"]}%</li>' for e in data["engines"])
    qs = "".join(f"<li>{_e(q)}</li>" for q in data["questions"])
    title = f'{(brand or {}).get("brand_name") or data["business"]}: AI visibility report for {data["business"]}'
    return ('<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            f'<title>{_e(title)}</title><link rel="stylesheet" href="/report/static/report.css"></head><body><main>'
            + _brand_header(brand, data["business"])
            + f'<h1>AI visibility report for {_e(data["business"])}</h1><p class="muted">Latest check: {_e(data["period"])}</p>'
            f'<section><p class="big">{data["share_pct"]}%</p><p>Mention share, averaged across {data["checks"]} checks. '
            f'Direction: <b>{arrow}</b> ({data["delta_points"]:+d} points).</p><p>{_e(data["summary"])}</p></section>'
            f'<section><h2>Trend</h2><table><thead><tr><th>Check date</th><th>Mention share</th></tr></thead><tbody>{trend}</tbody></table></section>'
            f'<section><h2>Competitors</h2><p class="muted">Share of answers that named each business.</p>'
            f'<table><thead><tr><th>Business</th><th>Share of answers</th></tr></thead><tbody>{_rows(data)}</tbody></table></section>'
            f'<section><h2>By AI engine</h2><ul>{eng}</ul></section>'
            f'<section><h2>Questions we asked</h2><ul>{qs}</ul></section>'
            f'<section class="note"><h2>How to read this report</h2><p>{_e(explain(data))}</p></section></main></body></html>')


def build_email(data, brand, location_id):
    """-> (subject, text, html). Carries the same wording, a link to the page and a working stop link."""
    sender = (brand or {}).get("brand_name") or data["business"]
    page, stop = report_link(location_id), unsubscribe_link(location_id)
    subject = f"{sender}: your monthly AI visibility report for {data['business']}"
    foot = (f"You get this email because {sender} set up a monthly report for this address. "
            f"To stop it, open {stop}")
    postal = (brand or {}).get("postal_address") or ""
    if postal:
        foot += f"\nSent by {sender}, {postal}"
    text = (f"{sender}\nAI visibility report for {data['business']}\n\n{data['summary']}\n\n"
            f"Mention share: {data['share_pct']}% (averaged across {data['checks']} checks)\n"
            + "".join(f"- {c['name']}: {c['pct']}% of answers\n" for c in data["competitors"][:5])
            + f"\n{explain(data)}\n\nFull report: {page}\n\n{foot}\n")
    body = (_brand_header(brand, data["business"]) + f'<h1>AI visibility report for {_e(data["business"])}</h1>'
            f'<p>{_e(data["summary"])}</p><p><b>Mention share: {data["share_pct"]}%</b> (averaged across {data["checks"]} checks)</p>'
            '<table cellpadding="4">' + _rows({**data, "competitors": data["competitors"][:5]}) + '</table>'
            f'<p>{_e(explain(data))}</p><p><a href="{_e(page)}">Open the full report</a></p>'
            f'<p style="color:#6b7280;font-size:12px">You get this email because {_e(sender)} set up a monthly report for this address. '
            f'<a href="{_e(stop)}">Stop these emails</a>.'
            + (f'<br>Sent by {_e(sender)}, {_e(postal)}' if postal else "") + '</p>')
    return subject, text, f'<!doctype html><html><body style="font-family:sans-serif">{body}</body></html>'


# ---------------------------------------------------------------- sending
def smtp_send(msg):
    cfg = config.get()
    with smtplib.SMTP(cfg["GHL_SMTP_HOST"], cfg["GHL_SMTP_PORT"], timeout=20) as s:
        s.starttls()
        if cfg["GHL_SMTP_USER"]:
            s.login(cfg["GHL_SMTP_USER"], cfg["GHL_SMTP_PASSWORD"])
        s.send_message(msg)


SENDER = smtp_send          # tests replace this; no mail leaves the process in tests


def mail_ready():
    cfg = config.get()
    return bool(cfg["GHL_SMTP_HOST"] and cfg["GHL_MAIL_FROM"] and cfg["GHL_PUBLIC_URL"] and cfg["GHL_TOKEN_KEY"])


def _mail_domain(addr):
    d = str(addr).rsplit("@", 1)[-1].strip(" >")
    return d if re.fullmatch(r"[A-Za-z0-9.-]+", d or "") else None


def send_report(location_id, brand, data):
    cfg = config.get()
    subject, text, body = build_email(data, brand, location_id)
    msg = EmailMessage()
    msg["Subject"], msg["To"] = subject, brand["recipient"]
    msg["From"] = f'{(brand.get("brand_name") or data["business"]).replace(chr(34), "")} <{cfg["GHL_MAIL_FROM"]}>'
    msg["Date"], msg["Message-ID"] = formatdate(localtime=False), make_msgid(domain=_mail_domain(cfg["GHL_MAIL_FROM"]))
    msg["List-Unsubscribe"] = f"<{unsubscribe_link(location_id)}>"
    msg["List-Unsubscribe-Post"] = "List-Unsubscribe=One-Click"
    msg.set_content(text)
    msg.add_alternative(body, subtype="html")
    SENDER(msg)


def send_due(now, plan_of):
    """Send this month's report where it is due. plan_of(loc_id) -> effective plan. Returns the location ids mailed.
    Due = Pro or trial, a recipient the installer typed, opted in and not stopped, the chosen day of the month reached,
    this month not yet sent, and at least 2 checks. The month is claimed before the send and released if it fails."""
    if not mail_ready():
        return []
    st, period, sent = store.get_store(), now.strftime("%Y-%m"), []
    for lid, b in st.list_brands():
        if not (b["recipient"] and b["send_opt_in"] and not b["unsubscribed_at"]) or now.day < b["send_day"]:
            continue
        loc = st.get_location(lid)
        if not loc or not loc["active"] or plan_of(loc) not in ("pro", "trial"):
            continue
        data = build(lid)
        if data is None or not st.claim_report(lid, period):
            continue
        try:
            send_report(lid, b, data)
            sent.append(lid)
        except Exception as e:                     # never echo the message: it may carry server details
            print(f"report mail failed: {type(e).__name__}", flush=True)
            st.release_report(lid, period, b["last_sent_period"])
    return sent
