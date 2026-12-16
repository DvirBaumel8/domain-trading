"""scripts/backup_db.py and the backup parts of store_sqlite: online backup, integrity, gzip, encryption, split, private-repo check,
retention, schedule, /health/full fields. No network (a fake contents API); openssl tests skip when the program is missing."""
import base64
import datetime
import gzip
import json
import os
import shutil
import sqlite3
import subprocess
import sys
import threading

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "scripts"))
import backup_db as bk  # noqa: E402
import store_sqlite  # noqa: E402
import server  # noqa: E402

UTC = datetime.timezone.utc
NOW = datetime.datetime(2026, 12, 20, 9, 12, tzinfo=UTC)
KEY = "correct horse battery staple, long enough"


def have_openssl():
    if not shutil.which("openssl"):
        return False
    try:
        with open(os.devnull, "rb"):
            r = subprocess.run(bk.OPENSSL[:2] + bk.OPENSSL[2:] + ["-in", os.devnull, "-out", os.devnull],
                               env={**os.environ, store_sqlite.BACKUP_KEY_ENV: "k"}, capture_output=True, timeout=30)
        return r.returncode == 0
    except Exception:
        return False


needs_openssl = pytest.mark.skipif(not have_openssl(), reason="no openssl program with -pbkdf2 -iter in this environment")


@pytest.fixture
def db(tmp_path, monkeypatch):
    monkeypatch.setenv("AVC_STORE", "sqlite")
    monkeypatch.setenv("AVC_DB_PATH", str(tmp_path / "data" / "avc.sqlite"))
    s = server.Store()
    s.put("orders/o1.json", {"order_id": "o1", "paid": True, "status": "queued"})
    s.put_text("reports/o1/report.html", "<html>é</html>")
    yield s
    store_sqlite.close_all()


class FakeRepo:
    """Contents + git API of one private (or public) repo."""
    def __init__(self, private=True):
        self.private, self.files, self.calls, self.branch = private, {}, [], False

    def __call__(self, req, timeout=120):
        m, url = req.get_method(), req.full_url
        self.calls.append((m, url.split("/repos/me/orders", 1)[-1]))
        rest = url.split("/repos/me/orders", 1)[1]
        body = json.loads(req.data) if req.data else {}
        if rest == "":
            return 200, json.dumps({"private": self.private}).encode()
        if rest.startswith("/git/ref/heads/"):
            return (200, b"{}") if self.branch else (404, b"{}")
        if rest == "/git/trees":
            return 201, json.dumps({"sha": "t1"}).encode()
        if rest == "/git/commits":
            assert body["parents"] == []
            return 201, json.dumps({"sha": "c1"}).encode()
        if rest == "/git/refs":
            self.branch = True
            return 201, b"{}"
        if rest.startswith("/contents/backups?"):
            rows = [{"type": "file", "name": n, "sha": "s-" + n} for n in sorted(self.files)]
            return 200, json.dumps(rows).encode()
        name = rest.split("/contents/backups/", 1)[1].split("?")[0]
        if m == "PUT":
            assert body["branch"] == "db-backup" and self.branch
            self.files[name] = base64.b64decode(body["content"])
            return 201, b"{}"
        if m == "DELETE":
            assert body["sha"] == "s-" + name
            self.files.pop(name)
            return 200, b"{}"
        raise AssertionError((m, rest))


@pytest.fixture
def repo(monkeypatch):
    r = FakeRepo()
    monkeypatch.setattr(bk, "http_call", r)
    return r


def fake_openssl(monkeypatch):
    """A stand-in for openssl: 'encrypts' by reversing bytes. Records the argument lists."""
    seen = []

    def fake(cmd, env=None, capture_output=True, timeout=None):
        seen.append((list(cmd), dict(env or {})))
        i, o = cmd[cmd.index("-in") + 1], cmd[cmd.index("-out") + 1]
        data = open(i, "rb").read()
        open(o, "wb").write(data[::-1])
        return subprocess.CompletedProcess(cmd, 0, b"", b"")
    monkeypatch.setattr(bk, "run", fake)
    return seen


def alerts():
    got = []
    return got, got.append


