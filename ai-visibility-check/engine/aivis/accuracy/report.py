"""R1 AI Accuracy Audit: the basic HTML report (CR-R1-ACCURACY part 2). Pure: Evaluation in, one HTML string out.
All four cell types, the Gemini column, the headline, the notice A.11, the method box, "Where to correct it", the clean and
mostly-missing copy. Every typed or assistant-written string is escaped; links are http or https only. There is no
`<div class='page'>` marker (an existing part-2 test forbids it) and no PDF word: part 3 wraps the report in PAGE_MARKER, which
delivery.report_html recognises for an accuracy order and puts the PDF download button right after. The internal notes of
texts.py are mapped to plain words."""
import html as _html
import re

from . import matcher as M
from . import texts
from .facts import DAY_NAMES, DAYS
from .score import COUNTED, ENGINES, fact_order

# (b) buyer-friendly notes: the internal labels never reach the buyer
NOTE_MAP = {
    texts.NOTE_NO_BLOCK: "Could not tell: the answer did not give this fact in a form we could check",
    texts.NOTE_CHANGED: "Could not tell: the two answers did not agree",
    texts.NOTE_DISAGREE: "Could not tell: the answers about this day did not agree",
    "answers disagree": "Could not tell: the answers about this day did not agree",
    "more than one number": "Could not tell: the answer gave more than one number",
    "more than one website": "Could not tell: the answer gave more than one website",
    "direction differs": "Could not tell: the street direction (north, south, east or west) was not the same in the answer",
}
SAFE_URL = re.compile(r"https?://[^\s<>\"']+", re.I)
STATUS_CLASS = {M.RIGHT: "right", M.DIFFERS: "differs", M.NOT_STATED: "notstated", M.COULD_NOT_TELL: "unsure"}
METHOD_TEXT = ("For each assistant we asked up to four questions about your business by its name and city. We did not send "
               "the phone number, street address, hours, website or email address you typed. We then compared each answer "
               "with what you typed, using fixed rules and no AI. When an answer was unclear, the result says Could not "
               "tell, not Differs. When a ChatGPT or Claude answer differed, we asked the same question once more (at most "
               "six times in all) and the result says whether the second answer agreed.")
NO_ANSWER_TEXT = "No answer received."
PAGE_MARKER = "<div class='accuracy-report'>"      # where delivery.report_html puts the PDF download button (R1 orders only)


def esc(v) -> str:
    """Text node: &, < and > escaped (quotes stay readable, so the fixed notices can be compared character for character)."""
    return _html.escape(str(v if v is not None else ""), quote=False)


def attr(v) -> str:
    """Attribute value: quotes escaped too."""
    return _html.escape(str(v if v is not None else ""), quote=True)


def answer_label(engine: str) -> str:
    """'AI-generated answer from ChatGPT API' (OpenAI and Anthropic display rules); Gemini has none."""
    return "" if engine == "gemini" else texts.ANSWER_LABEL.format(engine=engine_name(engine))


def _labelled(engine: str) -> str:
    lab = answer_label(engine)
    return f"<br><small>{esc(lab)}</small>" if lab else ""


def note_text(note: str) -> str:
    return NOTE_MAP.get(note, note)


def engine_name(e: str) -> str:
    return texts.ENGINE_NAMES.get(e, e)


def fact_label(fact: str, facts) -> str:
    if fact == "phone":
        return "Phone number"
    if fact == "address":
        return "Street address"
    if fact == "website":
        return "Website"
    if fact.startswith("hours_"):
        return "Hours: " + DAY_NAMES[DAYS.index(fact[6:])]
    if fact.startswith("service_"):
        i = int(fact.split("_")[1]) - 1
        return "Service: " + (facts.services[i] if i < len(facts.services) else "")
    return fact


def typed_value(fact: str, facts) -> str:
    if fact == "phone":
        return facts.phone
    if fact == "address":
        return ", ".join(x for x in (facts.street, facts.city, facts.zip) if x)
    if fact == "website":
        return facts.website
    if fact.startswith("hours_"):
        return facts.hours_text(DAYS.index(fact[6:]))
    if fact.startswith("service_"):
        i = int(fact.split("_")[1]) - 1
        return facts.services[i] if i < len(facts.services) else ""
    return ""


def links(urls) -> str:
    """Cited pages as clickable links (http and https only, escaped)."""
    out = [f'<a href="{attr(u)}" rel="noopener noreferrer nofollow">{esc(u)}</a>'
           for u in dict.fromkeys(urls or []) if SAFE_URL.fullmatch(str(u))]
    return "<br>".join(out)


def partial_note(partial: dict) -> str:
    """The first-page sentence of a partial report: names the missing assistants (never a number of dollars)."""
    names = " and ".join(engine_name(e) for e in partial.get("missing", []))
    shown = " and ".join(engine_name(e) for e in partial.get("usable", []))
    why = ("could not answer after we retried" if partial.get("reason") == "engine_unavailable"
           else "was not asked because this run reached its time or cost limit")
    return f"Partial report: {names} {why}, so this report shows {shown} only."


