"""Shared bootstrap for the CR-AVC-TRACK tests. Not a test module. No network, no sleeping: the clock is injected."""
import http.client, json, os, queue, shutil, sys, tempfile, unittest.mock
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "site"))
import server_base
import server, track

T0 = 1796731200       # 2026-12-08T12:00:00Z
DAY = "2026-12-08"
BROWSER = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0 Safari/537.36"
TOKEN = "s" * 12 + "t" * 12 + "u" * 8


class TrackCase(server_base.ServerCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.saved = (track.data_dir, track.clock, server.LOCAL_ORDERS, dict(os.environ))
        track.data_dir = lambda: self.tmp
        server.LOCAL_ORDERS = os.path.join(self.tmp, "orders")
        self.now = T0
        track.clock = lambda: self.now
        track.reset()
        os.environ["AVC_TRACK"] = "1"
        os.environ["AVC_STATS_TOKEN"] = TOKEN
        os.environ.pop("ADDONS_CHECKOUT", None)
        os.environ.pop("AIVIS_AGENCY", None)
        os.environ.pop("AIVIS_REDIRECT_TO", None)
        self.done = queue.Queue()
        orig_finish = server.H.finish

        def finish(h):                  # the handler counts after it writes the body: wait for its last step
            try:
                orig_finish(h)
            finally:
                self.done.put(1)
        p = unittest.mock.patch.object(server.H, "finish", finish); p.start(); self.addCleanup(p.stop)

    def tearDown(self):
        track.data_dir, track.clock, server.LOCAL_ORDERS = self.saved[:3]
        os.environ.clear(); os.environ.update(self.saved[3])
        track.reset()
        shutil.rmtree(self.tmp, ignore_errors=True)

    def raw(self, method, path, body=b"", headers=None):
        c = http.client.HTTPConnection("127.0.0.1", self.port)
        h = {"User-Agent": BROWSER, **(headers or {})}
        if body or method == "POST":
            h.setdefault("Content-Length", str(len(body)))
        c.request(method, path, body=body or None, headers=h)
        r = c.getresponse(); data = r.read(); out = (r.status, data, dict(r.getheaders()))
        c.close()
        self.done.get(timeout=10)
        return out

    def beacon(self, p="/", ref="", ua=BROWSER, ip="", k="view"):
        h = {"User-Agent": ua, "Content-Type": "application/json"}
        if ip:
            h["X-Forwarded-For"] = ip
        return self.raw("POST", "/api/t", json.dumps({"k": k, "p": p, "ref": ref}).encode(), h)

    def stats(self, query="", token=TOKEN):
        h = {"Authorization": "Bearer " + token} if token is not None else {}
        st, data, hd = self.raw("GET", "/api/stats" + ("?" + query if query else ""), headers=h)
        return st, json.loads(data), hd

    def rows(self, **kw):
        """Merged counts as {(day, source): {kind: n}} straight from the tracker (disk plus memory)."""
        return track.merged("2000-01-01", "2100-01-01")

    def count(self, kind, source=None):
        return sum(r[kind] for (d, s), r in self.rows().items() if source in (None, s))
