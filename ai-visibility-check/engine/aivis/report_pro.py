"""Polished one-page client report (HTML, print-ready for PDF).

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
from .report import GRADE_LABEL
from . import names as names_mod
from .score import other_businesses

E = html.escape

CSS = """
*{box-sizing:border-box}body{margin:0;background:#f4f6fb;font-family:Inter,'Segoe UI',Arial,sans-serif;color:#111827}
.page{position:relative;max-width:820px;margin:24px auto;background:#fff;border-radius:14px;padding:34px 40px;
box-shadow:0 6px 24px rgba(17,24,39,.08);overflow:hidden}
.ribbon{position:absolute;top:22px;right:-46px;transform:rotate(45deg);background:#f59e0b;color:#fff;font-weight:800;
letter-spacing:.12em;padding:6px 60px;font-size:12px}
.brand{display:flex;align-items:center;gap:10px;color:#4f46e5;font-weight:800;font-size:14px;letter-spacing:.04em}
.brand i{display:inline-block;width:22px;height:22px;border-radius:6px;background:linear-gradient(135deg,#6366f1,#06b6d4)}
h1{font-size:26px;margin:10px 0 2px}.sub{color:#6b7280;font-size:13px}
.notice{margin:16px 0;border:1px solid #fcd34d;background:#fffbeb;border-radius:10px;padding:10px 14px;font-size:12.5px;color:#78350f}
.grid{display:grid;grid-template-columns:200px 1fr;gap:22px;margin-top:18px;align-items:center}
.gauge{width:180px;height:180px;border-radius:50%;display:grid;place-items:center;
background:conic-gradient(var(--c) calc(var(--v)*1%),#e5e7eb 0)}
.gauge div{width:136px;height:136px;border-radius:50%;background:#fff;display:grid;place-items:center;text-align:center}
.gauge b{font-size:40px;display:block}.gauge span{font-size:11px;color:#6b7280}
.kpis{display:grid;grid-template-columns:repeat(3,1fr);gap:10px}
.kpi{background:#f9fafb;border-radius:10px;padding:12px}.kpi b{font-size:22px;display:block}.kpi span{font-size:11.5px;color:#6b7280}
h2{font-size:15px;margin:24px 0 8px;text-transform:uppercase;letter-spacing:.06em;color:#374151}
table{width:100%;border-collapse:collapse;font-size:12.5px}th,td{text-align:left;padding:7px 8px;border-bottom:1px solid #eef0f4}
th{color:#6b7280;font-weight:600;font-size:11.5px}
.bar{height:9px;border-radius:5px;background:#e0e7ff}.bar i{display:block;height:9px;border-radius:5px;background:#6366f1}
.q{background:#f9fafb;border-left:3px solid #6366f1;border-radius:6px;padding:10px 12px;font-size:12.5px}
.warn{background:#fef2f2;border-left:3px solid #ef4444}
ol{padding-left:18px;font-size:12.8px}ol li{margin-bottom:8px}.tag{display:inline-block;font-size:10.5px;border-radius:999px;
padding:1px 8px;margin-left:6px;background:#eef2ff;color:#3730a3}.tag.e{background:#ecfdf5;color:#065f46}
.foot{margin-top:22px;font-size:11px;color:#6b7280;border-top:1px solid #eef0f4;padding-top:10px}
@media(max-width:640px){.page{margin:0;border-radius:0;padding:18px 16px}.ribbon{position:static;transform:none;display:block;margin:-18px -16px 12px;padding:4px 0;text-align:center}\
.grid{grid-template-columns:1fr;justify-items:center}.grid>div{min-width:0;max-width:100%}.kpis{grid-template-columns:1fr;width:100%}\
.kpi b,.kpi span{overflow-wrap:anywhere}h1{font-size:22px}table{font-size:12px;table-layout:fixed;width:100%}\
th,td{word-break:break-word;overflow-wrap:anywhere}}
@page{size:Letter;margin:10mm}@media print{body{background:#fff}.page{box-shadow:none;margin:0;border-radius:0;padding:6px 8px;zoom:.78}h2{margin:14px 0 6px}.ribbon{top:14px}}
"""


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


def _guard(page, secret):
    """Last line of defence of an anonymized report: no known business name may be left in the HTML."""
    low = page.lower()
    for n in secret:
        if n.lower() in low or E(n).lower() in low:
            raise ValueError("anonymized report still contains a business name")
    return page


def _scrubber(amap):
    """text -> text with every known name replaced by its alias: longest names first, case-insensitive, whole words."""
    if not amap:
        return lambda t: t
    rx = re.compile(r"(?<!\w)(?:" + "|".join(re.escape(n) for n in sorted(amap, key=len, reverse=True)) + r")(?!\w)", re.I)
    return lambda t: rx.sub(lambda m: amap[m.group(0).lower()], t)


FREE_MODEL = "a free AI model"


def _vendor(provider):
    """The free self-check shows 'a free AI model', not the vendor behind it."""
    return FREE_MODEL if provider == "pollinations" else provider


ACCENT_RE = re.compile(r"#[0-9a-fA-F]{6}")
HEALTH_NICHES = frozenset({"dentist", "cosmetic_dentist", "orthodontist", "chiropractor", "med_spa", "veterinarian"})
NOT_MEDICAL = "This report measures how AI assistants name businesses. It is not medical advice."
UNBRANDED_NAME = "AI Visibility Report"


def method_footer(result, date):
    """The fixed method footer of every agency report (branded or not): engines used, answers counted,
    run date, and the honest limits. Health niches add the not-medical-advice line."""
    engines = ", ".join(sorted({f"{_vendor(p.provider)} ({p.mode})" for p in result.score.providers}))
    text = (f"Method: engines used: {engines}. Answers counted: {result.score.total_answers}. Run date: {date}. "
            "Results vary from run to run; no ranking is promised.")
    if result.niche.key in HEALTH_NICHES:
        text += " " + NOT_MEDICAL
    return text


def render(result, sample=False, anonymize=False, brand="AI Visibility Check", target_label=None,
           run_note="", date=None, register=None, partial_note="", names_asked=None, names_min=0,
           logo=None, accent=None, hide_vendor=False, footer=None, prepared_for=None, contact_line=None) -> str:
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
    amap, secret = {}, []           # lower-case name -> alias (anonymize only)
    if anonymize:
        groups = _known_names(result, others)
        aliases = _alias_map([g[0] for g in groups], target)
        for label, variants in groups:
            alias = aliases.get(label, tlabel)
            for v in variants:
                if len(v) >= 3:
                    amap.setdefault(v.lower(), alias)
            if len(re.sub(r"[^A-Za-z]", "", label)) >= 4 and label.lower() != tlabel.lower():
                secret.extend(v for v in variants if len(re.sub(r"[^A-Za-z]", "", v)) >= 4)
    scrub = _scrubber(amap)
    nm = lambda n: E(tlabel if n == target else scrub(n))
    ftext = lambda t: E(scrub(t))
    date = date or _dt.date.today().isoformat()
    color = "#ef4444" if s.score < 20 else "#f59e0b" if s.score < 50 else "#10b981"
    engines = ", ".join(sorted({f"{_vendor(p.provider)} ({p.mode})" for p in s.providers}))
    models = sorted({(_vendor(a.provider), a.model) for a, _, _ in result.records if a.model and a.provider != "pollinations"})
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
    h.append(f"<h1>{E(tlabel)}</h1><div class='sub'>{E(niche_label(result.niche.label))} · {E(result.city)} · "
             f"{len(result.prompts)} customer questions · {s.total_answers} AI answers · {E(date)}</div>")
    if partial_note:
        h.append("<div class='notice'><b>" + E(partial_note) + "</b>"
                 + ("" if partial_note.startswith("Partial report:") else " Do not rely on these numbers.") + "</div>")
    if sample:
        h.append("<div class='notice'><b>This is a sample report.</b> " + E(run_note) +
                 (" Business names are hidden on this public sample." if anonymize else "") +
                 " A paid report runs the AI assistants you "
                 "choose, on more questions and repeats; its numbers will differ from this sample.</div>")
    unconfirmed = [n for n, _, _, ok in others if not ok]
    kpi3 = (f"<div class='kpi'><b>{len(others) - len(unconfirmed)} of {len(others)}</b><span>practices AI named that we "
            f"confirmed exist</span></div>" if reg else
            f"<div class='kpi'><b>{total_named}</b><span>mentions in total; names for this trade are not register-checked</span></div>")
    kpi2 = f"<div class='kpi'><b>{len(others)}</b><span>other businesses named (names AI gave instead)</span></div>"
    h.append(f"<div class='grid'><div class='gauge' style='--v:{max(s.score,1)};--c:{color}'><div><div>"
             f"<b>{s.score}</b><span>out of 100<br>AI visibility</span></div></div></div><div><div class='kpis'>"
             f"<div class='kpi'><b>{sum(p.target_hits for p in s.providers)}/{s.total_answers}</b><span>answers that named this business</span></div>"
             f"{kpi2}{kpi3}</div>"
             f"<p class='sub' style='margin-top:10px'>Engines: {E(engines)}. We report how often you are named across many "
             f"questions, with a 95% range, because AI answers change every time.</p></div></div>")
    h.append("<h2>By AI assistant</h2><table><tr><th>Assistant</th><th>Mode</th><th>Named you</th><th>95% range</th></tr>")
    for p in s.providers:
        h.append(f"<tr><td>{E(_vendor(p.provider))}</td><td>{E(p.mode)}</td><td>{p.target_hits}/{p.answers} ({p.rate:.0%})</td>"
                 f"<td>{p.ci[0]:.0%}–{p.ci[1]:.0%}</td></tr>")
    h.append("</table>")
    h.append("<h2>Who AI recommends instead</h2>" if reg else
             "<h2>Business names AI gave instead (named by AI, not verified)</h2>")
    if others:
        h.append(f"<p class='sub'>Top {min(6, len(others))} of {len(others)}"
                 f"{'; register-matched names marked ✓' if reg else ''}</p>")
        h.append("<table><tr><th>Business</th><th style='width:45%'>Share of answers</th><th></th></tr>")
        for n, c, share, ok in others[:6]:
            mark = " <span class='tag e'>✓ register</span>" if reg and ok else ""
            h.append(f"<tr><td>{nm(n)}{mark}</td><td><div class='bar'><i style='width:{share*100:.0f}%'></i></div></td><td>{share:.0%}</td></tr>")
        h.append("</table>")
    else:
        h.append("<p class='sub'>none found</p>")
    if register:                     # the free check lists the names the AI gave (never as competitors)
        h.append(names_mod.to_html(names_mod.from_records(result.records, target, result.city, register, names_asked, names_min)))
    ex = next(((a.prompt, FREE_MODEL if a.provider == "pollinations" else a.provider,
                [(m.roster_name or m.raw).strip() for m in ms][:5]) for a, ms, _ in result.records
               if ms and target not in [m.roster_name for m in ms]), None)
    if ex:
        line = (f"Asked <b>“{E(ex[0])}”</b>, {E(ex[1])} named: {', '.join(nm(n) for n in ex[2])}. "
                f"<b>Not you.</b>")
        h.append("<h2>Example answer</h2><div class='q'>" + re.sub(r"\s+,", ",", line) + "</div>")
    if unconfirmed and reg:
        h.append(f"<h2>Could not confirm; check these yourself</h2><div class='q warn'>{len(unconfirmed)} of the "
                 f"{len(others)} other practices AI named could not be found in the official register for {E(result.city)} "
                 f"under that name, a listed other name, a practitioner or that address. That is often a trade name, a "
                 f"different legal name or another town: the register is incomplete and these may well be real "
                 f"businesses. Customers asking AI may be sent to them.<ul>"
                 + "".join(f"<li>{nm(n)}</li>" for n in unconfirmed) + "</ul></div>")
    elif unv:
        h.append(f"<h2>Names we could not verify</h2><div class='q warn'>{len(unv)} of {total_named} business-name mentions in "
                 f"these answers: we could not check these names against a register for this trade. Some may be real "
                 f"businesses, others may not exist.</div>")
    h.append("<h2>Likely reasons and what to fix</h2><ol>")
    for f in result.findings:
        cls = "tag e" if f.grade == "strong-correlation" else "tag"
        h.append(f"<li><b>{ftext(f.reason)}</b><br>{ftext(f.fix)}<br><span class='sub'>Evidence: {ftext(f.evidence)}</span><br><span class='{cls}'>{E(GRADE_LABEL[f.grade])}</span>"
                 f"<span class='tag'>effort: {E(f.effort)}</span></li>")
    h.append("</ol>")
    if agency:
        if contact_line:
            h.append(f"<div class='foot'>{E(contact_line)}</div>")
        h.append(f"<div class='foot'>{E(footer or method_footer(result, date))}</div></div></body></html>")
        return _guard("".join(h), secret)
    h.append("<div class='foot'><b>Method" + (" (partial)" if partial_note else "") + ".</b> Fixed set of real customer questions for this trade and city, asked to each "
             "assistant; " + ("every business name is checked against official registers (e.g. the US NPI registry). " if reg else
             "business names are listed as named by the AI and are not verified for this trade. ") + "Identical AI "
             "lists repeat in under 1% of runs (SparkToro, Jan 2026), so we report rates, not ranks. We never promise a "
             "ranking and never use fake reviews. " + models_txt + "Not affiliated with OpenAI, Google or Anthropic.</div>")
    h.append("</div></body></html>")
    return _guard("".join(h), secret)