def _cell_html(r, facts) -> str:
    c = r.cell
    label = texts.STATUS_LABELS[c.status]
    note = note_text(c.note)
    bits = [f'<b class="status">{esc(label)}</b>']
    if note and note != label:
        bits.append(f"<br><small>{esc(note)}</small>")
    shown = c.quote if c.status in (M.DIFFERS, M.COULD_NOT_TELL) and c.quote else c.said
    if shown:
        bits.append(f"<blockquote>{esc(shown)}</blockquote>" + _labelled(r.engine))
    if r.citations and r.engine != "gemini":
        bits.append(f"<small>{links(r.citations)}</small>")
    return f'<td class="cell {STATUS_CLASS[c.status]}">{"".join(bits)}</td>'


def _table(ev) -> str:
    head = "".join(f"<th>{esc(texts.GEMINI_HEADER if e == 'gemini' else engine_name(e))}</th>" for e in ENGINES)
    rows = []
    for fact in fact_order(ev.facts):
        cells = ""
        for e in ENGINES:
            r = ev.results.get((e, fact))
            cells += _cell_html(r, ev.facts) if r else '<td class="cell"></td>'
        rows.append(f"<tr><th scope='row'>{esc(fact_label(fact, ev.facts))}</th><td>{esc(typed_value(fact, ev.facts))}</td>{cells}</tr>")
    return (f"<table><thead><tr><th>Fact</th><th>What you typed</th>{head}</tr></thead><tbody>{''.join(rows)}</tbody></table>"
            f"<p><small>{esc(texts.GEMINI_NOTE)}</small></p>")


def _answers(ev) -> str:
    out = []
    for e in ENGINES:
        blocks = []
        for q in ev.plan:
            rec = ev.answers.get((e, q.id, 1))
            if rec is None or rec.parsed is None:
                blocks.append(f"<p>{esc(NO_ANSWER_TEXT)}</p>")
                continue
            cites = "" if e == "gemini" else links(rec.citations)
            blocks.append(f"<blockquote>{esc(rec.parsed.prose)}</blockquote>" + (f"<p><small>{cites}</small></p>" if cites else ""))
        out.append(f"<h3>{esc(engine_name(e))}</h3><p><small>{esc(texts.ANSWER_LABEL.format(engine=engine_name(e)))}</small></p>"
                   + "".join(blocks))
    return "".join(out)


def _corrections(ev) -> str:
    if ev.counts["D"] <= 0 or not ev.corrections:
        return ""
    items = []
    for c in ev.corrections:
        other = ", ".join(f'<a href="{attr(u)}" rel="noopener noreferrer nofollow">{esc(n)}</a>' if u else esc(n)
                          for n, u in c["links"])
        cited = f"<br><small>Page the assistant cited: {links(c['pages'])}</small>" if c["pages"] else ""
        items.append(f"<li><b>{esc(fact_label(c['fact'], ev.facts))}</b>: {esc(c['text'])}. Other official pages: {other}.{cited}</li>")
    return (f"<h2>{esc(texts.CORRECT_IT_TITLE)}</h2><ol>{''.join(items)}</ol><p><small>{esc(texts.CHATGPT_BETA_LINE)}</small></p>")


def _came_from(ev) -> str:
    rows = []
    for fact in fact_order(ev.facts):
        for e in COUNTED:
            r = ev.results.get((e, fact))
            if r and r.cell.status == M.DIFFERS:
                cites = links(r.citations)
                rows.append(f"<li><b>{esc(fact_label(fact, ev.facts))}</b>, {esc(engine_name(e))}: "
                            f"<blockquote>{esc(r.cell.quote)}</blockquote>" + _labelled(e) + (f"<small>{cites}</small>" if cites else "") + "</li>")
    return f"<h2>{esc(texts.DIFFERENT_ANSWER_TITLE)}</h2><ul>{''.join(rows)}</ul>" if rows else ""


def render(ev, partial=None) -> str:
    f = ev.facts
    lead, *rest = ev.headline
    parts = [f"<h1>{esc(texts.ACCURACY_NAME)}</h1>", f"<p><b>{esc(f.business_name)}</b>, {esc(f.city)}</p>"]
    if partial:
        parts.append(f"<p><b>{esc(partial.get('note') or partial_note(partial))}</b> See our "
                     '<a href="/refunds.html">refund policy</a>.</p>')
    parts.append(f'<p class="notice">{esc(ev.notice)}</p>')
    parts.append(f"<h2>{esc(lead)}</h2>" + "".join(f"<p>{esc(t)}</p>" for t in rest))
    parts.append(_table(ev))
    parts.append(_corrections(ev))
    parts.append(_came_from(ev))
    parts.append("<h2>What each assistant said</h2>" + _answers(ev))
    parts.append(f"<h2>How this was checked</h2><p>{esc(METHOD_TEXT)}</p>")
    parts.append(f"<p>{esc(texts.WHAT_THIS_IS_NEUTRAL)}</p><p>{esc(texts.NOT_INCLUDED_LINE)}</p>")
    body = "".join(p for p in parts if p)
    body = f"{PAGE_MARKER}{body}</div>"
    return ('<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="robots" content="noindex,nofollow">'
            '<meta name="referrer" content="no-referrer"><meta name="viewport" content="width=device-width,initial-scale=1">'
            f'<title>{esc(texts.ACCURACY_NAME)}</title><link rel="stylesheet" href="/assets/style.css"></head><body><section>'
            f'<div class="wrap" style="max-width:960px">{body}</div></section></body></html>')
