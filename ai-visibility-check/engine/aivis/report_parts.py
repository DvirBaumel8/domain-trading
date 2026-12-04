"""The wording and numbers the HTML report (report_pro) and the PDF (report_pdf) share, so they cannot drift:
engine display names, the blank-answer sentence, the 3-sentence summary, one row per question, the sources view."""
import hashlib

from .score import other_businesses, question_rows, QUESTION_LABEL

FREE_MODEL = "a free AI model"
ENGINE_NAMES = {"openai": "ChatGPT (OpenAI)", "gemini": "Gemini (Google)", "claude": "Claude (Anthropic)"}
SUPPORT_EMAIL = "dvir.domains@gmail.com"      # the same address as site/site_config.py (a test keeps them equal)
SCORE_DEFINITION = ("The 0-100 score is the average, across the AI assistants, of how often this business was named "
                    "in the answers we counted.")
NO_PROOF = ("No fix below has a proven, stable effect on whether AI names you; they are reasonable steps tied to what "
            "this run showed, not guarantees.")
HEALTH_NICHES = frozenset({"dentist", "cosmetic_dentist", "orthodontist", "chiropractor", "med_spa", "veterinarian"})
NOT_MEDICAL = ("This report measures how AI assistants name businesses. It is not medical advice and not a clinical "
               "rating of any provider.")
NO_REGISTER_NOTE = ("Named by AI, not verified: we could not check these names against a register for this trade. "
                    "Some may be real businesses you should know about.")


def engine_name(provider: str) -> str:
    if provider == "pollinations":
        return FREE_MODEL
    return ENGINE_NAMES.get(provider, provider)


def uniform_mode(providers) -> str:
    """The one mode every engine used, else ''."""
    modes = {p.mode for p in providers}
    return next(iter(modes)) if len(modes) == 1 else ""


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


def appear_line(rows) -> str:
    yes = [f"{r['label'].lower()} (“{_short(r['prompt'])}”)" for r in rows if r["appears"]]
    no = [f"{r['label'].lower()} (“{_short(r['prompt'])}”)" for r in rows if r["appears"] is False]
    return (f"You appear for: {'; '.join(yes) if yes else 'none of the questions'}. "
            f"You never appear for: {'; '.join(no) if no else 'none of the questions'}.")


def summary(result, tlabel: str) -> str:
    """Three plain sentences: the score, how often named, the stand-out win or miss."""
    s = result.score
    hits = sum(p.target_hits for p in s.providers)
    if not s.total_answers:
        return ("We have no usable answers for this report, so there is no score. "
                "Nothing here should be relied on. Please contact support.")
    others = other_businesses(result.records, result.target)
    s1 = f"{tlabel} scores {s.score} out of 100 for AI visibility in {result.city}."
    s2 = (f"AI assistants named {tlabel} in {hits} of the {s.total_answers} answers we counted, "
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
