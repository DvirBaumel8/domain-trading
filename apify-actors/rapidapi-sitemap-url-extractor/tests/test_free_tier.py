"""Free tier (CR-rapidapi-free-tier-caps): 1 start URL and at most 10 URLs when enforcement is on. With no tier env
(live today) every caller keeps the paid caps (CR-rapidapi-paid-caps-fix 22 Dec 2026). Offline."""
import pathlib
import sys

import httpx
import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from test_caps import run_rejected, urlset  # noqa: E402
from test_validation import run_main  # noqa: E402

pytestmark = pytest.mark.free_tier


@pytest.fixture(autouse=True)
def _enforcement_on(monkeypatch):
    """These tests run with tier enforcement switched on (the relay mode); a test that deletes the switch runs without it."""
    monkeypatch.setenv('RAPIDAPI_TRUST_INPUT_TIER', '1')
H = lambda r: httpx.Response(200, content=urlset(r.url.host, 500))  # noqa: E731


def rows(fake):
    return [r for b, _ in fake.pushed for r in b]


def test_omitted_max_urls_gives_ten_not_400(monkeypatch):
    fake, _ = run_main(monkeypatch, {'startUrls': ['https://ex.com/sitemap.xml']}, H)
    assert fake.failed is None and len(rows(fake)) == 10


def test_two_start_urls_and_eleven_urls_rejected(monkeypatch):
    assert run_rejected(monkeypatch, {'startUrls': ['https://a.com/sitemap.xml', 'https://b.com/sitemap.xml']}) == '2 start URLs; the limit is 1.'
    assert 'maxUrlsPerSite' in run_rejected(monkeypatch, {'startUrls': ['https://a.com/sitemap.xml'], 'maxUrlsPerSite': 11})
    assert 'maxUrlsPerSite' in run_rejected(monkeypatch, {'startUrls': ['https://a.com/sitemap.xml'], 'maxUrlsPerSite': 400})


def test_no_tier_env_keeps_the_paid_caps(monkeypatch):
    monkeypatch.delenv('RAPIDAPI_TRUST_INPUT_TIER', raising=False)
    fake, _ = run_main(monkeypatch, {'startUrls': ['https://ex.com/sitemap.xml'], 'rapidapiTier': 'free'}, H)
    assert fake.failed is None and len(rows(fake)) == 400
    assert run_rejected(monkeypatch, {'startUrls': [f'https://s{i}.com/sitemap.xml' for i in range(4)]}) == '4 start URLs; the limit is 3.'


def test_relay_tier_unlocks_paid_caps(monkeypatch):
    monkeypatch.setenv('RAPIDAPI_TRUST_INPUT_TIER', '1')
    fake, _ = run_main(monkeypatch, {'startUrls': ['https://ex.com/sitemap.xml'], 'rapidapiTier': 'PRO'}, H)
    assert len(rows(fake)) == 400
