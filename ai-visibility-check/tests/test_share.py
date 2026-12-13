"""CR-dist-2 (AVC shareable result and badge) behind AVC_SHARE. Acceptance 1 to 8. Offline, fake data, $0."""
import contextlib, hashlib, io, json, os, re, sqlite3, uuid, unittest
import xml.etree.ElementTree as ET
from html.parser import HTMLParser
import test_free_check as tf
import track_base as tb
import attrib, server, share, track

BIZ, CITY = "Marker Dental Co", "Boise, ID"


class ShareCase(tb.TrackCase):
    def setUp(self):
        super().setUp()
        share.reset(); attrib.reset()
        os.environ["AVC_SHARE"] = "1"
        server.JOBS.clear(); server.JOB_META.clear(); server.CHECK_LOG.clear()
        self.saved_clock = share.clock
        share.clock = lambda: self.now
        self.addCleanup(lambda: setattr(share, "clock", self.saved_clock))
        self.addCleanup(share.reset)

    def job(self, status="done", named_in=3, answers=5, business=BIZ, city=CITY):
        j = str(uuid.uuid4())
        server.JOBS[j] = {"status": status, "named_in": named_in, "answers": answers}
        server.JOB_META[j] = {"ip": "x", "started": server.clock(), "finished": server.clock()}
        if status == "done":
            share.remember(j, business, city, "dentist", named_in, answers, "model-memory", "13 Dec 2026")
        return j

    def post(self, body, ip="203.0.113.9"):
        st, data, hd = self.raw("POST", "/api/share", json.dumps(body).encode(),
                                {"Content-Type": "application/json", "X-Forwarded-For": ip})
        return st, json.loads(data), hd

    def make(self, **kw):
        st, obj, _ = self.post({"id": self.job(**kw), "confirm": True})
        self.assertEqual(st, 200, obj)
        return obj

    def sid(self, obj):
        return obj["url"].rsplit("/", 1)[1]

    def files(self):
        d = os.path.join(server.LOCAL_ORDERS, "shares")
        return sorted(os.listdir(d)) if os.path.isdir(d) else []


# ---------------------------------------------------------------- 1. switch off
class FlagOff(ShareCase):
    def test_routes_are_the_unknown_404_and_no_button(self):
        j = self.job()
        os.environ.pop("AVC_SHARE")
        unknown = self.raw("GET", "/no-such-path")
        for method, path, body in (("POST", "/api/share", json.dumps({"id": j, "confirm": True}).encode()),
                                   ("GET", "/s/abcdefghijk", b""), ("GET", "/s/abcdefghijk/badge.svg", b""),
                                   ("DELETE", "/api/share/abcdefghijk", b""), ("GET", "/assets/share.js", b"")):
            st, data, hd = self.raw(method, path, body, {"Content-Type": "application/json"})
            self.assertEqual((st, data), unknown[:2], path)
        st, js, _ = self.raw("GET", "/assets/app.js")
        self.assertEqual(st, 200)
        self.assertNotIn(b"share", js.lower())
        self.assertNotIn("share", server.health())     # the flag-off health pin stays byte-equal
        self.assertEqual(self.files(), [])
        st, page, _ = self.raw("GET", "/privacy.html")
        self.assertNotIn(b"Public result link", page)

    def test_remember_keeps_nothing_when_off(self):
        os.environ.pop("AVC_SHARE")
        share.remember("j", BIZ, CITY, "dentist", 1, 1, "model-memory", "x")
        self.assertEqual(share.PUBLIC, {})


class FlagOn(ShareCase):
    def test_health_and_script_and_legal_pages(self):
        self.assertIs(server.health()["share"], True)
        st, js, _ = self.raw("GET", "/assets/app.js")
        self.assertIn(share.BOX_TEXT.encode(), js)
        self.assertIn(b'checkbox" class="share-ok">', js)          # unticked by default
        self.assertNotIn(b"checked>", js)
        st, page, _ = self.raw("GET", "/privacy.html")
        self.assertIn(b"Public result link", page)
        st, page, _ = self.raw("GET", "/terms.html")
        self.assertIn(b"make a public link to a free result", page)


