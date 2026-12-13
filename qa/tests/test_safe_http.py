"""`python3 -m unittest discover -s qa/tests` (stdlib only, no network): qa/lib/safe_http.py refuses every checkout URL
before a socket is opened, never follows a redirect, and refuses a Location that points at a checkout (INC-2026-12-13-01)."""
import socket
import sys
import unittest
import unittest.mock
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "lib"))
import safe_http  # noqa: E402

BAD = ("http://127.0.0.1:8900/go/payLinkCheck", "/go/payLinkCheck?ref=x", "https://buy.polar.sh/polar_cl_xxx",
       "https://BUY.POLAR.SH/polar_cl_xxx", "https://polar.sh/checkout/xxx", "http://127.0.0.1:8900/%2Fgo%2FpayLinkCheck",
       "http://127.0.0.1:8900/x/%252Fgo%252Fy", "http://127.0.0.1:8900\\go\\payLinkCheck")
GOOD = ("http://127.0.0.1:8900/", "http://127.0.0.1:8900/health", "http://127.0.0.1:8900/more.html", "https://polar.sh/",
        "http://127.0.0.1:8900/good/x")


class _Resp:
    def __init__(self, status, headers):
        self.status, self.headers = status, headers

    def read(self):
        return b""

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


class _Opener:
    def __init__(self, status, headers):
        self.r = _Resp(status, headers)

    def open(self, req, timeout=None):
        return self.r


class SafeHttp(unittest.TestCase):
    def test_refuses_checkout_urls_with_no_socket(self):
        with unittest.mock.patch.object(socket, "socket", side_effect=AssertionError("a socket was opened")), \
             unittest.mock.patch.object(socket, "create_connection", side_effect=AssertionError("a socket was opened")):
            for url in BAD:
                with self.assertRaises(ValueError, msg=url):
                    safe_http.safe_get(url)
                with self.assertRaises(ValueError, msg=url):
                    safe_http.assert_safe_url(url)

    def test_other_urls_pass_the_check(self):
        for url in GOOD:
            self.assertEqual(safe_http.assert_safe_url(url), url)

    def test_redirect_to_a_checkout_is_refused_and_never_followed(self):
        for loc in ("https://buy.polar.sh/polar_cl_xxx", "/go/payLinkCheck", "https://polar.sh/checkout/abc"):
            with self.assertRaises(ValueError, msg=loc):
                safe_http.safe_get("http://127.0.0.1:8900/x", opener=_Opener(302, {"Location": loc}))
        st, _, hd = safe_http.safe_get("http://127.0.0.1:8900/x", opener=_Opener(302, {"Location": "/home"}))
        self.assertEqual((st, hd["Location"]), (302, "/home"))      # returned, not followed

    def test_qa_call_uses_the_guard(self):
        import qa
        with self.assertRaises(ValueError):
            qa.call("GET", "http://127.0.0.1:8900/go/payLinkCheck")


if __name__ == "__main__":
    unittest.main()
