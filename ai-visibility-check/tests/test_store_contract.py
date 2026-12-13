"""One contract for the three order stores (CR-avc-sqlite-store step M0): the local folder, SQLite and GitHub (a fake contents API).
Every backend must behave the same for every caller; SQLite also gets the concurrency, crash and index tests."""
import base64
import hashlib
import json
import os
import re
import sqlite3
import subprocess
import sys
import threading
import time
import urllib.parse

import pytest

import store_sqlite  # noqa: E402  (tests/conftest.py puts site/ on the path)
import delivery
import server

BACKENDS = ("local", "sqlite", "github")


class FakeGithub:
    """The contents API: files by path, real sha checks, directory listings with paging, create-only conflict is 422."""
    def __init__(self):
        self.files = {}

    @staticmethod
    def sha(raw):
        return hashlib.sha1(raw).hexdigest()

    def __call__(self, req, timeout=15):
        method = req.get_method()
        rest = req.full_url.split("/contents/", 1)[1]
        path, _, query = rest.partition("?")
        path = urllib.parse.unquote(path)
        q = urllib.parse.parse_qs(query)
        if method == "PUT":
            p = json.loads(req.data)
            old = self.files.get(path)
            if old is not None and p.get("sha") != self.sha(old):
                return (409 if p.get("sha") else 422), b"{}"
            self.files[path] = base64.b64decode(p["content"])
            return 201, b"{}"
        if method == "DELETE":
            p = json.loads(req.data)
            if path not in self.files:
                return 404, b"{}"
            if p.get("sha") != self.sha(self.files[path]):
                return 409, b"{}"
            del self.files[path]
            return 200, b"{}"
        if path in self.files:
            raw = self.files[path]
            return 200, json.dumps({"content": base64.b64encode(raw).decode(), "sha": self.sha(raw)}).encode()
        pre = path + "/"
        kids = {}
        for f in self.files:
            if f.startswith(pre):
                name = f[len(pre):].split("/")[0]
                kids[name] = "file" if "/" not in f[len(pre):] else "dir"
        if not kids:
            return 404, b"{}"
        rows = [{"type": t, "path": pre + n, "name": n} for n, t in sorted(kids.items())]
        per, page = int(q.get("per_page", ["30"])[0]), int(q.get("page", ["1"])[0])
        return 200, json.dumps(rows[(page - 1) * per: page * per]).encode()


@pytest.fixture(params=BACKENDS)
def store(request, tmp_path, monkeypatch):
    kind = request.param
    for k in ("ORDERS_REPO", "ORDERS_GITHUB_TOKEN", "AVC_STORE", "AVC_DB_PATH"):
        monkeypatch.delenv(k, raising=False)
    if kind == "local":
        monkeypatch.setattr(server, "LOCAL_ORDERS", str(tmp_path / "orders"))
    elif kind == "sqlite":
        monkeypatch.setenv("AVC_STORE", "sqlite")
        monkeypatch.setenv("AVC_DB_PATH", str(tmp_path / "avc.sqlite"))
    else:
        monkeypatch.setenv("ORDERS_REPO", "me/orders")
        monkeypatch.setenv("ORDERS_GITHUB_TOKEN", "tok")
        monkeypatch.setattr(server, "http_call", FakeGithub())
        monkeypatch.setattr(server, "_write_sleep", lambda s: None)
    s = server.Store()
    s.backend = kind
    yield s
    store_sqlite.close_all()


@pytest.fixture
def sq(tmp_path, monkeypatch):
    monkeypatch.setenv("AVC_STORE", "sqlite")
    monkeypatch.setenv("AVC_DB_PATH", str(tmp_path / "avc.sqlite"))
    yield server.Store()
    store_sqlite.close_all()


# ------------------------------------------------------------------ the contract, every backend
def test_get_missing(store):
    assert store.get("orders/none.json") == (None, None)
    assert store.get_raw("orders/none.json") == (None, None)
    assert store.get_text("orders/none.json") is None


def test_create_only_put_twice(store):
    assert store.put("a/x.json", {"n": 1}) is True
    assert store.put("a/x.json", {"n": 2}) is False
    assert store.get("a/x.json")[0] == {"n": 1}


def test_overwrite(store):
    store.put("a/x.json", {"n": 1})
    assert store.put("a/x.json", {"n": 2}, overwrite=True) is True
    assert store.get("a/x.json")[0] == {"n": 2}
    assert store.put("a/new.json", {"n": 3}, overwrite=True) is True


def test_update_on_missing_gets_none(store):
    seen = []
    new = store.update("a/u.json", lambda o: (seen.append(o), {"made": True})[1])
    assert seen == [None] and new == {"made": True}
    assert store.get("a/u.json")[0] == {"made": True}