# ---------------------------------------------------------------- 2. gate
class Gate(ShareCase):
    def test_each_refusal_writes_nothing(self):
        cases = [({"id": self.job(status="partial"), "confirm": True}, 404),
                 ({"id": self.job(status="failed"), "confirm": True}, 404),
                 ({"id": self.job(status="unavailable"), "confirm": True}, 404),
                 ({"id": str(uuid.uuid4()), "confirm": True}, 404),                   # expired / unknown
                 ({"id": self.job(named_in=0), "confirm": True}, 409),
                 ({"id": self.job()}, 400), ({"id": self.job(), "confirm": False}, 400),
                 ({"id": self.job(), "confirm": "true"}, 400), ({"id": self.job(), "confirm": 1}, 400),
                 ({"id": self.job(business="<script>x</script>"), "confirm": True}, 422),
                 ({"id": self.job(business='Acme"onload=x'), "confirm": True}, 422),
                 ({"id": self.job(business="Acme</svg>"), "confirm": True}, 422)]
        for body, code in cases:
            st, obj, _ = self.post(body)
            self.assertEqual(st, code, (body, obj))
        self.assertEqual(self.files(), [])

    def test_partial_job_with_stale_public_entry_is_refused(self):
        j = self.job()
        server.JOBS[j]["status"] = "partial"
        self.assertEqual(self.post({"id": j, "confirm": True})[0], 409)

    def test_deny_list(self):
        deny = os.path.join(self.tmp, "deny.txt")
        with open(deny, "w") as fh:
            fh.write("# comment\nmarker dental\n")
        saved = share.DENY_FILE; share.DENY_FILE = deny
        self.addCleanup(lambda: setattr(share, "DENY_FILE", saved))
        self.assertEqual(self.post({"id": self.job(), "confirm": True})[0], 422)
        self.assertEqual(self.files(), [])

    def test_sixth_from_one_address_and_global_cap(self):
        for _ in range(5):
            self.make()
        st, _, _ = self.post({"id": self.job(), "confirm": True})
        self.assertEqual(st, 429)
        self.assertEqual(len(self.files()), 5)
        self.assertEqual(self.post({"id": self.job(), "confirm": True}, ip="198.51.100.7")[0], 200)
        os.environ["AVC_SHARE_MAX"] = "6"
        self.assertEqual(self.post({"id": self.job(), "confirm": True}, ip="198.51.100.8")[0], 429)
        self.assertEqual(len(self.files()), 6)


# ---------------------------------------------------------------- 3. privacy contract
class Privacy(ShareCase):
    def test_record_page_badge_and_headers_carry_nothing_private(self):
        j = self.job()
        server.JOBS[j].update({"names": {"names": [{"name": "Other Smiles"}]}, "citations": [{"url": "https://cite.example/x"}]})
        st, obj, hd = self.post({"id": j, "confirm": True, "ref": "x-secret", "email": "a@b.example"})
        self.assertEqual(st, 200)
        self.assertEqual(sorted(obj), ["badge_html", "badge_md", "delete_token", "url"])
        sid = self.sid(obj)
        self.assertRegex(sid, r"^[A-Za-z0-9_-]{11}$")
        rec = json.load(open(os.path.join(server.LOCAL_ORDERS, "shares", sid + ".json")))
        self.assertEqual(sorted(rec), sorted(share.FIELDS))
        self.assertEqual(rec["delete_sha256"], hashlib.sha256(obj["delete_token"].encode()).hexdigest())
        st, page, ph = self.raw("GET", "/s/" + sid)
        st2, svg, sh = self.raw("GET", "/s/" + sid + "/badge.svg")
        blob = (json.dumps(rec) + page.decode() + svg.decode() + json.dumps(ph) + json.dumps(sh)).lower()
        for bad in ("203.0.113.9", "a@b.example", "x-secret", "other smiles", "cite.example", j, obj["delete_token"].lower(),
                    "leads/", "order"):
            self.assertNotIn(bad.lower(), blob, bad)
        for root, _, names in os.walk(self.tmp):
            for n in names:
                with open(os.path.join(root, n), "rb") as fh:
                    self.assertNotIn(obj["delete_token"].encode(), fh.read(), n)


