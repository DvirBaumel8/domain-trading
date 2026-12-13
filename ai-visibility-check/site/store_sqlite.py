"""SQLite order storage (CR-avc-sqlite-store, step M0). Same interface as server.GithubStore, one file on the VM volume.
Selected with AVC_STORE=sqlite (default off). Path-keyed key/value rows: the whole key schema is the path string.
WAL, synchronous=FULL, one connection per thread, create-only put, update in one BEGIN IMMEDIATE transaction.
Every database error becomes RuntimeError: a failed write is never a silent success (fail closed)."""
import datetime
import json
import os
import sqlite3
import threading

import delivery

DEFAULT_DB = "/data/avc.sqlite"
BACKUP_KEY_ENV = "AVC_BACKUP_KEY"      # read only by scripts/backup_db.py: the passphrase of the encrypted offsite copy
CLOSED_ORDER = ("ready", "held", "done", "delivered", "completed", "refunded")   # the exclusion list of delivery.sweep_orders
SCHEMA = """
CREATE TABLE IF NOT EXISTS kv (
  path TEXT PRIMARY KEY,
  folder TEXT NOT NULL,
  body TEXT NOT NULL,
  is_text INTEGER NOT NULL DEFAULT 0,
  ver INTEGER NOT NULL DEFAULT 1,
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL,
  status TEXT,
  paid INTEGER,
  open_flag INTEGER NOT NULL DEFAULT 0
);
CREATE INDEX IF NOT EXISTS kv_folder ON kv(folder, path);
CREATE INDEX IF NOT EXISTS kv_open ON kv(folder, path) WHERE open_flag=1;
"""
_INIT_LOCK = threading.Lock()
_INIT_DONE = set()
_LOCAL = threading.local()
_WLOCK = threading.RLock()      # one writer at a time inside this process; SQLite itself arbitrates between processes


def check_path(path):
    """A store path is relative, has no empty or '..' segment and no NUL or backslash. -> the path. ValueError otherwise."""
    if (not isinstance(path, str) or not path or path.startswith("/") or path.endswith("/") or "\0" in path
            or "\\" in path or any(seg in ("", ".", "..") for seg in path.split("/"))):
        raise ValueError("bad store path")
    return path


def is_open(folder, obj):
    """Is this record still to be worked on? orders: paid and not closed (the sweep rule); events: not done; reservations: not handled."""
    if not isinstance(obj, dict):
        return False
    if folder == "orders":
        if not obj.get("order_id") or obj.get("paid") is not True:
            return False
        return (obj.get("status") or "queued") not in CLOSED_ORDER
    if folder == "events":
        return obj.get("status") != "done"
    if folder == "reservations":
        return obj.get("status") not in ("handled", "done") and not obj.get("handled")
    return False


def _folder_of(path):
    return path.rpartition("/")[0]


def _now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")


def _derive(folder, obj):
    """-> (status, paid, open_flag) for the folders that have an open set, else (None, None, 0)."""
    if folder not in ("orders", "events", "reservations") or not isinstance(obj, dict):
        return None, None, 0
    st = obj.get("status")
    paid = obj.get("paid")
    return (str(st) if st is not None else None, (1 if paid is True else 0) if paid is not None else None,
            1 if is_open(folder, obj) else 0)


def db_path():
    return os.environ.get("AVC_DB_PATH", "").strip() or DEFAULT_DB


def backup_dir(path=None):
    """Local backup copies and the last-backup marker live in <folder of the db>/backup."""
    return os.path.join(os.path.dirname(path or db_path()) or ".", "backup")


def last_backup_at(path=None):
    """ISO time of the last backup that finished (scripts/backup_db.py writes last-backup.json), or None."""
    try:
        with open(os.path.join(backup_dir(path), "last-backup.json"), encoding="utf-8") as f:
            return str(json.load(f).get("at") or "") or None
    except (OSError, ValueError, AttributeError):
        return None


BACKUP_SLOTS = ((3, 10), (9, 10), (15, 10), (21, 10))      # Asia/Jerusalem, every 6 hours (DOM amendment 1)
BACKUP_STALE_SECONDS = 13 * 3600                           # two missed slots: alert


def _jerusalem():
    try:
        import zoneinfo
        return zoneinfo.ZoneInfo("Asia/Jerusalem")
    except Exception:           # no tz database in the image: a fixed UTC+2, an hour off in summer, still 4 slots a day
        return datetime.timezone(datetime.timedelta(hours=2))


