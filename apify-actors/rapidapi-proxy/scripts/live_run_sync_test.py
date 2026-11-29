"""Live run-sync check for ONE private RapidAPI proxy actor. Run by a human, never by CI or the tests.

    APIFY_TOKEN=... APIFY_ACTOR_ID=looped_kite~rapidapi-sitemap-url-extractor python3 live_run_sync_test.py

APIFY_TOKEN is read from the environment only and is never printed. The target must be one of the three
private actors; the public actors (ids or names, with or without the username) are refused before any
network call. APIFY_API_BASE (default https://api.apify.com) exists so the guard tests can use a fake server.
"""
from __future__ import annotations

import json
import os
import sys
import time
import urllib.error
import urllib.request

DEFAULT_BASE = 'https://api.apify.com'
USERNAME = 'looped_kite'
TIMEOUT_SECS = 180
PUBLIC_IDS = {'mKqSGmlx8krmtqgpU', 'VnrYq91nbRYrRMmS1', 'HcsxPAYrb95rOsOrQ'}
PUBLIC_NAMES = {'bulk-domain-availability-checker', 'bulk-dns-email-auth-checker', 'sitemap-url-extractor'}
PRIVATE_NAMES = {'rapidapi-' + n for n in PUBLIC_NAMES}

CASES = {
    'rapidapi-bulk-domain-availability-checker': {'domains': ['google.com', 'example.com'], 'maxDomains': 10, 'concurrency': 5},
    'rapidapi-bulk-dns-email-auth-checker': {'domains': ['google.com'], 'includeRecords': True, 'maxDomains': 5},
    'rapidapi-sitemap-url-extractor': {'startUrls': ['https://docs.apify.com/sitemap.xml'], 'maxUrlsPerSite': 20, 'checkStatus': False},
}


class Refused(Exception):
    pass


def resolve_target(actor_id: str) -> str:
    """Return the private actor name, or raise Refused. Pure: no network."""
    raw = (actor_id or '').strip()
    if not raw:
        raise Refused('APIFY_ACTOR_ID is not set.')
    name = raw.replace('/', '~').split('~', 1)[-1]
    if raw in PUBLIC_IDS or name in PUBLIC_IDS:
        raise Refused('Refusing to run: that is the id of a public actor.')
    if name in PUBLIC_NAMES:
        raise Refused('Refusing to run: that is the name of a public actor.')
    if name not in PRIVATE_NAMES:
        raise Refused('APIFY_ACTOR_ID must be the name of one of the three private rapidapi-* actors (use the name, not an id).')
    if '~' in raw.replace('/', '~') and raw.replace('/', '~').split('~', 1)[0] != USERNAME:
        raise Refused(f'The username must be {USERNAME}.')
    return name


def check_rows(name: str, rows) -> None:
    assert isinstance(rows, list), 'response must be an array of dataset items'
    if name == 'rapidapi-bulk-domain-availability-checker':
        by = {r.get('domain'): r for r in rows}
        for d in ('google.com', 'example.com'):
            assert d in by, f'no row for {d}'
            assert by[d].get('status') == 'registered' and by[d].get('available') is False, f'{d} should be registered: {by[d]}'
    elif name == 'rapidapi-bulk-dns-email-auth-checker':
        row = next((r for r in rows if r.get('domain') == 'google.com'), None)
        assert row is not None, 'no row for google.com'
        assert row.get('resolves') is True and row.get('mx') and row.get('dmarc'), f'google.com should resolve with MX and DMARC: {row}'
    else:
        urls = [r for r in rows if r.get('url')]
        assert urls, 'expected at least one url row (an empty [] is a failure)'
        assert len(urls) <= 20, 'maxUrlsPerSite 20 not respected'


def main(env=None) -> int:
    env = os.environ if env is None else env
    try:
        name = resolve_target(env.get('APIFY_ACTOR_ID', ''))
    except Refused as e:
        print(str(e), file=sys.stderr)
        return 2
    token = env.get('APIFY_TOKEN', '')
    if not token:
        print('APIFY_TOKEN is not set.', file=sys.stderr)
        return 2
    base = (env.get('APIFY_API_BASE') or DEFAULT_BASE).rstrip('/')
    url = f'{base}/v2/actors/{USERNAME}~{name}/run-sync-get-dataset-items?timeout={TIMEOUT_SECS}'
    req = urllib.request.Request(url, data=json.dumps(CASES[name]).encode(), method='POST',
                                 headers={'Content-Type': 'application/json', 'Authorization': f'Bearer {token}'})
    t0 = time.monotonic()
    status, body = None, b''
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT_SECS - 5) as r:
            status, body = r.status, r.read()
    except urllib.error.HTTPError as e:
        status, body = e.code, e.read()
    except (urllib.error.URLError, TimeoutError) as e:
        print(f'FAIL {name}: request error {type(e).__name__}', file=sys.stderr)
        return 1
    secs = time.monotonic() - t0
    try:
        assert status == 201, f'HTTP {status}, expected 201'
        assert secs < TIMEOUT_SECS, f'took {secs:.1f}s, must be under {TIMEOUT_SECS}s'
        rows = json.loads(body)
        check_rows(name, rows)
    except (AssertionError, ValueError) as e:
        print(f'FAIL {name}: {str(e).replace(token, "[redacted]")[:500]} ({secs:.1f}s)', file=sys.stderr)
        return 1
    print(f'OK {name}: {len(rows)} rows in {secs:.1f}s')
    return 0


if __name__ == '__main__':
    sys.exit(main())
