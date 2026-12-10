"""CR-LEGAL-LINKS-GHL part R: /terms /privacy /refunds /faq -> 301 to /<name>.html. Loopback only, no network."""
import http.client, io, os, sys, unittest
import contextlib
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "site"))
import legal_links
import track_base
import server

NAMES = ("terms", "privacy", "refunds", "faq")
# Pinned from the merge base (37ed834): GET of each answered 404, application/json, {"error": "not found"}.
UNMATCHED = ("//terms", "/terms//", "/terms.htm", "/Terms", "/terms/x", "/thanks", "/agency", "/nope")
BASE_404 = (404, "application/json", b'{"error": "not found"}')
ORIGIN = "https://x.example"


class Unit(unittest.TestCase):
    def test_matches(self):
        for n in NAMES:
            self.assertEqual(legal_links.location("/" + n), f"/{n}.html")
            self.assertEqual(legal_links.location("/" + n + "/"), f"/{n}.html")

    def test_query(self):
        for raw, want in (("/terms?ref=abc", "/terms.html?ref=abc"), ("/terms/?ref=a", "/terms.html?ref=a"),
                          ("/faq?", "/faq.html?"), ("/terms?a#b", "/terms.html?a"), ("/terms#b", "/terms.html")):
            self.assertEqual(legal_links.location(raw), want, raw)

    def test_not_matched(self):
        for raw in UNMATCHED + ("", "/", "/terms/x?y", "/terms.html", "/terms%2F", "/%74erms"):
            self.assertIsNone(legal_links.location(raw), raw)

    def test_hostile_query_is_printable_ascii(self):
        loc = legal_links.location('/terms?a=é b%<">\r\nX: 1&c= ')
        self.assertTrue(loc.startswith("/terms.html?"))
        self.assertTrue(all(32 < ord(c) < 127 for c in loc), loc)
        self.assertNotIn("\r", loc); self.assertNotIn("\n", loc)

    def test_module_is_pure(self):
        src = open(os.path.join(os.path.dirname(HERE), "site", "legal_links.py")).read()
        imports = [l.strip() for l in src.splitlines() if l.startswith(("import ", "from "))]
        self.assertEqual(imports, ["import urllib.parse"])


class Wire(track_base.TrackCase):
    def get(self, method, target):
        c = http.client.HTTPConnection("127.0.0.1", self.port)
        c.request(method, target)
        r = c.getresponse(); body = r.read(); out = (r.status, r.getheaders(), body)
        c.close()
        self.done.get(timeout=10)
        return out

    def hdr(self, hs, k):
        return [v for n, v in hs if n.lower() == k.lower()]

    def test_table(self):
        for n in NAMES:
            for suffix in ("", "/"):
                for m in ("GET", "HEAD"):
                    s, hs, body = self.get(m, "/" + n + suffix)
                    w = (m, n, suffix)
                    self.assertEqual(s, 301, w)
                    self.assertEqual(self.hdr(hs, "Location"), [f"/{n}.html"], w)
                    self.assertEqual(self.hdr(hs, "Content-Length"), ["0"], w)
                    self.assertEqual(self.hdr(hs, "Cache-Control"), ["public, max-age=3600"], w)
                    self.assertEqual(body, b"", w)

    def test_query_matches_redirect_to(self):
        for target in ("/terms?ref=abc", "/terms/?ref=a", "/faq?", "/terms?a#b", "/terms?q=a%20b%25<\"&x=1;y"):
            os.environ["AIVIS_REDIRECT_TO"] = ORIGIN
            try:
                ref_loc = self.hdr(self.get("GET", target)[1], "Location")[0]
            finally:
                os.environ.pop("AIVIS_REDIRECT_TO")
            loc = self.hdr(self.get("GET", target)[1], "Location")[0]
            self.assertEqual(loc.partition("?")[2], ref_loc.partition("?")[2], target)
            self.assertEqual("?" in loc, "?" in ref_loc, target)

    def test_not_matched_like_merge_base(self):
        # "//terms" is not sent: BaseHTTPRequestHandler rewrites a leading "//" to "/" before do_GET (stdlib, CVE-2025-0938
        # era hardening), so over the wire it IS "/terms". location("//terms") is None, covered in Unit.test_not_matched.
        for p in UNMATCHED[1:]:
            s, hs, body = self.get("GET", p)
            ctype = (self.hdr(hs, "Content-Type") or [""])[0].split(";")[0]
            self.assertEqual((s, ctype, body), BASE_404, p)

    def test_post_unchanged(self):
        c = http.client.HTTPConnection("127.0.0.1", self.port)
        c.request("POST", "/terms", body=b"", headers={"Content-Length": "0"})
        r = c.getresponse(); r.read(); c.close()
        self.assertNotEqual(r.status, 301)

    def test_nothing_counted(self):
        before = (self.rows(), os.path.exists(os.path.join(self.tmp, "track.sqlite3")))
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            for i in range(10):
                n = NAMES[i % 4]
                s, hs, _ = self.get("GET", f"/{n}?ref=abc")
                self.assertEqual(s, 301)
                self.assertEqual(self.hdr(hs, "Set-Cookie"), [])
        self.assertEqual(out.getvalue(), "")
        self.assertEqual(err.getvalue(), "")
        self.assertNotIn("PV", out.getvalue() + err.getvalue())
        server.track.flush()
        self.assertEqual(self.rows(), before[0])
        self.assertEqual(os.path.exists(os.path.join(self.tmp, "track.sqlite3")), before[1])
        self.assertEqual(self.count("view_raw"), 0)
        s, _, _ = self.get("GET", "/terms.html?ref=abc")
        self.assertEqual(s, 200)
        self.assertEqual(self.count("view_raw"), 1)

    def test_redirect_to_wins(self):
        os.environ["AIVIS_REDIRECT_TO"] = ORIGIN
        s, hs, _ = self.get("GET", "/terms")
        self.assertEqual((s, self.hdr(hs, "Location")), (301, [ORIGIN + "/terms"]))


if __name__ == "__main__":
    unittest.main()
