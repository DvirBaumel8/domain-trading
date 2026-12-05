"""The scan: questions in, who is named out. Only a stored-answer scanner exists in this build.
A live scanner needs Dvir's written approval of paid AI and a spend cap; until then LIVE_AI refuses to run."""
import json, re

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


class StoredScanner:
    """Answers come from a JSON file keyed by category. Deterministic, free; the cap still counts the estimate."""
    def __init__(self, path=None, fail=False):
        self.path, self.fail = path, fail
        self.cost_usd = config.get()["COST_PER_SCAN_USD"]     # stored answers cost nothing, but accrue the live estimate so the spend cap is exercised before live AI exists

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


def make_scanner():
    if config.get()["LIVE_AI"]:
        raise ScanError("live_ai_not_approved")     # no live scanner exists in this build
    return StoredScanner()


def run(scanner, business, website, city, category, questions):
    """Returns (score 0-100, per_question). Raises ScanError; a half-done scan is never returned."""
    qs = [q for q in (questions or []) if q and q.strip()][:3] or texts.default_questions(category, city)
    per = []
    for q in qs:
        names = scanner.answer(q, category)
        named = is_named(business, website, names)
        others = [] if named else [n for n in names if norm(n) != norm(business)][:3]
        per.append({"question": q, "named": named, "others": others})
    score = round(100 * sum(1 for p in per if p["named"]) / len(per))
    return score, per
