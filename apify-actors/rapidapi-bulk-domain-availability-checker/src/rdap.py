"""RDAP stack shared by the availability checker and the checkup report: input normalising, IANA bootstrap,
per-host throttle, one lookup with one retry policy (4 tries; network error waits 1+n s, 429/5xx waits 3*(n+1) s)."""
from __future__ import annotations
import asyncio
import re
import time
from datetime import datetime, timezone
from urllib.parse import urlparse

import httpx

LABEL_RE = re.compile(r'^(?!-)[a-z0-9-]{1,63}(?<!-)$')
EXTRA_RDAP = {  # ccTLDs with public RDAP that are missing from the IANA bootstrap file
    'io': 'https://rdap.identitydigital.services/rdap/',
    'me': 'https://rdap.identitydigital.services/rdap/',
    'co': 'https://rdap.registry.co/co/',
    'de': 'https://rdap.denic.de/',
}


def normalize_domain(raw: str) -> str | None:
    """Turn user input (URL, email, mixed case, IDN) into an ASCII domain, or None if invalid."""
    if not raw or not isinstance(raw, str):
        return None
    s = raw.strip().lower()
    s = re.sub(r'^[a-z][a-z0-9+.-]*://', '', s)  # scheme
    s = s.split('@')[-1]                            # email -> domain
    s = re.split(r'[/?#:\s]', s)[0]                 # path/port
    s = s.strip('.')
    if s.startswith('www.'):
        s = s[4:]
    if not s or '.' not in s:
        return None
    try:
        s = s.encode('idna').decode('ascii')
    except Exception:
        return None
    labels = s.split('.')
    if len(s) > 253 or not all(LABEL_RE.match(l) for l in labels):
        return None
    if not re.match(r'^(xn--[a-z0-9-]+|[a-z]{2,63})$', labels[-1]):
        return None
    return s


def parse_rdap(j: dict) -> dict:
    """Basic RDAP reading (availability checker). The checkup report passes its own richer parser to rdap_lookup."""
    ev = {e.get('eventAction'): e.get('eventDate') for e in j.get('events', []) if isinstance(e, dict)}
    registrar = None
    for ent in j.get('entities', []) or []:
        if 'registrar' in (ent.get('roles') or []):
            vc = ent.get('vcardArray')
            if isinstance(vc, list) and len(vc) > 1:
                for f in vc[1]:
                    if isinstance(f, list) and f and f[0] == 'fn':
                        registrar = f[3]
            registrar = registrar or ent.get('handle')
    created = (ev.get('registration') or '')[:10] or None
    expiry = (ev.get('expiration') or '')[:10] or None
    age = None
    if created:
        try:
            dt = datetime.strptime(created, '%Y-%m-%d').replace(tzinfo=timezone.utc)
            age = round((datetime.now(timezone.utc) - dt).days / 365.25, 2)
        except ValueError:
            pass
    ns = [n.get('ldhName', '').lower().rstrip('.') for n in j.get('nameservers', []) or [] if n.get('ldhName')]
    return dict(registrar=registrar, createdDate=created, expiryDate=expiry, domainAgeYears=age,
                rdapStatus=j.get('status') or [], rdapNameservers=ns)


def rdap_base_for(domain: str, bootstrap: dict) -> str | None:
    """Find the RDAP base URL for a domain's TLD from the IANA bootstrap file (longest suffix match)."""
    labels = domain.split('.')
    for i in range(1, len(labels)):
        suffix = '.'.join(labels[i:])
        if suffix in bootstrap:
            return bootstrap[suffix]
    return None


def index_bootstrap(raw: dict) -> dict:
    out = {}
    for entry in raw.get('services', []):
        tlds, urls = entry[0], entry[1]
        url = next((u for u in urls if u.startswith('https://')), urls[0] if urls else None)
        if not url:
            continue
        if not url.endswith('/'):
            url += '/'
        for t in tlds:
            out[t.lower()] = url
    return out


class HostThrottle:
    def __init__(self, interval: float):
        self.interval = interval
        self.locks: dict[str, asyncio.Lock] = {}
        self.last: dict[str, float] = {}

    async def wait(self, host: str):
        lock = self.locks.setdefault(host, asyncio.Lock())
        async with lock:
            delta = time.monotonic() - self.last.get(host, 0)
            if delta < self.interval:
                await asyncio.sleep(self.interval - delta)
            self.last[host] = time.monotonic()


async def rdap_lookup(client: httpx.AsyncClient, throttle: HostThrottle, base: str, domain: str,
                      parse=parse_rdap, headers: dict | None = None):
    """Return (http_status_or_None, parsed_dict_or_None, error)."""
    url = f'{base}domain/{domain}'
    host = urlparse(base).netloc
    err = None
    for attempt in range(4):
        await throttle.wait(host)
        try:
            r = await (client.get(url, headers=headers) if headers else client.get(url))
        except httpx.HTTPError as e:
            err = type(e).__name__
            await asyncio.sleep(1 + attempt)
            continue
        if r.status_code == 404:
            return 404, None, None
        if r.status_code == 200:
            try:
                return 200, parse(r.json()), None
            except ValueError:
                return None, None, 'bad RDAP JSON'
        if r.status_code in (429, 500, 502, 503, 504):
            await asyncio.sleep(3 * (attempt + 1))
            err = f'HTTP {r.status_code}'
            continue
        return None, None, f'HTTP {r.status_code}'
    return None, None, err or 'RDAP retries exhausted'
