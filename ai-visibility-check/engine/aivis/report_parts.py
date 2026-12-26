"""The wording and numbers the HTML report (report_pro) and the PDF (report_pdf) share, so they cannot drift:
engine display names, the blank-answer sentence, the 3-sentence summary, one row per question, the sources view."""
import hashlib
import os
import re

from .score import other_businesses, question_rows, QUESTION_LABEL

FREE_MODEL = "a free AI model"
ENGINE_NAMES = {"openai": "ChatGPT (OpenAI)", "gemini": "Gemini (Google)", "claude": "Claude (Anthropic)",
                "muse": "Muse (Meta)"}


def support_email() -> str:
    """The support address from AVC_SUPPORT_EMAIL (never in code; the repo is public). Empty when unset."""
    return os.environ.get("AVC_SUPPORT_EMAIL", "").strip()
SCORE_DEFINITION = ("The 0-100 score is the average, across the AI assistants, of how often this business was named "
                    "in the answers we counted.")
NO_PROOF = ("No fix below has a proven, stable effect on whether AI names you; they are reasonable steps tied to what "
            "this run showed, not guarantees.")
HEALTH_NICHES = frozenset({"dentist", "cosmetic_dentist", "orthodontist", "chiropractor", "med_spa", "veterinarian"})
NOT_MEDICAL = ("This report measures how AI assistants name businesses. It is not medical advice and not a clinical "
               "rating of any provider.")
NO_REGISTER_NOTE = ("Named by AI, not verified: we could not check these names against a register for this trade. "
                    "Some may be real businesses you should know about.")
CONFIRMED_NOTE = ("Matched in the official register under the name AI used. A name not matched is often a trade name, "
                  "another legal name or another town, so it may still be a real business.")   # next to the "confirmed exist" KPI


WEBSITE_NOT_READ = "We did not read your website for this report, so it has no website findings."
MODE_NOTE = ("Mode shows how an assistant answered: web-search means it searched the web, "
             "model-memory means it answered from the AI model alone.")


REFUND_PATH = "/refunds.html"       # the refund policy page of the site that sold and delivered the report
REFUND_LINE = "Refund policy: see the Refunds page (refunds.html) on the site where you ordered this report."


def register_outage_line(support_email: str = "") -> str:
    who = support_email or globals()["support_email"]()
    return ("The official register could not be checked today, so business names were not confirmed. "
            + (f"Email {who} and we will re-check them for you." if who else "Contact support and we will re-check them for you."))


def engine_name(provider: str) -> str:
    if provider == "pollinations":
        return FREE_MODEL
    return ENGINE_NAMES.get(provider, provider)


def uniform_mode(providers) -> str:
    """The one mode every engine used, else ''."""
    modes = {p.mode for p in providers}
    return next(iter(modes)) if len(modes) == 1 else ""


def engines_line(providers) -> str:
    """The engines of a report by display name; a mode in brackets only when the engines used different modes (then
    MODE_NOTE explains it). One mode for all: no mode text at all."""
    one = uniform_mode(providers)
    return ", ".join(sorted({engine_name(p.provider) + ("" if one else f" ({p.mode})") for p in providers}))


def example_answer(result):
    """-> (question, engine display name, [names]) of the first answer that named businesses but not the target, or None."""
    for a, ms, _ in result.records:
        if ms and result.target not in [m.roster_name for m in ms]:
            return a.prompt, engine_name(a.provider), [(m.roster_name or m.raw).strip() for m in ms][:5]
    return None


def blank_sentence(n: int) -> str:
    if n <= 0:
        return ""
    return (f"{n} answers came back empty and were not counted." if n != 1
            else "1 answer came back empty and was not counted.")


def report_id(result, date: str) -> str:
    return "AVC-" + hashlib.sha1(f"{result.target}|{result.city}|{date}".encode()).hexdigest()[:8].upper()


def question_view(result) -> list:
    """question_rows with an `appears` flag: True if any engine named the business, False if answered and never
    named, None if every answer to it was blank."""
    rows = question_rows(result.records, result.target)
    for r in rows:
        ans = sum(a for _, a in r["engines"].values())
        r["appears"] = None if ans == 0 else any(n for n, _ in r["engines"].values())
        r["label"] = QUESTION_LABEL.get(r["intent"], r["intent"].title() or "Question")
    return rows


