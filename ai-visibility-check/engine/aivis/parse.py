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


# ---- R3-1: what counts as a business name. By shape and by words of the trade, never by a list of known bad strings ----
_ALNUM = re.compile(r"[A-Za-z][A-Za-z'’]*")
_SYMBOLS = str.maketrans({"®": " ", "™": " ", "‑": "-", "–": "-", "—": "-", "‘": "'", "’": "'"})
CONNECTORS = {"of", "and", "at", "the", "for", "in", "on", "by", "de", "la", "del", "y", "or", "to", "dba", "a", "an"}
# the words that make a string a business of the trade: entity words, trade words, credentials (a stem also matches its plural)
BUSINESS_WORDS = {
    "dental", "dentistry", "dentist", "dentists", "orthodontics", "orthodontic", "orthodontist", "endodontics", "endodontic",
    "periodontics", "periodontal", "prosthodontics", "pediatric", "pediatrics", "oral", "surgery", "surgical", "implant",
    "implants", "dentures", "smile", "smiles", "clinic", "clinics", "center", "centers", "centre", "associates", "group",
    "studio", "practice", "partners", "company", "co", "corp", "inc", "llc", "llp", "pllc", "pa", "pc", "dds", "dmd", "md",
    "dvm", "services", "solutions", "contractors", "firm", "law", "attorneys", "lawyers", "hvac", "heating", "cooling",
    "plumbing", "plumbers", "roofing", "roofers", "electric", "electrical", "repair", "restoration", "construction",
    "air", "conditioning", "mechanical", "insulation", "pipes", "pipe", "drains", "drain", "rooter", "sewer", "spa", "braces", "teeth", "house", "works", "shop", "lab", "labs", "salon", "boutique", "depot", "hub", "aesthetics", "chiropractic", "veterinary", "hospital", "health", "wellness",
}
BUSINESS_STEMS = ("dent", "ortho", "endo", "perio", "prosth", "pedo")      # Dentist, Dental, Orthodontics, Endo, ...


def _niche_words():
    """Words from the niche list (label and plural of every niche): trade words for any niche."""
    from .niches import NICHES
    out = set()
    for n in NICHES.values():
        for w in re.findall(r"[a-z]{3,}", (n.label + " " + n.plural).lower()):
            out.add(w)
    return out


_CACHE = {}


def _biz_words():
    if "biz" not in _CACHE:
        _CACHE["biz"] = BUSINESS_WORDS | _niche_words()
    return _CACHE["biz"]


def _site_names():
    """Names of the review and directory sites the report knows (their host without the suffix): never a business."""
    if "sites" not in _CACHE:
        from . import sources
        names = {h.split(".")[0] for h in tuple(sources.DIRECTORIES) + tuple(sources.REVIEWS)}
        _CACHE["sites"] = {n for n in names if len(n) >= 3 and n not in GENERIC_WORDS and n not in _biz_words()}
    return _CACHE["sites"]


# words that make a string an item of advice, a heading or a fact, never a business name (no business word inside)
DAY_WORDS = {"monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday", "mon", "tue", "tues", "wed",
             "thu", "thur", "thurs", "fri", "sat", "sun", "weekday", "weekdays", "weekend", "weekends", "evenings", "evening",
             "mornings", "morning", "hours", "january", "february", "march", "april", "may", "june", "july", "august",
             "september", "october", "november", "december"}
BODY_WORDS = {"impacted", "wisdom", "tooth", "teeth", "incisor", "canine", "gum", "gums", "jaw", "bone",
              "nerve", "chip", "crown", "crowns", "bridge", "bridges", "filling", "fillings", "root", "canal", "extraction",
              "grafting", "graft", "sedation", "anesthesia", "xray", "x-ray", "x-rays", "xrays", "scan", "scans", "cbct",
              "whitening", "bleaching", "cleaning", "cleanings", "veneers", "aligners", "dentures", "wand"}
MODIFIER_WORDS = {"front", "back", "large", "small", "same-day", "same", "day", "iv", "3d", "knocked-out", "traditional", "lead",
                  "market", "markets", "student", "students", "school", "schools", "program", "programs", "event", "events",
                  "free", "pop-up", "owned", "digital", "laser", "best", "top", "top-rated", "overall", "budget", "lower-cost",
                  "low-cost", "cost", "price", "pricing", "package", "rates", "range", "typical", "expected", "new", "patient",
                  "patients", "favorites", "favorite", "picks", "pick", "recommendations", "contenders", "alternatives",
                  "alternative", "emergency", "urgent", "routine", "cosmetic", "general", "restorative", "makeovers", "makeover",
                  "location", "contact", "address", "phone", "website", "summary", "hygiene", "hygienist", "hygienists", "insurance", "medicaid", "medicare", "review", "reviews", "sites"}
