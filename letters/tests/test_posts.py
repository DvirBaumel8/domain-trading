"""From a post on a network to a sale: the short addresses, the views, and the report."""
import datetime, json, pathlib, sys, tempfile, unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "quality"))
import app, config, insight, letter, post_views, posts, stats  # noqa: E402
from store import Store  # noqa: E402

HEAD = ",".join(posts.COLUMNS) + "\n"
PHONE = "Mozilla/5.0 (iPhone; CPU iPhone OS 19_0 like Mac OS X) Safari/605.1"
FEED = """<feed xmlns:yt="http://www.youtube.com/xml/schemas/2015" xmlns:media="http://search.yahoo.com/mrss/" xmlns="http://www.w3.org/2005/Atom">
<entry><yt:videoId>AAAAAAAAAAA</yt:videoId><title>Planet</title><media:group><media:description>Go to https://letterheron.com/planet1 today</media:description>
<media:community><media:starRating count="7" average="5.00"/><media:statistics views="840"/></media:community></media:group></entry>
<entry><yt:videoId>BBBBBBBBBBB</yt:videoId><title>No address</title><media:group><media:description>Hi</media:description><media:community><media:statistics views="12"/></media:community></media:group></entry>
<entry><yt:videoId>CCCCCCCCCCC</yt:videoId><title>x</title></entry></feed>"""


