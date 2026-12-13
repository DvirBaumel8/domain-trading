"""Location isolation under concurrency (issue 268, C1): many threads sharing the one store connection never get another
location's row, token or installer, even while writers run; and the store lock is the only way to the connection."""
import json, os, pathlib, re, threading, unittest
from urllib.parse import urlencode

import crm as crm_mod
from tests import test_install as ti
from tests.base import Base, app, botcheck, st

LOCS = [f"loc{i}" for i in range(4)]


class TestConcurrentReadsAndWrites(Base):
    def test_readers_never_see_another_locations_data_while_writers_run(self):
        for l in LOCS:
            self.store.put_installer(id=l, brand=f"Brand {l}", questions=["q"])
            self.store.put_install(l, f"co-{l}", "Location", f"acc-{l}", f"ref-{l}", 9e9, "s")
            self.store.put_company(f"co-{l}", f"cacc-{l}", f"cref-{l}", 9e9)
            self.store.put_target(l, "wf", "t", f"https://services.leadconnectorhq.com/x/{l}")
            self.assertIsNone(self.store.begin(f"scan-{l}", l, "form", None, f"v-{l}", 1, st.now(),
                                               {"ip": None, "visitor": 99, "day": 99, "month": 99, "spend_micro": 10**9}))
        bad, errors, stop = [], [], threading.Event()

        def reader(n):
            try:
                for i in range(1200):
                    l = LOCS[(i + n) % 4]
                    r, g, s = self.store.installer(l), self.store.get_install(l), self.store.scan(f"scan-{l}")
                    c, locs, targets = self.store.get_company(f"co-{l}"), self.store.company_locations(f"co-{l}"), self.store.targets(l)
                    ok = (r and r["id"] == l and r["brand"] == f"Brand {l}" and g and g["location_id"] == l
                          and g["access_enc"] in (f"acc-{l}", None) and g["refresh_enc"] in (f"ref-{l}", None)
                          and s and s["id"] == f"scan-{l}" and s["installer_id"] == l
                          and c and c["access_enc"] == f"cacc-{l}" and locs == [l]
                          and all(t.endswith("/" + l) for t in targets)
                          and self.store.install_status(l) in ("connected", "needs_reconnect"))
                    if not ok:
                        bad.append((l, r, g, s, c, locs, targets))
            except Exception as e:  # noqa: BLE001
                errors.append(repr(e))

        def writer(w):
            try:
                i = 0
                while not stop.is_set() and i < 4000:
                    l = LOCS[(i + w) % 4]
                    self.store.put_install(l, f"co-{l}", "Location", f"acc-{l}", f"ref-{l}", 9e9, "s")
                    self.store.drop_install(l, "needs_reconnect")
                    self.store.put_install(l, f"co-{l}", "Location", f"acc-{l}", f"ref-{l}", 9e9, "s")
                    self.store.put_target(l, "wf", "t", f"https://services.leadconnectorhq.com/x/{l}")
                    self.store.update(f"scan-{l}", score=i)
                    self.store.claim_webhook(f"w{w}-{i}", l)
                    i += 1
            except Exception as e:  # noqa: BLE001
                errors.append(repr(e))
        rs = [threading.Thread(target=reader, args=(n,)) for n in range(8)]
        ws = [threading.Thread(target=writer, args=(w,)) for w in range(2)]
        [t.start() for t in ws + rs]
        [t.join() for t in rs]
        stop.set()
        [t.join() for t in ws]
        self.assertEqual(errors, [])
        self.assertEqual(bad, [])

    def test_a_failed_write_is_rolled_back_not_committed_by_the_next_thread(self):
        self.store.put_installer(id="a", brand="A", questions=["q"])
        with self.assertRaises(Exception):
            self.store.update("nope", no_such_column=1)                       # fails after BEGIN
        with self.assertRaises(Exception):
            with self.store._tx() as db:
                db.execute("INSERT INTO installers(id, brand, questions) VALUES('half','H','[]')")
                raise RuntimeError("boom")
        self.store.put_installer(id="b", brand="B", questions=["q"])          # commits on the same connection
        self.assertIsNone(self.store.installer("half"))
        self.assertEqual(self.store.installer("b")["brand"], "B")


class TestNoRawConnectionAccess(unittest.TestCase):
    def test_nothing_outside_store_py_touches_the_connection(self):
        root, bad = pathlib.Path(__file__).resolve().parent.parent, []
        for p in root.rglob("*.py"):
            rel = p.relative_to(root).parts
            if rel[0] in ("tests", "deploy") or p.name == "store.py":
                continue
            for n, line in enumerate(p.read_text().splitlines(), 1):
                if re.search(r"\.db\.", line):
                    bad.append(f"{p.name}:{n}")
        self.assertEqual(bad, [])


class RecordingCRM(crm_mod.CRM):
    """Records (location_id, token, path) for every call; no HTTP."""
    def __init__(self, provider):
        super().__init__(provider)
        self.seen = []

    def _call(self, iid, method, path, body=None):
        token = self.token_provider(iid)
        if not token:
            raise crm_mod.CRMError("not_installed")
        self.seen.append((iid, token, path))
        return {"contact": {"id": "c1"}}


class TestAppLevelIsolation(ti.InstallBase):
    def test_concurrent_scans_over_two_locations_use_only_their_own_token(self):
        os.environ["AUDIT_DEFAULT_DAY_CAP"] = "200"
        rec = app.STATE["crm"] = RecordingCRM(self.installs.token)
        for l in ("locA", "locB"):
            self.install_location(l)
        counter, lock, results, errors = [0], threading.Lock(), [], []

        def one(loc, mode):
            try:
                with lock:
                    counter[0] += 1
                    n = counter[0]
                if mode == "form":
                    body = urlencode({"business": "Bright Smile Dental", "city": "Raleigh", "category": "dentist", "email": f"lead{n}@example.com", "consent": "yes",
                                      "ft": botcheck.issue(__import__("time").time() - 60, loc)}).encode()
                    results.append(app.route("POST", f"/f/{loc}/scan", {}, {}, body, f"9.9.{n // 250}.{n % 250}")[0])
                else:
                    data = {"installer_id": loc, "contact_id": f"c{n}", "business": "Bright Smile Dental", "city": "Raleigh", "category": "dentist"}
                    results.append(app.route("POST", "/action/run", {}, {"X-Audit-Action-Secret": "s3cret"}, json.dumps(data).encode(), None)[0])
            except Exception as e:  # noqa: BLE001
                errors.append(repr(e))
        for _ in range(13):
            ts = [threading.Thread(target=one, args=(("locA", "locB")[i % 2], ("form", "action")[(i // 2) % 2])) for i in range(12)]
            [t.start() for t in ts]
            [t.join() for t in ts]
        self.assertEqual(errors, [])
        self.assertEqual(results, [200] * 156)
        self.assertGreaterEqual(len(rec.seen), 156)
        for loc, token, _path in rec.seen:
            self.assertTrue(token.startswith(f"ACC-{loc}-"), (loc, token))
        self.assertEqual({l for l, _t, _p in rec.seen}, {"locA", "locB"})


if __name__ == "__main__":
    unittest.main()
