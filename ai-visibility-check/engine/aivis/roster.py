"""Known businesses in a niche + city. Used to verify names in AI answers
and later as the prospect list.

Sources:
- NPPES NPI Registry API (CMS, free, no key): health niches (dentists,
  chiropractors, orthodontists). Returns practice name, address, phone.
  No emails. https://npiregistry.cms.hhs.gov/api-page
- CSV file: name,website,phone,email,source (e.g. state license-board
  exports or a paid Maps list, only after Dvir approves the spend).
"""
import csv
import json
import urllib.parse
import urllib.request
from dataclasses import dataclass

from .parse import normalize


@dataclass
class RosterEntry:
    name: str
    city: str = ""
    state: str = ""
    phone: str = ""
    website: str = ""
    email: str = ""
    source: str = ""
    npi: str = ""
    other_names: tuple = ()     # DBA / former names filed with the register
    address: str = ""           # first line of the practice (LOCATION) address
    practitioners: tuple = ()   # individual (NPI-1) clinicians at this practice: "Jane Smith" (no title, no credential)
    credential: str = ""        # only on an individual's own entry (an NPI-1 with no practice entry): "DDS"
    kind: str = "org"           # "org" (NPI-2) or "individual" (NPI-1)


SUFFIX_UPPER = {"pllc", "llc", "pc", "pa", "dds", "dmd", "md", "llp", "lp", "dvm", "inc", "dmd", "do"}
SMALL = {"and", "of", "the", "at", "in"}
FILLER = {"center", "centre", "clinic", "clinics", "group", "practice", "office", "offices", "associates",
          "care", "and", "the", "of"}


def title_case(s: str) -> str:
    out = []
    for i, w in enumerate(s.lower().split()):
        bare = w.strip(".,;")
        if bare.replace(".", "") in SUFFIX_UPPER:
            out.append(w.upper())
        elif w in SMALL and i:
            out.append(w)
        else:
            out.append(w[:1].upper() + w[1:])
    return " ".join(out)


def _dedupe_key(name: str) -> str:
    return " ".join(t for t in normalize(name).split() if t not in FILLER)


def dedupe_names(names) -> list:
    """Drop near-duplicates ('X Dental' vs 'X Dental Center PLLC'); keeps the first seen."""
    seen, out = set(), []
    for n in names:
        k = _dedupe_key(n) or n.lower()
        if k not in seen:
            seen.add(k)
            out.append(n)
    return out


_CITY_FORMS = (("st.", "st", "saint"), ("ft.", "ft", "fort"))


def city_spellings(city: str) -> list:
    """Spellings of a city to ask NPPES for ('St. Louis' -> 'St. Louis', 'St Louis', 'Saint Louis').

    NPPES files addresses under whatever the registrant typed. The typed spelling comes first.
    """
    words = city.split()
    out = [city]
    for forms in _CITY_FORMS:
        for i, w in enumerate(words):
            if w.lower() in forms:
                for f in forms:
                    if f != w.lower():
                        v = " ".join(words[:i] + [f.capitalize()] + words[i + 1:])
                        if v.lower() not in {x.lower() for x in out}:
                            out.append(v)
                break
    return out


def _nppes_page(op, taxonomy, city, state, kind, skip):
    q = urllib.parse.urlencode({"version": "2.1", "taxonomy_description": taxonomy, "city": city,
                                "state": state, "enumeration_type": kind, "limit": 200, "skip": skip})
    with op("https://npiregistry.cms.hhs.gov/api/?" + q, timeout=30) as r:
        return json.loads(r.read().decode()).get("results", [])


def _location(x, city):
    return next((a for a in x.get("addresses", []) if a.get("address_purpose") == "LOCATION"), {})


def person_name(basic) -> str:
    """'Jane Smith' from an NPI-1 basic block (first, middle initial dropped, last); '' if either is missing."""
    first, last = (basic.get("first_name") or "").strip(), (basic.get("last_name") or "").strip()
    return title_case(f"{first} {last}") if first and last else ""


def _from_individuals(op, taxonomy, city, state, limit):
    out, skip = [], 0
    while len(out) < limit:
        res = _nppes_page(op, taxonomy, city, state, "NPI-1", skip)
        for x in res:
            b = x.get("basic", {})
            name = person_name(b)
            loc = _location(x, city)
            if name:
                cred = (b.get("credential") or "").replace(".", "").strip().upper()
                out.append(RosterEntry(name, loc.get("city", city).title(), state, loc.get("telephone_number", ""),
                                       source="NPPES", npi=str(x.get("number", "")), credential=cred,
                                       address=(loc.get("address_1") or "").strip(), kind="individual"))
        if len(res) < 200 or skip >= 1000:
            break
        skip += 200
    return out


def _attach_individuals(orgs, people) -> list:
    """A clinician filed at a practice's address becomes one of that practice's practitioners; the rest
    stay as entries of their own (a solo practitioner is the practice)."""
    from .parse import _addr_key
    by_addr = {}
    for o in orgs:
        for k in _addr_key(o.address):
            by_addr.setdefault(k, o)
    extra = {}
    loose = []
    for p in people:
        host = next((by_addr[k] for k in _addr_key(p.address) if k in by_addr), None)
        if host is None:
            loose.append(p)
        else:
            extra.setdefault(id(host), []).append(p.name)
    for o in orgs:
        if id(o) in extra:
            o.practitioners = tuple(dict.fromkeys(o.practitioners + tuple(extra[id(o)])))
    return orgs + loose


def from_nppes(taxonomy: str, city: str, state: str, limit: int = 200, opener=None, individuals: bool = False) -> list:
    """Organizations (NPI-2): practices. With individuals=True also the clinicians (NPI-1), attached to the
    practice at the same address as a practitioner name, or kept as their own entry."""
    op = opener or urllib.request.urlopen
    out, skip = [], 0
    while len(out) < limit:
        res = _nppes_page(op, taxonomy, city, state, "NPI-2", skip)
        for x in res:
            b = x.get("basic", {})
            name = b.get("organization_name") or ""
            loc = _location(x, city)
            others = tuple(title_case(o["organization_name"]) for o in x.get("other_names", [])
                           if isinstance(o, dict) and o.get("organization_name"))
            if name:
                out.append(RosterEntry(title_case(name), loc.get("city", city).title(), state,
                                       loc.get("telephone_number", ""), source="NPPES", npi=str(x.get("number", "")),
                                       other_names=others, address=(loc.get("address_1") or "").strip()))
        if len(res) < 200 or skip >= 1000:
            break
        skip += 200
    # de-duplicate by name (chains file one NPI per location)
    out = _dedupe_entries(out)
    if individuals:
        out = _attach_individuals(out, _from_individuals(op, taxonomy, city, state, limit))
    return out[:limit]


def _dedupe_entries(entries) -> list:
    keep = set(dedupe_names([e.name for e in entries]))
    seen, out = set(), []
    for e in entries:
        if e.name in keep and e.name not in seen:
            seen.add(e.name)
            out.append(e)
    return out


def from_csv(path: str) -> list:
    with open(path, newline="", encoding="utf-8") as f:
        return _dedupe_entries([RosterEntry(**{k: (row.get(k) or "").strip() for k in
                               ("name", "city", "state", "phone", "website", "email", "source", "address")},
                                            other_names=tuple(o.strip() for o in (row.get("other_names") or "").split(";")
                                                              if o.strip()),
                                            practitioners=tuple(o.strip() for o in
                                                                (row.get("practitioners") or row.get("practitioner") or "").split(";")
                                                                if o.strip()))
                for row in csv.DictReader(f) if (row.get("name") or "").strip()])
