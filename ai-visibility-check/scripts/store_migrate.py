#!/usr/bin/env python3
"""Copy the private order store into the SQLite store and prove the copy (CR-avc-sqlite-store, M1-M4). Reads the source only.

  store_migrate.py --from github|DIR --to /data/avc.sqlite [--dry-run] [--final] [--skip-existing] [--sleep S]
  store_migrate.py --from /data/avc.sqlite --to github|DIR --reverse --since 2026-12-20T10:00:00   (rollback export)

--from github reads the repo named by ORDERS_REPO with ORDERS_GITHUB_TOKEN (one trees call for the file list, then one blob read per file;
use --sleep and --skip-existing to run in slices under the 5,000 requests an hour quota). --from DIR reads a local order folder.
--dry-run writes nothing: it reads the source and checks it (counts per folder, every order parses, every token resolves, every ready
order has its report). Without it the rows are copied byte for byte and the copy is verified: counts per folder, sha256 and git blob sha
of every row, and the same integrity checks on the copy. --final is the incremental pass of the cutover window (only rows whose source sha
changed are copied, then the full verification); a clean second pass copies 0 rows. --reverse exports rows created or changed in SQLite
since a time into the old store with create-only writes; a row that exists there with other content is reported, never overwritten.
Exit 0 only when there is no diff and no problem. Keys are never printed."""
import argparse
import base64
import datetime
import hashlib
import json
import os
import sys
import time
import urllib.parse
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.normpath(os.path.join(HERE, "..", "site")))
import store_sqlite  # noqa: E402

API = "https://api.github.com"
sleep = time.sleep          # tests replace it
CLOSED_FOR_REPORT = "ready"


def http_call(req, timeout=30):
    """-> (status, body bytes). Tests replace this."""
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, r.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read()


def blob_sha(raw):
    return hashlib.sha1(b"blob %d\0" % len(raw) + raw).hexdigest()


def sha256(raw):
    return hashlib.sha256(raw).hexdigest()


# ------------------------------------------------------------------ sources and destinations
class DirSource:
    """A local order folder (the sandbox store, or a checkout of the orders repo)."""
    def __init__(self, root):
        self.root = root

    def listing(self):
        out = {}
        for dp, _, names in os.walk(self.root):
            if os.path.relpath(dp, self.root).split(os.sep)[0] == ".git":
                continue
            for n in names:
                if n.endswith(".tmp"):
                    continue
                full = os.path.join(dp, n)
                rel = os.path.relpath(full, self.root).replace(os.sep, "/")
                with open(full, "rb") as f:
                    out[rel] = blob_sha(f.read())
        return out

    def read(self, path, sha=None):
        with open(os.path.join(self.root, *path.split("/")), "rb") as f:
            return f.read()


class GithubApi:
    def __init__(self, repo=None, token=None, branch=None):
        self.repo = (repo or os.environ.get("ORDERS_REPO", "")).strip()
        self.token = (token or os.environ.get("ORDERS_GITHUB_TOKEN", "")).strip()
        self.branch = branch
        if not (self.repo and self.token):
            raise SystemExit("ORDERS_REPO and ORDERS_GITHUB_TOKEN are needed for the github side")

    def call(self, method, url, data=None):
        hdr = {"Authorization": "Bearer " + self.token, "Accept": "application/vnd.github+json",
               "X-GitHub-Api-Version": "2022-11-28", "User-Agent": "aivis-orders-migrate"}
        if data is not None:
            hdr["Content-Type"] = "application/json"
        st = 0
        for attempt in range(4):
            st, body = http_call(urllib.request.Request(url, data=None if data is None else json.dumps(data).encode(),
                                                        method=method, headers=hdr))
            if st in (403, 429) or 500 <= st < 600:
                sleep(2 ** attempt)
                continue
            return st, body
        raise RuntimeError(f"github {method} failed ({st})")