def _short(q: str) -> str:
    return q.strip().rstrip("?").strip()


def appear_line(rows, sample=False) -> str:
    """The line above the question table. The public sample says it in one line (the table shows each question);
    a paid report lists the questions as before."""
    if sample:
        asked = [r for r in rows if r["appears"] is not None]
        yes = sum(1 for r in asked if r["appears"])
        return f"This practice appears for {yes or 'none'} of the {len(asked)} questions."
    yes = [f"“{_short(r['prompt'])}”" for r in rows if r["appears"]]
    no = [f"“{_short(r['prompt'])}”" for r in rows if r["appears"] is False]
    return (f"You appear for: {'; '.join(yes) if yes else 'none of the questions'}. "
            f"You never appear for: {'; '.join(no) if no else 'none of the questions'}.")


# The public sample speaks about the practice, never to the reader as if the sample were theirs (CR-avc-homepage-sample-
# quick-fixes-2026-12-18 item 3). Paid and agency reports keep "you". Text inside “...” (questions and AI answers,
# quoted as asked) is never changed.
SAMPLE_SUBJECT = "this practice"
SAMPLE_SCORE_LINE = ("The score measures how often AI named this practice, not how good it is. The report shows who AI "
                     "names instead and lists the concrete fixes, each with its evidence grade; no fix promises a ranking.")
_THIRD = tuple((re.compile(a), b) for a, b in (
    (r"\bYour own\b", "This practice's own"), (r"\byour own\b", "this practice's own"),
    (r"\bYour\b", "The practice's"), (r"\byour\b", "the practice's"),
    (r"\bYou were named\b", "This practice was named"), (r"\byou were named\b", "this practice was named"),
    (r"\byou are named\b", "this practice is named"), (r"\bwho you treat\b", "who it treats"),
    (r"\bservice you offer\b", "service it offers"), (r"\bwhere you ordered this report\b", "where this report was ordered"),
    (r"\bbusinesses you should know about\b", "businesses worth knowing about"),
    (r"\bcheck these yourself\b", "check these by hand"),
    (r"\bYou\b", "This practice"), (r"\byou\b", "this practice"),     # what is left is an object: "named you", "instead of you"
))
_QUOTED = re.compile(r"(“[^”]*”)")


def third_person(text: str) -> str:
    """The sample's wording of a report sentence: second person about the business becomes third person about the
    practice. Quoted questions and AI answers (“...”) stay exactly as asked or given."""
    parts = _QUOTED.split(text)
    for i in range(0, len(parts), 2):
        for rx, sub in _THIRD:
            parts[i] = rx.sub(sub, parts[i])
    return "".join(parts)


_CREDENTIAL = frozenset("dds dmd md do pa pc pllc llc inc ltd lp llp rn np jd esq ms ma phd".split())


def readable_quote(q: str) -> bool:
    """A quote that reads as a sentence on its own once the name before it is gone: it starts with a capital letter, a
    digit or an opening quote, and not with a credential or legal suffix that belonged to the name ("DDS (4.9 from 17
    reviews)." is what is left of "Jane Roe, DDS (4.9 from 17 reviews)."). The anonymized sample drops the rest; nothing
    is rewritten."""
    q = q.strip()
    first = re.match(r"[A-Za-z]+", q)
    if not q or not (q[0].isupper() or q[0].isdigit() or q[0] in "“\"'"):
        return False
    return not (first and first.group(0).lower() in _CREDENTIAL)