def test_update_skip_writes_nothing(store):
    store.put("a/u.json", {"n": 1})
    before = store.get_raw("a/u.json")
    assert store.update("a/u.json", lambda o: store.SKIP) is None
    assert store.get_raw("a/u.json") == before
    assert store.update("a/missing.json", lambda o: store.SKIP) is None
    assert store.get("a/missing.json") == (None, None)


def test_update_returning_none_keeps_the_change_made_in_place(store):
    store.put("a/u.json", {"n": 1})

    def fn(o):
        o["n"] += 1
    assert store.update("a/u.json", fn) == {"n": 2}
    assert store.get("a/u.json")[0] == {"n": 2}


def test_update_returns_a_new_object(store):
    store.put("a/u.json", {"n": 1})
    assert store.update("a/u.json", lambda o: {"n": 9}) == {"n": 9}
    assert store.get("a/u.json")[0] == {"n": 9}


def test_delete(store):
    store.put("a/d.json", {})
    assert store.delete("a/d.json") is True
    assert store.delete("a/d.json") is False
    assert store.get("a/d.json") == (None, None)


def test_list_prefix_one_level_sorted(store):
    for p in ("reports/o1/report.html", "reports/o2/report.html", "reports/index.json", "reports/b.json", "reports/a-b.json",
              "reports/a.json", "orders/z.json"):
        store.put_text(p, "x")
    assert store.list_prefix("reports/") == ["reports/a-b.json", "reports/a.json", "reports/b.json", "reports/index.json"]
    assert store.list_prefix("reports/o1/") == ["reports/o1/report.html"]
    assert store.list_prefix("nothing/") == []


def test_list_prefix_excludes_tmp_files(store):
    if store.backend == "github":
        pytest.skip("the contents API has no half-written files")
    store.put_text("a/x.json", "{}")
    store.put_text("a/x.json.abc.tmp", "half")
    assert store.list_prefix("a/") == ["a/x.json"]


def test_text_round_trip_with_unicode(store):
    text = "<html>Zażółć gęślą jaźń — \U0001f600 line\nsecond\n</html>"
    store.put_text("reports/o1/report.html", text)
    assert store.get_text("reports/o1/report.html") == text
    assert store.get_raw("reports/o1/report.html")[0] == text
    store.put_text("reports/o1/report.html", "v2")
    assert store.get_text("reports/o1/report.html") == "v2"


def test_json_byte_round_trip(store):
    obj = {"b": [1, 2, {"c": "é"}], "a": None, "t": True, "f": 1.5}
    store.put("a/j.json", obj)
    assert store.get_raw("a/j.json")[0] == json.dumps(obj, indent=1)
    assert store.get("a/j.json")[0] == obj


@pytest.mark.parametrize("bad", ["../x.json", "/abs.json", "a/../b.json", "a//b.json", "a/b\0c.json", "", "a/./b.json", "a\\b.json"])
def test_bad_paths_are_rejected(store, bad):
    for call in (lambda: store.get(bad), lambda: store.put(bad, {}), lambda: store.put_text(bad, "x"), lambda: store.delete(bad),
                 lambda: store.update(bad, lambda o: {}), lambda: store.get_raw(bad)):
        with pytest.raises(ValueError):
            call()


def test_list_open_default_matches_the_rule(store):
    store.put("orders/a.json", {"order_id": "a", "paid": True, "status": "queued"})
    store.put("orders/b.json", {"order_id": "b", "paid": True, "status": "ready"})
    store.put("orders/c.json", {"order_id": "c", "paid": False, "status": "queued"})
    store.put("orders/d.json", {"order_id": "d", "paid": True})
    store.put("orders/e.json", {"order_id": "e", "paid": True, "status": "failed"})
    assert [p for p, _ in store.list_open("orders/")] == ["orders/a.json", "orders/d.json", "orders/e.json"]
    store.put("events/1.json", {"status": "done"})
    store.put("events/2.json", {"status": "failed", "data": {}})
    assert [p for p, _ in store.list_open("events/")] == ["events/2.json"]


# ------------------------------------------------------------------ concurrency (local folder and SQLite)
def run_threads(n, fn):
    errs = []

    def wrap(i):
        try:
            fn(i)
        except BaseException as e:      # noqa: BLE001  (report from the thread)
            errs.append(e)
    ts = [threading.Thread(target=wrap, args=(i,)) for i in range(n)]
    [t.start() for t in ts]
    [t.join() for t in ts]
    assert errs == []


def test_32_threads_50_updates_lose_nothing(store):
    if store.backend == "github":
        pytest.skip("the remote store retries 5 times, it is not built for 32 writers")
    store.put("c/n.json", {"n": 0})

    def work(i):
        s = server.Store()
        for _ in range(50):
            s.update("c/n.json", lambda o: o.update(n=o["n"] + 1))
    run_threads(32, work)
    assert store.get("c/n.json")[0]["n"] == 1600


