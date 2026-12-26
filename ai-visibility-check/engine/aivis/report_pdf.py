"""A real PDF of the same report (pure pip: fpdf2, which needs Pillow; no Chrome, no system packages).

build(result, brand=..., logo_png=..., accent=..., prepared_for=..., contact_line=..., footer=...) -> bytes.
The numbers come from the same result object as the HTML; only the header and the footer differ per brand.
Text is limited to the PDF core font (Latin-1); `<` and `>` are dropped so no markup can ride along.
Body text is BODY_PT or larger; a long line is cut only at a word boundary, with "..."; every page carries the report
ID and "Page n of N". The PDF shows every headline number of the HTML report.
"""
import io
import re

from .niches import niche_label
from .report import GRADE_LABEL
from . import report_parts as rp
from .report_pro import ACCENT_RE, _anonymizer, _evidence_text, _guard, method_footer, rp_quotes, sample_notice, step_text
from .score import other_businesses
from .sources import TYPE_LABEL, unresolved_line

_FIXES = {"–": "-", "—": "-", "‘": "'", "’": "'", "“": '"', "”": '"', "·": "-",
          "…": "..."}


BODY_PT = 11            # body text size; headings are larger
HEAD_PT = 13
LINE = 5.6              # mm per body line
MAX_LISTED = 60         # names listed in "could not confirm"; the rest is "and M more"


def _cut(s, limit):
    """At most `limit` characters; a longer text is cut at a word boundary and ends in "..." (never mid-word)."""
    if len(s) <= limit:
        return s
    cut = s[:max(limit - 3, 1)]
    sp = cut.rfind(" ")
    if sp > limit // 2:
        cut = cut[:sp]
    return cut.rstrip(" ,;:-") + "..."


def _t(v, limit=1200):
    s = "".join(_FIXES.get(c, c) for c in str(v))
    s = re.sub(r"[<>\x00-\x1f]", " ", s)
    s = s.encode("latin-1", "replace").decode("latin-1")
    return _cut(re.sub(r"\s+", " ", s).strip(), limit)


def _rgb(accent):
    a = accent if accent and ACCENT_RE.fullmatch(accent) else "#4f46e5"
    return tuple(int(a[i:i + 2], 16) for i in (1, 3, 5))