class Posts(unittest.TestCase):
    def setUp(self):
        self.now = 1798800000
        self.it = insight.Insight(":memory:", ["/", "/cancel/planet-fitness"], ["to_name"], ["certified"], lambda: self.now)
        self.n = 0

    def visit(self, address, agent=PHONE, **more):
        self.n += 1
        self.assertTrue(self.it.view(json.dumps({"id": f"00000000-0000-4000-8000-{self.n:012d}", "p": "/cancel/planet-fitness", "z": "America/Chicago", "s": 12, **more}), address, agent))

    def test_every_address_is_its_own_and_leads_to_a_page_that_is_there(self):
        cfg = config.Config({"LETTERS_OFFER": "plain"})
        pages = {*app.SIMPLE, *app.guides.SUBJECTS, *(p for p, k in letter.PATHS.items() if k in letter.open_kinds(cfg))}
        self.assertEqual(len(posts.WAYS), len(posts.POSTS) * 4)
        for short, way in posts.WAYS.items():
            self.assertRegex(short, r"^/[a-z]{3,9}[1-3]?$")
            self.assertIn(way.partition("?")[0], pages)
            self.assertNotIn(short, pages | set(app.MOVED))
            if "#" in way:                                                              # the letter starts where the link says
                self.assertIn(f'id="{way.partition("#")[2]}"', app.pages.form(cfg, letter.PATHS[way.partition("?")[0]], {}, {}))
        clips = json.loads((pathlib.Path(posts.__file__).parent / "clips" / "clips.json").read_text())
        for c in clips:
            self.assertIn(c["name"], posts.POSTS)
            self.assertEqual(c["scenes"][-1]["big"], "letterheron.com/")           # make.mjs writes the address of each network here

    def test_a_person_from_a_post_is_followed_to_the_money_also_days_later(self):
        self.visit("1.1.1.1", us="youtube", um="post", uc="planet-fitness", f={"to_name": 4})
        self.visit("1.1.1.1", p="/")
        self.assertEqual(self.it.came("1.1.1.1", PHONE), "youtube/planet-fitness")
        self.it.step("letter_made", "gym", "1.1.1.1", PHONE, service="certified"); self.it.step("pay_clicked", "gym", "1.1.1.1", PHONE)
        self.visit("2.2.2.2", us="instagram")                                       # the link in our profile
        self.visit("3.3.3.3", agent=PHONE + " Instagram 300", r="l.instagram.com")   # opened inside the app, no mark
        self.visit("4.4.4.4", us="video", uc="aarp")                                # typed the address without its number
        self.visit("5.5.5.5", us="youtube", uc="made-up")
        self.visit("6.6.6.6", r="www.google.com")
        self.assertEqual([self.it.came(f"{n}.{n}.{n}.{n}", PHONE) for n in (2, 4, 5, 6, 9)], ["instagram", "video/aarp", "youtube", "google.com", ""])
        self.now += 1
        orders = [(self.now - 5, "gym", "mailed", 1195, "youtube/planet-fitness", ""), (self.now - 5, "gym", "mailed", 1195, "youtube/planet-fitness", "first"), (self.now - 5, "gym", "mailed", 395, "", "")]
        views = posts.read(HEAD + "2026-12-20,youtube,planet-fitness,100,1,0,\n2027-01-01,youtube,planet-fitness,840,7,0,https://www.youtube.com/watch?v=AAAAAAAAAAA\n2027-01-01,tiktok,aarp,50,0,0,\n")
        r = self.it.report(7, {"/cancel/planet-fitness": "gym"}, orders, views)
        net = {x["network"]: x for x in r["networks"]}
        self.assertEqual({k: net["youtube"][k] for k in ("views", "views_in_all", "visitors", "paid", "cents")},
                         {"views": 740, "views_in_all": 840, "visitors": 2, "paid": 1, "cents": 2390})
        self.assertEqual((net["instagram"]["visitors"], net["tiktok"]["views"], net["tiktok"]["visitors"]), (2, 50, 0))
        self.assertEqual([(x["network"], x["post"], x["visitors"], x["paid"]) for x in r["posts"]], [("youtube", "planet-fitness", 1, 1), ("video", "aarp", 1, 0), ("tiktok", "aarp", 0, 0)])
        self.assertEqual(r["came"], {"youtube/planet-fitness": 1, "unknown": 1})
        page = stats.page("X", r)
        for words in ("הרשתות: צפו, נכנסו, קנו", "740", "https://www.youtube.com/watch?v=AAAAAAAAAAA"):
            self.assertIn(words, page)
        self.assertIn("לא נספר", page)
        self.assertEqual(self.it.report(1, {})["networks"][0]["views"], 0)

    def test_the_views_file_says_which_row_is_wrong(self):
        good = "2027-01-02,tiktok,aarp,12,0,0,https://www.tiktok.com/@letter.heron/video/7"
        self.assertEqual(posts.read(posts.write(posts.read(HEAD + good))), posts.read(HEAD + good))
        for bad in (good.replace("12", "1.2K"), good.replace("aarp", "other"), good.replace("tiktok,", "x,"), good.replace("https", "javascript"), good + ",1", "2027-01-02,tiktok"):
            with self.assertRaisesRegex(ValueError, "line 2"):
                posts.read(HEAD + bad)

    def test_the_site_keeps_the_last_numbers_when_the_file_is_away(self):
        clock = [1000]
        with tempfile.TemporaryDirectory() as d:
            f = pathlib.Path(d) / "v.csv"
            f.write_text(HEAD + "2027-01-02,tiktok,aarp,12,0,0,\n")
            views = posts.Views(f.as_uri(), lambda: clock[0])
            self.assertEqual(len(views.rows()), 1)
            f.unlink(); clock[0] += 601
            self.assertEqual(len(views.rows()), 1)
        self.assertEqual(posts.Views("").rows(), {})

    def test_the_daily_count_reads_youtube_and_what_was_handed_in(self):
        was, posts.CHANNEL = posts.CHANNEL, "UCx"
        self.addCleanup(setattr, posts, "CHANNEL", was)
        with tempfile.TemporaryDirectory() as d:
            given, kept = pathlib.Path(d) / "given.csv", pathlib.Path(d) / "log" / "views.csv"
            given.write_text(HEAD + "2027-01-02,instagram,aarp,30,1,0,\n2027-01-02,youtube,aarp,1,0,0,https://www.youtube.com/shorts/BBBBBBBBBBB\n")
            post_views.main(given, kept, lambda url: FEED, datetime.date(2027, 1, 2))
            rows = posts.read(kept.read_text())
            self.assertEqual({k[1:]: v[0] for k, v in rows.items()}, {("instagram", "aarp"): 30, ("youtube", "aarp"): 12, ("youtube", "planet-fitness"): 840})

            def away(url):
                raise OSError
            post_views.main(given, kept, away, datetime.date(2027, 1, 3))
            self.assertEqual(len(posts.read(kept.read_text())), 3)

    def test_an_old_orders_file_gets_the_new_columns(self):
        import sqlite3
        with tempfile.TemporaryDirectory() as d:
            db = sqlite3.connect(f"{d}/o.db")
            db.execute("CREATE TABLE orders (id TEXT PRIMARY KEY, link TEXT UNIQUE NOT NULL, kind TEXT NOT NULL, service TEXT NOT NULL, cents INTEGER NOT NULL, details TEXT NOT NULL, status TEXT NOT NULL, payment_id TEXT NOT NULL DEFAULT '', result TEXT NOT NULL DEFAULT '{}', created INTEGER NOT NULL, changed INTEGER NOT NULL, sent_at INTEGER NOT NULL DEFAULT 0)")
            db.execute("INSERT INTO orders (id, link, kind, service, cents, details, status, created, changed) VALUES ('a','b','gym','certified',1195,'{}','mailed',5,5)"); db.commit(); db.close()
            s = Store(f"{d}/o.db")
            self.assertEqual(s.sold(0), [(5, "gym", "mailed", 1195, "", "")])


if __name__ == "__main__":
    unittest.main()