def test_racing_create_only_puts_exactly_one_wins(store):
    results = []
    barrier = threading.Barrier(16)

    def work(i):
        s = server.Store()
        barrier.wait()
        results.append(s.put("race/x.json", {"who": i}))
    run_threads(16, work)
    assert sorted(results) == [False] * 15 + [True]
    assert store.get("race/x.json")[0]["who"] in range(16)


# ------------------------------------------------------------------ SQLite only
def test_fn_raises_row_unchanged_and_lock_released(sq):
    sq.put("a/x.json", {"n": 1})

    def boom(o):
        o["n"] = 99
        raise KeyError("boom")
    with pytest.raises(KeyError):
        sq.update("a/x.json", boom)
    assert sq.get("a/x.json")[0] == {"n": 1}
    other = []
    t = threading.Thread(target=lambda: other.append(server.Store().update("a/x.json", lambda o: o.update(n=2))))
    t.start(); t.join(10)
    assert other == [{"n": 2}]
    assert not sq._c().in_transaction


def test_a_write_inside_a_failed_update_is_rolled_back(sq):
    def fn(o):
        sq.put("a/side.json", {"x": 1})        # the same thread joins the open transaction
        raise ValueError("no")
    with pytest.raises(ValueError):
        sq.update("a/x.json", fn)
    assert sq.get("a/side.json") == (None, None) and sq.get("a/x.json") == (None, None)


CRASH = r"""
import os, sys
sys.path.insert(0, sys.argv[1])
os.environ["AVC_STORE"] = "sqlite"; os.environ["AVC_DB_PATH"] = sys.argv[2]
import server
s = server.Store()
def fn(o):
    s.put("a/side.json", {"half": True})     # written inside the open transaction, never committed
    o["n"] = 999
    os._exit(9)                              # killed between BEGIN and COMMIT
s.update("a/x.json", fn)
"""


def test_killed_between_begin_and_commit_leaves_the_old_value(sq, tmp_path):
    sq.put("a/x.json", {"n": 1})
    site = os.path.dirname(os.path.abspath(server.__file__))
    r = subprocess.run([sys.executable, "-c", CRASH, site, str(tmp_path / "avc.sqlite")], capture_output=True, text=True, timeout=60)
    assert r.returncode == 9, r.stderr
    store_sqlite.close_all()
    fresh = server.Store()
    assert fresh.get("a/x.json")[0] == {"n": 1}
    assert fresh.get("a/side.json") == (None, None)
    assert fresh._c().execute("PRAGMA integrity_check").fetchone()[0] == "ok"
    assert fresh.update("a/x.json", lambda o: o.update(n=2)) == {"n": 2}


def test_read_only_database_fails_closed(sq):
    sq.put("a/x.json", {"n": 1})
    sq._c().execute("PRAGMA query_only=1")
    for call in (lambda: sq.put("a/y.json", {}), lambda: sq.put_text("a/z.html", "x"), lambda: sq.delete("a/x.json"),
                 lambda: sq.update("a/x.json", lambda o: o.update(n=5)), lambda: sq.put("a/x.json", {}, overwrite=True)):
        with pytest.raises(RuntimeError):
            call()
    assert sq.get("a/x.json")[0] == {"n": 1}
    assert not sq._c().in_transaction


def test_unopenable_database_fails_closed(tmp_path, monkeypatch):
    blocker = tmp_path / "file"
    blocker.write_text("x")
    monkeypatch.setenv("AVC_STORE", "sqlite")
    monkeypatch.setenv("AVC_DB_PATH", str(blocker / "sub" / "avc.sqlite"))
    with pytest.raises(RuntimeError):
        server.Store().get("a/x.json")


def test_unknown_store_name_fails_loudly(monkeypatch):
    monkeypatch.setenv("AVC_STORE", "mongo")
    with pytest.raises(RuntimeError):
        server.Store()
    monkeypatch.setenv("AVC_STORE", "github")
    assert isinstance(server.Store(), server.GithubStore)


def test_unset_store_is_the_github_store_class(monkeypatch):
    monkeypatch.delenv("AVC_STORE", raising=False)
    assert type(server.Store()) is server.Store and isinstance(server.Store(), server.GithubStore)


def make_orders(sq, n=5000):
    statuses = ["queued", "running", "failed", "ready", "held", "done", "delivered", "completed", "refunded", None, "received"]
    with sq._txn():
        for i in range(n):
            o = {"order_id": f"ORD-{i:05d}", "paid": i % 7 != 0, "order_type": "base" if i % 5 else "manual"}
            st = statuses[i % len(statuses)]
            if st:
                o["status"] = st
            sq.put(f"orders/ORD-{i:05d}.json", o)
        sq.put("orders/junk.json", ["not", "a", "dict"])
        sq.put("orders/noid.json", {"paid": True, "status": "queued"})
    return n