def build(result, date, brand, logo_png=None, accent=None, prepared_for=None, contact_line=None, footer=None, partial_note="",
          report_id=None, support_email=None, anonymize=False, target_label=None, run_note="", city_label=None,
          sample=False):
    """run_note (the public sample only): the sample note of the HTML sample is printed under the summary, and the
    web-search lines say "on that run". sample=True: the public sample's wording, as in report_pro.render(sample=True):
    third person about the practice, the one-line question summary and the score line."""
    from fpdf import FPDF
    s = result.score
    rid = report_id or rp.report_id(result, date)
    support = support_email or rp.support_email()
    tl = target_label or result.target
    others = other_businesses(result.records, result.target)     # the same list as the HTML table
    scrub, secret, secret_words, city_name = (_anonymizer(result, others, tl, city_label) if anonymize
                                              else (lambda t, words=False: t, [], [], ""))
    drawn = []
    v = rp.third_person if sample else (lambda t: t)
    slabel = rp.SAMPLE_SUBJECT if sample else tl
    sumlabel = slabel[:1].upper() + slabel[1:] if sample else tl

    def T(v, limit=1200, words=False):
        out = _t(scrub(str(v), words=words), limit)
        drawn.append(out)
        return out

    class Doc(FPDF):
        def footer(self):
            self.set_y(-14)
            self.set_font("Helvetica", "", BODY_PT)
            self.set_text_color(107, 114, 128)
            self.cell(0, 6, _t(f"Report ID: {rid}   |   Page {self.page_no()} of {{nb}}"), align="C")

    pdf = Doc(format="Letter", unit="mm")
    pdf.alias_nb_pages()
    pdf.set_auto_page_break(True, margin=20)
    pdf.set_margin(16)
    pdf.set_title(_t(brand, 120))
    pdf.add_page()
    r, g, b = _rgb(accent)
    ink = (17, 24, 39)

    def body(text, bold=False, grey=False, lh=LINE):
        pdf.set_font("Helvetica", "B" if bold else "", BODY_PT)
        pdf.set_text_color(*((107, 114, 128) if grey else ink))
        pdf.multi_cell(0, lh, text, new_x="LMARGIN", new_y="NEXT")
        pdf.set_text_color(*ink)

    def card(draw, accent_bar=None, pad=3):
        """A bordered card (rounded, light line) around what draw() prints; it starts on a new page if little room is
        left, and a card that runs past a page gets no frame rather than a broken one."""
        if pdf.get_y() > pdf.page_break_trigger - 40:
            pdf.add_page()
        page0, y0 = pdf.page_no(), pdf.get_y()
        pdf.set_y(y0 + pad)
        pdf.set_left_margin(16 + pad + (2 if accent_bar else 0))
        pdf.set_right_margin(16 + pad)
        pdf.set_x(pdf.l_margin)
        draw()
        pdf.set_left_margin(16)
        pdf.set_right_margin(16)
        y1 = pdf.get_y() + pad
        if pdf.page_no() == page0:
            pdf.set_draw_color(226, 232, 240)
            pdf.rect(16, y0, pdf.w - 32, y1 - y0, round_corners=True, corner_radius=2.5)
            if accent_bar:
                pdf.set_fill_color(*accent_bar)
                pdf.rect(16, y0, 1.6, y1 - y0, style="F")
        pdf.set_xy(16, y1 + 2)

    def heading(text):
        pdf.ln(4)
        pdf.set_text_color(r, g, b)
        pdf.set_font("Helvetica", "B", HEAD_PT)
        pdf.cell(0, 8, T(text), new_x="LMARGIN", new_y="NEXT")
        pdf.set_text_color(*ink)

    y0 = pdf.get_y()
    if logo_png:
        pdf.image(io.BytesIO(logo_png), x=16, y=y0, h=14)
        pdf.set_xy(16, y0 + 16)
    pdf.set_text_color(r, g, b)
    pdf.set_font("Helvetica", "B", HEAD_PT)
    pdf.cell(0, 8, _t(brand, 120), new_x="LMARGIN", new_y="NEXT")
    pdf.set_text_color(*ink)
    if prepared_for:
        body(T("Prepared for " + prepared_for, 160))
    pdf.set_font("Helvetica", "B", 20)
    pdf.multi_cell(0, 10, T(tl, 160), new_x="LMARGIN", new_y="NEXT")
    body(T(f"{niche_label(result.niche.label)} - {result.city} - {len(result.prompts)} customer questions - "
           f"{s.total_answers} AI answers - {date}"), grey=True)
    blank_line = rp.blank_sentence(s.blank_answers)
    if not (logo_png or accent or prepared_for or contact_line or footer):
        body(T(f"Business: {tl} | Report date: {date} | Report ID: {rid}" + (f" | Support: {support}" if support else "")))
    body(T(v(rp.REFUND_LINE)))
    if partial_note:                 # M4: the partial notice stays at the top, before the score
        pdf.ln(2)
        card(lambda: body(T(partial_note + ("" if partial_note.startswith("Partial report:") else " Do not rely on these numbers."), 700),
                          bold=True), accent_bar=(71, 85, 105))
    outage = getattr(result, "register_unavailable", False)
    if outage:
        body(T(rp.register_outage_line(support)), bold=True)
    if getattr(result, "website_line", ""):
        body(T(result.website_line))
    pdf.ln(2)
    hits = sum(p.target_hits for p in s.providers)
    unconfirmed = [n for n, _, _, ok in others if not ok]
    total_named = sum(len(ms) for _, ms, _ in result.records)
    reg = bool(result.has_register)
    kpis = [(f"{hits}/{s.total_answers}", "answers that named this business"),
            (f"{len(others)}", "other businesses named (names AI gave instead)"),
            ((f"{len(others) - len(unconfirmed)} of {len(others)}", "practices AI named that we confirmed exist") if reg else
             (f"{total_named}", "mentions in total; " + ("names were not confirmed today" if outage else
                                                          "names for this trade are not register-checked")))]

    def summary_card():
        body(T(rp.verdict(result, slabel), 400), bold=True)
        if sample:
            body(T(rp.SAMPLE_SCORE_LINE, 400))
        pdf.ln(1)
        y = pdf.get_y()
        pdf.set_font("Helvetica", "B", 26)
        pdf.set_text_color(r, g, b)
        pdf.cell(42, 12, f"{s.score} / 100")
        pdf.set_text_color(*ink)
        pdf.set_xy(pdf.l_margin, y + 12)
        pdf.set_font("Helvetica", "", BODY_PT)
        pdf.cell(42, 5, "AI visibility")
        x0, tw = pdf.l_margin + 44, (pdf.w - pdf.r_margin - pdf.l_margin - 44 - 6) / 3
        for i, (big, small) in enumerate(kpis):
            x = x0 + i * (tw + 3)
            pdf.set_fill_color(249, 250, 251)
            pdf.set_draw_color(238, 240, 244)
            pdf.rect(x, y, tw, 27, style="DF", round_corners=True, corner_radius=2)
            pdf.set_xy(x + 2, y + 1.5)
            pdf.set_font("Helvetica", "B", 13)
            pdf.cell(tw - 4, 6.5, T(big, 40))
            pdf.set_xy(x + 2, y + 8.5)
            pdf.set_font("Helvetica", "", BODY_PT)
            pdf.multi_cell(tw - 4, 4.6, T(small, 120), align="L")
        pdf.set_xy(pdf.l_margin, y + 29)
        if reg:
            body(T(rp.CONFIRMED_NOTE), grey=True)
        body(f"AI visibility. {hits} of {s.total_answers} answers named this business. {rp.SCORE_DEFINITION}")
        if blank_line:
            body(T(f"{rp.counted_line(s)} {blank_line} Every rate below uses only the answers that came back with text."))
        pdf.ln(1)
        body(T(v(rp.summary(result, sumlabel)), 900))
    card(summary_card, accent_bar=(r, g, b))
    if run_note:                     # M3: the sample facts right under the summary card, body size, in full
        card(lambda: (body(T("This is a sample report.", 100), bold=True), body(T(sample_notice(run_note, anonymize, bool(getattr(result, "run_info", None))), 1500))))
    one_mode = rp.uniform_mode(s.providers)
    body(T(f"Engines: {rp.engines_line(s.providers)}." + ("" if one_mode else " " + rp.MODE_NOTE)))
    heading("By AI assistant")
    for p in s.providers:
        body(T(f"{rp.engine_name(p.provider)}{'' if one_mode else ' (' + p.mode + ')'}: {v('named you')} "
               f"{p.target_hits}/{p.answers} ({p.rate:.0%}), 95% range {p.ci[0]:.0%}-{p.ci[1]:.0%}"))
    if one_mode:
        body(T(f"Every answer used {one_mode.replace('-', ' ')}" + (" on that run." if run_note else ".")))
    rows = rp.question_view(result)
    if rows:
        heading("What was asked, question by question")
        body(T(rp.appear_line(rows, sample=sample), 1500))
        pdf.ln(1)
        engs = [p.provider for p in s.providers] or sorted({e for rw in rows for e in rw["engines"]})
        for rw in rows:              # one block per question: the question, a text status per engine, who was named
            def block(rw=rw):
                body(T(rw["prompt"], 400), bold=True)
                marks = []
                for e in engs:
                    n, a = rw["engines"].get(e, (0, 0))
                    marks.append(f"{rp.engine_name(e)}: " + ("No answer" if not a else "Named" if n == a else
                                                             "Not named" if not n else f"Named {n} of {a}"))
                body(T("; ".join(marks), 400))
                body(T("AI named instead: " + (", ".join(rw["others"]) or "-"), 700), grey=True)
            card(block, pad=2)
    heading("Who AI recommends instead" if reg else "Business names AI gave instead (named by AI, not verified)")
    if others:
        for n, c, share, ok in others[:6]:
            body(T(f"{n}: {share:.0%} of answers"))
    else:
        body("none found")
    ev = result.evidence or {}
    if ev.get("domains") or ev.get("unresolved"):
        heading("Where AI got its picks")
        doms = ev.get("domains", [])
        if anonymize:
            prac = [d for d in doms if d["type"] == "practice"]
            doms = [d for d in doms if d["type"] != "practice"]
            if prac:
                doms = [{"host": f"{len(prac)} practice websites", "count": sum(d["count"] for d in prac), "type": "practice"}] + doms
        for d in doms[:8]:
            body(T(f"{d['host']} ({TYPE_LABEL.get(d['type'], d['type'])}): cited {d['count']} {'time' if d['count'] == 1 else 'times'}"))
        you = ev.get("you_cited", 0)
        body(T(v(f"Your own site or listing looks to be among the cited pages ({you} citations)." if you else
                 "No cited page looked like your own site or listing.")
               + (" " + unresolved_line(ev) if unresolved_line(ev) else
                  f" {ev['unresolved']} cited pages were Google redirect links we could not resolve." if ev.get("unresolved") else "")))
    quotes = rp_quotes(ev, result.target, anonymize)
    if quotes:
        heading("Why AI picked the top names")
        for n, qs in quotes:
            body(T(f"{n}: " + ("; ".join(f'"{scrub(q, words=True)}"' for q in qs) if qs else "no reason was given in the answers"), 2000))
            pdf.ln(1)
    ex = rp.example_answer(result)
    if ex:
        heading("Example answer")
        body(T(f"Asked \"{ex[0]}\", {ex[1]} named: {', '.join(ex[2])}. " + v("Not you."), 900))
    unv = [m.raw for _, ms, _ in result.records for m in ms if not m.verified]
    if unconfirmed and reg:
        heading(v("Could not confirm; check these yourself"))
        body(T(f"{len(unconfirmed)} of the {len(others)} other practices AI named could not be found in the official register "
               f"for {result.city} under that name, a listed other name, a practitioner or that address. That is often a "
               f"trade name, a different legal name or another town: the register is incomplete and these may well be real "
               f"businesses. Customers asking AI may be sent to them.", 1500))
        shown = unconfirmed[:MAX_LISTED]
        more = len(unconfirmed) - len(shown)
        pdf.set_font("Helvetica", "", BODY_PT)
        pdf.multi_cell(0, LINE, T("; ".join(shown) + (f"; and {more} more" if more else ""), 6000), new_x="LMARGIN", new_y="NEXT")
    elif unv:
        heading("Names we could not verify")
        body(T(f"{len(unv)} of {total_named} business-name mentions in these answers. "
               + v('Named by AI, not verified: the official register could not be checked today.' if outage else rp.NO_REGISTER_NOTE), 900))
    if rp.all_named(result):
        head, intro, bullets = rp.keep_it_up(result, tl)
        heading(head)
        body(T(v(intro), 900))
        for b_ in bullets:
            body(T("- " + v(b_), 900))
    if result.findings:
        heading("Likely reasons and what to fix")
        body(T(v(rp.NO_PROOF)))
    for i, f in enumerate(result.findings, 1):      # numbered cards: evidence grade and effort, never an impact badge
        def rec(i=i, f=f):
            body(T(f"{i}. {v(f.reason)}"), bold=True)
            body(T(v(f.fix)))
            for s in f.steps:
                body(T("- " + v(step_text(s, anonymize))))
            body(T(v(_evidence_text(f.evidence, anonymize))), grey=True)
            body(T(f"Evidence: {GRADE_LABEL[f.grade]} | Effort: {f.effort}"), bold=True)
        card(rec, pad=2)
    if result.niche.key in rp.HEALTH_NICHES:
        pdf.ln(2)
        body(T(rp.NOT_MEDICAL))
    pdf.ln(3)
    if contact_line:
        body(T(contact_line, 300), grey=True)
    if rp.confirmation_line(result):
        body(T(v(rp.confirmation_line(result)), 300), grey=True)
    if rp.pool_line(result):
        body(T(v(rp.pool_line(result)), 300), grey=True)
    body(T(v(footer or method_footer(result, date, sample_run=bool(run_note))), 1500), grey=True)
    if anonymize:          # the same last line of defence as the HTML
        _guard(" ".join(drawn), secret, city_name, secret_words)
    return bytes(pdf.output())
