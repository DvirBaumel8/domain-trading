"""H3: inputs are validated up front (fake Actor, mock transport, no network)."""
import asyncio
import pathlib
import sys

import httpx
import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from src import main as m  # noqa: E402
from src.core import normalize_start, valid_modified_since  # noqa: E402

REAL_CLIENT = httpx.AsyncClient


class FakeActor:
    def __init__(self, inp):
        self.inp, self.pushed, self.values, self.failed, self.logs = inp, [], {}, None, []
        self.status = None
        log = self.logs
        self.log = type('L', (), {'info': staticmethod(log.append), 'warning': staticmethod(log.append)})()

    async def __aenter__(self):
        return self

    async def __aexit__(self, *a):
        return False

    async def get_input(self):
        return self.inp

    async def push_data(self, rows, **kw):
        assert not kw, f'push_data must not pass charging arguments: {kw}'
        self.pushed.append((rows, None))

    async def set_value(self, k, v):
        self.values[k] = v

    async def set_status_message(self, msg):
        self.status = msg

    async def fail(self, status_message=None):
        self.failed = status_message


def run_main(monkeypatch, inp, handler):
    fake, calls = FakeActor(inp), []

    def h(req):
        calls.append(str(req.url))
        return handler(req)
    monkeypatch.setattr(m, 'Actor', fake)
    monkeypatch.setattr(m.httpx, 'AsyncClient', lambda **kw: REAL_CLIENT(transport=httpx.MockTransport(h), **kw))

    async def nosleep(_):
        return None
    monkeypatch.setattr(m.asyncio, 'sleep', nosleep)
    asyncio.run(m.main())
    return fake, calls


def assert_clean_exit(fake, calls, msg):
    assert calls == [] and fake.pushed == [] and fake.failed is None
    assert fake.status == msg or (msg.endswith('*') and fake.status.startswith(msg[:-1]))
    assert fake.values['STATUS'] == {'ok': False, 'reason': 'invalid_input', 'message': fake.status}


def test_modified_since_yesterday_exits_cleanly_at_once(monkeypatch):
    fake, calls = run_main(monkeypatch, {'startUrls': ['https://ex.com'], 'modifiedSince': 'yesterday'}, lambda r: httpx.Response(404))
    assert_clean_exit(fake, calls, 'modifiedSince must look like 2026-01-31')


def test_bad_regex_exits_cleanly(monkeypatch):
    fake, calls = run_main(monkeypatch, {'startUrls': ['https://ex.com'], 'includeRegex': '(['}, lambda r: httpx.Response(404))
    assert_clean_exit(fake, calls, 'Invalid regex:*')


@pytest.mark.parametrize('inp', [{}, {'startUrls': []}, {'startUrls': ['', None]}])
def test_missing_start_urls_exit_cleanly(monkeypatch, inp):
    fake, calls = run_main(monkeypatch, inp, lambda r: httpx.Response(404))
    assert_clean_exit(fake, calls, 'Add at least one website or sitemap URL.')
    assert 'INVALID_INPUTS' not in fake.values


def test_modified_since_accepts_dates():
    for ok in ('', '2026-01-31', '2026-01-31T10:00:00Z', '2026-01-31T10:00:00+02:00'):
        assert valid_modified_since(ok), ok
    for bad in ('yesterday', '2026-13-01', '31/01/2026', '2026-1-3'):
        assert not valid_modified_since(bad), bad


def test_bad_start_url_makes_no_http_call_and_is_listed(monkeypatch):
    fake, calls = run_main(monkeypatch, {'startUrls': ['not a url']}, lambda r: httpx.Response(404))
    assert calls == [] and fake.values['INVALID_INPUTS'] == ['not a url'] and fake.pushed == []
    assert sum('invalid' in l for l in fake.logs) == 1
    assert_clean_exit(fake, calls, 'Add at least one website or sitemap URL.')


def test_good_and_bad_mixed(monkeypatch):
    sm = b'<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"><url><loc>https://ex.com/a</loc></url></urlset>'
    fake, calls = run_main(monkeypatch, {'startUrls': ['mailto:a@b.c', 'ex.com/sitemap.xml', 'ftp://x.com']},
                           lambda r: httpx.Response(200, content=sm))
    assert fake.values['INVALID_INPUTS'] == ['mailto:a@b.c', 'ftp://x.com']
    assert [r['url'] for r in fake.pushed[0][0]] == ['https://ex.com/a'] and fake.pushed[0][1] is None
    assert calls == ['https://ex.com/sitemap.xml']


def test_dns_failure_logs_could_not_connect(monkeypatch):
    def h(req):
        e = httpx.ConnectError('x')
        e.__cause__ = __import__('socket').gaierror(-2, 'Name or service not known')
        raise e
    fake, _ = run_main(monkeypatch, {'startUrls': ['https://nope.invalid/sitemap.xml']}, h)
    text = ' '.join(fake.logs)
    assert 'could not connect (dns lookup failed)' in text and 'HTTP None' not in text


@pytest.mark.parametrize('raw,want', [('ex.com', 'https://ex.com'), ('http://ex.com/x', 'http://ex.com/x'),
                                      ('localhost:8080', None), ('javascript:x', None), ('a b.com', None), ('', None)])
def test_normalize_start(raw, want):
    assert normalize_start(raw) == want


def _big_sitemap(n):
    rows = ''.join(f'<url><loc>https://ex.com/p{i}</loc></url>' for i in range(n))
    return f'<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{rows}</urlset>'.encode()


def _checkstatus_handler(heads, seen_pushed_at_head, fake_ref):
    def handler(req):
        if req.method == 'HEAD':
            heads.append(1)
            seen_pushed_at_head.append(len(fake_ref[0].pushed))
            return httpx.Response(200)
        return httpx.Response(200, content=_big_sitemap(80))
    return handler


def _run_checked(monkeypatch, extra=None):
    heads, seen, ref = [], [], [None]
    fake = FakeActor({'startUrls': ['https://ex.com/sitemap.xml'], 'maxUrlsPerSite': 80, 'checkStatus': True, **(extra or {})})
    ref[0] = fake
    handler = _checkstatus_handler(heads, seen, ref)
    monkeypatch.setattr(m, 'Actor', fake)
    monkeypatch.setattr(m.httpx, 'AsyncClient', lambda **kw: REAL_CLIENT(transport=httpx.MockTransport(handler), **kw))
    return fake, heads, seen


def test_check_status_rows_are_pushed_in_chunks_before_the_whole_sitemap_is_checked(monkeypatch):
    monkeypatch.setattr(m, 'CHUNK', 30)  # the checkStatus cap (80) is below the real chunk size
    fake, heads, seen = _run_checked(monkeypatch)
    asyncio.run(m.main())
    assert [len(r) for r, _ in fake.pushed] == [30, 30, 20]
    assert seen[40] >= 1 and seen[0] == 0  # chunk 1 was already pushed while chunk 2 was being checked


def test_run_timeout_stops_cleanly_and_keeps_the_rows_already_pushed(monkeypatch):
    monkeypatch.setattr(m, 'CHUNK', 30)
    fake, heads, seen = _run_checked(monkeypatch)
    monkeypatch.setattr(m, 'time_budget', lambda *a, **k: 5.0)
    monkeypatch.setattr(m, '_clock', lambda: 0.0 if len(heads) < 30 else 100.0)
    asyncio.run(m.main())
    assert [len(r) for r, _ in fake.pushed] == [30]
    assert fake.status.startswith('Stopped before the run timeout') and '30' in fake.status
