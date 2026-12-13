"""scripts/store_migrate.py: folder and fake-GitHub sources into SQLite, verification, resume, final pass, tamper detection, rollback export."""
import base64
import hashlib
import json
import os
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "scripts"))
import store_migrate as sm  # noqa: E402
import store_sqlite  # noqa: E402


def tkey(token):
    return hashlib.sha256(token.encode()).hexdigest()


def fixture_files(n=6):
    files = {}
    for i in range(n):
        oid, token = f"ORD-{i:03d}", f"token-{i}-" + "x" * 30
        status = "ready" if i % 2 == 0 else "queued"
        files[f"orders/{oid}.json"] = json.dumps({"order_id": oid, "token": token, "paid": True, "status": status}, indent=1)
        files[f"tokens/{tkey(token)}.json"] = json.dumps({"order_id": oid}, indent=1)
        if status == "ready":
            files[f"reports/{oid}/report.html"] = f"<html>Zażółć {oid} — ok</html>"
            files[f"reports/{oid}/result.json"] = json.dumps({"score": i})
    files["events/e1.json"] = json.dumps({"status": "done"}, indent=1)
    files["purchases/p1.json"] = json.dumps({"ref": "p1"}, indent=1)
    return files


def write_dir(root, files):
    for p, t in files.items():
        f = os.path.join(root, *p.split("/"))
        os.makedirs(os.path.dirname(f), exist_ok=True)
        with open(f, "w", encoding="utf-8") as fh:
            fh.write(t)


@pytest.fixture
def folder(tmp_path):
    root = tmp_path / "old"
    write_dir(str(root), fixture_files())
    yield str(root)
    store_sqlite.close_all()


class FakeGithubApi:
    """repo, trees (recursive), blobs and contents, read from a dict of path -> text. Counts calls."""
    def __init__(self, files):
        self.files, self.calls = dict(files), []

    def sha(self, text):
        return sm.blob_sha(text.encode())

    def __call__(self, req, timeout=30):
        url, method = req.full_url, req.get_method()
        self.calls.append((method, url.split("/repos/", 1)[1]))
        assert "tok" not in url
        rest = url.split("/repos/me/orders", 1)[1]
        if method == "GET" and rest == "":
            return 200, json.dumps({"default_branch": "main"}).encode()
        if rest.startswith("/git/trees/"):
            tree = [{"path": p, "type": "blob", "sha": self.sha(t)} for p, t in self.files.items()]
            tree.append({"path": "orders", "type": "tree", "sha": "x"})
            return 200, json.dumps({"tree": tree, "truncated": False}).encode()
        if rest.startswith("/git/blobs/"):
            sha = rest.rsplit("/", 1)[1]
            for t in self.files.values():
                if self.sha(t) == sha:
                    return 200, json.dumps({"encoding": "base64", "content": base64.b64encode(t.encode()).decode()}).encode()
            return 404, b"{}"
        path = rest.split("/contents/", 1)[1]
        if method == "PUT":
            if path in self.files:
                return 422, b"{}"
            self.files[path] = base64.b64decode(json.loads(req.data)["content"]).decode()
            return 201, b"{}"
        if path in self.files:
            return 200, json.dumps({"content": base64.b64encode(self.files[path].encode()).decode()}).encode()
        return 404, b"{}"


@pytest.fixture
def gh(monkeypatch):
    api = FakeGithubApi(fixture_files())
    monkeypatch.setattr(sm, "http_call", api)
    monkeypatch.setenv("ORDERS_REPO", "me/orders")
    monkeypatch.setenv("ORDERS_GITHUB_TOKEN", "tok")
    monkeypatch.setattr(sm, "sleep", lambda s: None)
    return api


def test_folder_to_sqlite_is_exact(folder, tmp_path):
    db = str(tmp_path / "new.sqlite")
    rep = sm.migrate(sm.DirSource(folder), db)
    assert rep.problems == [] and rep.copied == len(fixture_files())
    st = store_sqlite.SqliteStore(db)
    for p, t in fixture_files().items():
        assert st.get_raw(p)[0] == t                      # byte for byte, including the unicode and the indent
    assert st.get("orders/ORD-000.json")[0]["status"] == "ready"
    assert [p for p, _ in st.list_open("orders/")] == [f"orders/ORD-{i:03d}.json" for i in (1, 3, 5)]
    assert rep.src_counts == rep.dst_counts == {"orders": 6, "tokens": 6, "reports": 6, "events": 1, "purchases": 1}


