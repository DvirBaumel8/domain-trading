"""Sitemap parsing helpers (pure, testable)."""
from __future__ import annotations
import re
import zlib
from collections.abc import Mapping
from datetime import datetime, timezone
from urllib.parse import urlparse, urljoin

from defusedxml import ElementTree as ET

COMMON_PATHS = ['/sitemap.xml', '/sitemap_index.xml', '/sitemap-index.xml', '/wp-sitemap.xml', '/sitemap/sitemap.xml']


def site_root(url: str) -> str:
    if not re.match(r'^https?://', url, re.I):
        url = 'https://' + url.strip()
    p = urlparse(url)
    return f'{p.scheme}://{p.netloc}'


def looks_like_sitemap(url: str) -> bool:
    path = urlparse(url if '://' in url else 'https://' + url).path.lower()
    return path.endswith(('.xml', '.xml.gz', '.gz')) or 'sitemap' in path


def sitemaps_from_robots(text: str, base: str) -> list[str]:
    out = []
    for line in (text or '').splitlines():
        m = re.match(r'^\s*sitemap\s*:\s*(\S+)', line, re.I)
        if m:
            out.append(urljoin(base + '/', m.group(1).strip()))
    return list(dict.fromkeys(out))


MAX_BYTES = 60 * 1024 * 1024


def maybe_gunzip(content: bytes, limit: int = MAX_BYTES) -> bytes:
    """Gunzip with the output cut at `limit` bytes (a gzip bomb never expands); corrupt data gives b''."""
    if content[:2] == b'\x1f\x8b':
        try:
            return zlib.decompressobj(16 + zlib.MAX_WBITS).decompress(content, limit)
        except zlib.error:
            return b''
    return content


def time_budget(environ: Mapping, now: datetime, margin: float = 30.0) -> float | None:
    """Seconds from `now` until ACTOR_TIMEOUT_AT minus `margin`, never below 0; None when it is missing or not a date."""
    raw = environ.get('ACTOR_TIMEOUT_AT')
    if not raw:
        return None
    try:
        end = datetime.fromisoformat(str(raw).replace('Z', '+00:00'))
    except ValueError:
        return None
    if end.tzinfo is None:
        end = end.replace(tzinfo=timezone.utc)
    return max(0.0, (end - now).total_seconds() - margin)


def _local(tag: str) -> str:
    return tag.rsplit('}', 1)[-1].lower() if isinstance(tag, str) else ''


class _Reader:
    """A file-like view over bytes for iterparse: reads slices, never copies the whole body."""

    def __init__(self, data):
        self.mv, self.pos = memoryview(data), 0

    def read(self, n: int = -1) -> bytes:
        end = len(self.mv) if n is None or n < 0 else min(len(self.mv), self.pos + n)
        out = bytes(self.mv[self.pos:end])
        self.pos = end
        return out


def _lines(data):
    start, n = 0, len(data)
    while start < n:
        end = data.find(b'\n', start)
        end = n if end < 0 else end
        yield bytes(data[start:end])
        start = end + 1


def _entry(u) -> dict:
    e = {'url': None, 'lastmod': None, 'changefreq': None, 'priority': None, 'imageCount': 0, 'hreflang': []}
    for c in u:
        t = _local(c.tag)
        if t == 'loc' and c.text:
            e['url'] = c.text.strip()
        elif t == 'lastmod' and c.text:
            e['lastmod'] = c.text.strip()
        elif t == 'changefreq' and c.text:
            e['changefreq'] = c.text.strip()
        elif t == 'priority' and c.text:
            try:
                e['priority'] = float(c.text.strip())
            except ValueError:
                pass
        elif t == 'image':
            e['imageCount'] += 1
        elif t == 'link' and c.get('rel') == 'alternate' and c.get('href'):
            e['hreflang'].append({'lang': c.get('hreflang'), 'url': c.get('href')})
    return e


