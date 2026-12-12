"""Store.update: read-modify-write that does not lose a concurrent change (sha compare on the remote store, a per-path lock locally)."""
import base64, hashlib, json, os, sys, tempfile, threading, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import test_server  # noqa: E402,F401  (temp orders folder, no-network guard)
import delivery, server  # noqa: E402


class VersionedRemote:
    """Contents API double with real sha checks: a PUT with a stale or missing sha for an existing file is 409/422."""
    def __init__(self):
        self.files = {}
        self.before_put = None          # a hook run once before the next PUT (a competing writer)

    def sha(self, path):
        return hashlib.sha1(self.files[path]).hexdigest()

    def __call__(self, req, timeout=15):
        method, path = req.get_method(), req.full_url.split("/contents/", 1)[1]
        if method == "PUT":
            if self.before_put:
                hook, self.before_put = self.before_put, None
                hook()
            p = json.loads(req.data)
            if path in self.files and p.get("sha") != self.sha(path):
                return (409 if p.get("sha") else 422), b"{}"
            self.files[path] = base64.b64decode(p["content"])
            return 201, b"{}"
        if path in self.files:
            return 200, json.dumps({"content": base64.b64encode(self.files[path]).decode(), "sha": self.sha(path)}).encode()
        return 404, b"{}"


class RemoteUpdate(unittest.TestCase):
    def setUp(self):
        self.saved = (server.http_call, server._write_sleep, dict(os.environ))
        os.environ.update({"ORDERS_REPO": "me/x", "ORDERS_GITHUB_TOKEN": "tok-secret"})
        self.remote = VersionedRemote()
        server.http_call, server._write_sleep = self.remote, lambda s: None
        self.store = server.Store()
        self.addCleanup(self.restore)

    def restore(self):
        server.http_call, server._write_sleep = self.saved[0], self.saved[1]
        os.environ.clear(); os.environ.update(self.saved[2])

    def test_a_competing_write_is_not_lost(self):
        self.store.put("orders/A.json", {"a": 1})
        competing = lambda: self.remote.files.__setitem__("orders/A.json", json.dumps({"a": 1, "other": 2}).encode())
        self.remote.before_put = competing
        calls = []

        def add_b(o):
            calls.append(1)
            o["b"] = 3
        self.store.update("orders/A.json", add_b)
        self.assertEqual(json.loads(self.remote.files["orders/A.json"]), {"a": 1, "other": 2, "b": 3})
        self.assertEqual(len(calls), 2)            # the first attempt hit the conflict and was redone on fresh data

    def test_skip_writes_nothing_and_missing_file_is_none(self):
        seen = []
        self.store.update("orders/none.json", lambda o: seen.append(o) or server.Store.SKIP)
        self.assertEqual(seen, [None])
        self.assertNotIn("orders/none.json", self.remote.files)

    def test_gives_up_after_the_retries(self):
        self.store.put("orders/A.json", {"a": 1})
        n = {"k": 0}

        def always_compete(o):
            n["k"] += 1
            self.remote.files["orders/A.json"] = json.dumps({"a": n["k"]}).encode()
            o["x"] = 1
        with self.assertRaises(RuntimeError):
            self.store.update("orders/A.json", always_compete, retries=3)
        self.assertEqual(n["k"], 3)


class LocalUpdate(unittest.TestCase):
    def test_threads_do_not_lose_updates(self):
        saved = server.LOCAL_ORDERS
        with tempfile.TemporaryDirectory() as d:
            server.LOCAL_ORDERS = d
            try:
                store = server.Store()
                store.put("orders/C.json", {"n": 0})

                def bump(o):
                    n = o["n"]
                    threading.Event().wait(0.001)           # widen the race window
                    o["n"] = n + 1
                ts = [threading.Thread(target=lambda: [store.update("orders/C.json", bump) for _ in range(10)]) for _ in range(8)]
                [t.start() for t in ts]; [t.join() for t in ts]
                self.assertEqual(store.get("orders/C.json")[0]["n"], 80)
            finally:
                server.LOCAL_ORDERS = saved

    def test_helper_falls_back_for_a_store_without_update(self):
        class Plain:
            def __init__(s): s.d = {"p": {"a": 1}}
            def get(s, p): return s.d.get(p), None
            def put(s, p, o, overwrite=False): s.d[p] = o; return True
        st = Plain()
        delivery.update_json(st, "p", lambda o: o.update(b=2))
        self.assertEqual(st.d["p"], {"a": 1, "b": 2})


if __name__ == "__main__":
    unittest.main()