def latest_backup_slot(now_utc):
    """The most recent scheduled backup time (UTC, aware) at or before `now_utc` (aware)."""
    tz = _jerusalem()
    local = now_utc.astimezone(tz)
    for back in (0, 1):
        day = (local - datetime.timedelta(days=back)).date()
        for h, m in reversed(BACKUP_SLOTS):
            slot = datetime.datetime(day.year, day.month, day.day, h, m, tzinfo=tz)
            if slot <= local:
                return slot.astimezone(datetime.timezone.utc)
    raise RuntimeError("no backup slot")        # unreachable: a slot exists in any 24 hours


def backup_due(now_utc, last_iso):
    """True when no backup has finished since the latest scheduled slot."""
    if not last_iso:
        return True
    try:
        last = datetime.datetime.fromisoformat(last_iso)
    except ValueError:
        return True
    if last.tzinfo is None:
        last = last.replace(tzinfo=datetime.timezone.utc)
    return last < latest_backup_slot(now_utc)


def close_all():
    """Close this thread's connections (tests, and a thread that is ending)."""
    for c in list(getattr(_LOCAL, "conns", {}).values()):
        try:
            c.close()
        except sqlite3.Error:
            pass
    _LOCAL.conns = {}
    _LOCAL.depth = {}


def _open(path):
    d = os.path.dirname(path)
    if d:
        os.makedirs(d, exist_ok=True)
    c = sqlite3.connect(path, timeout=5, isolation_level=None)
    c.execute("PRAGMA busy_timeout=5000")
    c.execute("PRAGMA synchronous=FULL")
    c.execute("PRAGMA foreign_keys=ON")
    with _INIT_LOCK:
        if path not in _INIT_DONE:
            c.execute("PRAGMA journal_mode=WAL")
            c.executescript(SCHEMA)
            _INIT_DONE.add(path)
    return c


def connection(path=None):
    """This thread's connection to the database (opened on first use)."""
    path = path or db_path()
    conns = getattr(_LOCAL, "conns", None)
    if conns is None:
        conns = _LOCAL.conns = {}
        _LOCAL.depth = {}
    c = conns.get(path)
    if c is None:
        try:
            c = conns[path] = _open(path)
        except (sqlite3.Error, OSError) as e:
            raise RuntimeError(f"orders store open failed ({type(e).__name__})") from None
    return c


def _fail(what, e):
    return RuntimeError(f"orders store {what} failed ({type(e).__name__})")


