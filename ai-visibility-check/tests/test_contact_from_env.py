"""The business address and support email come only from AVC_BUSINESS_ADDRESS / AVC_SUPPORT_EMAIL; unset pages still render."""
import os, pathlib, subprocess, sys, unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "site"))
sys.path.insert(0, str(ROOT / "engine"))
import server  # noqa: E402


class ContactFromEnv(unittest.TestCase):
    def test_no_default_in_code(self):
        env = {k: v for k, v in os.environ.items() if not k.startswith("AVC_")}
        out = subprocess.run([sys.executable, "-c", "import site_config as c; print(repr((c.BUSINESS_ADDRESS, c.SUPPORT_EMAIL)))"],
                             cwd=str(ROOT / "site"), env=env, capture_output=True, text=True).stdout.strip()
        self.assertEqual(out, "('', '')")

    def test_unset_pages_render_without_tokens_or_broken_mail_links(self):
        saved = (server.SUPPORT_EMAIL, server.BUSINESS_ADDRESS)
        server.SUPPORT_EMAIL = server.BUSINESS_ADDRESS = ""
        try:
            for n in ("terms.html", "privacy.html", "refunds.html", "agency.html", "thanks.html"):
                page = server.render_page((ROOT / "site" / n).read_bytes()).decode()
                self.assertNotIn("{{", page, n)
                self.assertNotIn('href="mailto:{{', page, n)
                self.assertNotRegex(page, r'href="mailto:[^"]*@', n)
                self.assertIn("via the support form", page, n) if n in ("terms.html", "refunds.html") else None
        finally:
            server.SUPPORT_EMAIL, server.BUSINESS_ADDRESS = saved

    def test_health_says_whether_contact_is_configured(self):
        self.assertIs(server.health()["contact_configured"], True)
        saved = server.SUPPORT_EMAIL
        server.SUPPORT_EMAIL = ""
        try:
            self.assertIs(server.health()["contact_configured"], False)
        finally:
            server.SUPPORT_EMAIL = saved


if __name__ == "__main__":
    unittest.main()
