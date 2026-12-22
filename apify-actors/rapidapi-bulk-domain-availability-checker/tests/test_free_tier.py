"""Free tier (CR-rapidapi-free-tier-caps): 10 names when enforcement is on. With no tier env (live today) every
caller keeps the paid caps (CR-rapidapi-paid-caps-fix 22 Dec 2026). Offline."""
import pathlib
import sys

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from test_caps import names, run_rejected  # noqa: E402
from test_checker import run_main  # noqa: E402

pytestmark = pytest.mark.free_tier


@pytest.fixture(autouse=True)
def _enforcement_on(monkeypatch):
    """These tests run with tier enforcement switched on (the relay mode); a test that deletes the switch runs without it."""
    monkeypatch.setenv('RAPIDAPI_TRUST_INPUT_TIER', '1')


def test_ten_ok_eleven_rejected_before_network(monkeypatch):
    f = run_main(monkeypatch, {'domains': names(10)})
    assert f.failed is None and len(f.pushed) == 10
    assert run_rejected(monkeypatch, {'domains': names(11)}) == '11 unique names; the limit is 10.'


def test_generated_names_over_ten_rejected(monkeypatch):
    msg = run_rejected(monkeypatch, {'keywords': ['alpha', 'beta', 'gamma', 'delta'], 'tlds': ['com', 'net', 'org']})
    assert msg == '11 unique names; the limit is 10.'


def test_no_tier_env_eleven_names_succeed(monkeypatch):
    monkeypatch.delenv('RAPIDAPI_TRUST_INPUT_TIER', raising=False)
    for extra in ({}, {'rapidapiTier': 'free'}):
        f = run_main(monkeypatch, {'domains': names(11), **extra})
        assert f.failed is None and len(f.pushed) == 11


def test_no_tier_env_paid_cap_150_still_enforced(monkeypatch):
    monkeypatch.delenv('RAPIDAPI_TRUST_INPUT_TIER', raising=False)
    f = run_main(monkeypatch, {'domains': names(150)})
    assert f.failed is None and len(f.pushed) == 150
    assert run_rejected(monkeypatch, {'domains': names(151)}) == '151 unique names; the limit is 150.'


def test_enforcement_on_unknown_tier_is_free(monkeypatch):
    assert '11 unique names' in run_rejected(monkeypatch, {'domains': names(11), 'rapidapiTier': 'enterprise'})


def test_relay_tier_unlocks_paid_caps(monkeypatch):
    monkeypatch.setenv('RAPIDAPI_TRUST_INPUT_TIER', '1')
    f = run_main(monkeypatch, {'domains': names(150), 'rapidapiTier': 'ULTRA'})
    assert f.failed is None and len(f.pushed) == 150
