"""Polished short client report (HTML, print-ready for PDF).

render(result, sample=..., anonymize=..., brand=..., run_note=...)
- sample=True adds a SAMPLE ribbon and a box explaining exactly how the data
  was made. It makes no claim about engines that were not used.
- anonymize=True replaces every business name except the target label with
  'Practice A', 'Practice B'... (for public pages).
"""
import datetime as _dt
import html
import re
import string

from .niches import niche_label
from .parse import GENERIC_WORDS
from .report import GRADE_LABEL
from . import names as names_mod
from .score import other_businesses
from . import report_parts as rp
from .sources import TYPE_LABEL, host_of, host_type, unresolved_line

E = html.escape

CSS = """
*{box-sizing:border-box}body{margin:0;background:#f4f6fb;font-family:Inter,'Segoe UI',Arial,sans-serif;color:#111827;font-size:15px;line-height:1.5}
.page{position:relative;max-width:860px;margin:24px auto;background:#fff;border-radius:14px;padding:34px 40px;
box-shadow:0 6px 24px rgba(17,24,39,.08);overflow:hidden}
.ribbon{position:absolute;top:22px;right:-46px;transform:rotate(45deg);background:#334155;color:#fff;font-weight:800;
letter-spacing:.12em;padding:6px 60px;font-size:12px}
.brand{display:flex;align-items:center;gap:10px;color:#4f46e5;font-weight:800;font-size:14px;letter-spacing:.04em}
.brand i{display:inline-block;width:22px;height:22px;border-radius:6px;background:linear-gradient(135deg,#6366f1,#06b6d4)}
h1{font-size:26px;margin:10px 0 2px;overflow-wrap:break-word;hyphens:none}.sub{color:#6b7280;font-size:13px}
.notice{margin:16px 0;border:1px solid #cbd5e1;border-left:4px solid #475569;background:#f8fafc;border-radius:10px;padding:12px 14px;color:#111827}
.summary{margin:18px 0 0;border:1px solid #e5e7eb;border-radius:14px;padding:20px;background:#fff;box-shadow:0 2px 10px rgba(17,24,39,.05)}
.verdict{font-size:17px;font-weight:600;margin:0 0 14px}
.grid{display:grid;grid-template-columns:190px 1fr;gap:22px;align-items:center}
.gauge{width:170px;height:170px;border-radius:50%;display:grid;place-items:center;
background:conic-gradient(var(--c) calc(var(--v)*1%),#e5e7eb 0)}
.gauge div{width:128px;height:128px;border-radius:50%;background:#fff;display:grid;place-items:center;text-align:center}
.gauge b{font-size:40px;display:block}.gauge span{font-size:11px;color:#6b7280}
.kpis{display:grid;grid-template-columns:repeat(3,1fr);gap:10px}
.kpi{background:#f9fafb;border:1px solid #eef0f4;border-radius:10px;padding:12px}.kpi b{font-size:22px;display:block}.kpi span{font-size:12px;color:#4b5563}
.counted{margin:12px 0 0;color:#111827}
.disclose{margin:14px 0 0;border:1px solid #e5e7eb;background:#f8fafc;border-radius:12px;padding:14px 16px;color:#111827}
.disclose p{margin:0 0 6px}.disclose p:last-child{margin:0}
h2{font-size:15px;margin:26px 0 8px;text-transform:uppercase;letter-spacing:.06em;color:#374151}
table{width:100%;border-collapse:collapse;font-size:13px}th,td{text-align:left;padding:7px 8px;border-bottom:1px solid #eef0f4;vertical-align:top}
th{color:#6b7280;font-weight:600;font-size:12px}
table.qt{table-layout:fixed}table.qt th,table.qt td{overflow-wrap:normal;word-break:normal;hyphens:none}
table.qt col.qc{width:34%}
.st{display:inline-block;font-size:12px;font-weight:600;border-radius:999px;padding:2px 9px;white-space:nowrap}
.st.y{background:#dcfce7;color:#14532d}.st.n{background:#fee2e2;color:#7f1d1d}.st.na{background:#e5e7eb;color:#374151}
.pill{display:inline-block;font-size:12px;border-radius:999px;padding:2px 9px;margin:0 4px 4px 0;background:#eef2ff;color:#3730a3;white-space:nowrap}
.inst-l{display:none}
.bar{height:9px;border-radius:5px;background:#e0e7ff}.bar i{display:block;height:9px;border-radius:5px;background:#6366f1}
.q{background:#f9fafb;border-left:3px solid #6366f1;border-radius:6px;padding:10px 12px;font-size:13px}
.warn{background:#f9fafb;border-left:3px solid #64748b}
.chips{margin-top:8px}.chip{display:inline-block;font-size:12px;border:1px solid #e5e7eb;border-radius:999px;padding:2px 9px;margin:0 4px 4px 0;background:#fff}
details.cc{margin-top:8px}details.cc summary{cursor:pointer;font-weight:600;color:#3730a3}
.print-list{display:none}
ol.recs{list-style:none;padding:0;margin:0;counter-reset:rec}
.rec{border:1px solid #e5e7eb;border-radius:12px;padding:12px 14px 12px 52px;margin:0 0 10px;position:relative;font-size:13.5px}
.steps{margin:6px 0;overflow-wrap:break-word}.steps div{margin:0 0 4px;padding-left:12px;border-left:2px solid #e5e7eb}
.rec:before{counter-increment:rec;content:counter(rec);position:absolute;left:14px;top:12px;width:26px;height:26px;border-radius:50%;
background:#eef2ff;color:#3730a3;font-weight:700;display:grid;place-items:center;font-size:13px}
.tag{display:inline-block;font-size:11.5px;border-radius:999px;padding:1px 9px;margin:6px 6px 0 0;background:#eef2ff;color:#3730a3}
.tag.e{background:#ecfdf5;color:#065f46}
.foot{margin-top:22px;font-size:11.5px;color:#6b7280;border-top:1px solid #eef0f4;padding-top:10px}
@media(max-width:640px){.page{margin:0;border-radius:0;padding:18px 16px}.ribbon{position:static;transform:none;display:block;margin:-18px -16px 12px;padding:4px 0;text-align:center}\
.summary{padding:14px}.grid{grid-template-columns:1fr;justify-items:center}.grid>div{min-width:0;max-width:100%}.kpis{grid-template-columns:1fr;width:100%}\
.kpi b,.kpi span{overflow-wrap:break-word}h1{font-size:22px}table{font-size:12.5px}\
.tw{overflow-x:auto;-webkit-overflow-scrolling:touch}th{white-space:nowrap}\
table.qt,table.qt tbody,table.qt tr,table.qt td{display:block;width:100%}table.qt colgroup,table.qt tr.qh{display:none}\
table.qt tr{border:1px solid #e5e7eb;border-radius:12px;padding:10px 12px;margin:0 0 10px}table.qt td{border:0;padding:3px 0}\
table.qt td.qq{font-weight:600;margin-bottom:4px}table.qt td.eng:before{content:attr(data-label) ": ";color:#4b5563}\
.inst-l{display:inline;color:#4b5563}}
@page{size:Letter;margin:10mm}@media print{*{-webkit-print-color-adjust:exact;print-color-adjust:exact}body{background:#fff}tr,li,.q,.kpi,.notice,.summary,.disclose,.rec{break-inside:avoid}h2{break-after:avoid}.page{box-shadow:none;margin:0;border-radius:0;padding:6px 8px;zoom:.78}h2{margin:14px 0 6px}.ribbon{top:14px}details.cc{display:none}.print-list{display:block}}
"""


