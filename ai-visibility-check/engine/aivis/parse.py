"""Find which businesses an answer names, and match them to a known roster.

Names not on the roster are kept as 'unverified' (could be real businesses
we don't have, or made up: model-memory answers often invent names).
"""
import re
from dataclasses import dataclass
from difflib import SequenceMatcher

SUFFIXES = r"\b(dds|dmd|md|pllc|pplc|plc|dba|llc|l\.l\.c|inc|pc|p\.c|pa|p\.a|ltd|co|corp|llp|esq|dvm)\b"
TITLES = r"^(dr\.?|doctor|the)\s+"
GENERIC = {"here are some options", "good options include", "note", "tips", "summary", "conclusion",
           "always check recent reviews", "why", "pros", "cons", "location", "phone", "website",
           "services", "reviews", "address", "hours", "key features", "highlights", "price", "pricing"}
LEAD = re.compile(r"^\s*(?:\d+[.)]|[-*•–]|#{1,4})\s+")
# lines where the model says it does not know: never a business name
NOT_SURE = re.compile(r"\b(not sure|unsure|don'?t know|do not know|cannot (?:verify|confirm|provide|find)|can'?t "
                      r"(?:verify|confirm|provide|find)|unable to|no (?:specific |reliable |known )?(?:information|"
                      r"businesses|record)|as an ai|i(?: am|'m) not|i have no|no way to|say so instead|"
                      r"instead of guessing|not aware of|could not find|couldn'?t find|does not exist|may not exist|"
                      r"might not exist|i apologi[sz]e|sorry)\b", re.I)
BOLD = re.compile(r"\*\*([^*]{2,80})\*\*")


@dataclass
class Mention:
    raw: str
    position: int
    roster_name: str = None     # None = unverified

    @property
    def verified(self):
        return self.roster_name is not None


def normalize(name: str) -> str:
    s = name.lower().replace("&", " and ").replace("’", "'")
    s = re.sub(r"[\u2013\u2014]", " ", s)
    s = re.sub(TITLES, "", s.strip())
    s = re.sub(SUFFIXES, " ", s)
    s = re.sub(r"[^a-z0-9' ]+", " ", s)
    s = re.sub(r"\s+", " ", s).strip()
    return s


def _clean_candidate(s: str) -> str:
    s = s.strip().strip("*_`\"' ")
    s = re.split(r"\s+[–—-]\s+|:\s|\s\(|,\s(?=[a-z])|\s\|\s", s, maxsplit=1)[0]
    s = s.strip().strip("*_`\"'.:; ")
    return s


def _extract(text: str) -> list:
    """[(candidate, context)]: candidates in order, de-duplicated; context = the list item / paragraph lines."""
    out = []
    lines = text.splitlines()
    for i, line in enumerate(lines):
        if not line.strip():
            continue
        bolds = BOLD.findall(line)
        ctx = line
        if bolds or LEAD.match(line):
            nxt = lines[i + 1] if i + 1 < len(lines) else ""
            if nxt.strip() and not LEAD.match(nxt) and not BOLD.search(nxt):
                ctx = line + " " + nxt          # an address on the continuation line belongs to this item
        if bolds:
            out.extend((_clean_candidate(b), ctx) for b in bolds if not NOT_SURE.search(b))
        elif LEAD.match(line) and not NOT_SURE.search(line):
            out.append((_clean_candidate(LEAD.sub("", line)), ctx))
    seen, res = set(), []
    for c, ctx in out:
        n = normalize(c)
        if not n or n in GENERIC or len(n) < 3 or len(c) > 80 or n in seen:
            continue
        if len(n.split()) > 9:      # a sentence, not a name
            continue
        seen.add(n)
        res.append((c, ctx))
    return res


def extract_candidates(text: str) -> list:
    """Ordered, de-duplicated business-name candidates from list/bold structure."""
    return [c for c, _ in _extract(text)]


# ---- filter: headings, labels, ratings, phones, addresses, prices, advice are not business names ----
NUM_LEAD = re.compile(r"^\d+[.)]\s+")
PHONE = re.compile(r"\(?\b\d{3}\)?[\s.-]*\d{3}[\s.-]\d{4}\b")
STREET = re.compile(r"\b\d+\s+(?:[\w.'#-]+\s+){0,4}?(?:rd|st|ave|blvd|dr|ct|pkwy|suite|ste|road|street|lane|ln|way)\b\.?", re.I)
ADVICE_START = {"ask", "check", "confirm", "verify", "read", "get", "take", "go", "look", "call", "tell", "if", "for",
                "with", "it", "it's", "when", "while", "because", "and", "or", "led", "known", "see", "make", "find",
                "stay", "keep", "avoid", "choose", "compare", "consider", "know", "understand", "expect", "beware",
                "watch", "ensure", "schedule", "budget", "prepare", "costs", "cost", "fees", "prices", "questions",
                "signs", "things", "factors", "common", "what", "how", "should", "must", "never", "always"}
