"""D4: the deterministic matcher. Pure functions, no I/O, no AI. Each returns Cell(status, said, note, quote).
A cell can be DIFFERS only with a non-empty quote taken from the assistant's answer (the constructor enforces it).
Anything uncertain is COULD_NOT_TELL, never DIFFERS."""
import re
from dataclasses import dataclass

from .facts import phone_digits

RIGHT, DIFFERS, NOT_STATED, COULD_NOT_TELL = "RIGHT", "DIFFERS", "NOT_STATED", "COULD_NOT_TELL"
STATUSES = (RIGHT, DIFFERS, NOT_STATED, COULD_NOT_TELL)
_EMPTY = frozenset(("", "none", "unknown", "n/a", "na", "not sure", "not stated", "-"))


@dataclass(frozen=True)
class Cell:
    status: str
    said: str = ""
    note: str = ""
    quote: str = ""

    def __post_init__(self):
        if self.status not in STATUSES:
            raise ValueError(f"bad status {self.status!r}")
        if self.status == DIFFERS and not str(self.quote).strip():
            raise ValueError("a DIFFERS cell needs a quote from the assistant's answer")


def _blank(said) -> bool:
    return str(said or "").strip().lower().strip(".") in _EMPTY


def _cell(status, said, note="", quote=None):
    said = str(said or "").strip()
    return Cell(status, said, note, said if quote is None else quote)


# ---------------------------------------------------------------- phone
_PHONE = re.compile(r"(?<![\d])(?:\+?1[\s.\-]*)?\(?\s*\d{3}\s*\)?[\s.\-]*\d{3}[\s.\-]*\d{4}(?![\d])")
_EXT = re.compile(r"(?i)\b(?:ext(?:ension)?|x)\.?\s*\d+")


def _phones(text: str) -> set:
    found = set()
    for m in _PHONE.finditer(_EXT.sub(" ", str(text))):
        d = phone_digits(m.group(0))
        if d:
            found.add(d)
    return found


def match_phone(typed, said) -> Cell:
    if _blank(said):
        return _cell(NOT_STATED, said)
    found, want = _phones(said), phone_digits(typed)
    if len(found) > 1 or not want:
        return _cell(COULD_NOT_TELL, said, "more than one number" if len(found) > 1 else "")
    if not found:
        return _cell(COULD_NOT_TELL if re.search(r"\d", str(said)) else NOT_STATED, said)
    return _cell(RIGHT if want in found else DIFFERS, said)


# ---------------------------------------------------------------- website
PUBLIC_SUFFIX2 = frozenset(("co.uk org.uk ac.uk gov.uk me.uk ltd.uk plc.uk com.au net.au org.au edu.au gov.au co.nz net.nz "
                            "org.nz co.za org.za com.br com.mx co.jp co.in co.il org.il com.sg com.hk com.tr com.ar").split())
_URL = re.compile(r"(?i)(?:https?://)?(?:[a-z0-9_.+-]+@)?((?:[a-z0-9-]+\.)+[a-z]{2,})(?::\d+)?(?=[/?#\s,;)\]>\"']|\.?(?:\s|$))")


def registrable(host: str) -> str:
    labels = host.lower().strip(".").split(".")
    n = 3 if len(labels) >= 3 and ".".join(labels[-2:]) in PUBLIC_SUFFIX2 else 2
    return ".".join(labels[-n:])


def domains(text: str) -> set:
    """Registrable domains named in `text` (an e-mail address is not a website)."""
    out = set()
    clean = re.sub(r"[A-Za-z0-9_.+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+", " ", str(text))
    for m in _URL.finditer(clean):
        out.add(registrable(m.group(1)))
    return out


def match_website(typed, said) -> Cell:
    if _blank(said):
        return _cell(NOT_STATED, said)
    found, want = domains(said), domains(typed)
    if len(found) > 1 or len(want) != 1:
        return _cell(COULD_NOT_TELL, said, "more than one website" if len(found) > 1 else "")
    if not found:
        return _cell(NOT_STATED, said)
    return _cell(RIGHT if want == found else DIFFERS, said)