_EXAMPLE_HOSTS = re.compile(r" \(for example [A-Za-z0-9.-]+(?:, [A-Za-z0-9.-]+)*\)")


MAX_LISTED = 60         # names printed in "could not confirm" (screen: all, in a <details>); the rest is "and M more"
STATUS = {"y": "Named", "n": "Not named", "na": "No answer"}


def status_badge(n, a):
    """One engine's answer(s) to one question as a text badge (colour plus words, never a glyph alone)."""
    if not a:
        return f"<span class='st na'>{STATUS['na']}</span>"
    if not n:
        return f"<span class='st n'>{STATUS['n']}</span>"
    return f"<span class='st y'>{STATUS['y'] if n == a else f'Named {n} of {a}'}</span>"


def _wrap_tables(page):
    """Every table sits in a .tw box: on a phone the box scrolls sideways, so no word is broken and no column is cut
    off (desktop and print: the box has no style)."""
    return page.replace("<table>", "<div class='tw'><table>").replace("</table>", "</table></div>")


def _evidence_text(e, anonymize=False):
    """An anonymized report drops the "(for example host, host)" list: a practice's own host would name it, and the
    stored anonymized hosts (siteNN.example) read like an unfilled placeholder."""
    if anonymize:
        e = _EXAMPLE_HOSTS.sub("", e)
    return e if e.startswith("Observed:") else "Evidence: " + e


_PAGE = re.compile(r"https://\S+[^\s.,;:)]")


def step_text(step, anonymize=False):
    """An anonymized report never prints a cited address (it can name a business): only the site of a public listing."""
    def hide(m):
        host = host_of(m.group(0))
        return "a practice page (address hidden here)" if host_type(host) == "practice" else f"a page on {host}"
    return _PAGE.sub(hide, step) if anonymize else step


