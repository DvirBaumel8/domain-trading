"""Every mock host resolves to a public address unless the test is marked `real_dns`."""
import pathlib
import sys

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from src import main as m  # noqa: E402


def pytest_configure(config):
    config.addinivalue_line('markers', 'real_dns: the test sets its own ssrf_guard.resolve')


@pytest.fixture(autouse=True)
def _public_dns(request, monkeypatch):
    if 'real_dns' not in request.keywords:
        async def resolve(host):
            return ['93.184.216.34']
        monkeypatch.setattr(m.ssrf_guard, 'resolve', resolve)
