"""check_url_links: the broken-link-auditor actor's checks for one URL and at most 25 links on that one page."""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from urllib.parse import quote, urlsplit

from .. import config
from .._vendored.link_core import MAX_REDIRECTS, categorize, extract_links, normalize_url, parse_robots, robots_sitemaps
from ..net import REDIRECTS, Blocked, FetchError, Net, clean

NAME = 'check_url_links'
TITLE = 'Check a URL and the links on that page'
DESCRIPTION = ('Read-only check of one URL: status and redirect chain, sitemaps declared in robots.txt, and the status '
               'of at most 25 links found on that one page. Respects robots.txt.')
INPUT_SCHEMA = {'type': 'object', 'properties': {'url': {'type': 'string', 'description': 'A public http(s) URL, e.g. https://example.com/'}},
                'required': ['url'], 'additionalProperties': False}
MAX_LINKS = 25
PAGE_BYTES = 1_000_000
ROBOTS_BYTES = 256_000
PROBE_BYTES = 1024
HTML_TYPES = ('text/html', 'application/xhtml+xml')


def safe_url(u: str | None) -> str | None:
    """A URL as data: percent-encoded (no spaces or quotes survive), control characters out, length capped."""
    return None if u is None else clean(quote(u, safe=":/?&=%@+,;~!$*()[]-._'"), 500)


def origin(url: str) -> str:
    p = urlsplit(url)
    return f'{p.scheme}://{p.netloc}'


def robots(net: Net, o: str) -> tuple:
    """(parser or None, text). Anything but a 200 robots.txt allows everything, as in the actor."""
    try:
        r = net.get(o + '/robots.txt', ROBOTS_BYTES)
        if r.status == 200:
            text = r.body.decode('utf-8', 'ignore')
            return parse_robots(text), text
    except (Blocked, FetchError):
        pass
    return None, ''


def allowed(parser, url: str) -> bool:
    return parser is None or parser.can_fetch(config.ROBOT_TOKEN, url)


def follow(net: Net, url: str, max_bytes: int) -> tuple[dict, object, bool]:
    """(row, final response or None, blocked). Redirects are followed by hand; every hop passes the SSRF check."""
    row = {'url': url, 'category': 'error', 'statusCode': None, 'finalUrl': None, 'redirectChain': [],
           'redirectLoop': False, 'error': None}
    cur, visited, chain, resp, blocked = url, {url}, row['redirectChain'], None, False
    try:
        while True:
            resp = net.get(cur, max_bytes)
            loc = resp.headers.get('location')
            if resp.status in REDIRECTS and loc:
                if len(chain) >= MAX_REDIRECTS:
                    row.update(redirectLoop=True, error=f'more than {MAX_REDIRECTS} redirects')
                    break
                chain.append({'status': resp.status, 'url': cur})
                nxt = normalize_url(loc, cur)
                if nxt is None:
                    row['error'] = 'redirect to an invalid URL'
                    break
                if nxt in visited:
                    row.update(redirectLoop=True, error='redirect loop')
                    break
                visited.add(nxt)
                cur = nxt
                continue
            break
    except Blocked as e:
        resp, blocked = None, e.reason != 'dns'
        row['error'] = str(e) if blocked else 'DNS lookup failed'
    except FetchError as e:
        resp, row['error'] = None, str(e)
    row['finalUrl'] = cur
    if resp is not None:
        row['statusCode'] = resp.status
    if row['error'] is None or row['redirectLoop']:
        row['category'] = categorize(row['statusCode'], chain, row['redirectLoop'])
    return row, resp, blocked


def _public(row: dict) -> dict:
    return {'url': safe_url(row['url']), 'category': row['category'], 'statusCode': row['statusCode'],
            'finalUrl': safe_url(row['finalUrl']), 'redirectChain': [{'status': h['status'], 'url': safe_url(h['url'])} for h in row['redirectChain']],
            'redirectLoop': row['redirectLoop'], 'error': row['error']}


def run(args: dict, net: Net) -> dict:
    url = normalize_url(args.get('url'))
    if not url:
        return {'error': 'not a valid http(s) URL'}
    try:
        net.check(url)
    except Blocked as e:
        return {'error': str(e) if e.reason != 'dns' else 'DNS lookup failed', 'url': safe_url(url)}
    parser, text = robots(net, origin(url))
    sitemaps = [safe_url(s) for s in robots_sitemaps(text, origin(url))[:10]]
    if not allowed(parser, url):
        return {'url': safe_url(url), 'category': 'robots_blocked', 'error': 'disallowed by robots.txt', 'sitemaps': sitemaps,
                'linksChecked': []}
    row, resp, blocked = follow(net, url, PAGE_BYTES)
    if blocked:
        return {'error': row['error'], 'url': safe_url(url)}
    out = _public(row)
    out['sitemaps'] = sitemaps
    out['sitemapNote'] = 'declared in robots.txt' if sitemaps else 'no sitemap declared in robots.txt'
    links = []
    ctype = (resp.headers.get('content-type') or '').split(';')[0].strip().lower() if resp is not None else ''
    if resp is not None and resp.status == 200 and ctype in HTML_TYPES:
        links = list(dict.fromkeys(u for u, _ in extract_links(resp.body.decode('utf-8', 'ignore'), row['finalUrl'])))
    out['linksFound'] = len(links)
    links = links[:MAX_LINKS]
    with ThreadPoolExecutor(5) as ex:
        origins = sorted({origin(u) for u in links})
        rules = dict(zip(origins, ex.map(lambda o: robots(net, o)[0], origins)))

        def one(u):
            if not allowed(rules[origin(u)], u):
                return {'url': u, 'category': 'robots_blocked', 'statusCode': None, 'finalUrl': None, 'redirectChain': [],
                        'redirectLoop': False, 'error': 'disallowed by robots.txt'}
            return follow(net, u, PROBE_BYTES)[0]
        checked = [_public(r) for r in ex.map(one, links)]
    out['linksChecked'] = checked
    summary = {}
    for r in checked:
        summary[r['category']] = summary.get(r['category'], 0) + 1
    out['linkSummary'] = summary
    return out