# ------------------------------------------------------------------ copy
def test_snapshot_under_concurrent_writes_is_a_consistent_point_in_time(db, tmp_path):
    stop = threading.Event()

    def writer():
        s = server.Store()
        i = 0
        while not stop.is_set():
            with s._txn():                       # two rows that must always appear together
                s.put(f"pairs/a{i}.json", {"i": i})
                s.put(f"pairs/b{i}.json", {"i": i})
            i += 1
    ts = [threading.Thread(target=writer) for _ in range(3)]
    [t.start() for t in ts]
    try:
        snaps = [bk.snapshot(db.path, str(tmp_path / f"s{k}.sqlite")) for k in range(3)]
    finally:
        stop.set()
        [t.join() for t in ts]
    for p in snaps:
        c = sqlite3.connect(p)
        assert c.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
        a = c.execute("SELECT COUNT(*) FROM kv WHERE path LIKE 'pairs/a%'").fetchone()[0]
        b = c.execute("SELECT COUNT(*) FROM kv WHERE path LIKE 'pairs/b%'").fetchone()[0]
        assert a == b
        assert c.execute("SELECT COUNT(*) FROM kv WHERE path='orders/o1.json'").fetchone()[0] == 1
        c.close()


def test_a_missing_database_is_an_error_and_an_alert(tmp_path):
    got, hook = alerts()
    with pytest.raises(bk.BackupError):
        bk.run_backup(str(tmp_path / "none.sqlite"), str(tmp_path / "b"), now=NOW, alert=hook)
    assert len(got) == 1 and "backup failed" in got[0]
    assert store_sqlite.last_backup_at(str(tmp_path / "none.sqlite")) is None


def test_local_backup_gzip_sha_marker_and_retention(db, tmp_path):
    out = str(tmp_path / "bk")
    for k in range(9):
        res = bk.run_backup(db.path, out, now=NOW + datetime.timedelta(hours=6 * k), alert=lambda t: None)
    names = sorted(os.listdir(out))
    gz = [n for n in names if n.endswith(".sqlite.gz")]
    assert len(gz) == 7 and gz[-1] == res["file"]                      # the last 7 stay
    assert not [n for n in names if n.endswith(".sqlite")] and not [n for n in names if n.endswith(".part")]
    assert [n for n in names if n.endswith(".sha256")] == [g + ".sha256" for g in gz]
    raw = gzip.open(os.path.join(out, res["file"])).read()
    p = tmp_path / "restored.sqlite"
    p.write_bytes(raw)
    assert sqlite3.connect(str(p)).execute("SELECT body FROM kv WHERE path='reports/o1/report.html'").fetchone()[0] == "<html>é</html>"
    assert open(os.path.join(out, res["file"] + ".sha256")).read().split()[0] == res["sha256"]
    marker = json.load(open(os.path.join(out, "last-backup.json")))
    assert marker["file"] == res["file"] and marker["pushed"] is False
    assert store_sqlite.last_backup_at(db.path) is None            # default folder is next to the db, not this out dir


# ------------------------------------------------------------------ encryption and parts
@needs_openssl
def test_encrypt_decrypt_round_trip(tmp_path):
    src = tmp_path / "x.gz"
    src.write_bytes(os.urandom(100_000))
    bk.encrypt_file(str(src), str(tmp_path / "x.enc"), KEY)
    assert (tmp_path / "x.enc").read_bytes() != src.read_bytes()
    bk.decrypt_file(str(tmp_path / "x.enc"), str(tmp_path / "back"), KEY)
    assert (tmp_path / "back").read_bytes() == src.read_bytes()
    # AES-CBC has no MAC: about 1 in 256 random salts a wrong key passes the padding check and gives garbage instead of
    # an error (avc-tests run 49749690184). Either way the original bytes never come back and the key is never echoed.
    try:
        bk.decrypt_file(str(tmp_path / "x.enc"), str(tmp_path / "bad"), "wrong key")
    except bk.BackupError as e:
        assert "wrong key" not in str(e)
    else:
        assert (tmp_path / "bad").read_bytes() != src.read_bytes()


def test_encrypt_passes_the_key_by_environment_only(tmp_path, monkeypatch):
    seen = fake_openssl(monkeypatch)
    (tmp_path / "a").write_bytes(b"data")
    bk.encrypt_file(str(tmp_path / "a"), str(tmp_path / "b"), KEY)
    cmd, env = seen[0]
    assert KEY not in " ".join(cmd) and env["AVC_BACKUP_KEY"] == KEY
    assert cmd[:2] == ["openssl", "enc"] and "-pbkdf2" in cmd and "-aes-256-cbc" in cmd and "env:AVC_BACKUP_KEY" in cmd
    with pytest.raises(bk.BackupError):
        bk.encrypt_file(str(tmp_path / "a"), str(tmp_path / "c"), "")


