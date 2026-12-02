import os, sys, unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from tests.test_base import Base
import app

PATHS = ("/privacy", "/terms", "/support")
PUB_PLACE = "PUBLISHER_NAME_PLACEHOLDER"
MAIL_PLACE = "SUPPORT_EMAIL_PLACEHOLDER"


def body(path):
    status, payload = app.ROUTES[("GET", path)](None)
    return status, payload.body.decode()


class TestLegalEnv(Base):
    def test_env_values_appear_and_placeholders_do_not(self):
        os.environ["GHL_PUBLISHER_NAME"] = "Example Publisher Ltd"
        os.environ["GHL_SUPPORT_EMAIL"] = "support@example.com"
        for p in PATHS:
            st, t = body(p)
            self.assertEqual(st, 200, p)
            self.assertIn("Example Publisher Ltd", t, p)
            self.assertIn("support@example.com", t, p)
            self.assertNotIn(PUB_PLACE, t, p)
            self.assertNotIn(MAIL_PLACE, t, p)

    def test_publisher_is_html_escaped(self):
        os.environ["GHL_PUBLISHER_NAME"] = "<b>x</b> & Co"
        os.environ["GHL_SUPPORT_EMAIL"] = "a@b.c"
        for p in PATHS:
            t = body(p)[1]
            self.assertIn("&lt;b&gt;x&lt;/b&gt; &amp; Co", t, p)
            self.assertNotIn("<b>x</b>", t, p)

    def test_unset_env_shows_placeholders(self):
        os.environ.pop("GHL_PUBLISHER_NAME", None)
        os.environ.pop("GHL_SUPPORT_EMAIL", None)
        for p in PATHS:
            t = body(p)[1]
            self.assertIn(PUB_PLACE, t, p)
            self.assertIn(MAIL_PLACE, t, p)


if __name__ == "__main__":
    unittest.main()
