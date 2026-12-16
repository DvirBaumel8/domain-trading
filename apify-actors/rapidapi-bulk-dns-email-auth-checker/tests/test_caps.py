"""Hard caps: over-cap input is rejected with Actor.fail and zero network (no client, no DoH)."""
import asyncio
import pathlib
import json
import socket
import sys
import time

import httpx
import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from src import main as m  # noqa: E402
from src import rapidapi_caps as caps  # noqa: E402

REAL_CLIENT = httpx.AsyncClient


class FakeActor:
    def __init__(self, inp):
        self.inp, self.pushed, self.failed, self.status = inp, [], None, None
        self.log = type('L', (), {'info': staticmethod(lambda *a, **k: None), 'warning': staticmethod(lambda *a, **k: None)})()

    async def __aenter__(self):
        return self

    async def __aexit__(self, *a):
        return False

    async def get_input(self):
        return self.inp

    async def push_data(self, row, **kw):
        assert not kw, f'push_data must not pass charging arguments: {kw}'
        self.pushed.append(row)

    async def set_status_message(self, msg):
        self.status = msg

    async def fail(self, status_message=None):
        self.failed = status_message


def doh(req: httpx.Request) -> httpx.Response:
    name, rtype = req.url.params['name'], req.url.params['type']
    if name == 'good.example' and rtype == 'NS':
        return httpx.Response(200, json={'Status': 0, 'Answer': [{'name': name, 'type': 2, 'TTL': 1, 'data': 'ns1.h.example.'}]})
    if name == 'good.example' and rtype == 'MX':
        return httpx.Response(200, json={'Status': 0, 'Answer': [{'name': name, 'type': 15, 'TTL': 1, 'data': '10 mx.good.example.'}]})
    return httpx.Response(200, json={'Status': 0})


def run_ok(monkeypatch, inp):
    fake = FakeActor(inp)
    monkeypatch.setattr(m, 'Actor', fake)
    monkeypatch.setattr(m.httpx, 'AsyncClient', lambda **kw: REAL_CLIENT(transport=httpx.MockTransport(doh), **kw))
    asyncio.run(m.main())
    return fake


def run_rejected(monkeypatch, inp):
    def boom(*a, **k):
        raise AssertionError('network used for an over-cap input')
    monkeypatch.setattr(socket.socket, 'connect', boom)
    monkeypatch.setattr(m.httpx, 'AsyncClient', boom)
    fake = FakeActor(inp)
    monkeypatch.setattr(m, 'Actor', fake)
    asyncio.run(m.main())
    assert fake.failed and fake.pushed == []
    return fake.failed


def doms(n):
    return [f'd{i}.example' for i in range(n)]


def test_100_ok_101_rejected(monkeypatch):
    f = run_ok(monkeypatch, {'domains': doms(100)})
    assert f.failed is None and len(f.pushed) == 100
    assert '101' in run_rejected(monkeypatch, {'domains': doms(101)})


@pytest.mark.parametrize('n', [101, 201])
def test_fast_cap_fail_exact_message(monkeypatch, n):
    inp = {'domains': doms(n) + ['d0.example', 'https://www.d1.example/x', 'a@d2.example']}
    t = time.monotonic()
    msg = run_rejected(monkeypatch, inp)
    assert msg == f'{n} unique domains; the limit is 100.'
    assert time.monotonic() - t < 3


def test_schema_and_openapi_match_cap():
    import re
    cap = caps.DNS_MAX_DOMAINS
    root = pathlib.Path(__file__).resolve().parents[1]
    sch = json.loads((root / '.actor' / 'input_schema.json').read_text())
    p = sch['properties']
    assert (p['domains']['maxItems'], p['maxDomains']['maximum']) == (cap, cap)
    assert 'default' not in p['maxDomains'], 'a schema default would be applied on the free plan too'
    spec = json.loads((root / 'openapi.json').read_text())
    body = next(iter(spec['paths'].values()))['post']['requestBody']['content']['application/json']['schema']['properties']
    assert (body['domains']['maxItems'], body['maxDomains']['maximum']) == (cap, cap) and 'default' not in body['maxDomains']
    yml = (root / 'openapi.json').read_text()
    texts = [json.dumps(sch), yml, (root / 'README.md').read_text()]
    for t in texts:
        assert not re.search(r'\b200\b(?! OK)[^\n]{0,20}(unique )?domains|1-200|1 to 200|over 200', t)
        assert 'maximum: 200' not in t and '"maximum": 200' not in t


def test_http2_client():
    client = m.make_client()
    assert client._transport._pool._http2 is True
    import h2  # noqa: F401
    reqs = (pathlib.Path(__file__).resolve().parents[1] / 'requirements.txt').read_text()
    assert 'httpx[http2]' in reqs


def test_time_guard_fails_without_success_rows(monkeypatch):
    monkeypatch.setattr(m, 'TIME_BUDGET_SECS', 1)

    async def slow(req):
        await asyncio.sleep(0.5)
        return doh(req)
    fake = FakeActor({'domains': doms(50)})
    monkeypatch.setattr(m, 'Actor', fake)
    monkeypatch.setattr(m.httpx, 'AsyncClient', lambda **kw: REAL_CLIENT(transport=httpx.MockTransport(slow), **kw))
    t = time.monotonic()
    asyncio.run(m.main())
    assert time.monotonic() - t < 3
    assert fake.failed and fake.failed.startswith('Time limit: checked')
    assert 'of 50 domains in 1 s' in fake.failed and fake.pushed == []


def test_duplicates_count_once(monkeypatch):
    f = run_ok(monkeypatch, {'domains': ['good.example', 'https://www.good.example/x', 'a@good.example'] * 100})
    assert f.failed is None and len(f.pushed) == 1


def test_selectors_cap_18_rejected_17_ok(monkeypatch):
    assert run_ok(monkeypatch, {'domains': ['good.example'], 'dkimSelectors': [f's{i}' for i in range(17)]}).failed is None
    assert 'dkimSelectors' in run_rejected(monkeypatch, {'domains': ['good.example'], 'dkimSelectors': [f's{i}' for i in range(18)]})


@pytest.mark.parametrize('key,val', [('maxDomains', 101), ('maxDomains', 0), ('concurrency', 11), ('concurrency', -3)])
def test_numeric_caps(monkeypatch, key, val):
    assert key in run_rejected(monkeypatch, {'domains': ['good.example'], key: val})


def test_more_than_max_domains_rejected_not_truncated(monkeypatch):
    assert 'maxDomains' in run_rejected(monkeypatch, {'domains': doms(6), 'maxDomains': 5})


def test_body_over_256_kib_rejected(monkeypatch):
    assert '256 KiB' in run_rejected(monkeypatch, {'domains': ['good.example'], 'note': 'x' * (256 * 1024)})


def test_valid_input_rows_and_no_charging(monkeypatch):
    f = run_ok(monkeypatch, {'domains': ['good.example', 'nothing.example'], 'includeRecords': True, 'concurrency': 10, 'maxDomains': 100})
    rows = {r['domain']: r for r in f.pushed}
    assert f.failed is None and rows['good.example']['resolves'] is True and rows['good.example']['mx']
    assert {'emailScore', 'issues', 'checkedAt', 'dkimSelectorsFound'} <= set(rows['good.example'])
