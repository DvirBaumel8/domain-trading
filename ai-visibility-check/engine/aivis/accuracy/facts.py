"""D1: the intake facts of one R1 order and their validation (before payment). Pure; raises OrderError(US_ONLY_MSG) for
anything outside the US. Controls and HTML are stripped; nothing typed is echoed unescaped."""
import re
from dataclasses import dataclass, field

from ..niches import NICHES
from ..order import (NAME_LENGTH_MSG, NAME_MAX, NAME_MIN, US_ONLY_MSG, US_STATES, OrderError, city_is_us,
                     intake_website)
from . import texts

DAYS = ("mon", "tue", "wed", "thu", "fri", "sat", "sun")
DAY_NAMES = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")
STREET_MAX, SERVICE_MIN, SERVICE_MAX, SERVICES_MAX, EMAIL_MAX = 100, 2, 60, 3, 120
_EMAIL = re.compile(r"[^@\s]+@[^@\s]+\.[^@\s]+")
_ZIP = re.compile(r"\d{5}(-\d{4})?")
_HHMM = re.compile(r"([01]?\d|2[0-3]):([0-5]\d)")
_TAGS = re.compile(r"<[^>]*>")
_CONTROLS = re.compile(r"[\x00-\x1f\x7f-\x9f  ]")


def clean(v, limit=None) -> str:
    """Typed text: HTML tags and angle brackets removed, controls turned into spaces, whitespace collapsed."""
    s = _CONTROLS.sub(" ", str(v if v is not None else ""))
    s = _TAGS.sub("", s).replace("<", "").replace(">", "")
    s = re.sub(r"\s+", " ", s).strip()
    return s[:limit] if limit else s


def _minutes(hhmm: str) -> int:
    m = _HHMM.fullmatch(hhmm.strip())
    if not m:
        raise OrderError("Opening hours must be 'closed' or an opening and a closing time like 09:00 and 17:30.")
    return int(m.group(1)) * 60 + int(m.group(2))


def parse_hours(raw) -> list:
    """Seven entries Monday to Sunday: 'closed' or one open and one close time (24-hour HH:MM). Accepts 'closed', a pair,
    a {'open','close'} dict or 'HH:MM-HH:MM'. Returns [None | (open_min, close_min)] x 7; a close time before the open
    time means after midnight."""
    if not isinstance(raw, (list, tuple)) or len(raw) != 7:
        raise OrderError("Enter the opening hours for all seven days, Monday to Sunday (or 'closed').")
    out = []
    for item in raw:
        if isinstance(item, dict):
            item = ("closed",) if str(item.get("closed", "")).lower() in ("1", "true", "yes") else (item.get("open"), item.get("close"))
        if isinstance(item, str):
            item = ("closed",) if item.strip().lower() == "closed" else tuple(re.split(r"\s*[-–—]\s*", item.strip()))
        item = tuple(item or ())
        if len(item) == 1 and str(item[0]).strip().lower() == "closed":
            out.append(None)
        elif len(item) == 2:
            out.append((_minutes(str(item[0])), _minutes(str(item[1]))))
        else:
            raise OrderError("Opening hours must be 'closed' or an opening and a closing time like 09:00 and 17:30.")
    return out


def hhmm(m: int) -> str:
    return f"{m // 60:02d}:{m % 60:02d}"


def phone_digits(raw):
    """The 10 digits of a US/Canada-plan number (leading 1 and an extension dropped), or None."""
    s = re.sub(r"(?i)\b(?:ext|extension|x)\.?\s*\d+\s*$", "", str(raw or "").strip())
    if re.search(r"[^\d\s().+\-]", s):
        return None
    d = re.sub(r"\D", "", s)
    if len(d) == 11 and d[0] == "1":
        d = d[1:]
    elif s.strip().startswith("+") and not s.strip().startswith("+1"):
        return None
    return d if len(d) == 10 and d[0] in "23456789" and d[3] in "23456789" else None


