"""Free tier (CR-rapidapi-free-tier-caps): 1 start URL and at most 10 URLs; omitted maxUrlsPerSite is 10. Offline."""
import pathlib
import sys

import httpx
import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from test_caps import run_rejected, urlset  # noqa: E402
from test_validation import run_main  # noqa: E402

pytestmark = pytest.mark.free_tier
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


def test_client_tier_field_is_ignored_without_the_relay(monkeypatch):
    monkeypatch.delenv('RAPIDAPI_TRUST_INPUT_TIER', raising=False)
    fake, _ = run_main(monkeypatch, {'startUrls': ['https://ex.com/sitemap.xml'], 'rapidapiTier': 'MEGA'}, H)
    assert len(rows(fake)) == 10


def test_relay_tier_unlocks_paid_caps(monkeypatch):
    monkeypatch.setenv('RAPIDAPI_TRUST_INPUT_TIER', '1')
    fake, _ = run_main(monkeypatch, {'startUrls': ['https://ex.com/sitemap.xml'], 'rapidapiTier': 'PRO'}, H)
    assert len(rows(fake)) == 400