def parse_sitemap(content: bytes, accept=None, limit: int | None = None):
    """Return ('index', [sitemap urls]) or ('urlset', [entries]) or ('text', [urls]) or ('invalid', []).

    Streamed: each <url> is dropped from the tree once read, so memory stays near the body size however many
    entries a file has. Page entries that `accept` turns down are not kept; parsing stops once `limit` are kept.
    """
    content = maybe_gunzip(content)

    def keep(e, out) -> bool:
        if accept is None or accept(e):
            out.append(e)
        return limit is not None and len(out) >= limit

    head = bytes(content[:1000]).lstrip()
    if not head.startswith(b'<'):
        # plain-text sitemap: one URL per line
        urls = []
        for raw in _lines(content):
            line = raw.decode('utf-8', 'ignore').strip()
            if re.match(r'^https?://', line) and keep({'url': line}, urls):
                break
        return ('text', urls) if urls else ('invalid', [])
    kind, out, stack = None, [], []
    try:
        for ev, el in ET.iterparse(_Reader(content), events=('start', 'end')):
            if ev == 'start':
                if kind is None:
                    kind = _local(el.tag)
                    if kind not in ('sitemapindex', 'urlset', 'rss', 'feed'):
                        return 'invalid', []
                stack.append(el)
                continue
            stack.pop()
            parent = stack[-1] if stack else None
            if kind in ('rss', 'feed'):
                if _local(el.tag) == 'link':
                    href = el.get('href') or (el.text or '').strip()
                    if href.startswith('http') and keep({'url': href}, out):
                        break
                if parent is not None:
                    parent.remove(el)
            elif len(stack) == 1:  # a child of <urlset> or <sitemapindex>
                if kind == 'sitemapindex':
                    out += [c.text.strip() for c in el if _local(c.tag) == 'loc' and c.text]
                elif _local(el.tag) == 'url':
                    e = _entry(el)
                    if e['url'] and keep(e, out):
                        break
                parent.remove(el)
    except Exception:
        return 'invalid', []
    if kind is None:
        return 'invalid', []
    return {'sitemapindex': 'index', 'urlset': 'urlset'}.get(kind, 'text'), out


def passes_filters(entry: dict, include: re.Pattern | None, exclude: re.Pattern | None, since: str | None) -> bool:
    u = entry['url']
    if include and not include.search(u):
        return False
    if exclude and exclude.search(u):
        return False
    if since:
        lm = (entry.get('lastmod') or '')[:10]
        if not lm or lm < since:
            return False
    return True


def normalize_start(raw) -> str | None:
    """A start URL or bare host as https/http URL text, or None when it cannot be a website or sitemap address."""
    if not isinstance(raw, str):
        return None
    s = raw.strip()
    if not s or re.search(r'\s', s):
        return None
    if '://' not in s:
        if re.match(r'^[a-z][a-z0-9+.-]*:', s, re.I) and not re.match(r'^[^/]*\.[^/]*:\d+(/|$)', s):
            return None  # mailto:, javascript:, data: ...
        s = 'https://' + s
    p = urlparse(s)
    host = p.hostname or ''
    if p.scheme.lower() not in ('http', 'https') or not re.fullmatch(r'[a-z0-9-]+(\.[a-z0-9-]+)+|\[[0-9a-f:.]+\]', host.lower().rstrip('.')):
        return None
    return s


def valid_modified_since(text: str) -> bool:
    """Empty is fine; otherwise YYYY-MM-DD or a full ISO date-time."""
    from datetime import datetime
    t = (text or '').strip()
    if not t:
        return True
    if not re.match(r'^\d{4}-\d{2}-\d{2}', t):
        return False
    try:
        datetime.fromisoformat(t[:10] if len(t) == 10 else t.replace('Z', '+00:00'))
    except ValueError:
        return False
    return True


def failure_reason(exc: BaseException) -> str:
    """Plain words for a failed request, never the URL."""
    import socket
    import ssl
    chain, e = [], exc
    while e is not None and e not in chain:
        chain.append(e)
        e = e.__cause__ or e.__context__
    text = ' '.join(str(c).lower() for c in chain)
    if any(isinstance(c, socket.gaierror) for c in chain) or any(h in text for h in ('name or service not known', 'nodename nor servname', 'name resolution', 'no address associated', 'getaddrinfo')):
        return 'dns lookup failed'
    if any(isinstance(c, ssl.SSLError) for c in chain):
        return 'tls error'
    if any(isinstance(c, ConnectionRefusedError) for c in chain):
        return 'connection refused'
    if any(isinstance(c, ConnectionResetError) for c in chain):
        return 'connection reset'
    if 'timeout' in type(exc).__name__.lower():
        return 'timeout'
    return type(exc).__name__