def expected_open(sq):
    out = []
    for o in delivery.list_orders(sq):
        if o.get("paid") is True and (o.get("status") or "queued") not in ("ready", "held", "done", "delivered", "completed", "refunded"):
            out.append(o["order_id"])
    return sorted(out)


def test_list_open_equals_the_filtered_full_scan_over_5000_orders(sq):
    make_orders(sq)
    got = sorted(o["order_id"] for o in delivery.list_orders(sq, open_only=True))
    want = expected_open(sq)
    assert got == want and 1000 < len(got) < 4000
    assert [p for p, _ in sq.list_open("orders/")] == sorted(p for p, _ in sq.list_open("orders/"))
    t = time.perf_counter()
    for _ in range(3):
        sq.list_open("orders/")
    assert (time.perf_counter() - t) / 3 < 0.2


def test_a_status_change_moves_the_row_in_and_out(sq):
    make_orders(sq, 200)
    oid = next(o["order_id"] for o in delivery.list_orders(sq, open_only=True))
    assert oid in [o["order_id"] for o in delivery.list_orders(sq, open_only=True)]
    delivery.set_status(sq, oid, "ready", lambda *a, **k: None)
    assert oid not in [o["order_id"] for o in delivery.list_orders(sq, open_only=True)]
    sq.update(f"orders/{oid}.json", lambda o: o.update(status="failed"))
    assert oid in [o["order_id"] for o in delivery.list_orders(sq, open_only=True)]
    sq.delete(f"orders/{oid}.json")
    assert oid not in [o["order_id"] for o in delivery.list_orders(sq, open_only=True)]
    assert sorted(o["order_id"] for o in delivery.list_orders(sq, open_only=True)) == expected_open(sq)


def test_list_open_uses_the_kv_open_index(sq):
    make_orders(sq, 50)
    plan = " ".join(r[3] for r in sq._c().execute(
        "EXPLAIN QUERY PLAN SELECT path, body FROM kv WHERE folder=? AND open_flag=1 ORDER BY path", ("orders",)))
    assert "kv_open" in plan and "TEMP B-TREE" not in plan.upper()


def test_list_open_for_events_and_a_store_without_it_still_works(sq):
    sq.put("events/1.json", {"status": "done"})
    sq.put("events/2.json", {"status": "claimed", "data": {"x": 1}, "tries": 1})
    assert [p for p, _ in sq.list_open("events/")] == ["events/2.json"]

    class OnlyListPrefix:
        def __init__(self, inner):
            self.inner = inner
        list_prefix = property(lambda s: s.inner.list_prefix)
        get = property(lambda s: s.inner.get)
    sq.put("orders/a.json", {"order_id": "a", "paid": True, "status": "queued"})
    assert [o["order_id"] for o in delivery.list_orders(OnlyListPrefix(sq), open_only=True)] == ["a"]


def test_schema_wal_and_pragmas(sq):
    c = sq._c()
    assert c.execute("PRAGMA journal_mode").fetchone()[0] == "wal"
    assert c.execute("PRAGMA synchronous").fetchone()[0] == 2         # FULL
    assert c.execute("PRAGMA busy_timeout").fetchone()[0] == 5000
    names = {r[0] for r in c.execute("SELECT name FROM sqlite_master")}
    assert {"kv", "kv_folder", "kv_open"} <= names


def test_version_counts_up_and_text_rows_have_no_open_flag(sq):
    sq.put("orders/a.json", {"order_id": "a", "paid": True, "status": "queued"})
    assert sq.get("orders/a.json")[1] == 1
    sq.update("orders/a.json", lambda o: o.update(status="failed"))
    assert sq.get("orders/a.json")[1] == 2
    sq.put_text("orders/t.json.txt", "{}")
    assert sq._c().execute("SELECT open_flag FROM kv WHERE path='orders/t.json.txt'").fetchone()[0] == 0


def test_connections_are_per_thread(sq):
    ids = []
    t = threading.Thread(target=lambda: ids.append(id(server.Store()._c())))
    t.start(); t.join()
    assert ids and ids[0] != id(sq._c())
    assert isinstance(sq._c(), sqlite3.Connection)


def test_a_path_with_a_dot_json_tmp_name_is_never_listed(sq):
    sq.put_text("a/x.json.tmp", "half")
    assert sq.list_prefix("a/") == []
    assert re.fullmatch(r"\d+", str(sq.get_raw("a/x.json.tmp")[1]))
