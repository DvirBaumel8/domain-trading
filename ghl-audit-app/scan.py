"""The scan: questions in, who is named out. StoredScanner (fixtures, free) or LiveScanner (livescan.py, paid, only with AUDIT_LIVE_AI)."""
import json, math, re

import config
import texts


class ScanError(Exception):
    pass


def norm(s):
    return re.sub(r"[^a-z0-9 ]+", "", (s or "").lower()).strip()


def host_of(site):
    s = norm_site(site)
    return s.split("/")[0] if s else ""


def norm_site(site):
    s = (site or "").strip().lower()
    s = re.sub(r"^https?://", "", s)
    return re.sub(r"^www\.", "", s).rstrip("/")


def is_named(business, website, names):
    b = norm(business)
    for n in names:
        nn = norm(n)
        if b and nn and (b == nn or b in nn or nn in b):
            return True
        if website and host_of(website) and host_of(website) in norm_site(n):
            return True
    return False


class NoAnswer(ScanError):
    """A question that got no usable answer (blank, failed, timed out, refused). Never the same as "not named"."""


class StoredScanner:
    """Answers come from a JSON file keyed by category. Deterministic and free: books 0, but the reservation at begin still checks the cap."""
    def __init__(self, path=None, fail=False):
        self.path, self.fail = path, fail
        self.cost_usd = 0.0

    def answer(self, question, category):
        if self.fail:
            raise ScanError("stub_error")
        try:
            with open(self.path or config.get()["STORED_ANSWERS"], encoding="utf-8") as f:
                data = json.load(f)
        except (OSError, ValueError):
            raise ScanError("stored_answers_unreadable")
        names = data.get(norm(category)) or data.get("default")
        if not isinstance(names, list):
            raise ScanError("no_stored_answer")
        return [str(n) for n in names]


def make_scanner(opener=None):
    cfg = config.get()
    if not cfg["LIVE_AI"]:
        return StoredScanner()
    if not (cfg["GEMINI_KEY"] or cfg["ANTHROPIC_KEY"]):
        raise ScanError("live_ai_not_configured")     # never a fallback to stored answers when live is on
    import livescan
    return livescan.LiveScanner(cfg, opener=opener)


def run(scanner, business, website, city, category, questions):
    """Returns (score 0-100, per_question). Raises ScanError; a half-done scan is never returned.
    A question with no answer is recorded as unanswered (named None) and ignored by the score; too many of them fail the scan."""
    qs = [q for q in (questions or []) if q and q.strip()][:3] or texts.default_questions(category, city)
    per = []
    for q in qs:
        try:
            names = scanner.answer(q, category)
        except NoAnswer:
            per.append({"question": q, "named": None, "others": [], "answered": False})
            continue
        named = is_named(business, website, names)
        others = [] if named else [n for n in names if norm(n) != norm(business)][:3]
        per.append({"question": q, "named": named, "others": others, "answered": True})
    answered = [p for p in per if p["answered"]]
    if len(answered) < math.ceil(2 * len(per) / 3):
        raise ScanError("too_few_answers")
    return round(100 * sum(1 for p in answered if p["named"]) / len(answered)), per
