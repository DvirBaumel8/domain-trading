"""SSRF guard and memory bound (CR-rapidapi-free-tier-caps part D). Offline: mock transport, fake resolver."""
import asyncio
import pathlib
import sys
import tracemalloc

import httpx
import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from src import main as m  # noqa: E402
from src import ssrf_guard  # noqa: E402
from src.core import parse_sitemap  # noqa: E402
from test_validation import run_main  # noqa: E402

PUBLIC = '93.184.216.34'
DNS = {'ex.com': [PUBLIC], 'www.ex.com': [PUBLIC], 'cdn.ex.com': [PUBLIC], 'other.com': [PUBLIC],
       'inside.ex.com': ['10.0.0.7'], 'meta.ex.com': ['169.254.169.254'], 'mixed.ex.com': [PUBLIC, '127.0.0.1']}


def urlset(urls):
    body = ''.join(f'<url><loc>{u}</loc></url>' for u in urls)
    return f'<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{body}</urlset>'.encode()


def index(urls):
    body = ''.join(f'<sitemap><loc>{u}</loc></sitemap>' for u in urls)
    return f'<sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{body}</sitemapindex>'.encode()


@pytest.fixture
def dns(monkeypatch):
    async def resolve(host):
        if host not in DNS:
            raise OSError('no such host')
        return DNS[host]
    monkeypatch.setattr(ssrf_guard, 'resolve', resolve)


@pytest.mark.real_dns
@pytest.mark.parametrize('url', ['http://127.0.0.1/sitemap.xml', 'http://10.0.0.1/sitemap.xml', 'http://169.254.169.254/latest/meta-data',
                                 'http://[::1]/sitemap.xml', 'http://[fd00::1]/sitemap.xml', 'http://[fe80::1]/sitemap.xml',
                                 'http://192.168.1.1/sitemap.xml', 'http://172.16.0.1/sitemap.xml', 'http://localhost/sitemap.xml',
                                 'http://inside.ex.com/sitemap.xml', 'http://meta.ex.com/sitemap.xml', 'http://mixed.ex.com/sitemap.xml',
                                 'http://[::ffff:127.0.0.1]/sitemap.xml'])
def test_private_targets_blocked_before_any_request(monkeypatch, dns, url):
    fake, calls = run_main(monkeypatch, {'startUrls': [url]}, lambda r: httpx.Response(200, content=urlset(['https://ex.com/a'])))
    assert calls == [] and fake.pushed == []


@pytest.mark.real_dns
def test_redirect_to_private_ip_blocked(monkeypatch, dns):
    def h(r):
        if r.url.host == 'ex.com':
            return httpx.Response(302, headers={'location': 'http://169.254.169.254/latest/meta-data'})
        return httpx.Response(200, content=urlset(['https://ex.com/secret']))
    fake, calls = run_main(monkeypatch, {'startUrls': ['https://ex.com/sitemap.xml']}, h)
    assert calls == ['https://ex.com/sitemap.xml'] and fake.pushed == []


@pytest.mark.real_dns
def test_cross_host_robots_and_nested_sitemaps_blocked(monkeypatch, dns):
    def h(r):
        if r.url.path == '/robots.txt':
            return httpx.Response(200, text='Sitemap: https://other.com/s.xml\nSitemap: https://ex.com/main.xml\n')
        if r.url.host == 'ex.com' and r.url.path == '/main.xml':
            return httpx.Response(200, content=index(['https://other.com/child.xml', 'https://cdn.ex.com/child.xml']))
        return httpx.Response(200, content=urlset([f'https://{r.url.host}/page']))
    fake, calls = run_main(monkeypatch, {'startUrls': ['ex.com']}, h)
    assert not any('other.com' in c for c in calls)
    assert 'https://cdn.ex.com/child.xml' in calls, 'a subdomain of the start site is the same site'
    assert [r['url'] for b, _ in fake.pushed for r in b] == ['https://cdn.ex.com/page']


@pytest.mark.real_dns
def test_redirect_to_another_site_blocked_for_sitemaps(monkeypatch, dns):
    def h(r):
        if r.url.host == 'ex.com':
            return httpx.Response(301, headers={'location': 'https://other.com/sitemap.xml'})
        return httpx.Response(200, content=urlset(['https://other.com/a']))
    fake, calls = run_main(monkeypatch, {'startUrls': ['https://ex.com/sitemap.xml']}, h)
    assert calls == ['https://ex.com/sitemap.xml'] and fake.pushed == []