class SqliteStore:
    """Private order storage in one SQLite file."""
    SKIP = delivery.SKIP
    remote = False
    kind = "sqlite"

    def __init__(self, path=None):
        self.path = path or db_path()

    def _c(self):
        return connection(self.path)

    # ----- reads
    def _row(self, path):
        check_path(path)
        try:
            return self._c().execute("SELECT body, ver FROM kv WHERE path=?", (path,)).fetchone()
        except sqlite3.Error as e:
            raise _fail("read", e) from None

    def get(self, path):
        """-> (obj, ver) or (None, None)."""
        r = self._row(path)
        return (None, None) if r is None else (json.loads(r[0]), r[1])

    def get_raw(self, path):
        """-> (text, ver) or (None, None)."""
        r = self._row(path)
        return (None, None) if r is None else (r[0], r[1])

    def get_text(self, path):
        return self.get_raw(path)[0]

    def list_prefix(self, prefix):
        """Paths of the rows directly under a folder like 'orders/', sorted (never a deeper folder, never a .tmp name)."""
        folder = prefix.strip("/")
        try:
            rows = self._c().execute("SELECT path FROM kv WHERE folder=? ORDER BY path", (folder,)).fetchall()
        except sqlite3.Error as e:
            raise _fail("list", e) from None
        return [r[0] for r in rows if not r[0].endswith(".tmp")]

    def list_open(self, prefix):
        """-> [(path, obj)] of the open records under a folder (orders, events, reservations), sorted by path, from the kv_open index."""
        folder = prefix.strip("/")
        try:
            rows = self._c().execute("SELECT path, body FROM kv WHERE folder=? AND open_flag=1 ORDER BY path",
                                     (folder,)).fetchall()
        except sqlite3.Error as e:
            raise _fail("list", e) from None
        return [(p, json.loads(b)) for p, b in rows]

    # ----- writes
    def _write(self, path, body, is_text, overwrite, obj=None):
        """Insert, or upsert when overwrite. -> True when a row was written, False when create-only met an existing row."""
        check_path(path)
        folder = _folder_of(path)
        st, paid, op = (None, None, 0) if is_text else _derive(folder, obj)
        now = _now()
        sql = ("INSERT INTO kv(path,folder,body,is_text,ver,created_at,updated_at,status,paid,open_flag) VALUES(?,?,?,?,1,?,?,?,?,?) "
               + ("ON CONFLICT(path) DO UPDATE SET body=excluded.body, is_text=excluded.is_text, ver=kv.ver+1, "
                  "updated_at=excluded.updated_at, status=excluded.status, paid=excluded.paid, open_flag=excluded.open_flag"
                  if overwrite else "ON CONFLICT(path) DO NOTHING"))
        try:
            with _WLOCK:
                cur = self._c().execute(sql, (path, folder, body, 1 if is_text else 0, now, now, st, paid, op))
            return cur.rowcount > 0
        except sqlite3.Error as e:
            raise _fail("write", e) from None

    def put(self, path, obj, overwrite=False):
        """Create (or replace if overwrite). Returns False if it exists and overwrite is False."""
        return self._write(path, json.dumps(obj, indent=1), False, overwrite, obj)

    def put_text(self, path, text):
        """Store a text row (report.html etc.), replacing any older copy."""
        self._write(path, text, True, True)

    def _txn(self):
        return _Txn(self._c(), self.path)

    def update(self, path, fn, retries=5):
        """Read-modify-write of one JSON row in one BEGIN IMMEDIATE transaction: no concurrent writer can interleave, fn runs once.
        `fn(obj)` gets the stored object (None when missing), changes it in place or returns a new one, or returns SKIP to write
        nothing. If fn raises, nothing is written and the lock is released. -> the object written (SKIP: None).
        A nested call on the same thread (from inside fn) joins the open transaction."""
        check_path(path)
        with self._txn():
            obj, _ = self.get(path)
            new = fn(obj)
            if new is SqliteStore.SKIP:
                return None
            new = obj if new is None else new
            self._write(path, json.dumps(new, indent=1), False, True, new)
            return new

    def delete(self, path):
        """Remove one row. True if it existed and is gone, False if there was nothing to remove."""
        check_path(path)
        try:
            with _WLOCK:
                return self._c().execute("DELETE FROM kv WHERE path=?", (path,)).rowcount > 0
        except sqlite3.Error as e:
            raise _fail("delete", e) from None

    # ----- operator helpers (backup, health, migration)
    def import_row(self, path, text):
        """Store `text` exactly as it is (the migration copies a file byte for byte). A .json file that parses is a JSON row, anything else
        a text row. Replaces an older row."""
        obj, is_text = None, True
        if path.endswith(".json"):
            try:
                obj, is_text = json.loads(text), False
            except ValueError:
                pass
        self._write(path, text, is_text, True, obj)

    def db_bytes(self):
        try:
            return os.path.getsize(self.path)
        except OSError:
            return 0


class _Txn:
    """BEGIN IMMEDIATE ... COMMIT around a block; any exception rolls back and re-raises as it is (a database error becomes
    RuntimeError). Re-entrant per thread: an inner block joins the outer transaction."""
    def __init__(self, conn, path):
        self.c, self.path, self.outer = conn, path, False

    def __enter__(self):
        depth = _LOCAL.depth
        self.outer = depth.get(self.path, 0) == 0
        if self.outer:
            _WLOCK.acquire()
            try:
                self.c.execute("BEGIN IMMEDIATE")
            except sqlite3.Error as e:
                _WLOCK.release()
                raise _fail("write", e) from None
        depth[self.path] = depth.get(self.path, 0) + 1
        return self

    def __exit__(self, et, ev, tb):
        depth = _LOCAL.depth
        depth[self.path] -= 1
        if not self.outer:
            return False
        try:
            if et is None:
                try:
                    self.c.execute("COMMIT")
                except sqlite3.Error as e:
                    if self.c.in_transaction:
                        self.c.execute("ROLLBACK")
                    raise _fail("write", e) from None
            elif self.c.in_transaction:
                self.c.execute("ROLLBACK")
        except sqlite3.Error:
            pass
        finally:
            _WLOCK.release()
        return False