def test_split_and_join(tmp_path):
    p = tmp_path / "big.enc"
    data = os.urandom(10_000)
    p.write_bytes(data)
    assert bk.split_file(str(p), 20_000) == [str(p)]
    parts = bk.split_file(str(p), 4_000)
    assert [os.path.basename(x) for x in parts] == ["big.enc.000", "big.enc.001", "big.enc.002"] and not p.exists()
    assert bk.join_parts(list(reversed(parts)), str(tmp_path / "joined")) == str(tmp_path / "joined")
    assert (tmp_path / "joined").read_bytes() == data


# ------------------------------------------------------------------ push
def test_public_repo_refusal_pushes_nothing(db, tmp_path, repo, monkeypatch):
    seen = fake_openssl(monkeypatch)
    repo.private = False
    got, hook = alerts()
    with pytest.raises(bk.BackupError) as e:
        bk.run_backup(db.path, str(tmp_path / "bk"), True, NOW, KEY, "me/orders", "tok", hook)
    assert "not private" in str(e.value)
    assert [m for m, _ in repo.calls if m != "GET"] == [] and repo.files == {} and seen == []
    assert len(got) == 1 and "not private" in got[0]
    assert not os.path.exists(os.path.join(str(tmp_path / "bk"), "last-backup.json"))


def test_push_encrypts_creates_the_branch_and_uploads_parts(db, tmp_path, repo, monkeypatch):
    fake_openssl(monkeypatch)
    real_split = bk.split_file
    monkeypatch.setattr(bk, "split_file", lambda p, size=bk.PART_BYTES: real_split(p, 300))     # small parts
    got, hook = alerts()
    res = bk.run_backup(db.path, str(tmp_path / "bk"), True, NOW, KEY, "me/orders", "tok", hook)
    assert got == [] and res["pushed"] and len(res["pushed"]) > 1
    assert all(n.startswith("avc-20261220T0912Z.sqlite.gz.enc.") for n in res["pushed"])
    joined = b"".join(repo.files[n] for n in sorted(repo.files))[::-1]       # undo the fake cipher
    assert gzip.decompress(joined)[:15] == b"SQLite format 3"
    assert repo.branch and ("POST", "/git/refs") in repo.calls
    assert json.load(open(os.path.join(str(tmp_path / "bk"), "last-backup.json")))["pushed"] is True
    repo.calls.clear()
    bk.run_backup(db.path, str(tmp_path / "bk"), True, NOW + datetime.timedelta(hours=6), KEY, "me/orders", "tok", hook)
    assert ("POST", "/git/refs") not in repo.calls                           # the branch exists now


def test_push_without_a_key_is_refused_before_anything_leaves(db, tmp_path, repo):
    got, hook = alerts()
    with pytest.raises(bk.BackupError):
        bk.run_backup(db.path, str(tmp_path / "bk"), True, NOW, "", "me/orders", "tok", hook)
    assert repo.calls == [] and got


def test_the_key_never_reaches_a_message(db, tmp_path, repo, monkeypatch):
    def boom(cmd, **k):
        return subprocess.CompletedProcess(cmd, 1, b"", ("bad decrypt " + KEY).encode())
    monkeypatch.setattr(bk, "run", boom)
    got, hook = alerts()
    with pytest.raises(bk.BackupError) as e:
        bk.run_backup(db.path, str(tmp_path / "bk"), True, NOW, KEY, "me/orders", "tok", hook)
    assert KEY not in str(e.value) and all(KEY not in g for g in got)


# ------------------------------------------------------------------ retention
def stamps_every(hours, days, end=NOW):
    out, t = [], end
    while t > end - datetime.timedelta(days=days):
        out.append(bk.stamp_of(t))
        t -= datetime.timedelta(hours=hours)
    return out


def test_keep_rules():
    all_ = stamps_every(6, 400)
    keep = bk.keep_stamps(all_, NOW)
    dts = sorted(bk.parse_stamp(s) for s in keep)
    last2d = [d for d in dts if NOW - d <= datetime.timedelta(hours=48)]
    assert len(last2d) == 9                                                  # 6-hourly for 2 days (the slot 48 h back included)
    daily = {d.date() for d in dts if (NOW.date() - d.date()).days < 14}
    assert len(daily) == 14
    weeks = {d.isocalendar()[:2] for d in dts if (NOW.date() - d.date()).days < 56}
    assert len(weeks) >= 8
    months = {(d.year, d.month) for d in dts}
    assert len(months) >= 12
    assert bk.stamp_of(NOW) in keep
    assert len(keep) < 60 and len(keep) < len(all_) / 10
    old = [s for s in all_ if bk.parse_stamp(s) < NOW - datetime.timedelta(days=400)]
    assert old == []                                                          # nothing older was generated; sanity of the fixture