ROLE_PLURALS = re.compile(r"(?:ists|schools|studios|centers|clinics|practices|providers|offices|programs|events|routes|"
                          r"alternatives|favorites|recommendations|contenders|picks|options|specialists)$")
PRODUCT_BRANDS = {"opalescence", "zoom", "glo", "philips", "crest", "whitestrips", "cerec", "itero", "waterlase", "ultradent",
                  "invisalign", "clearcorrect", "kor", "boost", "lumineers", "snap-on", "sonicare", "oral-b", "colgate",
                  "sensodyne", "listerine", "hydrafacial", "coolsculpting", "botox", "juvederm"}
AREA_WORDS = {"area", "corridor", "side", "district", "neighborhood", "creek", "hills", "valley", "village", "downtown", "midtown",
              "uptown", "north", "south", "east", "west", "northeast", "northwest", "southeast", "southwest", "central", "far",
              "just", "outside", "across", "near", "along", "around", "nearby", "county", "suburbs"}
ROAD_WORDS = {"rd", "road", "st", "street", "ave", "avenue", "blvd", "boulevard", "dr", "drive", "ln", "lane", "pkwy", "parkway",
              "hwy", "highway", "way", "ct", "court", "pl", "place", "corridor", "loop", "i-440", "i-40", "i-540"}
LEAD_PREP = {"near", "along", "just", "closest", "across", "around", "outside", "inside", "in", "on", "at", "best", "top", "good",
             "great", "worth", "plan", "book", "mention", "describe", "clarify", "pick", "weigh", "protect", "prioritize", "bring",
             "one", "choosing", "ways", "names", "highly", "well-reviewed", "well", "before", "after", "free", "lower"}
LOCATION_LABEL = {"office", "location", "branch"}
STATE_TAIL = re.compile(r",\s*[A-Z]{2}\.?$")
HEADING_PREFIX = {"best", "top", "top-rated", "highly", "well-reviewed", "great", "good", "worth", "ways", "names"}


def _norm_symbols(c: str) -> str:
    return c.translate(_SYMBOLS)


def _tokens(c: str) -> list:
    """Words of a candidate without possessives and trademark signs; camelCase split ('CarolinasDentist')."""
    out = []
    for w in re.findall(r"[A-Za-z0-9][A-Za-z0-9'.-]*", _norm_symbols(c)):
        w = re.sub(r"'s?$", "", w).strip(".-'")
        if w:
            out.extend(re.sub(r"(?<=[a-z])(?=[A-Z])", " ", w).split())
    return out


def _has_business_word(c: str) -> bool:
    biz = _biz_words()
    for w in _tokens(c):
        lw = w.lower()
        if lw in biz or lw.startswith(BUSINESS_STEMS) or (lw.endswith("s") and lw[:-1] in biz):
            return True
        if "-" in lw and any(p in biz or p.startswith(BUSINESS_STEMS) for p in lw.split("-")):
            return True
    return False


_NOT_NAME = DAY_WORDS | BODY_WORDS | MODIFIER_WORDS | AREA_WORDS | ROAD_WORDS | CONNECTORS


_BODY_STEM = re.compile(r"(?:molars?|incisors?|canines?)$")      # molar, premolar, ...


def _is_proper(w: str, area_ok: bool = False) -> bool:
    """A word that can be part of a business's own name: capitalised, not a trade, role, place-type or advice word.
    area_ok: a compass or place-type word ('North', 'Village') counts, because a business may carry it."""
    lw = w.lower()
    if any(ch.isdigit() for ch in lw) and not re.fullmatch(r"\d{4}|\d+(?:st|nd|rd|th)?|\d+[dD]", lw):
        return True                                                  # 'A0', '24-7', '1800Dentist': a number that names a business
    skip = _NOT_NAME - (AREA_WORDS | ROAD_WORDS) if area_ok else _NOT_NAME
    if not w[:1].isupper() or lw in GENERIC_WORDS or lw in skip or lw in PRODUCT_BRANDS or lw in _site_names():
        return False
    return not ROLE_PLURALS.search(lw) and lw not in PLURAL_ROLE and not _BODY_STEM.search(lw)


def _split_hyphen_proper(c):
    return [p for w in _tokens(c) for p in (w.split("-") if "-" in w else [w])]


def _lower_content_word(c: str, short_ok: bool = False) -> bool:
    """A whole-lowercase word that is not a connector: the string is a phrase or sentence, not a Title Case name.
    short_ok: a lowercase word of up to 3 letters ('Fix it ...') is let through."""
    for w in re.findall(r"[A-Za-z][A-Za-z'’-]*", _norm_symbols(c)):
        if w.islower() and w.lower() not in CONNECTORS and len(w) > (3 if short_ok else 1):
            return True
    return False


