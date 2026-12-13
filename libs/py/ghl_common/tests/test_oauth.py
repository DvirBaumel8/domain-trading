import io, unittest, urllib.error

from ghl_common import oauth
from ghl_common.tests.base import NoNetwork


class Fake:
    def __init__(self, *answers):
        self.answers, self.calls = list(answers), []

    def __call__(self, method, url, form=None, headers=None):
        self.calls.append((method, url, form, headers))
        a = self.answers.pop(0)
        if isinstance(a, Exception):
            raise a
        return a


GOOD = {"access_token": "a", "refresh_token": "r", "expires_in": 100}


class Helpers(unittest.TestCase):
    def test_tokens_ok_and_expiry(self):
        self.assertTrue(oauth.tokens_ok(GOOD))
        for bad in ({}, {"access_token": "a"}, {"access_token": "", "refresh_token": "r"}, {"access_token": 1, "refresh_token": "r"}):
            self.assertFalse(oauth.tokens_ok(bad))
        self.assertEqual(oauth.expires_at(GOOD, 1000), 1100)
        self.assertEqual(oauth.expires_at({"expires_in": "x"}, 1000), 1000)

    def test_refresh_rejected(self):
        self.assertTrue(oauth.refresh_rejected(400) and oauth.refresh_rejected(401))
        self.assertFalse(any(oauth.refresh_rejected(s) for s in (0, 408, 429, 500, 200)))


class Calls(unittest.TestCase):
    def test_token_call_merges_credentials_and_survives_network_errors(self):
        h = Fake((200, GOOD), OSError("down"))
        self.assertEqual(oauth.refresh(h, "cid", "sec", "R1", "Company"), (200, GOOD))
        m, url, form, _ = h.calls[0]
        self.assertEqual((m, url), ("POST", oauth.API + "/oauth/token"))
        self.assertEqual(form, {"client_id": "cid", "client_secret": "sec", "grant_type": "refresh_token", "refresh_token": "R1", "user_type": "Company"})
        self.assertEqual(oauth.exchange_code(h, "cid", "sec", "C", "https://x/cb"), (0, {}))

    def test_connect_location(self):
        h = Fake((201, GOOD), (403, {}), (200, {"access_token": "a"}))
        self.assertEqual(oauth.connect_location(h, "ct", "co", "loc"), GOOD)
        self.assertEqual(h.calls[0][2], {"companyId": "co", "locationId": "loc"})
        self.assertEqual(h.calls[0][3], {"Authorization": "Bearer ct"})
        for _ in range(2):
            with self.assertRaises(oauth.OAuthError):
                oauth.connect_location(h, "ct", "co", "loc")

    def test_installed_locations_and_location_info(self):
        h = Fake((200, {"locations": [{"_id": "a"}, {}, {"_id": "b"}]}), (500, {}), (200, {"location": {"name": "N"}}), (200, {"name": "M"}))
        self.assertEqual(oauth.installed_locations(h, "t", "co", "app"), ["a", "b"])
        self.assertIn("appId=app", h.calls[0][1])
        with self.assertRaises(oauth.OAuthError):
            oauth.installed_locations(h, "t", "co", "app")
        self.assertEqual(oauth.location_info(h, "t", "a/b"), (200, {"name": "N"}))
        self.assertIn("a%2Fb", h.calls[2][1])
        self.assertEqual(oauth.location_info(h, "t", "x")[1], {"name": "M"})


class Opener:
    def __init__(self, status, raw):
        self.status, self.raw, self.req = status, raw, None

    def open(self, req, timeout=None):
        self.req, self.timeout = req, timeout
        if self.status >= 400:
            raise urllib.error.HTTPError(req.full_url, self.status, "x", {}, io.BytesIO(self.raw))
        o = self

        class R:
            status = o.status
            def read(s): return o.raw
            def __enter__(s): return s
            def __exit__(s, *a): return False
        return R()


class MakeHttp(NoNetwork):
    def test_success_error_and_bad_body(self):
        op = Opener(200, b'{"a":1}')
        http = oauth.make_http("UA/1", opener=op)
        self.assertEqual(http("POST", "https://x/y", form={"k": "v"}, headers={"Authorization": "B"}), (200, {"a": 1}))
        self.assertEqual((op.timeout, op.req.get_header("User-agent"), op.req.get_header("Content-type")), (15, "UA/1", "application/x-www-form-urlencoded"))
        self.assertEqual(op.req.data, b"k=v")
        seen = []
        http = oauth.make_http("UA", opener=Opener(403, b"nope"), on_error=lambda *a: seen.append(a))
        self.assertEqual(http("GET", "https://x/y"), (403, {}))
        self.assertEqual(seen[0][2], 403)
        self.assertEqual(oauth.make_http("UA", opener=Opener(200, b"[1]"))("GET", "https://x"), (200, {}))

    def test_default_opener_does_not_follow_redirects(self):
        self.assertIsNone(oauth.NoRedirect().redirect_request())