def sample_notice(run_note, anonymize, paid_settings=False):
    """The sample note of the public sample, the same words in the HTML and the PDF (no drift). paid_settings: the
    sample was run on a paid report's own settings (it has a run record): its run note says how a paid report differs."""
    tail = ("" if paid_settings else
            " A paid report checks ChatGPT, Gemini and Claude, on more questions and repeats; its numbers will differ "
            "from this sample.")
    return run_note + (" Business names are hidden on this public sample." if anonymize else "") + tail


def _agency_css(accent):
    if not accent:
        return ""
    return (f".brand{{color:{accent}}}.bar i{{background:{accent}}}.q{{border-left-color:{accent}}}"
            f".tag{{color:{accent}}}")


def _alias_map(names, keep):
    letters = list(string.ascii_uppercase) + [a + b for a in string.ascii_uppercase for b in string.ascii_uppercase]
    out, i = {}, 0
    for n in names:
        if n == keep or n in out:
            continue
        out[n] = f"Practice {letters[i]}"
        i += 1
    return out


def _known_names(result, others):
    """Every business name the report knows (other than the target), in report order: the other-businesses list,
    then every mention's register name and raw text. -> [(label, [variants])], one entry per business."""
    target = result.target
    groups, index = [], {}

    def add(label, *variants):
        key = label.lower()
        if key not in index:
            index[key] = len(groups)
            groups.append((label, []))
        v = groups[index[key]][1]
        v.extend(x for x in (label, *variants) if x and x not in v)
    for n, _, _, _ in others:
        add(n)
    for _, ms, _ in result.records:
        for m in ms:
            if m.roster_name == target:
                continue
            add((m.roster_name or m.raw).strip(), m.raw.strip(), (m.roster_name or "").strip())
    for n, _, _ in result.score.competitors:
        if n != target:
            add(n)
    return groups


# Words that may stay in an anonymized page even when a business name contains them: they are plain trade or
# question wording (the generic words of parse.GENERIC_WORDS and these), never a way to find one business.
COMMON_WORDS = frozenset("emergency urgent general gentle sedation trusted highly rated best top local quality "
                         "nearby affordable same-day prosthodontics prosthodontist implants dentistry "
                         # plain English and report wording that some register names also use (the 18 Dec sample's
                         # names: "Your ...", "Root ...", "Community ...", "Hygiene ..."); a whole name is still aliased
                         "your about have most root hygiene community association complex restorative work".split())
CITY_LABEL = "your city"


def _words(text):
    return re.findall(r"[A-Za-z][A-Za-z'-]*[A-Za-z]|[A-Za-z]", text)


def _distinctive(text, skip=()):
    """The words of a business name that identify it: four letters or more, not generic trade wording."""
    return [w for w in _words(text) if len(w) >= 4 and w.lower() not in GENERIC_WORDS
            and w.lower() not in COMMON_WORDS and w.lower() not in skip]


def _city_name(city):
    return (city or "").split(",")[0].strip()


def _guard(page, secret, city="", tokens=()):
    """Last line of defence of an anonymized report: no known business name may be left in the HTML (as it is, or as a
    whole word of a name, e.g. inside a quote), and neither may the city the run was made for."""
    low = page.lower()
    for n in secret:
        if n.lower() in low or E(n).lower() in low:
            raise ValueError("anonymized report still contains a business name")
    words = [w for w in tokens if w] + ([_city_name(city)] if _city_name(city) else [])
    for w in words:
        if re.search(r"(?<![a-z0-9])" + re.escape(w.lower()) + r"(?![a-z0-9])", low):
            raise ValueError("anonymized report still contains a business name or the city")
    return page


def _word_rx(words):
    return re.compile(r"(?<!\w)(?:" + "|".join(re.escape(n) for n in sorted(words, key=len, reverse=True)) + r")(?!\w)",
                      re.I) if words else None


def _scrubber(amap, city="", wmap=None, city_label=CITY_LABEL):
    """text -> text with every known name replaced by its alias (longest names first, case-insensitive, whole words)
    and the city of the run replaced by CITY_LABEL. Stable: one name, one alias, everywhere. wmap ({word: alias}):
    the distinctive words of the names, replaced too (used for quotes, where an answer may give half a name)."""
    names_rx, words_rx = _word_rx(amap), _word_rx(wmap)
    cname = _city_name(city)
    state = (city or "").split(",")[1].strip() if "," in (city or "") else ""
    city_rx = re.compile(r"(?<!\w)" + re.escape(cname) + (r"(?:\s*,\s*" + re.escape(state) + r")?" if state else "") + r"(?!\w)",
                         re.I) if cname else None

    def scrub(t, words=False):
        if names_rx:
            t = names_rx.sub(lambda m: amap[m.group(0).lower()], t)
        if words and words_rx:
            t = words_rx.sub(lambda m: wmap[m.group(0).lower()], t)
        return city_rx.sub(city_label, t) if city_rx else t
    return scrub


