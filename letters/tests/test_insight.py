"""Counting visitors (`insight.py`, `seen.js`, `/stats`): what is kept, what is never kept, who may read it."""
import hashlib, http.client, json, os, sys, threading, unittest, uuid
from http.server import ThreadingHTTPServer
from urllib.parse import urlencode

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import app
import config
import insight
import journey
import stats
from tests.test_letters import GOOD

PHONE = "Mozilla/5.0 (iPhone; CPU iPhone OS 19_0 like Mac OS X) AppleWebKit/605 Version/19.0 Mobile/15E148 Safari/604.1"
WORD = "a-long-password-for-the-tests"


def seen(page="/cancel/gym", **more):
    return {"id": str(uuid.uuid4()), "p": page, "r": "www.google.com", "w": 390, "h": 800, "t": 1, "l": "en-US", "z": "America/Chicago",
            "s": 42, "d": 80, "f": {}, "c": [], "last": "", **more}


class Clock:
    t = 1_798_700_000

    def __call__(self):
        return self.t


class Counting(unittest.TestCase):
    def setUp(self):
        self.clock = Clock()
        self.it = app.insight.Insight(":memory:", ["/", "/cancel/gym"], ["to_name", "account"], ["certified"], self.clock)

    def view(self, address="203.0.113.7", agent=PHONE, **more):
        return self.it.view(json.dumps(seen(**more)), address, agent)

    def all_text(self):
        return json.dumps([self.it._run(f"SELECT * FROM {t}") for t in ("views", "steps", "salt")])

    def test_nothing_private_is_kept(self):
        self.view(f={"to_name": 5, "Dana Miller": 3}, last="secret words", page="/order/abcdefghijklmnopqrstuvwxyz123456", z="<b>", r="evil.example/path?mail=a@b.c")
        kept = self.all_text()
        for word in ("203.0.113.7", "iPhone OS", "Dana", "secret", "abcdefghijkl", "<b>", "evil", "a@b.c"):
            self.assertNotIn(word, kept)
        self.assertIn('"/order"', kept)

    def test_search_words_keep_letters_only(self):
        self.view(page="/", q="Refund 4111-1111 a@b.c", n=0)
        row = json.loads(self.it._run("SELECT data FROM views")[0][0])
        self.assertEqual((row["search"], row["hits"]), ("refund", 0))
        self.clock.t += 1
        self.assertEqual(self.it.report(1, {})["searches"], [{"words": "refund", "found": False, "times": 1}])

    def test_the_same_page_view_is_one_row_and_tomorrow_is_a_new_visitor(self):
        v = seen()
        for s in (2, 60):
            self.assertTrue(self.it.view(json.dumps({**v, "s": s}), "203.0.113.7", PHONE))
        rows = self.it._run("SELECT visitor, data FROM views")
        self.assertEqual((len(rows), json.loads(rows[0][1])["seconds"]), (1, 60))
        self.assertTrue(self.it.view(json.dumps({**v, "s": 61}), "198.51.100.9", PHONE))       # the phone moved from Wi-Fi to the network
        self.assertEqual(len({r[0] for r in self.it._run("SELECT visitor FROM views")}), 1)
        self.clock.t += 86400
        self.view()
        self.assertEqual(len({r[0] for r in self.it._run("SELECT visitor FROM views")}), 2)
        self.assertEqual(len(self.it._run("SELECT * FROM salt")), 1)

    def test_the_path_through_a_page_keeps_only_our_own_words(self):
        self.view(tr=[[1, "s", 0, 0], [5, "m", 500, 300], [9, "f", 0, 0, "account"], [30, "o", 1, 0, "account"], [31, "o", 1, 0, "Dana Miller"], [40, "x", 500, 900, "p, The short answer"], [50, "k", 2000, -4, "button: Continue"],
                      [51, "z", 1, 1], ["a", "k"], "junk", [60, "s", 0, 1200, "Dana Miller"]], ht=2000, h=800)
        self.assertNotIn("Dana", self.all_text() + json.dumps(self.it._run("SELECT * FROM trails")))
        self.clock.t += 1
        latest = self.it.report(1, {})
        self.assertEqual(latest["dead_clicks"], [{"page": "/cancel/gym", "where": "p, The short answer", "times": 1}])
        views = self.it.visit(latest["latest"][0]["visit"])
        self.assertEqual([(t, w) for t, w, _ in journey.story(views[0])], [(1, "f"), (3, "o"), (4, "x"), (5, "k"), (6, "s")])
        self.assertIn("100%", journey.story(views[0])[-1][2])
        page = journey.visit(views, 1, {"/cancel/gym"})
        self.assertIn("/cancel/gym", page)
        self.assertNotIn("/cancel/gym&quot;", journey.visit(views, 1, set()))                  # a page that is not public is never framed
        self.assertEqual(len(self.it.paths("/cancel/gym", True, 1)), 1)
        self.assertEqual(self.it.paths("/cancel/gym", False, 1), [])
        self.assertIn("data-replay", journey.click_map("/cancel/gym", True, self.it.paths("/cancel/gym", True, 1), 1, {"/cancel/gym"}))
        self.clock.t += insight.KEEP_TRAILS + 5
        self.it.forget()
        self.assertEqual(self.it._run("SELECT (SELECT COUNT(*) FROM trails), (SELECT COUNT(*) FROM views)")[0], (0, 1))

    def test_bots_floods_and_broken_answers_are_refused(self):
        self.assertFalse(self.view(agent="Googlebot/2.1"))
        self.assertFalse(self.view(agent=""))
        for raw in ("", "[]", "{", json.dumps({"id": "x"}), json.dumps(seen(s="x", d=None, f=[], c="x")).replace('"id"', '"no"')):
            self.assertFalse(self.it.view(raw, "a", PHONE), raw)
        self.assertTrue(self.view(s=-5, d=10 ** 9, f=[], c="x", w=None))
        self.assertLessEqual(sum(self.view(address="flood") for _ in range(insight.MAX_VISITOR + 20)), insight.MAX_VISITOR)

    def test_we_are_counted_apart_by_the_clock_of_the_browser(self):
        self.view(address="203.0.113.1", z="Asia/Jerusalem"); self.it.step("letter_made", "gym", "203.0.113.1", PHONE)
        self.view(address="203.0.113.2"); self.view(address="203.0.113.3", z="Europe/London")
        self.view(address="203.0.113.4", z="UTC"); self.view(address="203.0.113.5", z="Etc/Unknown"); self.view(address="203.0.113.3", z="UTC", f={"to_name": 3}, page="/")
        self.clock.t += 1
        r = self.it.report(1, {"/cancel/gym": "gym"})
        self.assertEqual((r["ours"], r["totals"]["visitors"], r["totals"]["in_us"]), ({"visitors": 1, "views": 1}, 2, 1))
        self.assertEqual((r["machines"], [x["place"] for x in r["latest"]]), ({"visitors": 2, "views": 2}, ["America/Chicago", "Europe/London"]))      # who touched a form is a person
        self.assertEqual([s["people"] for s in r["funnel"]], [2, 2, 0, 0, 0, 0])
        self.assertIn("הורדנו 1 מבקרים", stats.page("X", r))

    def test_the_report_follows_a_person_to_the_payment(self):
        self.view(page="/", us="hackceleration", c=["/cancel/gym"])
        self.view(f={"to_name": 9, "account": 30}, last="account", b=1)
        for name in ("letter_made", "pay_clicked", "paid"):
            self.it.step(name, "gym", "203.0.113.7", PHONE, service="certified")
        self.view(address="198.51.100.9", f={"account": 50}, last="account")
        self.it.step("bad_form", "gym", "198.51.100.9", PHONE, fields=["to_zip"])
        self.it.step("paid", "gym", "192.0.2.1", PHONE)                    # not counted: this browser never sent a view
        self.clock.t += 1
        r = self.it.report(7, {"/cancel/gym": "gym"}, [(self.clock.t - 5, "gym", "mailed", 1695)])
        self.assertEqual([s["people"] for s in r["funnel"]], [2, 2, 2, 1, 1, 1])
        self.assertEqual((r["totals"]["visitors"], r["totals"]["paid"], r["before"]["visitors"]), (2, 1, 0))
        self.assertEqual(r["letters"][0]["left_at"], {"account": 1})
        self.assertEqual({s["name"]: s["paid"] for s in r["sources"]}, {"hackceleration": 1, "google.com": 0})
        self.assertEqual((r["orders"]["cents"], r["form_errors"][0]["field"], r["places"][0]["name"]), (1695, "to_zip", "US"))
        self.assertIn("hackceleration", stats.page("X", r))
        self.clock.t += insight.KEEP + 5
        self.it.forget()
        self.assertEqual(self.it._run("SELECT COUNT(*) FROM views")[0][0], 0)
        self.assertIn("0%", stats.page("X", self.it.report(30, {})))


