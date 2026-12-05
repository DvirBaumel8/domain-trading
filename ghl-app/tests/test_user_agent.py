import io, logging, os, sys, unittest, urllib.error
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import config  # noqa: E402
import oauth  # noqa: E402
from test_base import Base  # noqa: E402


class _Resp:
    status = 200

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def read(self):
        return b"{}"


class UserAgent(Base):
    def test_token_request_sends_honest_user_agent(self):
        seen = {}

        def fake(req, timeout=None):
            seen["ua"] = req.get_header("User-agent")
            return _Resp()
        with mock.patch("urllib.request.urlopen", fake):
            oauth._http("POST", oauth.API + "/oauth/token", form={"a": "b"})
        self.assertEqual(seen["ua"], config.USER_AGENT)
        self.assertTrue(seen["ua"].startswith("AIVisibilityTracker/"))
        self.assertNotIn("urllib", seen["ua"].lower())

    def test_failure_logs_status_and_snippet_without_secret(self):
        secret = "s3cret-value"
        os.environ["GHL_CLIENT_SECRET"] = secret
        self.addCleanup(os.environ.pop, "GHL_CLIENT_SECRET", None)
        body = f"error code: 1010 {secret}".encode()

        def boom(req, timeout=None):
            raise urllib.error.HTTPError(req.full_url, 403, "Forbidden", {}, io.BytesIO(body))
        with mock.patch("urllib.request.urlopen", boom), self.assertLogs("ghl.oauth", "WARNING") as cm:
            status, _ = oauth._http("POST", oauth.API + "/oauth/token", form={})
        self.assertEqual(status, 403)
        out = "\n".join(cm.output)
        self.assertIn("403", out)
        self.assertIn("1010", out)
        self.assertNotIn(secret, out)


if __name__ == "__main__":
    unittest.main()
