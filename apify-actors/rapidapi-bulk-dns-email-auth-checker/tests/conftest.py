"""The older tests here check the paid-tier caps; they run as a verified 'pro' caller.
A test marked `free_tier` runs with the real tier rule (no trusted relay = free)."""
import pathlib
import sys

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from src import main as m  # noqa: E402
from src.rapidapi_fast import CACHE  # noqa: E402


def pytest_configure(config):
    config.addinivalue_line('markers', 'free_tier: run with the real tier rule instead of a verified pro caller')


@pytest.fixture(autouse=True)
def _paid_tier(request, monkeypatch):
    if 'free_tier' not in request.keywords:
        monkeypatch.setattr(m, 'tier_from_input', lambda inp, environ: 'pro')


@pytest.fixture(autouse=True)
def _fresh_cache():
    """The short lookup cache lives for the process; each test starts with it empty."""
    CACHE.clear()
    yield
    CACHE.clear()