class GithubSource(GithubApi):
    """Read side: one git trees call lists every file, one blob call reads a file."""
    def listing(self):
        st, body = self.call("GET", f"{API}/repos/{self.repo}")
        if st != 200:
            raise RuntimeError(f"repo read failed ({st})")
        branch = self.branch or json.loads(body).get("default_branch") or "main"
        st, body = self.call("GET", f"{API}/repos/{self.repo}/git/trees/{urllib.parse.quote(branch)}?recursive=1")
        if st != 200:
            raise RuntimeError(f"tree read failed ({st})")
        j = json.loads(body)
        if j.get("truncated"):
            raise RuntimeError("the file list is truncated by GitHub; use --from DIR with a checkout instead")
        return {e["path"]: e["sha"] for e in j.get("tree", []) if e.get("type") == "blob" and not e["path"].endswith(".tmp")}

    def read(self, path, sha=None):
        st, body = self.call("GET", f"{API}/repos/{self.repo}/git/blobs/{sha}")
        if st != 200:
            raise RuntimeError(f"blob read failed ({st})")
        j = json.loads(body)
        if j.get("encoding") != "base64":
            raise RuntimeError("unexpected blob encoding")
        return base64.b64decode(j["content"])


class GithubDest(GithubApi):
    """Write side of --reverse: create-only. A path that exists is compared, never replaced."""
    def _url(self, path):
        return f"{API}/repos/{self.repo}/contents/{urllib.parse.quote(path)}"

    def read(self, path):
        st, body = self.call("GET", self._url(path))
        if st == 404:
            return None
        if st != 200:
            raise RuntimeError(f"read failed ({st})")
        return base64.b64decode(json.loads(body)["content"])

    def create(self, path, raw):
        st, _ = self.call("PUT", self._url(path), {"message": "order data", "content": base64.b64encode(raw).decode()})
        if st in (200, 201):
            return True
        if st in (409, 422):
            return False
        raise RuntimeError(f"write failed ({st})")


class DirDest:
    def __init__(self, root):
        self.root = root

    def read(self, path):
        f = os.path.join(self.root, *path.split("/"))
        if not os.path.isfile(f):
            return None
        with open(f, "rb") as fh:
            return fh.read()

    def create(self, path, raw):
        f = os.path.join(self.root, *path.split("/"))
        os.makedirs(os.path.dirname(f), exist_ok=True)
        try:
            with open(f, "xb") as fh:
                fh.write(raw)
        except FileExistsError:
            return False
        return True


def make_source(spec):
    return GithubSource() if spec == "github" else DirSource(spec)


def make_dest(spec):
    return GithubDest() if spec == "github" else DirDest(spec)


# ------------------------------------------------------------------ the copy
META = "CREATE TABLE IF NOT EXISTS migrate_src (path TEXT PRIMARY KEY, src_sha TEXT NOT NULL, sha256 TEXT NOT NULL, copied_at TEXT NOT NULL)"


def prefix_of(path):
    return path.split("/", 1)[0]


def counts(paths):
    out = {}
    for p in paths:
        out[prefix_of(p)] = out.get(prefix_of(p), 0) + 1
    return out


class Report:
    def __init__(self):
        self.problems = []
        self.copied = self.unchanged = self.skipped = 0
        self.src_counts, self.dst_counts = {}, {}
        self.order_status = {}

    def problem(self, text):
        self.problems.append(text)

    def lines(self):
        out = [f"copied {self.copied}, unchanged {self.unchanged}, skipped {self.skipped}"]
        names = sorted(set(self.src_counts) | set(self.dst_counts))
        if names:
            out.append("folder                     source   target")
            for n in names:
                s, d = self.src_counts.get(n, 0), self.dst_counts.get(n, 0)
                out.append(f"{n:<26} {s:>6}   {d:>6}{'' if s == d else '   <-- DIFF'}")
        if self.order_status:
            out.append("orders by status: " + ", ".join(f"{k} {v}" for k, v in sorted(self.order_status.items())))
        out += [f"PROBLEM: {p}" for p in self.problems]
        out.append("RESULT: " + ("OK, no diff" if not self.problems else f"{len(self.problems)} problem(s)"))
        return out


