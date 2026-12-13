#!/usr/bin/env python3
"""Back up the SQLite order store (CR-avc-sqlite-store, section 3 and DOM amendments 1-2). Stdlib plus the `openssl` program.

  backup_db.py [--db /data/avc.sqlite] [--dir /data/backup] [--push]
  backup_db.py --decrypt PART [PART ...] --out FILE.sqlite.gz        (restore step: needs AVC_BACKUP_KEY)

One run: SQLite online backup of the live file (writers keep working), PRAGMA integrity_check of the copy, gzip, sha256, local copies
(the last 7 are kept), then with --push: check that the orders repo is PRIVATE (else abort, alert, nothing is sent), encrypt with
`openssl enc -aes-256-cbc -pbkdf2` (passphrase from env AVC_BACKUP_KEY, passed by variable name, never on a command line), split in
50 MB parts, upload to the branch `db-backup` of the orders repo (ORDERS_REPO, ORDERS_GITHUB_TOKEN), and prune that branch to 6-hourly
for 2 days, 14 daily, 8 weekly, 12 monthly (only files with our own name pattern are ever deleted). On success it writes
<backup dir>/last-backup.json, which /health/full reports as last_backup_at. Any failure raises an alert and exits 1. The server runs
this itself every 6 hours (03:10, 09:10, 15:10, 21:10 Asia/Jerusalem)."""
import argparse
import base64
import datetime
import gzip
import hashlib
import json
import os
import re
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import urllib.parse
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.normpath(os.path.join(HERE, "..", "site")))
import store_sqlite  # noqa: E402

API = "https://api.github.com"
BRANCH = "db-backup"
REMOTE_DIR = "backups"
PART_BYTES = 50 * 1024 * 1024
KEEP_LOCAL = 7
OPENSSL = ["openssl", "enc", "-aes-256-cbc", "-pbkdf2", "-iter", "200000", "-salt", "-pass", "env:" + store_sqlite.BACKUP_KEY_ENV]
NAME_RE = re.compile(r"^avc-(\d{8}T\d{4}Z)\.sqlite\.gz\.enc(?:\.(\d{3}))?$")
LOCAL_RE = re.compile(r"^avc-(\d{8}T\d{4}Z)\.sqlite\.gz$")
run = subprocess.run            # tests replace it


class BackupError(RuntimeError):
    pass


def http_call(req, timeout=120):
    """-> (status, body bytes). Tests replace this."""
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, r.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read()


def stamp_of(now):
    return now.astimezone(datetime.timezone.utc).strftime("%Y%m%dT%H%MZ")


def parse_stamp(s):
    return datetime.datetime.strptime(s, "%Y%m%dT%H%MZ").replace(tzinfo=datetime.timezone.utc)


# ------------------------------------------------------------------ the copy
def snapshot(db, dest):
    """Online backup of `db` into the new file `dest`; integrity_check must say ok. Writers on `db` are not blocked."""
    if not os.path.isfile(db):
        raise BackupError("the database file does not exist")
    src = sqlite3.connect(db, timeout=30)
    try:
        dst = sqlite3.connect(dest)
        try:
            src.backup(dst)
            res = dst.execute("PRAGMA integrity_check").fetchall()
        finally:
            dst.close()
    except sqlite3.Error as e:
        raise BackupError(f"backup failed ({type(e).__name__})") from None
    finally:
        src.close()
    if res != [("ok",)]:
        raise BackupError("the backup copy failed integrity_check")
    return dest


def gzip_file(src, dst):
    with open(src, "rb") as i, gzip.GzipFile(dst, "wb", compresslevel=6, mtime=0) as o:
        shutil.copyfileobj(i, o, 1 << 20)
    return dst


def file_sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _openssl(args_in, args_out, key, decrypt):
    if not key:
        raise BackupError(store_sqlite.BACKUP_KEY_ENV + " is not set")
    cmd = OPENSSL[:2] + (["-d"] if decrypt else []) + OPENSSL[2:] + ["-in", args_in, "-out", args_out]
    r = run(cmd, env={**os.environ, store_sqlite.BACKUP_KEY_ENV: key}, capture_output=True, timeout=1800)
    if r.returncode != 0:
        raise BackupError("openssl " + ("decrypt" if decrypt else "encrypt") + f" failed (exit {r.returncode})")   # never echo stderr: it may name the key


def encrypt_file(src, dst, key):
    _openssl(src, dst, key, False)


def decrypt_file(src, dst, key):
    _openssl(src, dst, key, True)


def split_file(path, size=PART_BYTES):
    """The file itself when it fits in one part, else path.000, path.001 ... (the original is removed). -> list of paths."""
    if os.path.getsize(path) <= size:
        return [path]
    parts = []
    with open(path, "rb") as f:
        while True:
            chunk = f.read(size)
            if not chunk:
                break
            p = f"{path}.{len(parts):03d}"
            with open(p, "wb") as o:
                o.write(chunk)
            parts.append(p)
    os.remove(path)
    return parts