def test_second_run_copies_nothing_and_still_verifies(folder, tmp_path):
    db = str(tmp_path / "new.sqlite")
    sm.migrate(sm.DirSource(folder), db)
    rep = sm.migrate(sm.DirSource(folder), db, final=True)
    assert rep.problems == [] and rep.copied == 0 and rep.unchanged == len(fixture_files())


def test_final_pass_copies_only_what_changed(folder, tmp_path):
    db = str(tmp_path / "new.sqlite")
    sm.migrate(sm.DirSource(folder), db)
    path = os.path.join(folder, "orders", "ORD-001.json")
    o = json.load(open(path))
    o["status"] = "ready"
    json.dump(o, open(path, "w"), indent=1)
    write_dir(folder, {"reports/ORD-001/report.html": "<html>new</html>"})
    rep = sm.migrate(sm.DirSource(folder), db, final=True)
    assert rep.copied == 2 and rep.problems == []          # the changed order and the new report, nothing else
    rep = sm.migrate(sm.DirSource(folder), db, final=True)
    assert rep.copied == 0 and rep.problems == []          # the second pass shows 0 diffs


def test_skip_existing_leaves_a_changed_row_for_the_final_pass(folder, tmp_path):
    db = str(tmp_path / "new.sqlite")
    sm.migrate(sm.DirSource(folder), db)
    path = os.path.join(folder, "events", "e1.json")
    open(path, "w").write(json.dumps({"status": "failed"}))
    rep = sm.migrate(sm.DirSource(folder), db, skip_existing=True)
    assert rep.skipped == 1 and rep.copied == 0
    assert any("source changed after it was copied" in p for p in rep.problems)
    rep = sm.migrate(sm.DirSource(folder), db, final=True)
    assert rep.copied == 1 and rep.problems == []
    assert store_sqlite.SqliteStore(db).get("events/e1.json")[0] == {"status": "failed"}


def test_github_source_uses_one_tree_call_and_one_blob_read_per_file(gh, tmp_path):
    db = str(tmp_path / "new.sqlite")
    rep = sm.migrate(sm.GithubSource(), db)
    assert rep.problems == [] and rep.copied == len(fixture_files())
    urls = [c for _, c in gh.calls]
    assert sum("/git/trees/" in u for u in urls) == 1 and sum("/git/blobs/" in u for u in urls) == len(fixture_files())
    assert all(m == "GET" for m, _ in gh.calls)
    # a second run reads the tree again but not a single blob
    gh.calls.clear()
    assert sm.migrate(sm.GithubSource(), db, final=True).copied == 0
    assert sum("/git/blobs/" in c for _, c in gh.calls) == 0


def test_github_truncated_tree_is_an_error(gh, monkeypatch):
    real = gh.__call__

    def trunc(req, timeout=30):
        st, body = real(req, timeout)
        if "/git/trees/" in req.full_url:
            return st, json.dumps({**json.loads(body), "truncated": True}).encode()
        return st, body
    monkeypatch.setattr(sm, "http_call", trunc)
    with pytest.raises(RuntimeError):
        sm.GithubSource().listing()


def test_resume_after_an_interrupt(folder, tmp_path):
    db = str(tmp_path / "new.sqlite")
    src = sm.DirSource(folder)
    real, n = src.read, []

    def flaky(path, sha=None):
        n.append(path)
        if len(n) == 8:
            raise KeyboardInterrupt
        return real(path, sha)
    src.read = flaky
    with pytest.raises(KeyboardInterrupt):
        sm.migrate(src, db)
    done = store_sqlite.connection(db).execute("SELECT COUNT(*) FROM migrate_src").fetchone()[0]
    assert done == 7
    src.read = real
    rep = sm.migrate(src, db, skip_existing=True)
    assert rep.problems == [] and rep.skipped == 0 and rep.unchanged == 7 and rep.copied == len(fixture_files()) - 7


def test_a_tampered_row_is_found_and_the_exit_is_non_zero(folder, tmp_path, capsys):
    db = str(tmp_path / "new.sqlite")
    assert sm.main(["--from", folder, "--to", db]) == 0
    c = store_sqlite.connection(db)
    c.execute("UPDATE kv SET body = replace(body, 'queued', 'queuee') WHERE path='orders/ORD-001.json'")
    capsys.readouterr()
    assert sm.main(["--from", folder, "--to", db, "--final"]) == 1
    out = capsys.readouterr().out
    assert "orders/ORD-001.json: sha256 differs" in out and "RESULT: 1 problem" in out


