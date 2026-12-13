"""Free tier (CR-rapidapi-free-tier-caps): 10 names, a client tier is never trusted. Offline."""
import pathlib
import sys

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from test_caps import names, run_rejected  # noqa: E402
from test_checker import run_main  # noqa: E402

pytestmark = pytest.mark.free_tier


def test_ten_ok_eleven_rejected_before_network(monkeypatch):
    f = run_main(monkeypatch, {'domains': names(10)})
    assert f.failed is None and len(f.pushed) == 10
    assert run_rejected(monkeypatch, {'domains': names(11)}) == '11 unique names; the limit is 10.'


def test_generated_names_over_ten_rejected(monkeypatch):
    msg = run_rejected(monkeypatch, {'keywords': ['alpha', 'beta', 'gamma', 'delta'], 'tlds': ['com', 'net', 'org']})
    assert msg == '11 unique names; the limit is 10.'


def test_client_tier_field_is_ignored_without_the_relay(monkeypatch):
    monkeypatch.delenv('RAPIDAPI_TRUST_INPUT_TIER', raising=False)
    assert '11 unique names' in run_rejected(monkeypatch, {'domains': names(11), 'rapidapiTier': 'mega'})


def test_relay_tier_unlocks_paid_caps(monkeypatch):
    monkeypatch.setenv('RAPIDAPI_TRUST_INPUT_TIER', '1')
    f = run_main(monkeypatch, {'domains': names(150), 'rapidapiTier': 'ULTRA'})
    assert f.failed is None and len(f.pushed) == 150