class Site(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cfg = config.Config({"LETTERS_DB": ":memory:", "LETTERS_STATS_SHA256": hashlib.sha256(WORD.encode()).hexdigest()})
        handler = type("H", (app.Handler,), {"svc": app.build(cfg), "seen": app.watch(cfg)})
        cls.handler = handler
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown(); cls.server.server_close()

    def ask(self, method, path, body=None, **headers):
        c = http.client.HTTPConnection("127.0.0.1", self.server.server_port, timeout=10)
        c.request(method, path, body, {"User-Agent": PHONE, **{k.replace("_", "-"): v for k, v in headers.items()}})
        r = c.getresponse()
        out = r.status, r.headers, r.read()
        c.close()
        return out

    def test_a_whole_visit_and_who_may_read_it(self):
        here = f"http://127.0.0.1:{self.server.server_port}"
        self.assertIn(b"/seen.js", self.ask("GET", "/")[2])
        self.assertEqual(self.ask("POST", "/seen", json.dumps(seen()), Origin="https://evil.example")[0], 204)
        self.assertEqual(self.handler.seen._run("SELECT COUNT(*) FROM views")[0][0], 0)
        self.ask("POST", "/seen", json.dumps(seen(f={"to_name": 3})), Origin=here)
        self.ask("POST", "/cancel/gym", urlencode({**GOOD, "to_zip": ""}))
        page = self.ask("POST", "/cancel/gym", urlencode(GOOD))[1]["Location"]
        self.ask("GET", self.ask("POST", page + "/pay")[1]["Location"].partition(str(self.server.server_port))[2] or page + "/paid")
        self.ask("GET", page + "/paid")
        self.assertEqual(self.ask("GET", "/stats")[0], 401)
        for bad in ("Bearer short", "Bearer " + "x" * 30, "Basic !!!", "Other " + WORD):
            self.assertEqual(self.ask("GET", "/stats", Authorization=bad)[0], 401)
        report = json.loads(self.ask("GET", "/stats?json=1&days=1", Authorization="Bearer " + WORD)[2])
        self.assertEqual([s["people"] for s in report["funnel"]], [1] * 6)
        self.assertEqual((report["orders"]["paid"], report["form_errors"][0]["field"]), (1, "to_zip"))
        status, headers, body = self.ask("GET", "/stats?days=abc", Authorization="Bearer " + WORD)
        self.assertEqual((status, headers["Cache-Control"]), (200, "no-store"))
        self.assertIn("שילמו".encode(), body)
        visit = report["latest"][0]["visit"]
        self.assertEqual(report["latest"][0]["steps"][0]["page"], "/cancel/gym")
        self.assertEqual(self.ask("GET", f"/stats?visit={visit}")[0], 401)
        for path, wanted in ((f"/stats?visit={visit}", 200), ("/stats?visit=" + "0" * 16, 404), ("/stats?map=/cancel/gym", 200), ("/stats?map=/nowhere", 200)):
            self.assertEqual(self.ask("GET", path, Authorization="Bearer " + WORD)[0], wanted, path)
        self.assertEqual([self.ask("GET", p)[1]["X-Frame-Options"] for p in ("/cancel/gym", page, "/stats")], ["SAMEORIGIN", "DENY", "DENY"])        # only our own site may frame a page, and never a customer's letter

    def test_a_broken_counter_never_stops_a_customer(self):
        was, self.handler.seen = self.handler.seen, object()
        try:
            self.assertEqual(self.ask("POST", "/cancel/gym", urlencode(GOOD))[0], 303)
            self.assertEqual(self.ask("POST", "/seen", "{}", Origin=f"http://127.0.0.1:{self.server.server_port}")[0], 204)
        finally:
            self.handler.seen = was

    def test_no_password_in_the_code_means_nobody(self):
        self.assertFalse(stats.allowed("Bearer " + WORD, ""))
        self.assertFalse(stats.allowed("", hashlib.sha256(b"").hexdigest()))
        self.assertFalse(stats.allowed("", ""))


if __name__ == "__main__":
    unittest.main()