def _anonymizer(result, others, tlabel, city_label=None):
    """-> (scrub, secret names, secret words, city name). scrub(text) replaces every known name by its alias, the
    city by CITY_LABEL; scrub(text, words=True) also replaces each distinctive word of a name (the target's own words
    by its label). Used by the HTML and the PDF alike, so an alias is the same in both. city_label replaces the city
    (default CITY_LABEL); the public sample passes its public city, which is not the fixture's city."""
    target = result.target
    groups = _known_names(result, others)
    aliases = _alias_map([g[0] for g in groups], target)
    city_words = {w.lower() for w in _words(_city_name(result.city))}
    amap, secret, words = {}, [], {}
    for label, variants in groups:
        alias = aliases.get(label, tlabel)
        for v in variants:
            if len(v) >= 3:
                amap.setdefault(v.lower(), alias)
        if len(re.sub(r"[^A-Za-z]", "", label)) >= 4 and label.lower() != tlabel.lower():
            secret.extend(v for v in variants if len(re.sub(r"[^A-Za-z]", "", v)) >= 4)
            for v in variants:
                for w in _distinctive(v, city_words):
                    words.setdefault(w.lower(), alias)
    for w in _distinctive(target, city_words):          # the target's own words: its label
        words.setdefault(w.lower(), tlabel)
    amap.setdefault(target.lower(), tlabel)
    keep = {w.lower() for w in _distinctive(tlabel)}
    # a "name" that is a plain phrase of one of our own public questions (the 18 Dec sample: "Dental Anxiety") identifies
    # no business: it is shown as it is everywhere, never aliased and never secret, so the questions read as asked
    texts = [p.text.lower() for p in result.prompts]
    asked = {n for n in amap if amap[n] != tlabel
             and any(re.search(r"(?<!\w)" + re.escape(n) + r"(?!\w)", t) for t in texts)}
    asked_words = {w.lower() for n in asked for w in _distinctive(n, city_words)}
    secret = [v for v in secret if v.lower() not in asked]
    words = {w: a for w, a in words.items() if w not in asked_words}
    amap = {n: a for n, a in amap.items() if n not in asked}
    # a public city label naming the run's own city (the 18 Dec sample: a real Raleigh run shown as Raleigh) is a
    # disclosed fact, not a secret: the guard then checks names only
    shown = city_label and _city_name(city_label).lower() == _city_name(result.city).lower()
    return (_scrubber(amap, result.city, words, city_label or CITY_LABEL), secret, [w for w in words if w not in keep],
            "" if shown else _city_name(result.city))


FREE_MODEL = rp.FREE_MODEL


def rp_quotes(ev, target, anonymize):
    """The "Why AI picked the top names" lines, HTML and PDF alike: [(name, [quotes])], the target left out. An
    anonymized report keeps only quotes that still read as a sentence (report_parts.readable_quote); a name left with
    none says that no reason was given."""
    return [(n, [q for q in qs if rp.readable_quote(q)] if anonymize else qs)
            for n, qs in ev.get("quotes", []) if n != target]


ACCENT_RE = re.compile(r"#[0-9a-fA-F]{6}")
HEALTH_NICHES = rp.HEALTH_NICHES
NOT_MEDICAL = "This report measures how AI assistants name businesses. It is not medical advice."   # agency footer
UNBRANDED_NAME = "AI Visibility Report"
OUTAGE_NOTE = "Named by AI, not verified: the official register could not be checked today."


def method_footer(result, date, sample_run=False):
    """The fixed method footer of every agency report (branded or not): engines used, answers counted,
    run date, and the honest limits. Health niches add the not-medical-advice line."""
    one = rp.uniform_mode(result.score.providers)
    engines = rp.engines_line(result.score.providers)
    if one:
        engines += f"; every answer used {one.replace('-', ' ')}" + (" on that run" if sample_run else "")
    elif result.score.providers:
        engines += ". " + rp.MODE_NOTE.rstrip(".")
    text = (f"Method: engines used: {engines}. Answers counted: {result.score.total_answers}. Run date: {date}. "
            "Results vary from run to run; no ranking is promised.")
    if rp.method_sentence(result, date):
        text += " " + rp.method_sentence(result, date)
    if result.niche.key in HEALTH_NICHES:
        text += " " + NOT_MEDICAL
    return text