def test_a_missing_and_an_extra_row_are_found(folder, tmp_path):
    db = str(tmp_path / "new.sqlite")
    sm.migrate(sm.DirSource(folder), db)
    c = store_sqlite.connection(db)
    c.execute("DELETE FROM kv WHERE path='purchases/p1.json'")
    c.execute("INSERT INTO kv(path,folder,body,created_at,updated_at) VALUES('purchases/extra.json','purchases','{}','x','x')")
    rep = sm.verify(sm.DirSource(folder).listing(), db, sm.Report())
    text = "\n".join(rep.problems)
    assert "purchases/p1.json: missing in the copy" in text and "purchases/extra.json: in the copy but not in the source" in text


def test_dry_run_writes_nothing_and_checks_the_source(folder, tmp_path):
    db = str(tmp_path / "new.sqlite")
    rep = sm.migrate(sm.DirSource(folder), db, dry_run=True)
    assert rep.problems == [] and not os.path.exists(db)
    os.remove(os.path.join(folder, "reports", "ORD-000", "report.html"))
    write_dir(folder, {"orders/ORD-009.json": "not json", "orders/ORD-010.json": json.dumps({"order_id": "ORD-010", "token": "t"}),
                       f"tokens/{tkey('other')}.json": json.dumps({"order_id": "ORD-010"}),
                       "tokens/" + "0" * 64 + ".json": json.dumps({"order_id": "ORD-404"})})
    rep = sm.migrate(sm.DirSource(folder), db, dry_run=True)
    text = "\n".join(rep.problems)
    assert "ready but reports/ORD-000/report.html is missing" in text
    assert "orders/ORD-009.json: not JSON" in text
    assert "does not match" in text and "no such order" in text
    assert not os.path.exists(db)


def test_a_mismatched_order_file_name_is_a_problem(folder, tmp_path):
    write_dir(folder, {"orders/ORD-777.json": json.dumps({"order_id": "ORD-888", "token": "t"})})
    rep = sm.migrate(sm.DirSource(folder), str(tmp_path / "new.sqlite"), dry_run=True)
    assert any("does not match the file name" in p for p in rep.problems)


def test_cli_dry_run_exit_codes(folder, tmp_path, capsys):
    assert sm.main(["--from", folder, "--to", str(tmp_path / "x.sqlite"), "--dry-run"]) == 0
    assert "RESULT: OK, no diff" in capsys.readouterr().out
    with pytest.raises(SystemExit):
        sm.main(["--from", folder, "--to", "x", "--reverse"])


def test_reverse_exports_new_rows_create_only_and_reports_conflicts(folder, tmp_path, capsys):
    db = str(tmp_path / "new.sqlite")
    sm.migrate(sm.DirSource(folder), db)
    st = store_sqlite.SqliteStore(db)
    since = "2999-01-01T00:00:00+00:00"
    assert sm.reverse(db, sm.DirDest(folder), since).copied == 0           # nothing is newer than the far future
    since = "2000-01-01T00:00:00"
    c = store_sqlite.connection(db)
    c.execute("UPDATE kv SET updated_at='1999-01-01T00:00:00+00:00', created_at='1999-01-01T00:00:00+00:00'")
    st.put("orders/ORD-100.json", {"order_id": "ORD-100", "paid": True})                    # created after the cutover
    st.update("orders/ORD-001.json", lambda o: o.update(status="ready"))                    # changed after the cutover
    st.put("events/e1.json", {"status": "done"}, overwrite=True)                              # rewritten, same content
    rep = sm.reverse(db, sm.DirDest(folder), since)
    assert rep.copied == 1 and rep.unchanged == 1 and len(rep.problems) == 1
    assert "orders/ORD-001.json" in rep.problems[0]
    assert json.load(open(os.path.join(folder, "orders", "ORD-100.json")))["order_id"] == "ORD-100"
    assert json.load(open(os.path.join(folder, "orders", "ORD-001.json")))["status"] == "queued"     # never overwritten
    again = sm.reverse(db, sm.DirDest(folder), since)
    assert again.copied == 0 and again.unchanged == 2


def test_reverse_to_github_is_create_only(gh, folder, tmp_path):
    db = str(tmp_path / "new.sqlite")
    sm.migrate(sm.DirSource(folder), db)
    c = store_sqlite.connection(db)
    c.execute("UPDATE kv SET updated_at='1999-01-01T00:00:00+00:00'")
    st = store_sqlite.SqliteStore(db)
    st.put("orders/ORD-100.json", {"order_id": "ORD-100"})
    st.update("orders/ORD-003.json", lambda o: o.update(status="failed"))
    rep = sm.reverse(db, sm.GithubDest(), "2000-01-01")
    assert rep.copied == 1 and len(rep.problems) == 1
    assert "orders/ORD-100.json" in gh.files and json.loads(gh.files["orders/ORD-003.json"])["status"] == "queued"
    assert [m for m, _ in gh.calls if m == "DELETE"] == []