HEADING_END = {"about", "for", "to", "with", "of", "in", "on", "at", "from", "before", "after", "when"}
ADVICE_WORD = re.compile(r"\b(tips?|how to|why|when|caveats?|best for|top pick|vs\.?|options?|quick|stands? out)\b", re.I)
SENTENCE_WORDS = {"is", "are", "was", "were", "has", "have", "offers", "offer", "include", "includes", "led", "known",
                  "recommended", "accepting", "accepts", "or", "you", "your", "they", "them", "that", "this"}
CERT_WORDS = {"provider", "providers", "preferred", "elite", "tier", "certified", "plus"}
TRADE_ONLY = {"general", "prosthodontist", "prosthodontics", "periodontist", "endodontist", "specialist", "specialists",
              "restorative", "emergency"}
PLURAL_ROLE = {"practices", "providers", "options", "reviews", "ratings", "consultations", "estimates", "offices",
               "clinics", "dentists", "specialists", "orthodontists", "extras", "results", "chains", "trays",
               "retainers", "locals", "patients", "calculations", "fees", "costs", "prices", "questions", "signs", "factors",
               "tips", "steps", "mistakes", "requirements", "benefits", "issues"}
HOURS = re.compile(r"\d\s?(?:a|p)\.?m\b|\b(?:mon|tues?|wed(?:nes)?|thu(?:rs)?|fri|sat(?:ur)?|sun)(?:day)?\b[\s\w–—-]*\d", re.I)
RATING = re.compile(r"\d(?:\.\d)?[\s-]*(?:stars?|rating)\b|\brating\b", re.I)
PERSON_AT = re.compile(r"^(?:dr\.?|doctor)\s+[^,]{2,60}?\s+at\s+(?=\S)", re.I)


def tidy_candidate(c: str):
    """The business name inside a candidate, or None when the candidate is not a business name
    (heading, label, phone, rating, price, address, hours, advice, trade/role word, certification, fragment)."""
    c = NUM_LEAD.sub("", c.strip())
    c = PERSON_AT.sub("", c).strip()        # 'Dr. X at Y Dental' -> 'Y Dental'
    if not c or c.endswith(":"):
        return None
    if c[0] in "($#" or re.match(r"^\d[\d.,/:-]*(?:\s|$)", c):
        return None                         # phone, price, rating, house number, '24/7'
    if PHONE.search(c) or "$" in c or STREET.search(c) or HOURS.search(c) or RATING.search(c):
        return None
    if c[0].islower():
        return None                         # sentence fragment ('with a fever', 'written estimate')
    words = re.findall(r"[A-Za-z][A-Za-z'.&-]*", c)
    low = [w.lower().strip(".'") for w in words]
    if not low or low[0] in ADVICE_START or ADVICE_WORD.search(c):
        return None
    if any(w in SENTENCE_WORDS or w in PLURAL_ROLE for w in low) or low[-1] in CERT_WORDS:
        return None
    if low[-1] in HEADING_END:
        return None                         # 'Costs and fees to ask about', 'Stay safe in the heat'
    if any(w in CERT_WORDS for w in low) and any(w in {"invisalign", "provider", "tier"} for w in low):
        return None
    caps = [w for w in re.findall(r"[A-Za-z][A-Za-z']*", c) if w[0].isupper() and len(w) > 1]
    if caps and all(w.lower() in GENERIC_WORDS or w.lower() in TRADE_ONLY for w in caps):
        return None                         # only generic trade words ('Orthodontist', 'General Dentist')
    return c


GENERIC_WORDS = {
    "and", "of", "the", "at", "in", "for", "a", "by", "on", "to", "dr",
    # trade words (all niches)
    "dental", "dentistry", "dentist", "dentists", "orthodontics", "orthodontic", "orthodontist", "endodontics",
    "periodontics", "smile", "smiles", "family", "cosmetic", "implant", "implants", "pediatric", "kids", "teeth",
    "care", "center", "centre", "clinic", "clinics", "associates", "group", "practice", "office", "studio", "spa",
    "health", "premier", "modern", "advanced", "professional", "professionals", "services", "service", "company",
    "co", "law", "firm", "lawyers", "lawyer", "attorneys", "attorney", "injury", "personal", "legal", "offices",
    "hvac", "air", "heating", "cooling", "conditioning", "plumbing", "plumber", "roofing", "roofers", "roof",
    "electric", "electrical", "med", "medical", "aesthetics", "aesthetic", "wellness", "beauty", "laser",
    "chiropractic", "chiropractor", "veterinary", "vet", "animal", "hospital", "garage", "door", "doors",
    "repair", "home", "homes", "realty", "real", "estate", "team", "solar", "auto", "partners", "llp",
    # places / directions
    "north", "south", "east", "west", "central", "downtown", "midtown", "uptown", "city", "texas", "tx",
}