def render(result, sample=False, anonymize=False, brand="AI Visibility Check", target_label=None,
           run_note="", date=None, register=None, partial_note="", names_asked=None, names_min=0,
           logo=None, accent=None, hide_vendor=False, footer=None, prepared_for=None, contact_line=None,
           report_id=None, support_email=None, city_label=None) -> str:
    """logo (a data: URI), accent (#rrggbb), hide_vendor, footer, prepared_for and contact_line are the agency
    options: with none of them the output is byte-for-byte the same as before they existed."""
    agency = bool(logo or accent or hide_vendor or footer or prepared_for or contact_line)
    accent = accent if accent and ACCENT_RE.fullmatch(accent) else None
    if logo and not re.fullmatch(r"data:image/(png|jpeg);base64,[A-Za-z0-9+/=]+", logo):
        logo = None
    s = result.score
    target = result.target
    tlabel = target_label or target
    unv = []
    for ans, ms, _ in result.records:
        for m in ms:
            if not m.verified:
                unv.append(m.raw)
    total_named = sum(len(ms) for _, ms, _ in result.records)
    reg = getattr(result, "has_register", False)
    others = other_businesses(result.records, target)     # the one list: KPI, findings and table
    scrub, secret, secret_words, city_name = (_anonymizer(result, others, tlabel, city_label) if anonymize
                                              else (lambda t, words=False: t, [], [], ""))
    nm = lambda n: E(tlabel if n == target else scrub(n))
    ftext = lambda t: E(scrub(t))
    qtext = lambda t: E(scrub(t, words=True)) if anonymize else E(t)
    v = rp.third_person if sample else (lambda t: t)      # the sample speaks about the practice, not to the reader
    slabel = rp.SAMPLE_SUBJECT if sample else tlabel       # the sample's verdict and summary say "this practice"
    sumlabel = slabel[:1].upper() + slabel[1:] if sample else tlabel
    date = date or _dt.date.today().isoformat()
    color = "#ef4444" if s.score < 20 else "#f59e0b" if s.score < 50 else "#10b981"
    one_mode = rp.uniform_mode(s.providers)
    engines = rp.engines_line(s.providers)
    models = sorted({(rp.engine_name(a.provider), a.model) for a, _, _ in result.records if a.model and a.provider != "pollinations"})
    models_txt = ("Engines and exact models: " + "; ".join(f"{E(p)} {E(m)}" for p, m in models) +
                  f"; run date {E(date)}. ") if models else ""
    h = [f"<!doctype html><html lang='en'><head><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'>"
         f"<title>{E(brand)} — {E(tlabel)}</title><style>{CSS}{_agency_css(accent) if agency else ''}</style></head><body><div class='page'>"]
    if sample:
        h.append("<div class='ribbon'>SAMPLE</div>")
    if agency:
        mark = f"<img src='{logo}' alt='' style='max-height:44px;max-width:220px'>" if logo else ("" if hide_vendor else "<i></i>")
        h.append(f"<div class='brand'>{mark}{E(brand.upper())}</div>")
        if prepared_for:
            h.append(f"<div class='sub'>Prepared for {E(prepared_for)}</div>")
    else:
        h.append(f"<div class='brand'><i></i>{E(brand.upper())}</div>")
    h.append(f"<h1>{E(tlabel)}</h1><div class='sub'>{E(niche_label(result.niche.label))} · {E(scrub(result.city))} · "
             f"{len(result.prompts)} customer questions · {s.total_answers} AI answers · {E(date)}</div>")
    blank_line = rp.blank_sentence(s.blank_answers)
    if partial_note:                 # M4: the partial notice stays at the top of the report, before the score
        h.append("<div class='notice'><b>" + E(partial_note) + "</b>"
                 + ("" if partial_note.startswith("Partial report:") else " Do not rely on these numbers.") + "</div>")
    support = support_email or rp.support_email()
    if getattr(result, "register_unavailable", False):
        h.append(f"<div class='notice'><b>{E(rp.register_outage_line(support))}</b></div>")
    if getattr(result, "website_line", ""):
        h.append(f"<div class='notice'>{E(result.website_line)}</div>")
    if not agency:
        h.append(f"<div class='sub'>Business: {E(tlabel)} · Report date: {E(date)} · Report ID: "
                 f"{E(report_id or rp.report_id(result, date))} · "
                 + (f"Support: <a href='mailto:{E(support)}'>{E(support)}</a> · " if support else "")
                 + f"<a href='{rp.REFUND_PATH}'>Refund policy</a></div>")
    else:
        h.append(f"<div class='sub'><a href='{rp.REFUND_PATH}'>Refund policy</a></div>")
    unconfirmed = [n for n, _, _, ok in others if not ok]
    outage = getattr(result, "register_unavailable", False)
    kpi3 = (f"<div class='kpi'><b>{len(others) - len(unconfirmed)} of {len(others)}</b><span>practices AI named that we "
            f"confirmed exist</span></div>" if reg else
            f"<div class='kpi'><b>{total_named}</b><span>mentions in total; "
            f"{'names were not confirmed today' if outage else 'names for this trade are not register-checked'}</span></div>")
    kpi2 = f"<div class='kpi'><b>{len(others)}</b><span>other businesses named (names AI gave instead)</span></div>"
    counted = (f"<p class='counted'>{E(rp.counted_line(s))} {E(blank_line)} Every rate below uses only the answers "
               "that came back with text.</p>" if blank_line else "")
    h.append(f"<div class='summary'><p class='verdict'>{E(scrub(rp.verdict(result, slabel)))}</p>"
             + (f"<p style='margin:-6px 0 14px'>{E(rp.SAMPLE_SCORE_LINE)}</p>" if sample else "") +
             f"<div class='grid'><div class='gauge' style='--v:{max(s.score,1)};--c:{color}'><div><div>"
             f"<b>{s.score}</b><span>out of 100<br>AI visibility</span></div></div></div><div><div class='kpis'>"
             f"<div class='kpi'><b>{sum(p.target_hits for p in s.providers)}/{s.total_answers}</b><span>answers that named this business</span></div>"
             f"{kpi2}{kpi3}</div>"
             + (f"<p class='sub' style='margin-top:8px'>{E(rp.CONFIRMED_NOTE)}</p>" if reg else "") +
             f"<p class='sub' style='margin-top:10px'>Engines: {E(engines)}.{' ' + E(rp.MODE_NOTE) if not one_mode else ''} "
             f"{E(v('We report how often you are named across many questions, with a 95% range, because AI answers change every time.'))}</p>"
             f"<p class='sub'>{E(rp.SCORE_DEFINITION)}</p></div></div>{counted}"
             f"<p class='counted summ'>{E(scrub(v(rp.summary(result, sumlabel))))}</p></div>")
    if sample:                       # M3: the sample facts, right under the summary card, never collapsed, body size
        h.append("<div class='disclose'><p><b>This is a sample report.</b> " + E(sample_notice(run_note, anonymize, bool(getattr(result, "run_info", None)))) + "</p></div>")
    mode_th = "" if one_mode else "<th>Mode</th>"
    h.append(f"<h2>By AI assistant</h2><table><tr><th>Assistant</th>{mode_th}<th>{E(v('Named you'))}</th><th>95% range</th></tr>")
    for p in s.providers:
        mode_td = "" if one_mode else f"<td>{E(p.mode)}</td>"
        h.append(f"<tr><td>{E(rp.engine_name(p.provider))}</td>{mode_td}<td>{p.target_hits}/{p.answers} ({p.rate:.0%})</td>"
                 f"<td>{p.ci[0]:.0%}–{p.ci[1]:.0%}</td></tr>")
    h.append("</table>")
    rows = rp.question_view(result)
    if rows:
        h.append("<h2>What was asked, question by question</h2>")
        h.append(f"<p class='sub'>{E(scrub(rp.appear_line(rows, sample=sample)))}</p>")
        engs = [p.provider for p in s.providers] or sorted({e for r in rows for e in r["engines"]})
        h.append("<table class='qt'><colgroup><col class='qc'>" + "<col>" * (len(engs) + 1) + "</colgroup>"
                 "<tr class='qh'><th>Question</th>" + "".join(f"<th>{E(rp.engine_name(e))}</th>" for e in engs)
                 + "<th>AI named instead</th></tr>")
        for r in rows:
            cells = ""
            for e in engs:
                n, a = r["engines"].get(e, (0, 0))
                cells += f"<td class='eng' data-label='{E(rp.engine_name(e), quote=True)}'>{status_badge(n, a)}</td>"
            inst = "".join(f"<span class='pill'>{nm(o)}</span>" for o in r["others"]) or "—"
            h.append(f"<tr><td class='qq'>{E(scrub(r['prompt']))}</td>{cells}<td><span class='inst-l'>AI named instead: </span>{inst}</td></tr>")
        h.append("</table>")
    h.append("<h2>Who AI recommends instead</h2>" if reg else
             "<h2>Business names AI gave instead (named by AI, not verified)</h2>")
    if others:
        ticks = reg and any(ok for _, _, _, ok in others[:6])
        h.append(f"<p class='sub'>Top {min(6, len(others))} of {len(others)}"
                 f"{'; register-matched names marked ✓' if ticks else ''}</p>")
        h.append("<table><tr><th>Business</th><th style='width:45%'>Share of answers</th><th></th></tr>")
        for n, c, share, ok in others[:6]:
            mark = " <span class='tag e'>✓ register</span>" if reg and ok else ""
            h.append(f"<tr><td>{nm(n)}{mark}</td><td><div class='bar'><i style='width:{share*100:.0f}%'></i></div></td><td>{share:.0%}</td></tr>")
        h.append("</table>")
    else:
        h.append("<p class='sub'>none found</p>")
    ev = result.evidence or {}
    if ev.get("domains") or ev.get("unresolved"):
        h.append("<h2>Where AI got its picks</h2>")
        doms = ev.get("domains", [])
        if anonymize:         # a practice's own site would give its name away: one row for all of them
            prac = [d for d in doms if d["type"] == "practice"]
            doms = [d for d in doms if d["type"] != "practice"]
            if prac:
                doms = [{"host": f"{len(prac)} practice websites", "count": sum(d["count"] for d in prac), "type": "practice"}] + doms
        if doms:
            h.append("<table><tr><th>Source</th><th>Type</th><th>Times cited</th></tr>")
            for d in doms[:8]:
                h.append(f"<tr><td>{E(d['host'])}</td><td>{E(TYPE_LABEL.get(d['type'], d['type']))}</td><td>{d['count']}</td></tr>")
            h.append("</table>")
        you = ev.get("you_cited", 0)
        h.append("<p class='sub'>" + E(v(f"Your own site or listing looks to be among the cited pages ({you} citations)." if you else
                 "No cited page looked like your own site or listing."))
                 + (" " + unresolved_line(ev) if unresolved_line(ev) else
                  f" {ev['unresolved']} cited pages were Google redirect links we could not resolve." if ev.get("unresolved") else "")
                 + "</p>")
    quotes = rp_quotes(ev, target, anonymize)
    if quotes:
        h.append("<h2>Why AI picked the top names</h2><ul>")
        for n, qs in quotes:
            body = "; ".join(f"“{qtext(q)}”" for q in qs) if qs else "no reason was given in the answers"
            h.append(f"<li><b>{nm(n)}</b>: {body}</li>")
        h.append("</ul>")
    if register:                     # the free check lists the names the AI gave (never as competitors)
        h.append(names_mod.to_html(names_mod.from_records(result.records, target, result.city, register, names_asked, names_min)))
    ex = rp.example_answer(result)
    if ex:
        line = (f"Asked <b>“{E(scrub(ex[0]))}”</b>, {E(ex[1])} named: {', '.join(nm(n) for n in ex[2])}. "
                f"<b>{E(v('Not you.'))}</b>")
        h.append("<h2>Example answer</h2><div class='q'>" + re.sub(r"\s+,", ",", line) + "</div>")
    if unconfirmed and reg:
        shown = unconfirmed[:MAX_LISTED]
        more = len(unconfirmed) - len(shown)
        h.append(f"<h2>{E(v('Could not confirm; check these yourself'))}</h2><div class='q warn'>{len(unconfirmed)} of the "
                 f"{len(others)} other practices AI named could not be found in the official register for {E(scrub(result.city))} "
                 f"under that name, a listed other name, a practitioner or that address. That is often a trade name, a "
                 f"different legal name or another town: the register is incomplete and these may well be real "
                 f"businesses. Customers asking AI may be sent to them."
                 f"<details class='cc'><summary>Show all {len(unconfirmed)} names</summary><div class='chips'>"
                 + "".join(f"<span class='chip'>{nm(n)}</span>" for n in unconfirmed) + "</div></details>"
                 "<p class='print-list'>" + "; ".join(nm(n) for n in shown) + (f"; and {more} more" if more else "")
                 + "</p></div>")
    elif unv:
        h.append(f"<h2>Names we could not verify</h2><div class='q warn'>{len(unv)} of {total_named} business-name mentions in "
                 f"these answers. {E(v(OUTAGE_NOTE if outage else rp.NO_REGISTER_NOTE))}</div>")
    if rp.all_named(result):
        head, intro, bullets = rp.keep_it_up(result, tlabel)
        h.append(f"<h2>{E(head)}</h2><div class='q'>{E(v(intro))}<ul>"
                 + "".join(f"<li>{E(scrub(v(b)))}</li>" for b in bullets) + "</ul></div>")
    if result.findings:
        h.append("<h2>Likely reasons and what to fix</h2>")
        h.append(f"<p class='sub'>{E(v(rp.NO_PROOF))}</p><ol class='recs'>")
    for f in result.findings:
        steps = "".join(f"<div>{ftext(v(step_text(s, anonymize)))}</div>" for s in f.steps)
        steps = f"<div class='steps'>{steps}</div>" if steps else ""
        cls = "tag e" if f.grade == "strong-correlation" else "tag"
        h.append(f"<li class='rec'><b>{ftext(v(f.reason))}</b><br>{ftext(v(f.fix))}{steps}<br><span class='sub'>{ftext(v(_evidence_text(f.evidence, anonymize)))}</span><br>"
                 f"<span class='{cls}'>{E(GRADE_LABEL[f.grade])}</span><span class='tag'>effort: {E(f.effort)}</span></li>")
    if result.findings:
        h.append("</ol>")
    if not agency and result.niche.key in HEALTH_NICHES:
        h.append(f"<div class='foot'>{E(rp.NOT_MEDICAL)}</div>")
    again = rp.confirmation_line(result)
    if again:
        h.append(f"<div class='foot'>{E(v(again))}</div>")
    dated = rp.pool_line(result)
    if dated:
        h.append(f"<div class='foot'>{E(v(dated))}</div>")
    if agency:
        if contact_line:
            h.append(f"<div class='foot'>{E(contact_line)}</div>")
        h.append(f"<div class='foot'>{E(footer or method_footer(result, date))}</div></div></body></html>")
        return _guard(_wrap_tables("".join(h)), secret, city_name, secret_words)
    h.append("<div class='foot'><b>Method" + (" (partial)" if partial_note else "") + ".</b> Fixed set of real customer questions for this trade and city, asked to each "
             "assistant; " + ("every business name is checked against official registers (e.g. the US NPI registry). " if reg else
             ("business names are listed as named by the AI; the official register could not be checked today. " if outage else
             "business names are listed as named by the AI and are not verified for this trade. ")) + "Identical AI "
             "lists repeat in under 1% of runs (SparkToro, Jan 2026), so we report rates, not ranks. We never promise a "
             "ranking and never use fake reviews. " + models_txt + (v(rp.method_sentence(result, date)) + " " if rp.method_sentence(result, date) else "") + "Not affiliated with OpenAI, Google" + (", Anthropic or Meta" if any(p.provider == "muse" for p in s.providers) else " or Anthropic") + ".</div>")
    h.append("</div></body></html>")
    return _guard(_wrap_tables("".join(h)), secret, city_name, secret_words)


