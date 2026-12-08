"""Shared bootstrap for the CR-AVC-FINDING tests. Not a test module. No network, injected clock, fake OpenAI opener."""
import http.client, io, json, os, shutil, sys, tempfile, urllib.error
from email.message import Message

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "site"))
import server_base
import server, findings, track
from aivis import free_caps

T0 = 1796731200       # 2026-12-08T12:00:00Z
TOKEN = "f" * 12 + "g" * 12 + "h" * 8
BROWSER = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0 Safari/537.36"
NAMES4 = ["Alpha Plumbing", "Beta Pipes", "Delta Water Works", "Gamma Drains"]      # the order the engine lists them


def openai_body(names, urls=(("https://example.org/a", "Page A"),)):
    text = json.dumps({"businesses": list(names), "note": ""})
    ann = [{"type": "url_citation", "url": u, "title": t, "start_index": 0, "end_index": 1} for u, t in urls]
    return {"output": [{"type": "web_search_call"},
                       {"type": "message", "content": [{"type": "output_text", "text": text, "annotations": ann}]}],
            "usage": {"input_tokens": 300, "output_tokens": 100}}


class Resp:
    def __init__(self, obj): self.b = json.dumps(obj).encode()
    def read(self): return self.b
    def __enter__(self): return self
    def __exit__(self, *a): return False


class FakeOpener:
    """Scripted OpenAI: `names` answers every call; `fail` makes every call an HTTP 400. Records each request."""
    def __init__(self, names=NAMES4, fail=False, urls=(("https://example.org/a", "Page A"),)):
        self.names, self.fail, self.urls, self.reqs = names, fail, urls, []

    def __call__(self, req, timeout=0):
        self.reqs.append(req)
        if self.fail:
            raise urllib.error.HTTPError("https://x/", 400, "bad", Message(), io.BytesIO(b""))
        return Resp(openai_body(self.names, self.urls))

    def hosts(self):
        return sorted({urllib.parse.urlsplit(r.full_url).netloc for r in self.reqs})


import urllib.parse


def lead(i=0, **kw):
    return {"business": f"Zeta Plumbing {chr(65 + i % 26)}{i // 26}", "city": "Austin, TX", "niche": "plumber", **kw}


class FindingsCase(server_base.ServerCase):
    daily_real = False         # True: the ledger keeps its real daily USD slice and check count

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.saved = (server.LOCAL_ORDERS, findings.clock, findings.OPENER, free_caps.LEDGER, dict(os.environ),
                      track.data_dir, track.clock)
        server.LOCAL_ORDERS = os.path.join(self.tmp, "orders")
        track.data_dir = lambda: self.tmp
        self.now = T0
        findings.clock = lambda: self.now
        track.clock = lambda: self.now
        track.reset()
        findings.reset()
        self.opener = findings.OPENER = FakeOpener()
        kw = {} if self.daily_real else {"daily_caps": {"gemini": 1e9, "openai": 1e9}, "daily_max": 10 ** 6}
        self.led = free_caps.install(free_caps.CapLedger(clock=lambda: self.now, lane_load=server._lane_load,
                                                         lane_save=server._lane_save, **kw))
        for k in ("AVC_FINDINGS", "AVC_FINDINGS_TOKEN", "AVC_FINDINGS_MONTHLY_USD", "AVC_FINDINGS_DAILY_MAX", "AVC_TRACK",
                  "AIVIS_REDIRECT_TO", "GEMINI_API_KEY"):
            os.environ.pop(k, None)
        os.environ.update({"AVC_FINDINGS": "1", "AVC_FINDINGS_TOKEN": TOKEN, "OPENAI_API_KEY": "test-key-not-real"})
        self.store = server.Store()

    def tearDown(self):
        server.LOCAL_ORDERS, findings.clock, findings.OPENER = self.saved[:3]
        free_caps.install(self.saved[3])
        os.environ.clear(); os.environ.update(self.saved[4])
        track.data_dir, track.clock = self.saved[5:7]
        track.reset(); findings.reset()
        shutil.rmtree(self.tmp, ignore_errors=True)

    # -- helpers -------------------------------------------------------------------------------
    def roster(self, niche, city):
        return "none", []

    def intake(self, leads):
        return findings.intake(self.store, leads, server.clean)

    def work(self):
        return findings.work_once(self.store, self.roster)

    def make_ready(self, i=0, names=NAMES4, **kw):
        """Intake one lead and run it. -> its record."""
        self.opener.names = names
        res = self.intake([lead(i, **kw)])[0]
        self.assertEqual(self.work(), "processed")
        return findings.record_for(self.store, res["lead_id"])

    def call(self, method, path, body=None, token=TOKEN, headers=None):
        h = {"User-Agent": BROWSER, **(headers or {})}
        if token is not None:
            h["Authorization"] = "Bearer " + token
        raw = body if isinstance(body, bytes) else (json.dumps(body).encode() if body is not None else b"")
        if method in ("POST", "PUT"):
            h["Content-Length"] = str(len(raw))
        c = http.client.HTTPConnection("127.0.0.1", self.port)
        c.request(method, path, body=raw or None, headers=h)
        r = c.getresponse(); data = r.read(); out = (r.status, data, dict(r.getheaders()))
        c.close()
        return out

    def jcall(self, *a, **k):
        st, data, h = self.call(*a, **k)
        return st, (json.loads(data) if data and h.get("Content-Type", "").startswith("application/json") else data)

    def files_text(self):
        out = b""
        for root, _, names in os.walk(self.tmp):
            for n in names:
                with open(os.path.join(root, n), "rb") as f:
                    out += f.read()
        return out