def denied(c: str, city: str = "") -> bool:
    """True for a string that is never a business, whether or not the register has a name that looks like it:
    day, month, date or hours; money or percent; a house number; a place, area or road with no business word; a review or
    directory site; a product brand; a body part or service phrase; a heading prefix; a sentence."""
    raw = _norm_symbols(c).strip()
    if "<" in raw or ">" in raw:
        return False                                                 # markup is kept as it came: the renderers escape it
    if not raw or raw[0] in ",;:.)]}-*·•|/\\":
        return True                                                  # ', I'd call', '. note', ') 555'
    if raw[0] in "($#":
        return True
    if re.match(r"^\d{2,}[-A-Za-z]?\b", raw) or "%" in raw or "$" in raw:
        return True                                                  # a house number, a percent, a price
    words = _tokens(raw)
    low = [w.lower() for w in words]
    if not low:
        return True
    biz = _has_business_word(raw)
    if any(w in DAY_WORDS for w in low) and not biz:
        return True
    if any(w in PRODUCT_BRANDS for w in low):
        return True
    compact = re.sub(r"[^a-z0-9]", "", raw.lower())
    if any(w in _site_names() for w in low) or any(len(n) >= 5 and n in compact for n in _site_names()):
        return True
    if len(low) > 1 and (low[0] in HEADING_PREFIX or low[0] in LEAD_PREP):
        return True                                                  # 'Best ...', 'Near ...', 'Plan for ...'
    if STATE_TAIL.search(raw) and not biz:
        return True
    city_tokens = set(normalize(city.split(",")[0]).split()) if city else set()
    if not biz:
        if low[-1] in ROAD_WORDS or any(w in AREA_WORDS for w in low) or (city_tokens and city_tokens & set(low)):
            return True                                              # an area, corridor or road
        if "/" in raw:
            return True
    if low[-1] in ROAD_WORDS and len(low) > 1 and not any(w in BUSINESS_WORDS for w in low):
        return True
    if not biz and any(w in BODY_WORDS for w in low):
        return True                                                  # 'Battle Bridge': a body or structure word, no business word
    if len(low) > 2 and low[-1] in LOCATION_LABEL and any(w in ROAD_WORDS for w in low[:-1]):
        return True                                                  # 'Louisburg Rd Office': a location label inside a practice
    if not biz and not has_proper_name(raw) and not re.match(r"^Drs?\.?\s+[A-Z]", raw):
        return True                                                  # only a trade or service phrase, no business word
    return False


def has_proper_name(c: str) -> bool:
    return any(_is_proper(w, area_ok=True) for w in _split_hyphen_proper(_norm_symbols(c)))


def is_business(c: str, ctx: str = "") -> bool:
    """The positive test for a name the register did not confirm. Any of: it has a business or trade word and a name of its
    own; it is 'Dr./Drs. <Name>' (a practitioner); it is a proper name and the same list item gives an address or phone (or,
    for 2+ capitalised words, a rating or website). Never a sentence (a lowercase content word inside), never made only of
    generic words."""
    raw = _norm_symbols(c).strip()
    if not raw:
        return False
    if "<" in raw or ">" in raw:
        return True                                                  # markup is kept as it came: the renderers escape it
    caps = [w for w in _tokens(raw) if w[:1].isupper() and w.lower() not in CONNECTORS]
    strong = bool(ctx) and bool(PHONE.search(ctx) or STREET.search(ctx))
    weak = bool(ctx) and bool(RATING.search(ctx) or re.search(r"https?://|www\.|\b[\w-]+\.(?:com|org|net)\b", ctx, re.I))
    if has_proper_name(raw) and not _lower_content_word(raw, short_ok=True) and \
            (strong or weak) and len(caps) >= 2:
        return True                                                  # attributed to an address, phone, rating or website
    if _lower_content_word(raw):
        return False
    if re.fullmatch(r"[A-Z]{5,}", raw):
        return True                                                  # a one-word company name written in capitals
    if re.match(r"^Drs?\.?\s+[A-Z]", raw):
        rest = re.sub(r"^Drs?\.?\s+", "", raw)
        return len(re.findall(r"[A-Za-z][A-Za-z.'-]*", rest)) >= 1
    return _has_business_word(raw) and has_proper_name(raw)


_IN_TAIL = re.compile(r"\s+(?:for|in|on|near|along|across|around|from|with|by)\s+.+$", re.I)
_POSSESSIVE = re.compile(r"[’']s?\b.*$")