PREVIEW_LABEL = "Sample report (example)"


def preview_card(result, target_label, city_label, facts, framing=""):
    """The home page hero's mini report (static HTML, made by scripts/build_sample.py from the same sample data): the
    "Sample report (example)" label, the score card, one question card with anonymized names only, and the sample facts
    (`facts`, a list of plain sentences) in body-size text, never collapsed. Same anonymizer and guard as the report."""
    s = result.score
    others = other_businesses(result.records, result.target)
    scrub, secret, secret_words, city_name = _anonymizer(result, others, target_label, city_label)
    nm = lambda n: E(target_label if n == result.target else scrub(n))
    rows = [r for r in rp.question_view(result) if r["appears"] is not None]
    won = [r for r in rows if r["appears"]]
    row = max(won, key=lambda r: sum(n for n, _ in r["engines"].values())) if won else rows[0]
    engs = [p.provider for p in s.providers]
    hits = sum(p.target_hits for p in s.providers)
    color = "#ef4444" if s.score < 20 else "#f59e0b" if s.score < 50 else "#10b981"
    badges = "".join(f"<li><span>{E(rp.engine_name(e))}</span>{status_badge(*row['engines'].get(e, (0, 0)))}</li>" for e in engs)
    pills = "".join(f"<span class='pill'>{nm(o)}</span>" for o in row["others"][:3])
    page = (f"<div class='mini' role='figure' aria-label='{PREVIEW_LABEL}'><p class='mini-label'>{PREVIEW_LABEL}</p>"
            f"<div class='mini-score'><div class='ring' style='--v:{max(s.score, 1)};--c:{color}'><b>{s.score}</b><span>/100</span></div>"
            f"<div><b>{E(rp.verdict(result, 'this practice'))}</b><p class='small'>{E(scrub(niche_label(result.niche.label)))}"
            f" · {E(city_label)} · {hits}/{s.total_answers} answers named it</p>"
            + (f"<p class='small'>{E(framing)}</p>" if framing else "") + "</div></div>"
            f"<div class='mini-q'><p class='mini-qt'>“{E(scrub(row['prompt'], words=True))}”</p><ul>{badges}</ul>"
            + (f"<p class='small'>AI named instead: {pills}</p>" if pills else "") + "</div>"
            + "<div class='mini-facts'>" + "".join(f"<p>{E(f, quote=False)}</p>" for f in facts) + "</div></div>")
    return _guard(page, secret, city_name, secret_words)