@dataclass
class Facts:
    business_name: str
    city: str                 # "City, ST"
    niche: str
    street: str
    phone: str
    hours: list               # 7 x (None | (open_min, close_min))
    email: str
    zip: str = ""
    website: str = ""
    services: list = field(default_factory=list)
    consent: bool = True
    consent_version: str = texts.CONSENT_VERSION

    @property
    def state(self) -> str:
        return self.city.rsplit(",", 1)[1].strip()

    @property
    def city_name(self) -> str:
        return self.city.rsplit(",", 1)[0].strip()

    def hours_text(self, i) -> str:
        h = self.hours[i]
        return "closed" if h is None else f"{hhmm(h[0])}-{hhmm(h[1])}"

    def to_record(self) -> dict:
        d = {k: getattr(self, k) for k in ("business_name", "city", "niche", "street", "zip", "phone", "website",
                                           "services", "email", "consent", "consent_version")}
        d["hours"] = [self.hours_text(i) for i in range(7)]
        return d


def validate_facts(d: dict) -> Facts:
    """Validate one intake body. OrderError(US_ONLY_MSG) for a non-US place, state or phone; OrderError(message) otherwise."""
    d = d or {}
    name = clean(d.get("business_name"))
    if not NAME_MIN <= len(name) <= NAME_MAX:
        raise OrderError(NAME_LENGTH_MSG)
    city = clean(d.get("city"), 80)
    if not city_is_us(city):
        raise OrderError(US_ONLY_MSG)
    st = city.rsplit(",", 1)[1].strip()
    niche = clean(d.get("niche"))
    if niche not in NICHES:
        raise OrderError("Choose your type of business from the list.")
    street = clean(d.get("street"))
    if not street or len(street) > STREET_MAX or not re.match(r"\d", street):
        raise OrderError(f"Enter the street address, starting with the street number (at most {STREET_MAX} characters).")
    m = re.search(r",\s*([A-Za-z]{2})\.?\s*(?:\d{5}(?:-\d{4})?)?\s*$", street) or re.search(r"\b([A-Z]{2})\s+\d{5}(?:-\d{4})?\s*$", street)
    if m:
        code = m.group(1).upper()
        has_zip = bool(re.search(r"\d{5}(-\d{4})?\s*$", street))
        if code in US_STATES and code != st and (has_zip or code not in ("NE", "NW", "SE", "SW")):
            raise OrderError(US_ONLY_MSG)       # a direction ("Main St, NE") is not a state unless a ZIP follows
    zip_ = clean(d.get("zip"))
    if zip_ and not _ZIP.fullmatch(zip_):
        raise OrderError("A ZIP code is 5 digits (or 5+4, like 78701-1234).")
    phone_raw = clean(d.get("phone"), 40)
    digits = phone_digits(phone_raw)
    if not digits:
        raise OrderError(US_ONLY_MSG)
    email = clean(d.get("email"))
    if not email or len(email) > EMAIL_MAX or not _EMAIL.fullmatch(email):
        raise OrderError("Enter a valid email address.")
    try:
        website = intake_website(clean(d.get("website"), 200))
    except ValueError as e:
        raise OrderError(str(e)) from None
    services = d.get("services") or []
    if isinstance(services, str):
        services = [services]
    if not isinstance(services, (list, tuple)):
        raise OrderError("Services must be a list of up to 3.")
    services = [clean(s) for s in services if clean(s)]
    if len(services) > SERVICES_MAX or any(not SERVICE_MIN <= len(s) <= SERVICE_MAX for s in services):
        raise OrderError(f"Up to {SERVICES_MAX} services, each {SERVICE_MIN} to {SERVICE_MAX} characters.")
    if d.get("consent") is not True and str(d.get("consent")).lower() not in ("true", "1", "on", "yes"):
        raise OrderError("Tick the box to confirm you own this business or are authorised to ask for this check.")
    return Facts(business_name=name, city=city, niche=niche, street=street, phone=phone_raw, hours=parse_hours(d.get("hours")),
                 email=email, zip=zip_, website=website, services=services, consent=True)
