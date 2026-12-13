"""Checkout guard for every QA and audit script (CR-avc-go-interstitial part B, 13 Dec 2026, INC-2026-12-13-01).

assert_safe_url(url) raises ValueError, before any socket is opened, for a URL that could open a Polar checkout session:
one whose lowercased, percent-decoded form contains "/go/", "buy.polar.sh" or "polar.sh/checkout". safe_get(url) checks the
URL, never follows a redirect (a 3xx comes back as the answer) and checks the Location it got as well. Stdlib only."""
import urllib.error, urllib.parse, urllib.request

BLOCKED = ("/go/", "buy.polar.sh", "polar.sh/checkout")


def assert_safe_url(url):
    s = str(url or "")
    for _ in range(3):                      # %2F, double encoding
        s = urllib.parse.unquote(s)
    low = s.lower().replace("\\", "/")
    for b in BLOCKED:
        if b in low:
            raise ValueError("refused: a checkout URL (" + b + ") must never be fetched by QA")
    return url


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):
        return None


_OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}), _NoRedirect)


def safe_get(url, headers=None, timeout=30, opener=None):
    """GET without following redirects. Returns (status, body bytes, headers dict). A Location pointing at a checkout
    raises ValueError too, so the caller can never follow it by hand either."""
    assert_safe_url(url)
    req = urllib.request.Request(url, method="GET", headers=dict(headers or {}))
    try:
        with (opener or _OPENER).open(req, timeout=timeout) as r:
            status, body, hd = r.status, r.read(), dict(r.headers)
    except urllib.error.HTTPError as e:
        status, body, hd = e.code, e.read(), dict(e.headers)
    loc = hd.get("Location") or hd.get("location")
    if loc:
        assert_safe_url(urllib.parse.urljoin(url, loc))
    return status, body, hd