# ---------------------------------------------------------------- 4. escaping
class Escaping(ShareCase):
    def test_page_escapes_if_bad_text_ever_passes(self):
        rec = {"id": "abcdefghijk", "business": "<script>alert(1)</script>", "city": '"onload=x', "niche_label": "</svg>",
               "named_in": 1, "answers": 2, "method": "web-search", "data_date": "<b>", "created": "", "delete_sha256": ""}
        page = share.page(rec, "help@example.com").decode()
        for raw in ("<script>", '"onload', "</svg>", "<b>"):
            self.assertNotIn(raw, page)

    def test_svg_is_well_formed_for_the_largest_input(self):
        ET.fromstring(share.badge(10 ** 6, 10 ** 6))
        rec = self.make(business="A" * 80)
        st, svg, _ = self.raw("GET", "/s/" + self.sid(rec) + "/badge.svg")
        root = ET.fromstring(svg)
        self.assertEqual((root.get("width"), root.get("height")), ("260", "28"))
        self.assertNotIn(b"AAAA", svg)


# ---------------------------------------------------------------- 5. headers
class Headers(ShareCase):
    def test_page_and_badge_headers(self):
        sid = self.sid(self.make())
        st, page, h = self.raw("GET", "/s/" + sid)
        self.assertEqual(st, 200)
        self.assertEqual((h["X-Robots-Tag"], h["Cache-Control"], h["Referrer-Policy"]),
                         ("noindex, nofollow", "public, max-age=300", "strict-origin-when-cross-origin"))
        text = re.sub(r"<[^>]+>", "", page.decode())
        self.assertIn(f"{BIZ}, {CITY}: named in 3 of 5 AI answers to local dentist questions on 13 Dec 2026.", text)
        self.assertIn("AI output, not verified, and not an endorsement.", text)
        self.assertIn("no web search", text)
        self.assertIn("/?utm_source=shared_result&amp;utm_medium=page", page.decode())
        st, svg, h = self.raw("GET", "/s/" + sid + "/badge.svg")
        self.assertEqual((h["Content-Type"], h["Cache-Control"], h["X-Content-Type-Options"], h["Content-Security-Policy"]),
                         ("image/svg+xml", "public, max-age=3600", "nosniff", "default-src 'none'; style-src 'unsafe-inline'"))
        st, sm, _ = self.raw("GET", "/sitemap.xml")
        self.assertNotIn(b"/s/", sm)

    def test_unknown_badge_is_404_never_a_generic_badge(self):
        st, data, h = self.raw("GET", "/s/abcdefghijk/badge.svg")
        self.assertEqual(st, 404)
        self.assertNotIn("svg", h["Content-Type"])


# ---------------------------------------------------------------- 6. delete and TTL
class Delete(ShareCase):
    def test_owner_wrong_token_operator_and_ttl(self):
        a, b, c = self.make(), self.make(), self.make()
        st, _, _ = self.raw("DELETE", "/api/share/" + self.sid(a), headers={"Authorization": "Bearer " + b["delete_token"]})
        self.assertEqual(st, 404)
        st, _, _ = self.raw("DELETE", "/api/share/" + self.sid(a), headers={"Authorization": "Bearer " + a["delete_token"]})
        self.assertEqual(st, 200)
        self.assertEqual(self.raw("GET", "/s/" + self.sid(a))[0], 404)
        st, _, _ = self.raw("DELETE", "/api/share/" + self.sid(b), headers={"Authorization": "Bearer " + tb.TOKEN})
        self.assertEqual(st, 200)
        self.assertEqual(self.files(), [self.sid(c) + ".json"])
        self.now += 91 * 86400
        self.assertEqual(self.raw("GET", "/s/" + self.sid(c))[0], 410)
        self.assertEqual(self.raw("GET", "/s/" + self.sid(c) + "/badge.svg")[0], 410)
        server.maintenance_tick()
        self.assertEqual(self.files(), [])
        self.assertEqual(self.raw("GET", "/s/" + self.sid(c))[0], 404)

    def test_compare_is_constant_time(self):
        import inspect
        self.assertIn("hmac.compare_digest", inspect.getsource(share.delete))