def _decode(raw):
    return raw.decode("utf-8")


def source_checks(listing, read, rep):
    """The integrity rules on the source itself (what --dry-run can say without writing). `read(path)` -> text or None."""
    orders = {}
    for p in sorted(listing):
        if p.startswith("orders/") and p.endswith(".json") and p.count("/") == 1:
            t = read(p)
            try:
                o = json.loads(t)
            except (ValueError, TypeError):
                rep.problem(f"{p}: not JSON")
                continue
            if not isinstance(o, dict) or not o.get("order_id"):
                rep.problem(f"{p}: no order_id")
                continue
            if p != f"orders/{o['order_id']}.json":
                rep.problem(f"{p}: order_id {o['order_id']} does not match the file name")
            orders[o["order_id"]] = o
            rep.order_status[str(o.get("status") or "(none)")] = rep.order_status.get(str(o.get("status") or "(none)"), 0) + 1
    for p in sorted(listing):
        if p.startswith("tokens/") and p.endswith(".json") and p.count("/") == 1:
            try:
                idx = json.loads(read(p))
                o = orders.get(idx.get("order_id"))
            except (ValueError, AttributeError, TypeError):
                rep.problem(f"{p}: not a token record")
                continue
            if o is None:
                rep.problem(f"{p}: no such order")
            elif hashlib.sha256(str(o.get("token", "")).encode()).hexdigest() != p[len("tokens/"):-len(".json")]:
                rep.problem(f"{p}: the order's token does not match")
    for oid, o in orders.items():
        if o.get("status") == CLOSED_FOR_REPORT and f"reports/{oid}/report.html" not in listing:
            rep.problem(f"orders/{oid}.json is ready but reports/{oid}/report.html is missing")
    return rep


def _db(path):
    c = store_sqlite.connection(path)
    c.execute(META)
    return c


def migrate(source, db_path, dry_run=False, final=False, skip_existing=False, nap=0.0, log=print):
    """-> Report. Copies (unless dry_run), then verifies (unless dry_run). final: always compare the source sha (no skip-existing)."""
    rep = Report()
    listing = source.listing()
    rep.src_counts = counts(listing)
    if dry_run:
        cache = {}

        def read(p):
            if p not in cache:
                cache[p] = _decode(source.read(p, listing[p]))
                if nap:
                    sleep(nap)
            return cache[p]
        try:
            source_checks(listing, read, rep)
            for p in sorted(listing):
                if p not in cache and p.endswith(".json"):
                    read(p)
        except UnicodeDecodeError:
            rep.problem("a source file is not UTF-8 text")
        rep.skipped = len(listing)
        rep.dst_counts = rep.src_counts
        return rep
    skip_existing = skip_existing and not final
    st = store_sqlite.SqliteStore(db_path)
    c = _db(db_path)
    done = dict(c.execute("SELECT path, src_sha FROM migrate_src").fetchall())
    for i, p in enumerate(sorted(listing)):
        sha = listing[p]
        if p in done and done[p] == sha:
            rep.unchanged += 1
            continue
        if p in done and skip_existing:
            rep.skipped += 1
            continue
        try:
            store_sqlite.check_path(p)
            raw = source.read(p, sha)
            text = _decode(raw)
        except (ValueError, UnicodeDecodeError) as e:
            rep.problem(f"{p}: cannot copy ({type(e).__name__})")
            continue
        with st._txn():          # the row and the record of its source sha commit together
            st.import_row(p, text)
            c.execute("INSERT OR REPLACE INTO migrate_src(path, src_sha, sha256, copied_at) VALUES(?,?,?,?)",
                      (p, sha, sha256(raw), store_sqlite._now()))
        rep.copied += 1
        if nap:
            sleep(nap)
        if (i + 1) % 500 == 0:
            log(f"... {i + 1} of {len(listing)}")
    verify(listing, db_path, rep)
    return rep


