"""The older tests here check the paid-tier caps; they run as a verified 'pro' caller.
A test marked `free_tier` runs with the real tier rule (no trusted relay = free).
Every mock host resolves to a public address unless the test is marked `real_dns`."""
import pathlib
import sys

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from src import main as m  # noqa: E402


def pytest_configure(config):
    config.addinivalue_line('markers', 'free_tier: run with the real tier rule instead of a verified pro caller')
    config.addinivalue_line('markers', 'real_dns: the test sets its own ssrf_guard.resolve')


@pytest.fixture(autouse=True)
def _paid_tier(request, monkeypatch):
    if 'free_tier' not in request.keywords:
        monkeypatch.setattr(m, 'tier_from_input', lambda inp, environ: 'pro')


@pytest.fixture(autouse=True)
def _public_dns(request, monkeypatch):
    """Mock hosts resolve to a public test address; a test marked `real_dns` sets its own resolver."""
    if 'real_dns' not in request.keywords:
        async def resolve(host):
            return ['93.184.216.34']
        monkeypatch.setattr(m.ssrf_guard, 'resolve', resolve)