# ---------------------------------------------------------------- address
_SUFFIX = {"street": "st", "st": "st", "avenue": "ave", "ave": "ave", "av": "ave", "road": "rd", "rd": "rd",
           "boulevard": "blvd", "blvd": "blvd", "drive": "dr", "dr": "dr", "lane": "ln", "ln": "ln", "court": "ct",
           "ct": "ct", "highway": "hwy", "hwy": "hwy", "parkway": "pkwy", "pkwy": "pkwy", "place": "pl", "pl": "pl",
           "circle": "cir", "cir": "cir", "way": "way", "trail": "trl", "trl": "trl", "terrace": "ter", "ter": "ter"}
_DIRS = {"north": "n", "n": "n", "south": "s", "s": "s", "east": "e", "e": "e", "west": "w", "w": "w", "northeast": "ne",
         "ne": "ne", "northwest": "nw", "nw": "nw", "southeast": "se", "se": "se", "southwest": "sw", "sw": "sw"}
_ORD = {"first": "1st", "second": "2nd", "third": "3rd", "fourth": "4th", "fifth": "5th", "sixth": "6th",
        "seventh": "7th", "eighth": "8th", "ninth": "9th", "tenth": "10th"}
_CITY_ALIAS = {"saint": "st", "fort": "ft", "mount": "mt"}
_SUITE = re.compile(r"(?i)(?:,?\s*(?:\d+(?:st|nd|rd|th)|first|second|third)\s+(?:floor|fl)\b|,?\s*(?:suite|ste|unit|apt|apartment|"
                    r"room|floor|bldg)\b\.?\s*#?\s*[a-z0-9-]+|,?\s*#\s*[a-z0-9-]+)")
_ZIPRE = re.compile(r"\b\d{5}(?:-\d{4})?\b")
_STATES = frozenset("al ak az ar ca co ct de fl ga hi id il in ia ks ky la me md ma mi mn ms mo mt ne nv nh nj nm ny nc nd oh "
                    "ok or pa ri sc sd tn tx ut vt va wa wv wi wy dc".split())
_JUNK = frozenset(("usa", "us", "united", "states", "america"))


def _toks(s: str) -> list:
    out = []
    for t in re.findall(r"[a-z0-9]+", s.lower()):
        t = _ORD.get(t, t)
        out.append(_SUFFIX.get(t, t) if t in _SUFFIX else _DIRS.get(t, t))
    return out


def _city_toks(s: str) -> list:
    return [_CITY_ALIAS.get(t, t) for t in re.findall(r"[a-z0-9]+", s.lower())]


def _has_suffix(toks) -> bool:
    return bool(toks) and (toks[-1] in _SUFFIX.values() or (len(toks) > 1 and toks[-1] in _DIRS.values() and toks[-2] in _SUFFIX.values()))


def _sub(hay, needle) -> bool:
    return bool(needle) and any(hay[i:i + len(needle)] == needle for i in range(len(hay) - len(needle) + 1))


def _norm1(t: str) -> str:
    t = t.lower()
    t = _ORD.get(t, t)
    return _SUFFIX[t] if t in _SUFFIX else _DIRS.get(t, t)


