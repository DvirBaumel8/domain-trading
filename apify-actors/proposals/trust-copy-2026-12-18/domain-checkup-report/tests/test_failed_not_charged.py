"""D2: a failed report row is returned but never charged (fake Actor, no network)."""
import asyncio
import pathlib
import sys

import httpx

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from src import main as m  # noqa: E402
from src.saving import is_failed  # noqa: E402


class FakeActor:
    def __init__(self, inp):
        self.inp, self.pushed, self.values, self.status = inp, [], {}, None
        self.log = type('L', (), {'info': staticmethod(lambda *a, **k: None), 'warning': staticmethod(lambda *a, **k: None)})()

    async def __aenter__(self):
        return self

    async def __aexit__(self, *a):
        return False

    async def get_input(self):
        return self.inp

    async def push_data(self, row, charged_event_name=None):
        self.pushed.append((row['domain'], charged_event_name))

    async def set_value(self, k, v):
        self.values[k] = v

    async def set_status_message(self, msg):
        self.status = msg

    async def fail(self, status_message=None):
        pass


def _run(monkeypatch):
    async def fake_check(d, *a, **k):
        if d == 'boom.com':
            raise RuntimeError('x')
        if d == 'down.com':
            return {'domain': d, 'status': 'unknown', 'error': 'DNS lookup failed (resolvers unreachable)'}
        return {'domain': d, 'status': 'registered', 'error': None}
    fake = FakeActor({'domains': ['ok.com', 'down.com', 'boom.com'], 'lookupRdap': False})
    real = httpx.AsyncClient
    monkeypatch.setattr(m, 'Actor', fake)
    monkeypatch.setattr(m, 'check_one', fake_check)
    monkeypatch.setattr(m.httpx, 'AsyncClient', lambda **kw: real(transport=httpx.MockTransport(lambda r: httpx.Response(404)), **kw))
    asyncio.run(m.main())
    return fake, dict(fake.pushed)


def test_success_row_is_charged_as_report(monkeypatch):
    assert _run(monkeypatch)[1]['ok.com'] == 'report'


def test_failed_rows_are_not_charged(monkeypatch):
    fake, got = _run(monkeypatch)
    assert got['down.com'] is None and got['boom.com'] is None
    assert '1 domain checkup report' in fake.status


def test_is_failed_only_for_unknown_with_error():
    assert is_failed({'status': 'unknown', 'error': 'x'})
    assert not is_failed({'status': 'unknown', 'error': None})
    assert not is_failed({'status': 'registered', 'error': 'note'})