@pytest.mark.real_dns
def test_same_site_redirect_followed(monkeypatch, dns):
    def h(r):
        if r.url.host == 'ex.com':
            return httpx.Response(301, headers={'location': 'https://www.ex.com/sitemap.xml'})
        return httpx.Response(200, content=urlset(['https://www.ex.com/a']))
    fake, _ = run_main(monkeypatch, {'startUrls': ['https://ex.com/sitemap.xml']}, h)
    assert [r['url'] for b, _ in fake.pushed for r in b] == ['https://www.ex.com/a']


@pytest.mark.real_dns
def test_check_status_leaks_nothing_for_blocked_pages(monkeypatch, dns):
    pages = ['https://ex.com/ok', 'http://127.0.0.1/admin', 'http://inside.ex.com/x', 'https://ex.com/to-meta']

    def h(r):
        if r.url.path == '/sitemap.xml':
            return httpx.Response(200, content=urlset(pages))
        if r.url.path == '/to-meta':
            return httpx.Response(302, headers={'location': 'http://169.254.169.254/'})
        return httpx.Response(200)
    fake, calls = run_main(monkeypatch, {'startUrls': ['https://ex.com/sitemap.xml'], 'checkStatus': True}, h)
    rows = {r['url']: r for b, _ in fake.pushed for r in b}
    assert rows['https://ex.com/ok']['statusCode'] == 200 and rows['https://ex.com/ok']['finalUrl'] == 'https://ex.com/ok'
    for u in pages[1:]:
        assert rows[u]['statusCode'] is None and rows[u]['finalUrl'] is None, u
    assert not any('127.0.0.1' in c or 'inside' in c or '169.254' in c for c in calls)


def test_same_site_rule():
    assert ssrf_guard.same_site('www.ex.com', 'ex.com') and ssrf_guard.same_site('cdn.ex.com', 'www.ex.com')
    assert not ssrf_guard.same_site('ex.com.evil.net', 'ex.com') and not ssrf_guard.same_site('notex.com', 'ex.com')


def test_ip_rules():
    for ip in ('127.0.0.1', '10.1.2.3', '172.16.0.1', '192.168.0.1', '169.254.169.254', '::1', 'fc00::1', 'fe80::1', '0.0.0.0', '::ffff:10.0.0.1'):
        assert ssrf_guard.ip_blocked(ip), ip
    assert not ssrf_guard.ip_blocked(PUBLIC)


def big_sitemap(mb):
    pad = 'x' * 200
    one = len(f'<url><loc>https://ex.com/{pad}/0000000</loc></url>')
    n = mb * 1024 * 1024 // one
    return urlset(f'https://ex.com/{pad}/{i:07d}' for i in range(n)), n


def test_60_mb_sitemap_parses_in_bounded_memory():
    body, n = big_sitemap(60)
    tracemalloc.start()
    try:
        kind, items = parse_sitemap(body, accept=lambda e: False)  # a filter that keeps nothing: the whole file is read
        _, peak = tracemalloc.get_traced_memory()
    finally:
        tracemalloc.stop()
    assert kind == 'urlset' and items == []
    assert peak < 16 * 1024 * 1024, f'parser peak {peak / 1e6:.1f} MB for {n} entries'
    kind, items = parse_sitemap(body, limit=50)
    assert len(items) == 50


def test_60_mb_sitemap_end_to_end_stays_under_256_mb(monkeypatch):
    body, _ = big_sitemap(60)

    async def stream_body():
        for i in range(0, len(body), 1 << 20):
            yield body[i:i + (1 << 20)]

    def h(r):
        return httpx.Response(200, content=stream_body())
    tracemalloc.start()
    try:
        fake, _ = run_main(monkeypatch, {'startUrls': ['https://ex.com/sitemap.xml'], 'maxUrlsPerSite': 1000}, h)
        _, peak = tracemalloc.get_traced_memory()
    finally:
        tracemalloc.stop()
    assert sum(len(b) for b, _ in fake.pushed) == 1000
    assert peak < 160 * 1024 * 1024, f'run peak {peak / 1e6:.1f} MB (the body itself is 60 MB)'


def test_check_status_never_contacts_a_blocked_address():
    async def go():
        sent = []
        client = httpx.AsyncClient(transport=httpx.MockTransport(lambda r: sent.append(r) or httpx.Response(200)))
        try:
            return await m.check_status(client, 'http://127.0.0.1:8080/'), sent
        finally:
            await client.aclose()
    (code, final), sent = asyncio.run(go())
    assert (code, final, sent) == (None, None, [])