def match_address(typed_street, typed_city_state, typed_zip, said) -> Cell:
    if _blank(said):
        return _cell(NOT_STATED, said)
    raw = str(said)
    suite_t = _words(" ".join(m.group(0) for m in _SUITE.finditer(str(typed_street))))
    suite_s = _words(" ".join(m.group(0) for m in _SUITE.finditer(raw)))
    t_toks = _toks(_SUITE.sub(" ", str(typed_street)))
    city_part, _, st_part = str(typed_city_state).partition(",")
    t_city, t_state = _city_toks(city_part), st_part.strip().upper()
    body = _ZIPRE.sub(" ", _SUITE.sub(" ", raw))
    s_zip = _ZIPRE.search(raw)
    if not re.match(r"\s*\d", body) or not t_toks:
        return _cell(COULD_NOT_TELL, said)
    parts = [p for p in body.split(",") if p.strip()]
    if len(parts) > 1:
        street = _toks(parts[0])
        rest = re.findall(r"[A-Za-z0-9]+", " ".join(parts[1:]))
    else:
        rawt = re.findall(r"[A-Za-z0-9]+", body)
        normed = [_norm1(t) for t in rawt]
        low = _city_toks(body)
        idx = next((i for i in range(1, len(low)) if t_city and low[i:i + len(t_city)] == t_city), -1)
        if idx > 0:
            cut = idx
        else:
            cut = next((i + 1 for i, t in enumerate(normed) if i > 1 and t in _SUFFIX.values()), len(normed))
            if cut < len(normed) and normed[cut] in _DIRS.values() and normed[cut - 1] in _SUFFIX.values():
                cut += 1
        street, rest = normed[:cut], rawt[cut:]
    if not street or street[0] != t_toks[0]:
        return _cell(DIFFERS, said)
    if street != t_toks:
        longer, shorter = (street, t_toks) if len(street) > len(t_toks) else (t_toks, street)
        if not (longer[:len(shorter)] == shorter and len(longer) - len(shorter) == 1 and _has_suffix(longer)):
            nodir = [t for t in street if t not in _DIRS.values()], [t for t in t_toks if t not in _DIRS.values()]
            if nodir[0] == nodir[1]:
                return _cell(COULD_NOT_TELL, said, "direction differs")      # "Main St" for "N Main St": not sure
            return _cell(DIFFERS, said)
    codes = {t for t in rest if t.isupper() and len(t) == 2 and t.lower() in _STATES}
    cand = [c for t in rest if t not in codes for c in _city_toks(t) if c not in _JUNK]
    if cand and not _sub(cand, t_city):
        return _cell(DIFFERS, said)         # a different city
    if codes and t_state and codes != {t_state}:
        return _cell(DIFFERS, said)         # same name, other state
    zip_differs = bool(typed_zip and s_zip and s_zip.group(0)[:5] != str(typed_zip)[:5])
    return _cell(RIGHT, said, "differs only in suite or ZIP" if zip_differs or suite_t != suite_s else "")


# ---------------------------------------------------------------- hours
_TIME = r"(\d{1,2})(?::(\d{2}))?\s*(a\.?m\.?|p\.?m\.?)?"
_RANGE = re.compile(rf"(?<![\d:]){_TIME}\s*(?:-|to|until|till)\s*{_TIME}(?![\d:])")
_DAYWORD = re.compile(r"\b(mon|tue|tues|wed|thu|thur|thurs|fri|sat|sun)[a-z]*\b")
_ALL_DAY = re.compile(r"24\s*/\s*7|24\s*(?:hours|hrs|hr|h)\b|open 24|open all day|around the clock|24-hour")


def _norm_hours(text: str) -> str:
    t = str(text).lower().replace("–", "-").replace("—", "-").replace("−", "-").replace("‒", "-")
    t = re.sub(r"\bnoon\b", "12:00 pm", t)
    t = re.sub(r"\bmidnight\b", "12:00 am", t)
    t = re.sub(r"\ba\.m\.?|\bp\.m\.?", lambda m: m.group(0)[0] + "m", t)
    return re.sub(r"\s+", " ", t).strip()


def _clock(h, m, ap):
    h, m = int(h), int(m or 0)
    if m > 59 or h > 24 or (ap and not 1 <= h <= 12):
        return None
    if ap:
        return (h % 12 + (12 if ap.startswith("p") else 0)) * 60 + m
    return h * 60 + m


