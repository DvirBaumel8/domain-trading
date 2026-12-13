"""Pure helpers: normalisation, candidate generation, DNS/RDAP interpretation."""
from __future__ import annotations
import re
from pathlib import Path

from .rdap import index_bootstrap, normalize_domain, parse_rdap, rdap_base_for  # noqa: F401  (shared/rdap.py)

LABEL_RE = re.compile(r'^(?!-)[a-z0-9-]{1,63}(?<!-)$')


def clean_label(raw: str) -> str | None:
    s = re.sub(r'[\s_]+', '', (raw or '').strip().lower())
    s = s.split('.')[0] if '.' in s else s
    try:
        s = s.encode('idna').decode('ascii')
    except Exception:
        return None
    return s if LABEL_RE.match(s) else None


def generate_candidates(keywords, tlds, prefixes=None, suffixes=None):
    """Yield (domain, keyword) for keyword x (prefix/suffix variants) x tld, de-duplicated, order-preserving."""
    tlds = [t.strip().lower().lstrip('.') for t in (tlds or ['com']) if t and t.strip()]
    pre = [''] + [p for p in (clean_label(x) for x in (prefixes or [])) if p]
    suf = [''] + [p for p in (clean_label(x) for x in (suffixes or [])) if p]
    seen = set()
    for kw in keywords or []:
        base = clean_label(kw)
        if not base:
            continue
        for p in pre:
            for s in suf:
                label = f'{p}{base}{s}'
                if len(label) > 63:
                    continue
                for t in tlds:
                    d = normalize_domain(f'{label}.{t}')
                    if d and d not in seen:
                        seen.add(d)
                        yield d, kw


PARKING_NS = {
    'afternic.com': 'Afternic (listed for sale)', 'sedoparking.com': 'Sedo parking', 'dan.com': 'Dan.com (listed for sale)',
    'parkingcrew.net': 'ParkingCrew', 'bodis.com': 'Bodis parking', 'above.com': 'Above.com parking',
    'parklogic.com': 'ParkLogic', 'uniregistrymarket.link': 'Uniregistry market', 'domaincontrol.com': None,
    'atom.com': 'Atom (listed for sale)', 'squadhelp.com': 'Atom/Squadhelp (listed for sale)', 'hugedomains.com': 'HugeDomains (for sale)',
    'brandbucket.com': 'BrandBucket (for sale)', 'namebright.com': None, 'dynadot.com': None,
}


def parked_hint(nameservers) -> str | None:
    for ns in nameservers or []:
        for key, label in PARKING_NS.items():
            if label and (ns == key or ns.endswith('.' + key)):
                return label
    return None


TLD_LIST_URL = 'https://data.iana.org/TLD/tlds-alpha-by-domain.txt'
BUNDLED_TLDS = Path(__file__).with_name('iana_tlds.txt')


def parse_tld_list(text: str) -> set[str]:
    """Parse the IANA tlds-alpha-by-domain.txt format (comment lines start with #)."""
    return {l.strip().lower() for l in (text or '').splitlines() if l.strip() and not l.startswith('#')}


def bundled_tlds() -> set[str]:
    return parse_tld_list(BUNDLED_TLDS.read_text())


def is_valid_tld_list(tlds: set[str]) -> bool:
    return len(tlds) >= 500 and 'com' in tlds


def should_push(row: dict, only_available: bool, include_likely: bool) -> bool:
    """Which rows reach the dataset. With onlyAvailable, only 'available' (plus 'likely_available' if asked)."""
    if not only_available:
        return True
    return row.get('status') == 'available' or (include_likely and row.get('status') == 'likely_available')


def is_charged(row: dict) -> bool:
    """Invalid-TLD and unknown (inconclusive) rows are returned but never charged."""
    return row.get('status') not in ('invalid_tld', 'unknown')