def join_parts(parts, out):
    """Parts in name order, back into one file."""
    with open(out, "wb") as o:
        for p in sorted(parts):
            with open(p, "rb") as f:
                shutil.copyfileobj(f, o, 1 << 20)
    return out


# ------------------------------------------------------------------ retention
def keep_stamps(stamps, now):
    """Which backups to keep: all of the last 2 days (6-hourly), the last of each day for 14 days, of each ISO week for 8 weeks,
    of each month for 12 months. The newest is always kept. -> set of stamps."""
    when = {s: parse_stamp(s) for s in stamps}
    keep = set()
    if when:
        keep.add(max(when, key=when.get))
    keep |= {s for s, d in when.items() if now - d <= datetime.timedelta(hours=48)}
    today = now.date()

    def last_of(keyfn, ok):
        best = {}
        for s, d in when.items():
            if ok(d):
                k = keyfn(d)
                if k not in best or d > when[best[k]]:
                    best[k] = s
        return set(best.values())
    keep |= last_of(lambda d: d.date(), lambda d: (today - d.date()).days < 14)
    keep |= last_of(lambda d: d.isocalendar()[:2], lambda d: (today - d.date()).days < 8 * 7)
    keep |= last_of(lambda d: (d.year, d.month), lambda d: (today.year * 12 + today.month) - (d.year * 12 + d.month) < 12)
    return keep


def prune_local(folder, keep=KEEP_LOCAL):
    names = sorted(n for n in os.listdir(folder) if LOCAL_RE.match(n))
    for n in names[:-keep] if keep else names:
        for suffix in ("", ".sha256"):
            try:
                os.remove(os.path.join(folder, n + suffix))
            except OSError:
                pass


# ------------------------------------------------------------------ the private repo
class Remote:
    def __init__(self, repo, token):
        self.repo, self.token = repo, token

    def call(self, method, path, data=None, retries=3):
        hdr = {"Authorization": "Bearer " + self.token, "Accept": "application/vnd.github+json",
               "X-GitHub-Api-Version": "2022-11-28", "User-Agent": "aivis-db-backup"}
        if data is not None:
            hdr["Content-Type"] = "application/json"
        st, body = 0, b""
        for attempt in range(retries):
            st, body = http_call(urllib.request.Request(f"{API}/repos/{self.repo}{path}", method=method, headers=hdr,
                                                        data=None if data is None else json.dumps(data).encode()))
            if st == 429 or 500 <= st < 600:
                continue
            break
        return st, body

    def check_private(self):
        st, body = self.call("GET", "")
        if st != 200:
            raise BackupError(f"cannot read the repository ({st})")
        if json.loads(body).get("private") is not True:
            raise BackupError("the orders repository is not private: nothing was pushed")

    def ensure_branch(self):
        st, _ = self.call("GET", f"/git/ref/heads/{BRANCH}")
        if st == 200:
            return
        if st != 404:
            raise BackupError(f"branch check failed ({st})")
        st, body = self.call("POST", "/git/trees", {"tree": [{"path": "README", "mode": "100644", "type": "blob",
                                                              "content": "encrypted database backups\n"}]})
        if st != 201:
            raise BackupError(f"branch create failed ({st})")
        st, body = self.call("POST", "/git/commits", {"message": "db-backup branch", "tree": json.loads(body)["sha"], "parents": []})
        if st != 201:
            raise BackupError(f"branch create failed ({st})")
        st, _ = self.call("POST", "/git/refs", {"ref": f"refs/heads/{BRANCH}", "sha": json.loads(body)["sha"]})
        if st not in (201, 422):
            raise BackupError(f"branch create failed ({st})")

    def files(self):
        """{name: sha} of the files in backups/ on the branch."""
        out, page = {}, 1
        while True:
            st, body = self.call("GET", f"/contents/{REMOTE_DIR}?ref={BRANCH}&per_page=100&page={page}")
            if st == 404:
                return out
            if st != 200:
                raise BackupError(f"listing failed ({st})")
            rows = [r for r in json.loads(body) if r.get("type") == "file"]
            out.update({r["name"]: r["sha"] for r in rows})
            if len(rows) < 100:
                return out
            page += 1

    def put(self, name, raw):
        path = urllib.parse.quote(f"{REMOTE_DIR}/{name}")
        st, _ = self.call("PUT", f"/contents/{path}", {"message": "db backup", "branch": BRANCH, "content": base64.b64encode(raw).decode()})
        if st not in (200, 201):
            raise BackupError(f"upload of {name} failed ({st})")

    def delete(self, name, sha):
        path = urllib.parse.quote(f"{REMOTE_DIR}/{name}")
        st, _ = self.call("DELETE", f"/contents/{path}", {"message": "db backup retention", "branch": BRANCH, "sha": sha})
        if st not in (200, 404):
            raise BackupError(f"delete of {name} failed ({st})")


