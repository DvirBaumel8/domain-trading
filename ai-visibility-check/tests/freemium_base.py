"""Shared bootstrap for the CR-AVC-FREEMIUM tests. Not a test module. No network, no sleeping, injected clock."""
import http.client, json, os, shutil, sys, tempfile, time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "site"))
import server_base
import server, freemium, track
import aivis.order as order
from aivis import free_caps
from aivis.providers.base import Answer

T0 = 1796731200       # 2026-12-08T12:00:00Z
BROWSER = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0 Safari/537.36"
NAMES = ["Alpha Plumbing", "Beta Pipes", "Delta Water Works", "Epsilon Rooter", "Gamma Drains"]   # the order the page lists them
REST = NAMES[3:]
SOURCE = "https://example.org/secret-source"
SUGGESTION = "<div>Google suggestion snippet</div>"
FORM = {"business": "Zed Plumbing", "city": "Austin, TX", "niche": "plumber"}
GOOD = {"email": "Visitor@Example.com", "consent": True, "website": ""}


class Provider:
    """One scripted answer with six names, one source and one Search Suggestions snippet. Counts its calls."""
    name, mode, paid = "pollinations", "web-search", False
    calls = 0

    def ask(self, prompt, city="", run=0):
        Provider.calls += 1
        text = "\n".join(f"{i + 1}. **{n}**" for i, n in enumerate(NAMES))
        return Answer(self.name, "openai", prompt, text, [], self.mode, 0.0, run,
                      live={"citations": [{"url": SOURCE, "title": "Secret Source"}], "suggestions": SUGGESTION})


class FreemiumCase(server_base.ServerCase):
    flag = "1"

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.saved = (server.LOCAL_ORDERS, server.clock, server.FREE_RUN, order.build_free_provider, free_caps.LEDGER,
                      track.data_dir, track.clock, dict(os.environ))
        server.LOCAL_ORDERS = os.path.join(self.tmp, "orders")
        track.data_dir = lambda: self.tmp
        self.now = T0
        server.clock = lambda: self.now
        track.clock = lambda: self.now
        track.reset(); freemium.reset()
        for d in (server.JOBS, server.JOB_META, server.CHECK_LOG, server.ROSTER_CACHE):
            d.clear()
        free_caps.install(free_caps.CapLedger(clock=lambda: self.now, lane_load=server._lane_load, lane_save=server._lane_save,
                                              daily_caps={"gemini": 1e9, "openai": 1e9}, daily_max=10 ** 6))
        for k in ("AVC_TEST_BYPASS_TOKEN", "AIVIS_REDIRECT_TO", "AVC_FREEMIUM_UI", "AVC_TRACK"):
            os.environ.pop(k, None)
        if self.flag is not None:
            os.environ["AVC_FREEMIUM_UI"] = self.flag
        server.FREE_RUN = True
        Provider.calls = 0
        order.build_free_provider = lambda: Provider()

    def tearDown(self):
        server.LOCAL_ORDERS, server.clock, server.FREE_RUN, order.build_free_provider, led = self.saved[:5]
        free_caps.install(led)
        track.data_dir, track.clock = self.saved[5:7]
        os.environ.clear(); os.environ.update(self.saved[7])
        track.reset(); freemium.reset()
        for d in (server.JOBS, server.JOB_META, server.CHECK_LOG):
            d.clear()
        shutil.rmtree(self.tmp, ignore_errors=True)

    # -- http
    def call(self, method, path, obj=None, headers=None):
        raw = obj if isinstance(obj, bytes) else (json.dumps(obj).encode() if obj is not None else b"")
        h = {"User-Agent": BROWSER, **(headers or {})}
        if method == "POST":
            h["Content-Length"] = str(len(raw))
            h.setdefault("Content-Type", "application/json")
        c = http.client.HTTPConnection("127.0.0.1", self.port)
        c.request(method, path, body=raw or None, headers=h)
        r = c.getresponse(); data = r.read(); out = (r.status, data, dict(r.getheaders()))
        c.close()
        return out

    def jcall(self, *a, **k):
        st, data, hd = self.call(*a, **k)
        return st, json.loads(data), hd

    def run_check(self, form=None, headers=None):
        """POST /api/check, wait for the job, poll once. -> (job id, post answer, first poll answer)."""
        st, post, _ = self.jcall("POST", "/api/check", {**FORM, **(form or {})}, headers)
        self.assertEqual(st, 200, post)
        if post.get("status") != "queued":
            return post.get("id"), post, post
        job = post["id"]
        end = time.time() + 20
        while time.time() < end:
            with server.LOCK:
                if server.JOBS.get(job, {}).get("status") not in (None, "running"):
                    break
            time.sleep(0.02)
        else:
            self.fail("job did not finish")
        _, poll, _ = self.jcall("GET", "/api/check/" + job)
        return job, post, poll

    def unlock(self, job, body=None, headers=None):
        return self.jcall("POST", f"/api/check/{job}/unlock", GOOD if body is None else body, headers)

    def leads(self):
        s = server.Store()
        return [s.get(p)[0] for p in s.list_prefix("leads/")]

    def tree_text(self):
        """Every byte under the temp folder (private store, data folder), as one string."""
        out = []
        for root, _, files in os.walk(self.tmp):
            for f in files:
                with open(os.path.join(root, f), "rb") as fh:
                    out.append(fh.read().decode("utf-8", "replace"))
        return "\n".join(out)