def _distinctive_tokens(n: str, extra_stop=frozenset()) -> frozenset:
    return frozenset(t for t in n.split() if t not in GENERIC_WORDS and t not in extra_stop and len(t) > 1)


def _name_pairs(roster) -> list:
    """[(name, primary name)]: strings map to themselves; a RosterEntry also offers its other names and practitioners."""
    out = []
    for r in roster:
        if isinstance(r, str):
            out.append((r, r))
        else:
            out.append((r.name, r.name))
            out.extend((o, r.name) for o in getattr(r, "other_names", ()) if o)
            out.extend((o, r.name) for o in getattr(r, "practitioners", ()) if o)
    return out


def match_name(candidate: str, roster_names, threshold: float = 0.9, city: str = ""):
    """Return the roster name that candidate refers to, or None.

    Strict on purpose: the first live run showed loose fuzzy matching maps
    'Austin Dental Clinic' onto 'Austin Dental Associates'. Rules:
    1) equal after normalising (suffixes, Dr., punctuation) -> match, or the whole
       candidate is a leading prefix of the register name and has a distinctive token;
    2) otherwise both names must share the same NON-generic tokens (city and
       trade words removed), and those tokens must exist;
    3) plus a string-similarity floor to avoid odd collisions.
    """
    c = normalize(candidate)
    if not c:
        return None
    pairs = _name_pairs(roster_names)
    city_stop = frozenset(normalize(city.split(",")[0]).split()) if city else frozenset()
    cd = _distinctive_tokens(c, city_stop)
    best, best_score = None, 0.0
    for r, primary in pairs:
        n = normalize(r)
        if not n:
            continue
        if c == n:
            return primary
        nd = _distinctive_tokens(n, city_stop)
        if cd and n.startswith(c + " "):
            # register legal names often append an owner surname ('Crestwood Dental Group Maxwell'):
            # the whole candidate is a leading prefix and carries a distinctive token
            if best_score < 0.9:
                best, best_score = primary, 0.9
            continue
        if not cd or not nd or cd != nd:
            continue
        if (len(cd) == 1 or len(nd) == 1) and len(cd & nd) < 2:
            continue    # one distinctive token only: needs exact equality (handled above) or 2+ shared
        score = max(SequenceMatcher(None, c, n).ratio(), 0.9 if (c in n or n in c) else 0.0)
        score = max(score, 0.9)  # same distinctive tokens is strong evidence
        if score > best_score:
            best, best_score = primary, score
    return best if best_score >= threshold else None


_ADDR = re.compile(r"\b(\d{1,6})\s+(?:[NSEW]\.?\s+)?([A-Za-z]+)")
_STREET_ALIAS = {"road": "rd", "street": "st", "suite": "ste", "avenue": "ave", "boulevard": "blvd",
                 "drive": "dr", "court": "ct", "parkway": "pkwy"}


def _addr_key(text: str):
    """(house number, first street word) pairs found in text, lower-case; Rd/Road, St/Street, Ste/Suite are equal."""
    out = set()
    for num, word in _ADDR.findall(text or ""):
        w = word.lower()
        out.add((num, _STREET_ALIAS.get(w, w)))
    return out


def _match_address(context: str, entries):
    found = _addr_key(context)
    if not found:
        return None
    for e in entries:
        a = getattr(e, "address", "")
        if a and _addr_key(a) & found:
            return e.name
    return None


def find_mentions(text: str, roster_names=(), city: str = "") -> list:
    """Structured candidates first; then roster names that appear in prose.

    roster_names: names (str) or RosterEntry objects. An entry also matches by its other names, and by its
    street address when the same list item gives one. Candidates that are not business names are dropped
    (see tidy_candidate) unless they match the register."""
    mentions, used = [], set()
    roster_names = list(roster_names)
    entries = [r for r in roster_names if not isinstance(r, str)]
    for i, (cand, ctx) in enumerate(_extract(text), 1):
        r = match_name(cand, roster_names, city=city) if roster_names else None
        if r is None and entries:
            r = _match_address(ctx, entries)
        if r is None:
            cand = tidy_candidate(cand)
            if cand is None:
                continue
            r = match_name(cand, roster_names, city=city) if roster_names else None
        if r and r in used:
            continue
        if r:
            used.add(r)
        mentions.append(Mention(cand, i, r))
    low = " " + normalize(text) + " "
    pos = len(mentions)
    for r, primary in _name_pairs(roster_names):
        if primary in used:
            continue
        n = normalize(r)
        if len(n) >= 5 and f" {n} " in low:
            pos += 1
            used.add(primary)
            mentions.append(Mention(primary, pos, primary))
    return mentions