def expand_candidate(c: str, city: str = "") -> list:
    """The business names inside one candidate: 'A / B' and 'A, B' split when each side is a business, and a tail ('for a
    weekday evening', 'in Chapel Hill', ', 27607', ', Olde Raleigh', a possessive) is cut when what is left is a business.
    Returns [c] when nothing applies."""
    c = _norm_symbols(c).strip()
    out = []
    for part in re.split(r"\s+/\s+", c):
        part = part.strip()
        if part != c and not part:
            continue
        out.extend(_split_commas(part, city))
    return [_cut_tail(p) for p in out if p.strip()] or [c]


def _split_commas(part: str, city: str) -> list:
    if "," not in part:
        return [part]
    left, right = [x.strip() for x in part.split(",", 1)]
    if _has_business_word(left) and not re.match(r"^Drs?\.?\s", left):
        r2 = right
        if re.match(r"^\d{4,5}\b", r2) or STATE_TAIL.search("," + r2) and len(r2) <= 3:
            return [left]                                            # ', 27607' ', NC'
        if not _has_business_word(r2) and (re.match(r"^[A-Z][A-Za-z.' -]{2,30}$", r2)):
            return [left]                                            # ', Olde Raleigh': an area
        if _has_business_word(r2) and has_proper_name(r2) and not re.match(r"^(?:DDS|DMD|MD|PA|PLLC|MS|MPH)\b", r2):
            return [left] + _split_commas(r2, city)
    return [part]


def _cut_tail(p: str) -> str:
    m = _IN_TAIL.search(p)
    if m and _has_business_word(p[:m.start()]):
        p = p[:m.start()]
    m = _POSSESSIVE.search(p)
    if m and _has_business_word(p[:m.start()]) and (_lower_content_word(m.group(0)) or '"' in m.group(0) or "“" in m.group(0)):
        p = p[:m.start()]                                            # "Village Dental's "Smiles ..." ; not "Sagofin's Mechanical"
    m = re.search(r"\s*[*(\[].*$", p)
    if m and _has_business_word(p[:m.start()]):
        p = p[:m.start()]                                            # a stray '*(Best' left by the markdown
    return p.strip().strip(",;:-·").strip()


class Found(list):
    """The mentions of one answer; `dropped` counts the candidates the name filter removed (a number, never a name)."""
    dropped = 0

    def __init__(self, *a):
        super().__init__(*a)
        self.short_forms = []      # bare forms with no business word ('Kedefen'): see score.other_businesses


def question_phrases(questions) -> list:
    """The run's own questions, normalized and padded, for drop_question_phrases."""
    return [f" {normalize(getattr(q, 'text', q))} " for q in questions]


def drop_question_phrases(mentions, phrases):
    """Leave out an unverified "name" that is a whole phrase of one of the run's own questions: an answer heading such as
    "Dental Anxiety:" (asked "Need help with dental anxiety ...") is the question's topic, not a business. A register
    match is always kept. phrases: question_phrases(...). Works in place (a Found keeps its identity); a drop is counted
    in `dropped`, like every other name-filter drop. -> mentions."""
    if not phrases:
        return mentions
    keep = [m for m in mentions if m.verified or not normalize(m.raw)
            or not any(f" {normalize(m.raw)} " in q for q in phrases)]
    if len(keep) != len(mentions):
        if isinstance(mentions, Found):
            mentions.dropped += len(mentions) - len(keep)
        mentions[:] = keep
    return mentions


def find_mentions(text: str, roster_names=(), city: str = "") -> list:
    """Structured candidates first; then roster names that appear in prose.

    roster_names: names (str) or RosterEntry objects. An entry also matches by its other names, and by its
    street address when the same list item gives one. A candidate must pass the deny step (day, area, site, product, body
    part, sentence: see `denied`), is cut to the business part (`expand_candidate`), and, when the register has no match,
    must pass `tidy_candidate` and the positive test `is_business`. A register match overrides the positive test, never
    the deny step."""
    mentions, used = Found(), set()
    roster_names = list(roster_names)
    entries = [r for r in roster_names if not isinstance(r, str)]
    i = 0
    for cand0, ctx in _extract(text):
        for cand in expand_candidate(cand0, city):
            if denied(cand, city):
                mentions.dropped += 1
                continue
            i += 1
            r = match_name(cand, roster_names, city=city) if roster_names else None
            if r is None and entries:
                r = _match_address(ctx, entries)
            if r is None:
                tidy = tidy_candidate(cand)
                if tidy is None or denied(tidy, city):
                    mentions.dropped += 1
                    continue
                if not is_business(tidy, ctx):
                    mentions.dropped += 1
                    if not _has_business_word(tidy) and not _lower_content_word(tidy):
                        mentions.short_forms.append(tidy)
                    continue
                cand = tidy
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
        if len(n) >= 5 and f" {n} " in low and not denied(primary, city):     # a register name that is an area or a day is no business
            pos += 1
            used.add(primary)
            mentions.append(Mention(primary, pos, primary))
    return mentions