def verify(listing, db_path, rep):
    """Counts per folder, sha256 and blob sha of every row, and the integrity rules on the copy."""
    c = _db(db_path)
    present = set()
    for p, body, h in c.execute("SELECT kv.path, kv.body, m.sha256 FROM kv LEFT JOIN migrate_src m ON m.path = kv.path"):
        present.add(p)
        sha = listing.get(p)
        if sha is None:
            continue
        raw = body.encode("utf-8")
        if sha256(raw) != h:
            rep.problem(f"{p}: sha256 differs from what was read")
        elif blob_sha(raw) != sha:
            rep.problem(f"{p}: the source changed after it was copied (run --final)")
    rep.dst_counts = counts(present)
    rep.src_counts = counts(listing)
    for n in sorted(set(rep.src_counts) | set(rep.dst_counts)):
        if rep.src_counts.get(n, 0) != rep.dst_counts.get(n, 0):
            rep.problem(f"folder {n}: {rep.src_counts.get(n, 0)} in the source, {rep.dst_counts.get(n, 0)} in the copy")
    for p in sorted(set(listing) - present):
        rep.problem(f"{p}: missing in the copy")
    for p in sorted(present - set(listing)):
        rep.problem(f"{p}: in the copy but not in the source")

    def read(p):
        r = c.execute("SELECT body FROM kv WHERE path=?", (p,)).fetchone()
        return r[0] if r else "null"
    source_checks({p: 1 for p in present}, read, rep)
    return rep


# ------------------------------------------------------------------ rollback export
def to_utc(s):
    d = datetime.datetime.fromisoformat(s)
    if d.tzinfo is None:
        d = d.replace(tzinfo=datetime.timezone.utc)
    return d.astimezone(datetime.timezone.utc).isoformat(timespec="seconds")


def reverse(db_path, dest, since, log=print):
    """Rows created or changed in SQLite at or after `since`, written to the old store create-only. -> Report (copied = created)."""
    rep = Report()
    since = to_utc(since)
    c = store_sqlite.connection(db_path)
    rows = c.execute("SELECT path, body FROM kv WHERE updated_at >= ? ORDER BY path", (since,)).fetchall()
    rep.src_counts = counts(p for p, _ in rows)
    for p, body in rows:
        raw = body.encode("utf-8")
        if dest.create(p, raw):
            rep.copied += 1
            continue
        old = dest.read(p)
        if old == raw:
            rep.unchanged += 1
        else:
            rep.problem(f"{p}: exists in the old store with other content (not overwritten)")
    rep.dst_counts = rep.src_counts if not rep.problems else {}
    return rep


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--from", dest="src", required=True, help="github, or a folder (or, with --reverse, the sqlite file)")
    ap.add_argument("--to", dest="dst", required=True, help="the sqlite file (or, with --reverse, github or a folder)")
    ap.add_argument("--dry-run", action="store_true", help="read and check the source, write nothing")
    ap.add_argument("--final", action="store_true", help="the incremental pass of the cutover window")
    ap.add_argument("--skip-existing", action="store_true", help="do not re-read rows already copied (resume a sliced run)")
    ap.add_argument("--reverse", action="store_true", help="export rows made in SQLite since --since to the old store")
    ap.add_argument("--since", help="ISO time of the cutover (with --reverse)")
    ap.add_argument("--sleep", type=float, default=0.0, help="seconds to wait after each source read")
    a = ap.parse_args(argv)
    if a.reverse:
        if not a.since:
            ap.error("--reverse needs --since")
        rep = reverse(a.src, make_dest(a.dst), a.since)
    else:
        if a.since:
            ap.error("--since is for --reverse")
        rep = migrate(make_source(a.src), a.dst, dry_run=a.dry_run, final=a.final, skip_existing=a.skip_existing, nap=a.sleep)
    print("\n".join(rep.lines()))
    return 1 if rep.problems else 0


if __name__ == "__main__":
    sys.exit(main())