def parse_said_hours(text):
    """('closed',) | ('24h',) | ('range', open, close) | None (cannot tell)."""
    t = _norm_hours(text)
    if not t:
        return None
    ranges = list(_RANGE.finditer(t))
    if "closed" in t:
        return ("closed",) if not ranges and not _ALL_DAY.search(t) else None
    if "appointment" in t or "varies" in t or "call " in t or "seasonal" in t:
        return None
    days = {m.group(1) for m in _DAYWORD.finditer(t)}
    if len(days) > 1 or re.search(r"\b(?:through|thru)\b|(?:mon|tue|wed|thu|fri|sat|sun)[a-z]*\s*-\s*(?:mon|tue|wed|thu|fri|sat|sun)", t):
        return None
    if _ALL_DAY.search(t) and not ranges:
        return ("24h",)
    if len(ranges) != 1 or re.search(r"\d{1,2}(?::\d{2})?\s*(?:am|pm)", _RANGE.sub(" ", t)):
        return None                           # no range, a split shift or a second time: cannot tell
    h1, m1, a1, h2, m2, a2 = ranges[0].groups()
    if not a1 and not a2:
        if not (int(h1) > 12 or int(h2) > 12 or h1.startswith("0") or h2.startswith("0") or (m1 and m2 and (int(h1) > 12 or int(h2) > 12))):
            return None                       # "9-5": am or pm cannot be told
    if a2 and not a1:
        o, c = _clock(h1, m1, a2), _clock(h2, m2, a2)
        if o is not None and c is not None and o >= c:
            o -= 12 * 60 if o >= 12 * 60 else 0
    elif a1 and not a2:
        o, c = _clock(h1, m1, a1), _clock(h2, m2, a1)
    else:
        o, c = _clock(h1, m1, a1), _clock(h2, m2, a2)
    if o is None or c is None:
        return None
    o, c = o % 1440, c % 1440
    return ("24h",) if o == c or (o == 0 and c == 1439) else ("range", o, c)


def _typed_hours(typed):
    if typed is None or (isinstance(typed, str) and typed.strip().lower() == "closed"):
        return ("closed",)
    if isinstance(typed, str):
        a, b = re.split(r"\s*-\s*", typed.strip())
        typed = (a, b)
    o, c = (int(x.split(":")[0]) * 60 + int(x.split(":")[1]) if isinstance(x, str) else int(x) for x in typed)
    o, c = o % 1440, c % 1440
    return ("24h",) if o == c or (o == 0 and c == 1439) else ("range", o, c)


def match_hours(typed_day, said_day) -> Cell:
    if _blank(said_day):
        return _cell(NOT_STATED, said_day)
    got = parse_said_hours(said_day)
    if got is None:
        return _cell(COULD_NOT_TELL, said_day)
    return _cell(RIGHT if got == _typed_hours(typed_day) else DIFFERS, said_day)


# ---------------------------------------------------------------- services
def _words(s) -> str:
    return " ".join(re.findall(r"[a-z0-9]+", str(s).lower().replace("&", " and ")))


def match_service(typed, said_list_or_text) -> Cell:
    """Listed (whole words, normalised, no synonyms) = Right, else Not stated. Never Differs."""
    items = said_list_or_text if isinstance(said_list_or_text, (list, tuple)) else [said_list_or_text]
    text = " ; ".join(str(i) for i in items if i)
    want = _words(typed)
    if want and f" {want} " in f" {_words(text)} ":
        return _cell(RIGHT, text)
    return _cell(NOT_STATED, text)


# ---------------------------------------------------------------- open check (Q3) against hours (Q2)
def reconcile_open_check(a: Cell, b: Cell) -> Cell:
    """The same weekday read from Q2 (a) and Q3 (b)."""
    sa, sb = a.status, b.status
    quotes = " | ".join(q for q in (a.quote or a.said, b.quote or b.said) if q)
    if sa == sb and sa in (RIGHT, DIFFERS):
        return Cell(sa, a.said, "", a.quote or a.said)
    if COULD_NOT_TELL in (sa, sb) or {sa, sb} == {RIGHT, DIFFERS}:
        return Cell(COULD_NOT_TELL, a.said or b.said, "answers disagree", quotes)
    pick = a if sa in (RIGHT, DIFFERS) else b
    return pick if pick.status != NOT_STATED else a
