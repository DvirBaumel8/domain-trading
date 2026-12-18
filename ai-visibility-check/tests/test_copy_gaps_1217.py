"""CR-avc-copy-gaps-FIX-2026-12-17 acceptance: A3 no "you choose" on the built site, A4 no price on /reserve (that file
is tests/test_reserve.py), A6 one 4 Dec caveat on the home page, A7 the support email in every /city* and /ai-answers/*
footer and plain agency wording. Pages are served by the real server; no network."""
import glob, http.client, os, re, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.join(HERE, "..", "site")
sys.path.insert(0, SITE)
os.environ.setdefault("ORDERS_LOCAL_DIR", os.path.join(tempfile.mkdtemp(), "orders"))
import server, cities  # noqa: E402
from server_base import ServerCase  # noqa: E402


class CopyGaps(ServerCase):
    def get(self, path):
        c = http.client.HTTPConnection("127.0.0.1", self.port)
        c.request("GET", path, headers={"Host": "example.org", "X-Forwarded-Proto": "https"})
        r = c.getresponse(); body = r.read().decode(); c.close()
        return r.status, body

    def test_a3_no_choice_of_assistants_anywhere_on_the_site(self):
        for p in glob.glob(os.path.join(SITE, "**", "*.html"), recursive=True) + glob.glob(os.path.join(SITE, "*.py")):
            text = open(p, encoding="utf-8").read()
            for banned in ("assistants you choose", "subset you chose"):
                self.assertNotIn(banned, text, p)
        self.assertIn("A paid report checks ChatGPT, Gemini and Claude", self.get("/sample-report.html")[1])

    def test_a6_caveat_once_on_home(self):
        self.assertEqual(self.get("/")[1].count("Real sample report (run of 18 Dec 2026"), 1)

    def test_a7_city_and_answer_pages_carry_the_support_email(self):
        paths = ["/city"] + ["/city/" + s for s in sorted(cities.load_markets())[:3]] + \
                ["/ai-answers/" + os.path.basename(p)[:-5] for p in glob.glob(os.path.join(SITE, "data", "answer-index", "*.json"))]
        self.assertGreater(len(paths), 2)
        for p in paths:
            st, body = self.get(p)
            self.assertEqual(st, 200, p)
            foot = re.search(r"<footer>.*?</footer>", body, re.S).group(0)
            self.assertIn(f'<a href="mailto:{server.SUPPORT_EMAIL}">{server.SUPPORT_EMAIL}</a>', foot, p)
            self.assertNotIn("{{", foot, p)

    def test_a7_agency_wording(self):
        for name in ("agency.html", "agency-terms.html", "agency-thanks.html", "agency_web.py"):
            text = open(os.path.join(SITE, name), encoding="utf-8").read()
            self.assertNotIn("expire into money", text, name)
            self.assertIn("unused reports cannot be exchanged for money", text, name)
