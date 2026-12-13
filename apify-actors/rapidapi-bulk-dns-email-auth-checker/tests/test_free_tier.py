"""Free tier (CR-rapidapi-free-tier-caps): 10 domains, a client tier is never trusted, per-plan breaker. Offline."""
import pathlib
import sys
from datetime import datetime, timezone

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from src import rapidapi_cu_breaker as breaker  # noqa: E402
from test_caps import FakeActor, doms, run_ok, run_rejected  # noqa: E402

pytestmark = pytest.mark.free_tier


class Store:
    def __init__(self, rec=None):
        self.rec = rec

    async def get_value(self, k):
        return self.rec

    async def set_value(self, k, v):
        self.rec = v


def test_ten_ok_eleven_rejected_before_network(monkeypatch):
    f = run_ok(monkeypatch, {'domains': doms(10)})
    assert f.failed is None and len(f.pushed) == 10
    assert run_rejected(monkeypatch, {'domains': doms(11)}) == '11 unique domains; the limit is 10.'


def test_omitted_max_domains_defaults_to_the_free_cap(monkeypatch):
    assert 'maxDomains' in run_rejected(monkeypatch, {'domains': doms(1), 'maxDomains': 100})


def test_client_tier_field_is_ignored_without_the_relay(monkeypatch):
    monkeypatch.delenv('RAPIDAPI_TRUST_INPUT_TIER', raising=False)
    assert '11 unique domains' in run_rejected(monkeypatch, {'domains': doms(11), 'rapidapiTier': 'MEGA'})


def test_relay_tier_unlocks_paid_caps(monkeypatch):
    monkeypatch.setenv('RAPIDAPI_TRUST_INPUT_TIER', '1')
    f = run_ok(monkeypatch, {'domains': doms(100), 'rapidapiTier': 'MEGA'})
    assert f.failed is None and len(f.pushed) == 100
    assert '11 unique domains' in run_rejected(monkeypatch, {'domains': doms(11), 'rapidapiTier': 'enterprise'})


def test_breaker_blocks_free_plan_before_network_and_paid_goes_on(monkeypatch):
    now = datetime.now(timezone.utc)
    store = Store({'used': {breaker.day_key(now, 'free'): 5.0}, 'alerted': []})

    async def open_store(self, name=None):
        assert name == breaker.STORE_NAME
        return store
    monkeypatch.setattr(FakeActor, 'open_key_value_store', open_store, raising=False)
    monkeypatch.setenv('RAPIDAPI_CU_BREAKER_ENABLED', '1')
    monkeypatch.setenv('RAPIDAPI_TRUST_INPUT_TIER', '1')
    assert run_rejected(monkeypatch, {'domains': doms(1)}) == breaker.MESSAGE
    assert store.rec['alerted'] == [breaker.day_key(now, 'free')]
    f = run_ok(monkeypatch, {'domains': doms(2), 'rapidapiTier': 'pro'})
    assert f.failed is None and len(f.pushed) == 2
    assert store.rec['used'][breaker.day_key(now, 'paid')] > 0