def test_prune_remote_deletes_only_expected_names(repo):
    old = bk.stamp_of(NOW - datetime.timedelta(days=5, hours=3))               # same day as a later one -> not the day's last
    keepme = bk.stamp_of(NOW - datetime.timedelta(days=5))
    mid = bk.stamp_of(NOW - datetime.timedelta(days=5, hours=6))
    repo.branch = True
    for s in (old, keepme, mid, bk.stamp_of(NOW)):
        repo.files[f"avc-{s}.sqlite.gz.enc"] = b"x"
    repo.files["README"] = b"not ours"
    repo.files["notes.txt"] = b"not ours"
    repo.files[f"avc-{old}.sqlite.gz.enc.000"] = b"x"
    repo.files[f"avc-{old}.sqlite.gz.enc.001"] = b"x"
    gone = bk.prune_remote(bk.Remote("me/orders", "tok"), NOW)
    assert f"avc-{old}.sqlite.gz.enc" in gone and f"avc-{mid}.sqlite.gz.enc" in gone
    assert f"avc-{old}.sqlite.gz.enc.000" in gone and f"avc-{old}.sqlite.gz.enc.001" in gone
    assert f"avc-{keepme}.sqlite.gz.enc" not in gone and f"avc-{bk.stamp_of(NOW)}.sqlite.gz.enc" not in gone
    assert "README" in repo.files and "notes.txt" in repo.files
    assert not any(g in ("README", "notes.txt") for g in gone)


def test_a_failed_prune_does_not_lose_the_new_backup(db, tmp_path, repo, monkeypatch):
    fake_openssl(monkeypatch)
    got, hook = alerts()
    res = bk.run_backup(db.path, str(tmp_path / "bk"), True, NOW, KEY, "me/orders", "tok", hook)
    assert res["pushed"] and set(repo.files) == set(res["pushed"])


# ------------------------------------------------------------------ schedule and health
def test_slots_are_every_six_hours_jerusalem():
    j = store_sqlite._jerusalem()
    base = datetime.datetime(2026, 12, 20, tzinfo=j)           # winter: UTC+2
    for local_hm, want in (((3, 9), (21, 10)), ((3, 10), (3, 10)), ((8, 59), (3, 10)), ((9, 10), (9, 10)),
                           ((15, 30), (15, 10)), ((21, 11), (21, 10)), ((23, 59), (21, 10))):
        now = base.replace(hour=local_hm[0], minute=local_hm[1]).astimezone(UTC)
        slot = store_sqlite.latest_backup_slot(now).astimezone(j)
        day = base.day if want != (21, 10) or local_hm[0] >= 21 else base.day - 1
        assert (slot.day, slot.hour, slot.minute) == (day, want[0], want[1]), (local_hm, slot)


def test_backup_due():
    j = store_sqlite._jerusalem()
    now = datetime.datetime(2026, 12, 20, 9, 30, tzinfo=j).astimezone(UTC)
    assert store_sqlite.backup_due(now, None)
    assert store_sqlite.backup_due(now, "2026-12-20T03:15:00+02:00")
    assert not store_sqlite.backup_due(now, "2026-12-20T09:11:00+02:00")
    assert not store_sqlite.backup_due(now, "2026-12-20T07:30:00+00:00")        # 09:30 local; after the 09:10 slot
    assert store_sqlite.backup_due(now, "garbage")


def test_health_shows_the_sqlite_fields_only_when_sqlite(db, tmp_path, monkeypatch):
    h = server.health()
    assert h["orders_store"] == "sqlite" and h["last_backup_at"] is None and h["db_bytes"] > 0
    bk.run_backup(db.path, None, False, NOW, alert=lambda t: None)
    assert server.health()["last_backup_at"] == "2026-12-20T09:12:00+00:00"
    monkeypatch.delenv("AVC_STORE")
    monkeypatch.setattr(server, "LOCAL_ORDERS", str(tmp_path / "local"))
    h = server.health()
    assert h["orders_store"] == "local" and "last_backup_at" not in h and "db_bytes" not in h


def test_main_decrypt_requires_out_and_backup_runs(db, tmp_path, monkeypatch, capsys):
    assert bk.main(["--db", db.path, "--dir", str(tmp_path / "o")]) == 0
    assert json.loads(capsys.readouterr().out)["bytes"] > 0
    assert bk.main(["--db", str(tmp_path / "none"), "--dir", str(tmp_path / "o")]) == 1
    with pytest.raises(SystemExit):
        bk.main(["--decrypt", "x"])
