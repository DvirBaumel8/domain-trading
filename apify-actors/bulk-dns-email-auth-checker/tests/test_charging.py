"""D2: a failed row is returned but never charged (fake Actor, no network)."""
import asyncio
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from src import main as m  # noqa: E402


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

    async def push_data(self, row, charged_event_name=None):
        self.pushed.append((row['domain'], charged_event_name))

    async def set_status_message(self, msg):
        self.status = msg

    async def fail(self, status_message=None):
        self.failed = status_message


def _run(monkeypatch):
    async def fake_check(r, d, selectors, include_records):
        if d == 'boom.com':
            raise RuntimeError('x')
        return {'domain': d, 'error': 'DNS lookup failed (resolvers unreachable)' if d == 'down.com' else None, 'issues': []}
    fake = FakeActor({'domains': ['ok.com', 'down.com', 'boom.com']})
    monkeypatch.setattr(m, 'Actor', fake)
    monkeypatch.setattr(m, 'check_domain', fake_check)
    asyncio.run(m.main())
    return dict(fake.pushed)


def test_success_row_is_charged(monkeypatch):
    assert _run(monkeypatch)['ok.com'] == 'result'


def test_error_rows_are_not_charged(monkeypatch):
    got = _run(monkeypatch)
    assert got['down.com'] is None and got['boom.com'] is None
