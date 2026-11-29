"""Hard caps: over-cap input is rejected with Actor.fail and zero network."""
import asyncio
import pathlib
import socket
import sys

import httpx
import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from src import main as m  # noqa: E402
from test_validation import FakeActor, run_main  # noqa: E402


def urlset(prefix, n):
    body = ''.join(f'<url><loc>https://{prefix}/p{i}</loc></url>' for i in range(n))
    return f'<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{body}</urlset>'.encode()


def run_rejected(monkeypatch, inp):
    def boom(*a, **k):
        raise AssertionError('network used for an over-cap input')
    monkeypatch.setattr(socket.socket, 'connect', boom)
    monkeypatch.setattr(m.httpx, 'AsyncClient', boom)
    fake = FakeActor(inp)
    monkeypatch.setattr(m, 'Actor', fake)
    asyncio.run(m.main())
    assert fake.failed, 'Actor.fail must be used'
    assert fake.pushed == [] and 'STATUS' not in fake.values
    return fake.failed


def test_four_start_urls_rejected_three_ok(monkeypatch):
    urls = [f'https://s{i}.com/sitemap.xml' for i in range(4)]
    assert 'start URLs' in run_rejected(monkeypatch, {'startUrls': urls})
    fake, calls = run_main(monkeypatch, {'startUrls': urls[:3]}, lambda r: httpx.Response(200, content=urlset(r.url.host, 1)))
    assert fake.failed is None and len(calls) == 3


def test_check_status_with_400_per_site_rejected(monkeypatch):
    msg = run_rejected(monkeypatch, {'startUrls': ['https://ex.com/sitemap.xml'], 'checkStatus': True, 'maxUrlsPerSite': 400})
    assert 'maxUrlsPerSite' in msg and '80' in msg


@pytest.mark.parametrize('inp,key', [({'maxUrlsPerSite': 401}, 'maxUrlsPerSite'), ({'maxUrlsPerSite': 0}, 'maxUrlsPerSite'),
                                     ({'maxSitemaps': 11}, 'maxSitemaps'), ({'checkStatus': True, 'maxUrlsPerSite': 81}, 'maxUrlsPerSite')])
def test_numeric_caps(monkeypatch, inp, key):
    assert key in run_rejected(monkeypatch, dict(inp, startUrls=['https://ex.com/sitemap.xml']))


def test_body_over_256_kib_rejected(monkeypatch):
    assert '256 KiB' in run_rejected(monkeypatch, {'startUrls': ['https://ex.com/sitemap.xml'], 'note': 'x' * (256 * 1024)})


def test_at_cap_values_accepted(monkeypatch):
    h = lambda r: httpx.Response(200, content=urlset('ex.com', 500)) if r.url.path.endswith('.xml') else httpx.Response(200)  # noqa: E731
    fake, _ = run_main(monkeypatch, {'startUrls': ['https://ex.com/sitemap.xml'], 'maxUrlsPerSite': 400, 'maxSitemaps': 10}, h)
    assert fake.failed is None and sum(len(b) for b, _ in fake.pushed) == 400
    fake, _ = run_main(monkeypatch, {'startUrls': ['https://ex.com/sitemap.xml'], 'maxUrlsPerSite': 80, 'checkStatus': True}, h)
    rows = [r for b, _ in fake.pushed for r in b]
    assert fake.failed is None and len(rows) == 80 and all(r['statusCode'] == 200 for r in rows)


def test_total_cap_stops_before_next_start_url(monkeypatch):
    calls = []

    def h(r):
        calls.append(str(r.url))
        return httpx.Response(200, content=urlset(r.url.host, 500))
    urls = ['https://a.com/sitemap.xml', 'https://b.com/sitemap.xml', 'https://c.com/sitemap.xml']
    fake, _ = run_main(monkeypatch, {'startUrls': urls}, h)
    rows = [r for b, _ in fake.pushed for r in b]
    assert len(rows) == 400 and {r['site'] for r in rows} == {urls[0]}
    assert calls == [urls[0]], 'discovery of later start URLs must not begin'


def test_total_cap_shared_across_sites(monkeypatch):
    urls = ['https://a.com/sitemap.xml', 'https://b.com/sitemap.xml']
    fake, calls = run_main(monkeypatch, {'startUrls': urls, 'maxUrlsPerSite': 300},
                           lambda r: httpx.Response(200, content=urlset(r.url.host, 500)))
    rows = [r for b, _ in fake.pushed for r in b]
    assert len(rows) == 400 and sum(r['site'] == urls[1] for r in rows) == 100


def test_check_status_total_cap_80(monkeypatch):
    urls = ['https://a.com/sitemap.xml', 'https://b.com/sitemap.xml']
    h = lambda r: httpx.Response(200, content=urlset(r.url.host, 100)) if r.url.path.endswith('.xml') else httpx.Response(200)  # noqa: E731
    fake, calls = run_main(monkeypatch, {'startUrls': urls, 'checkStatus': True}, h)
    assert sum(len(b) for b, _ in fake.pushed) == 80
    assert not any('b.com' in c for c in calls)


def test_never_charges(monkeypatch):
    fake, _ = run_main(monkeypatch, {'startUrls': ['https://ex.com/sitemap.xml']}, lambda r: httpx.Response(200, content=urlset('ex.com', 3)))
    assert fake.pushed and all(ev is None for _, ev in fake.pushed)
