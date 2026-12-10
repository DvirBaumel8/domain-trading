"""Every word a visitor or an installer's client can read. One place, so one test can check it.
Never: HighLevel, GHL, sub-account, agency, location. Never a ranking promise or a guarantee."""
import html, re

PRODUCT = "AI Visibility Prospect Audit"
VARY_NOTE = ("AI answers vary: the same question can get a different answer on another day or from another assistant. "
             "This is a snapshot of one moment, not a promise of future results.")
SOURCE_NOTE = ("These answers come from two AI assistants. One answers from its own knowledge; the other may also search the web. "
               "Answers vary between asks and between assistants, so this is a snapshot of one moment.")
SAMPLE_NOTE = ("Sample mode: these results come from stored examples, not from a live check of your business. "
               "A live check is not switched on yet.")
NO_ANSWER = "No answer received"
NAMED, NOT_NAMED = "Named", "Not named"
INSTEAD = "Named instead"
DEFAULT_TAG = "ai-visibility-audit"

MSG = {
    "ip_limit": "Too many checks have been started from this connection today. Please try again tomorrow.",
    "visitor_limit": "A check for this email has already been run the maximum number of times today. Please try again tomorrow.",
    "installer_day": "This business has reached its daily limit of checks. Please try again tomorrow.",
    "installer_month": "This business has reached its monthly limit of checks. Please try again next month.",
    "global_cap": "Checks are paused for now. Please try again later.",
    "paused": "Checks are paused for now. Please try again later.",
    "invalid": "Please enter a valid email and a business name or website.",
    "failed": "We could not finish your check. Nothing was recorded. Please try again later.",
    "delivery": "We could not save your report, so no result is shown. Please try again later.",
    "not_installed": "This check is not connected yet, so no result can be shown. Nothing was recorded.",
    "retry": "Please check and send again in a moment.",
    "bot": "We could not accept this submission. Please reload the page and try again.",
    "unknown_form": "This check is not available.",
    "unauthorized": "Not authorized.",
}


def esc(s):
    return html.escape(str(s), quote=True)


HEX = re.compile(r"^#[0-9a-fA-F]{6}$")


def safe_colour(v, default):
    return v if isinstance(v, str) and HEX.match(v) else default


def safe_logo(v):
    return v if isinstance(v, str) and v.startswith("https://") and not any(c in v for c in '"\'<> \n\r') else ""


def default_questions(category, city):
    c, t = category or "business", city or "my area"
    return [f"Who are the best {c} businesses in {t}?",
            f"Which {c} company in {t} would you recommend, and why?",
            f"I need a {c} in {t}. Who should I contact?"]


def _page(brand, body, colour, accent, logo):
    logo_html = f'<img src="{esc(logo)}" alt="" height="40">' if logo else ""
    return (f'<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            f'<meta name="robots" content="noindex"><title>{esc(brand)}</title><style>'
            f'body{{font-family:system-ui,sans-serif;margin:0;background:#f6f7f9;color:#1d2330}}main{{max-width:560px;margin:0 auto;padding:24px}}'
            f'header{{background:{colour};color:#fff;padding:16px 24px;display:flex;gap:12px;align-items:center}}h1{{font-size:20px;margin:0}}'
            f'.card{{background:#fff;border-radius:10px;padding:16px;margin:12px 0;border-left:6px solid {accent}}}'
            f'label{{display:block;margin:12px 0 4px;font-weight:600}}input{{width:100%;padding:10px;box-sizing:border-box}}'
            f'button{{margin-top:16px;background:{accent};color:#fff;border:0;padding:12px 20px;border-radius:8px;font-size:16px}}'
            f'.note{{font-size:14px;color:#4a5365}}</style></head><body><header>{logo_html}<h1>{esc(brand)}</h1></header><main>{body}</main></body></html>')


def form_page(inst, message="", token="", values=None, sample=False):
    v = lambda k: f' value="{esc((values or {}).get(k, ""))}"'  # noqa: E731
    msg = f'<p class="card" role="alert">{esc(message)}</p>' if message else ""
    smp = f'<p class="card note" role="note">{esc(SAMPLE_NOTE)}</p>' if sample else ""
    body = (f'{smp}{msg}<p>See whether AI assistants name your business when people ask about your area.</p>'
            f'<form method="post" action="/f/{esc(inst["id"])}/scan">'
            f'<input type="hidden" name="ft" value="{esc(token)}">'
            '<div style="position:absolute;left:-9999px" aria-hidden="true"><label for="fax">Leave this empty</label>'
            '<input id="fax" name="fax" tabindex="-1" autocomplete="off"></div>'
            '<label for="name">Your name (optional)</label><input id="name" name="name"'+v('name')+' autocomplete="name">'
            '<label for="business">Business name</label><input id="business" name="business"'+v('business')+'>'
            '<label for="website">Website (optional)</label><input id="website" name="website" placeholder="https://"'+v('website')+'>'
            '<label for="city">City</label><input id="city" name="city"'+v('city')+'>'
            '<label for="category">Category</label><input id="category" name="category" placeholder="for example, dentist"'+v('category')+'>'
            '<label for="email">Email</label><input id="email" name="email" type="email" required'+v('email')+'>'
            '<button type="submit">Run my check</button></form>'
            f'<p class="note">{esc(VARY_NOTE)}</p>')
    return _style(inst, body)


def _style(inst, body):
    return _page(inst["brand"], body, safe_colour(inst.get("colour"), "#1f3a5f"), safe_colour(inst.get("accent"), "#2f7d5b"), safe_logo(inst.get("logo_url")))


def result_blocks(business, per_question):
    out = [f"<h2>{esc(business)}</h2>"]
    for q in per_question:
        status = NO_ANSWER if q["named"] is None else NAMED if q["named"] else NOT_NAMED
        instead = ""
        if q["others"]:
            instead = f'<p>{INSTEAD}: {esc(", ".join(q["others"]))}</p>'
        out.append(f'<div class="card"><p><strong>{esc(q["question"])}</strong></p><p>{status}</p>{instead}</div>')
    return "".join(out)


def result_page(inst, business, score, per_question, report_url=None, live=False):
    link = f'<p><a href="{esc(report_url)}">Open your report</a></p>' if report_url else ""
    body = (result_blocks(business, per_question) + f"<p>Score: {int(score)} out of 100</p>{link}"
            f'<p class="note">{esc(VARY_NOTE)}</p>' + (f'<p class="note">{esc(SOURCE_NOTE)}</p>' if live else f'<p class="note">{esc(SAMPLE_NOTE)}</p>'))
    return _style(inst, body)


def error_page(inst, message):
    return _style(inst, f'<p class="card" role="alert">{esc(message)}</p><p class="note">{esc(VARY_NOTE)}</p>')


def crm_note(business, score, per_question, report_url, live=False):
    lines = [f"{PRODUCT}: {business}", f"Score: {int(score)} out of 100", f"Report: {report_url}"]
    for q in per_question:
        lines.append(f'- {q["question"]} -> {NO_ANSWER if q["named"] is None else NAMED if q["named"] else NOT_NAMED}' + (f' ({INSTEAD}: {", ".join(q["others"])})' if q["others"] else ""))
    lines.append(VARY_NOTE)
    lines.append(SOURCE_NOTE if live else SAMPLE_NOTE)
    return "\n".join(lines)