def summary(result, tlabel: str) -> str:
    """Three plain sentences: the score, how often named, the stand-out win or miss."""
    s = result.score
    hits = sum(p.target_hits for p in s.providers)
    if not s.total_answers:
        return ("We have no usable answers for this report, so there is no score. "
                "Nothing here should be relied on. Please contact support.")
    others = other_businesses(result.records, result.target)
    s1 = f"{tlabel} scores {s.score} out of 100 for AI visibility in {result.city}."
    s2 = (f"AI assistants named you in {hits} of the {s.total_answers} answers we counted, "
          f"and named {len(others)} other businesses.")
    rows = [r for r in question_view(result) if r["appears"] is not None]
    won = [r for r in rows if r["appears"]]
    if won:
        best = max(won, key=lambda r: sum(n for n, _ in r["engines"].values()))
        who = ", ".join(engine_name(e) for e, (n, _) in sorted(best["engines"].items()) if n)
        s3 = f"The standout win is “{_short(best['prompt'])}”, where {who} named you."
    else:
        s3 = f"The standout miss: none of the {len(rows)} customer questions led an AI assistant to name you."
    return " ".join((s1, s2, s3))


def verdict(result, tlabel: str) -> str:
    """The one-sentence verdict at the top of the summary card (HTML and PDF): a plain band and the count it rests on."""
    s = result.score
    if not s.total_answers:
        return "No usable answers came back, so this report has no score."
    hits = sum(p.target_hits for p in s.providers)
    band = "Rarely named" if s.score < 20 else "Sometimes named" if s.score < 50 else "Often named"
    return f"{band}: AI assistants named {tlabel} in {hits} of the {s.total_answers} answers we counted."


def counted_line(s) -> str:
    """'13 of 15 answers counted.' (only shown when some answers came back empty)."""
    return f"{s.total_answers} of {s.total_answers + s.blank_answers} answers counted."


def all_named(result) -> bool:
    """Score 100 in the strict sense: at least one counted answer, and every counted answer named the business."""
    s = result.score
    return bool(s.total_answers) and all(p.target_hits == p.answers for p in s.providers)


def keep_it_up(result, tlabel: str):
    """-> (heading, intro, [bullets]) for a report where every counted answer named the business. Written from this
    run only: the questions asked and the engines that named the business. General advice is marked as advice."""
    s = result.score
    rows = [r for r in question_view(result) if r["appears"]]
    engines = ", ".join(engine_name(p.provider) for p in s.providers)
    intro = (f"Every one of the {s.total_answers} answers we counted named {tlabel}, on {engines}. "
             f"Nothing in this run needs fixing.")
    bullets = [f"“{_short(r['prompt'])}”: named by {', '.join(engine_name(e) for e, (n, _) in sorted(r['engines'].items()) if n)}."
               for r in rows]
    bullets.append("To keep it: keep your business name, address, phone and hours the same on your website and on the "
                   "sites you are listed on, and re-check monthly with the same questions. This is advice, not a promise "
                   "that AI will keep naming you.")
    return "What is working, and how to keep it", intro, bullets


def method_sentence(result, date) -> str:
    """The one method sentence for a run that differs from today's 30 questions x 2 rounds (AIVIS_PROMPTS, AIVIS_ROUNDS),
    built from the run record (result.run_info). "" for every other result, so those reports stay as they were."""
    info = getattr(result, "run_info", None)
    if not info:
        return ""
    rounds = info["rounds"]
    text = f"This report used {info['questions']} questions in {rounds} {'round' if rounds == 1 else 'rounds'} per assistant"
    if info.get("reasks"):
        text += f", plus {info['reasks']} re-asks where you were named"
    return text + f"; answers collected on {date}."


def confirmation_line(result) -> str:
    """"Asked again where you were named: named again in k of m." for an adaptive run with re-asks, else ""."""
    c = getattr(result, "confirmation", None)
    if not c or not c.get("asked"):
        return ""
    return f"Asked again where you were named: named again in {c['named']} of {c['asked']}."


def pool_line(result) -> str:
    """The answer-date line of a run with the answer pool on, else "" (pool off: the report is unchanged). Answers reused
    from the pool were collected earlier for other businesses in the same city and trade; never said to be made for this
    customer on the report day."""
    p = getattr(result, "pool_info", None)
    if not p:
        return ""
    if not p.get("reused"):
        return f"Answers collected on {p['collected']}."
    text = f"Answers collected on {p['oldest']} for businesses in your city and trade"
    if p["reused"] < p.get("answers", 0):
        text = f"{p['reused']} of {p['answers']} answers were collected for businesses in your city and trade, the oldest on {p['oldest']}; the rest on {p['collected']}"
    return text + "; the scoring is for your business."