def prune_remote(remote, now):
    """Delete the backups the retention rules do not keep. Only files whose name matches NAME_RE. -> sorted list of deleted names."""
    files = {n: s for n, s in remote.files().items() if NAME_RE.match(n)}
    stamps = {NAME_RE.match(n).group(1) for n in files}
    keep = keep_stamps(stamps, now)
    gone = sorted(n for n in files if NAME_RE.match(n).group(1) not in keep)
    for n in gone:
        remote.delete(n, files[n])
    return gone


def push(gz_path, stamp, key, repo, token, now, workdir):
    remote = Remote(repo, token)
    remote.check_private()
    enc = os.path.join(workdir, f"avc-{stamp}.sqlite.gz.enc")
    encrypt_file(gz_path, enc, key)
    parts = split_file(enc)
    remote.ensure_branch()
    for p in parts:
        with open(p, "rb") as f:
            remote.put(os.path.basename(p), f.read())
    return [os.path.basename(p) for p in parts], prune_remote(remote, now)


# ------------------------------------------------------------------ one run
def post_alert(text):
    """The same webhook the server alerts to (ORDER_ALERT_WEBHOOK_URL); no target set: stderr."""
    url = os.environ.get("ORDER_ALERT_WEBHOOK_URL", "").strip()
    text = re.sub(r"https?://\S+", "[link]", text)
    if not url:
        print("alert (no target set): " + text, file=sys.stderr)
        return False
    try:
        st, _ = http_call(urllib.request.Request(url, data=json.dumps({"text": text, "content": text}).encode(), method="POST",
                                                 headers={"Content-Type": "application/json", "User-Agent": "aivis-alert"}), 15)
        return 200 <= st < 300
    except Exception:
        return False


def run_backup(db=None, outdir=None, do_push=False, now=None, key=None, repo=None, token=None, alert=post_alert):
    """-> dict (file, sha256, bytes, pushed parts, pruned). Raises BackupError after sending one alert."""
    db = db or store_sqlite.db_path()
    outdir = outdir or store_sqlite.backup_dir(db)
    now = now or datetime.datetime.now(datetime.timezone.utc)
    key = key if key is not None else os.environ.get(store_sqlite.BACKUP_KEY_ENV, "")
    repo = repo if repo is not None else os.environ.get("ORDERS_REPO", "").strip()
    token = token if token is not None else os.environ.get("ORDERS_GITHUB_TOKEN", "").strip()
    stamp = stamp_of(now)
    try:
        os.makedirs(outdir, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=outdir) as work:
            raw = snapshot(db, os.path.join(work, f"avc-{stamp}.sqlite"))
            gz = os.path.join(outdir, f"avc-{stamp}.sqlite.gz")
            gzip_file(raw, gz + ".part")
            os.replace(gz + ".part", gz)
            res = {"file": os.path.basename(gz), "sha256": file_sha256(gz), "bytes": os.path.getsize(gz), "pushed": [], "pruned": []}
            with open(gz + ".sha256", "w") as f:
                f.write(f"{res['sha256']}  {res['file']}\n")
            if do_push:
                if not (key and repo and token):
                    raise BackupError("push needs " + store_sqlite.BACKUP_KEY_ENV + ", ORDERS_REPO and ORDERS_GITHUB_TOKEN")
                res["pushed"], res["pruned"] = push(gz, stamp, key, repo, token, now, work)
        prune_local(outdir)
        marker = {"at": now.isoformat(timespec="seconds"), "file": res["file"], "sha256": res["sha256"], "bytes": res["bytes"],
                  "pushed": bool(res["pushed"])}
        tmp = os.path.join(outdir, "last-backup.json.part")
        with open(tmp, "w") as f:
            json.dump(marker, f)
        os.replace(tmp, os.path.join(outdir, "last-backup.json"))
        return res
    except BackupError as e:
        alert("[AVC] database backup failed: " + str(e))
        raise
    except (OSError, ValueError, subprocess.SubprocessError) as e:
        alert(f"[AVC] database backup failed ({type(e).__name__})")
        raise BackupError(f"backup failed ({type(e).__name__})") from None


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--db")
    ap.add_argument("--dir")
    ap.add_argument("--push", action="store_true", help="encrypt and upload to the private orders repo, branch db-backup")
    ap.add_argument("--decrypt", nargs="+", metavar="PART", help="restore step: join the downloaded parts and decrypt to --out (a .sqlite.gz)")
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    try:
        if a.decrypt:
            if not a.out:
                ap.error("--decrypt needs --out")
            with tempfile.TemporaryDirectory() as work:
                joined = join_parts(a.decrypt, os.path.join(work, "joined.enc"))
                decrypt_file(joined, a.out, os.environ.get(store_sqlite.BACKUP_KEY_ENV, ""))
            print("decrypted:", a.out)
            return 0
        res = run_backup(a.db, a.dir, a.push)
    except BackupError as e:
        print("backup failed:", e, file=sys.stderr)
        return 1
    print(json.dumps(res))
    return 0


if __name__ == "__main__":
    sys.exit(main())