# ---------------------------------------------------------------- 7. counting
class Counting(ShareCase):
    def rows(self):
        con = sqlite3.connect(track.db_path())
        try:
            return {(k, h): n for k, h, n in con.execute("SELECT kind, host, n FROM share_counts")}
        finally:
            con.close()

    def test_bot_adds_nothing_browser_adds_one_and_host(self):
        sid = self.sid(self.make())
        self.raw("GET", "/s/" + sid + "/badge.svg", headers={"User-Agent": "Googlebot/2.1", "Referer": "https://blog.example/p"})
        self.assertEqual(self.rows().get(("badge_load", ""), 0), 0)
        self.raw("GET", "/s/" + sid + "/badge.svg", headers={"Referer": "https://Blog.Example/post?q=1"})
        self.raw("GET", "/s/" + sid)
        r = self.rows()
        self.assertEqual((r[("share_create", "")], r[("badge_load", "")], r[("host", "blog.example")], r[("share_view", "")]),
                         (1, 1, 1, 1))
        st, obj, _ = self.stats("by=share")
        self.assertEqual(st, 200)
        self.assertEqual(obj["days"][0]["hosts"], {"blog.example": 1})
        self.assertIn("upper bound", obj["note"])

    def test_host_cap(self):
        saved = share.HOSTS_PER_DAY; share.HOSTS_PER_DAY = 2
        self.addCleanup(lambda: setattr(share, "HOSTS_PER_DAY", saved))
        sid = self.sid(self.make())
        for h in ("a.example", "b.example", "c.example", "a.example"):
            self.raw("GET", "/s/" + sid + "/badge.svg", headers={"Referer": f"https://{h}/"})
        r = self.rows()
        self.assertEqual((r[("host", "a.example")], r[("host", "b.example")], r[("host", "other")]), (2, 1, 1))

    def test_badge_landing_is_channel_badge(self):
        os.environ["AVC_ATTRIB"] = "1"
        self.raw("POST", "/api/t", json.dumps({"k": "view", "p": "/", "ref": "", "ft": "|badge|embed|/"}).encode(),
                 {"Content-Type": "application/json"})
        chans = {k[1] for k in attrib.merged("2000-01-01", "2100-01-01")[0]}
        self.assertIn("badge", chans)


# ---------------------------------------------------------------- 8. snippets
class Snippets(ShareCase):
    def test_html_and_markdown(self):
        obj = self.make()
        sid = self.sid(obj)
        link = "https://check.answertrackerai.com/?utm_source=badge&utm_medium=embed"
        alt = "AI Visibility Score — AnswerTrackerAI: named in 3 of 5 AI answers"
        got = []

        class P(HTMLParser):
            def handle_starttag(self, tag, attrs):
                got.append((tag, dict(attrs)))
        P().feed(obj["badge_html"])
        self.assertEqual(got[0], ("a", {"href": link}))
        self.assertEqual(got[1][1], {"src": f"https://check.answertrackerai.com/s/{sid}/badge.svg", "alt": alt,
                                     "width": "260", "height": "28"})
        self.assertEqual(obj["badge_md"], f"[![{alt}](https://check.answertrackerai.com/s/{sid}/badge.svg)]({link})")
        for s in (obj["badge_html"], obj["badge_md"]):
            self.assertNotIn("Marker", s)


# ---------------------------------------------------------------- free_job keeps the public fields
class FromFreeJob(tf.Base):
    def setUp(self):
        super().setUp()
        share.reset(); os.environ["AVC_SHARE"] = "1"
        self.addCleanup(share.reset); self.addCleanup(os.environ.pop, "AVC_SHARE", None)

    def test_done_check_is_remembered_without_names_or_citations(self):
        r, _ = self.free(["1. **Zed Co**\n2. **Beta Smiles**"], niche="dentist", jid="abcdef12-1111")
        self.assertEqual(r["status"], "done")
        pub = share.PUBLIC["abcdef12-1111"]
        self.assertEqual(sorted(pub), ["answers", "business", "city", "data_date", "method", "named_in", "niche_label"])
        self.assertEqual((pub["business"], pub["niche_label"], pub["named_in"]), ("Zed Co", "dentist", 1))

    def test_partial_is_not_remembered(self):
        with contextlib.redirect_stderr(io.StringIO()):
            self.free(["!timeout"] * 8, jid="abcdef12-2222")
        self.assertNotIn("abcdef12-2222", share.PUBLIC)


if __name__ == "__main__":
    unittest.main()
