"""SQLite store (/data/health.db). Every read and write holds the store lock; writes roll back on error.
Tokens arrive already encrypted (install.py). Nothing else touches the database file."""
import contextlib, json, sqlite3, threading
from datetime import datetime, timezone

import config

SCHEMA = """
CREATE TABLE IF NOT EXISTS installs(location_id TEXT PRIMARY KEY, company_id TEXT, user_type TEXT, access_enc TEXT, refresh_enc TEXT,
  expires_at REAL, status TEXT NOT NULL, scopes TEXT, plan_id TEXT, plan_kind TEXT NOT NULL DEFAULT 'unknown',
  installed_at TEXT, uninstalled_at TEXT, updated TEXT NOT NULL, reconnect_notified INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS company_tokens(company_id TEXT PRIMARY KEY, access_enc TEXT NOT NULL, refresh_enc TEXT NOT NULL, expires_at REAL NOT NULL, updated TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS domains(id INTEGER PRIMARY KEY AUTOINCREMENT, location_id TEXT NOT NULL, domain TEXT NOT NULL, kind TEXT NOT NULL DEFAULT 'email',
  dkim_selectors TEXT NOT NULL DEFAULT '[]', created_at TEXT NOT NULL, updated_at TEXT NOT NULL, UNIQUE(location_id, domain, kind));
CREATE TABLE IF NOT EXISTS checks(id INTEGER PRIMARY KEY AUTOINCREMENT, domain_id INTEGER NOT NULL, started_at TEXT NOT NULL, finished_at TEXT,
  sample INTEGER NOT NULL DEFAULT 0, resolver TEXT, overall TEXT, result_json TEXT, fingerprint TEXT);
CREATE TABLE IF NOT EXISTS record_state(domain_id INTEGER NOT NULL, record TEXT NOT NULL, status TEXT NOT NULL, value_norm TEXT, since_at TEXT NOT NULL,
  PRIMARY KEY(domain_id, record));
CREATE TABLE IF NOT EXISTS trigger_targets(location_id TEXT NOT NULL, workflow_id TEXT NOT NULL, trigger_id TEXT NOT NULL, target_url TEXT NOT NULL,
  key TEXT, created_at TEXT NOT NULL, PRIMARY KEY(location_id, workflow_id, trigger_id));
CREATE TABLE IF NOT EXISTS event_outbox(id INTEGER PRIMARY KEY AUTOINCREMENT, location_id TEXT NOT NULL, domain_id INTEGER, payload TEXT NOT NULL,
  status TEXT NOT NULL DEFAULT 'pending', tries INTEGER NOT NULL DEFAULT 0, next_at REAL NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS webhooks_seen(id TEXT PRIMARY KEY, at TEXT NOT NULL, location_id TEXT);
CREATE TABLE IF NOT EXISTS scheduler_lease(name TEXT PRIMARY KEY, holder TEXT NOT NULL, until REAL NOT NULL);
CREATE TABLE IF NOT EXISTS scheduler_status(name TEXT PRIMARY KEY, last_run REAL, last_run_at TEXT, renewed INTEGER, failed INTEGER, errors INTEGER, last_error TEXT);
CREATE INDEX IF NOT EXISTS domains_loc ON domains(location_id);
CREATE INDEX IF NOT EXISTS checks_dom ON checks(domain_id, started_at);
CREATE INDEX IF NOT EXISTS webhooks_loc ON webhooks_seen(location_id);
"""
PLAN_KINDS = ("free", "paid", "unknown")
MAX_SELECTORS = 10


def now():
    return datetime.now(timezone.utc)


def now_iso():
    return now().isoformat()


class Store:
    def __init__(self, path=None):
        self.lock = threading.RLock()
        self.db = sqlite3.connect(path or config.get()["DB_PATH"], check_same_thread=False)
        self.db.row_factory = sqlite3.Row
        self.db.executescript(SCHEMA)
        self.db.commit()

    def close(self):
        self.db.close()

    @contextlib.contextmanager
    def _tx(self):
        with self.lock:
            try:
                yield self.db
                self.db.commit()
            except BaseException:
                self.db.rollback()
                raise

    def _one(self, q, args=()):
        with self.lock:
            return self.db.execute(q, args).fetchone()

    def _all(self, q, args=()):
        with self.lock:
            return self.db.execute(q, args).fetchall()

    # ---- installs. status: connected | needs_reconnect | uninstalled | pending (a plan arrived before the install) ----
    def put_install(self, location_id, company_id, user_type, access_enc, refresh_enc, expires_at, scopes):
        """A fresh connection. The stored plan and the first install time are kept; uninstalled_at is cleared."""
        t = now_iso()
        with self._tx() as db:
            db.execute("INSERT INTO installs(location_id, company_id, user_type, access_enc, refresh_enc, expires_at, status, scopes, installed_at, updated)"
                       " VALUES(?,?,?,?,?,?,?,?,?,?) ON CONFLICT(location_id) DO UPDATE SET company_id=excluded.company_id, user_type=excluded.user_type,"
                       " access_enc=excluded.access_enc, refresh_enc=excluded.refresh_enc, expires_at=excluded.expires_at, status=excluded.status,"
                       " scopes=excluded.scopes, installed_at=COALESCE(installs.installed_at, excluded.installed_at), uninstalled_at=NULL,"
                       " updated=excluded.updated, reconnect_notified=0",
                       (location_id, company_id, user_type, access_enc, refresh_enc, expires_at, "connected", scopes, t, t))

    def get_install(self, location_id):
        r = self._one("SELECT * FROM installs WHERE location_id=?", (location_id,))
        return dict(r) if r else None

    def install_status(self, location_id):
        r = self._one("SELECT status FROM installs WHERE location_id=?", (location_id,))
        return r[0] if r else None

    def set_plan(self, location_id, plan_id, plan_kind):
        """Stores the plan. A plan that arrives before the install creates a token-free 'pending' row, so it is not lost."""
        if plan_kind not in PLAN_KINDS:
            raise ValueError("plan_kind")
        with self._tx() as db:
            db.execute("INSERT OR IGNORE INTO installs(location_id, status, updated) VALUES(?, 'pending', ?)", (location_id, now_iso()))
            db.execute("UPDATE installs SET plan_id=?, plan_kind=?, updated=? WHERE location_id=?", (plan_id, plan_kind, now_iso(), location_id))

    def plan_kind(self, location_id):
        r = self._one("SELECT plan_kind FROM installs WHERE location_id=?", (location_id,))
        return r[0] if r else "unknown"

    def mark_needs_reconnect(self, location_id):
        """Tokens are deleted; the location's domains and history stay."""
        with self._tx() as db:
            db.execute("UPDATE installs SET access_enc=NULL, refresh_enc=NULL, expires_at=NULL, status='needs_reconnect', updated=? WHERE location_id=?",
                       (now_iso(), location_id))

    def flag_install(self, location_id, status):
        """Sets the status only; the ciphertext stays, so fixing the key config can still recover the install."""
        with self._tx() as db:
            db.execute("UPDATE installs SET status=?, updated=? WHERE location_id=?", (status, now_iso(), location_id))

    def uninstall(self, location_id):
        """Deletes the tokens, domains, trigger targets, pending events and check history of that location; keeps a token-free row."""
        with self._tx() as db:
            ids = [r[0] for r in db.execute("SELECT id FROM domains WHERE location_id=?", (location_id,))]
            for i in ids:
                db.execute("DELETE FROM checks WHERE domain_id=?", (i,))
                db.execute("DELETE FROM record_state WHERE domain_id=?", (i,))
            db.execute("DELETE FROM domains WHERE location_id=?", (location_id,))
            db.execute("DELETE FROM trigger_targets WHERE location_id=?", (location_id,))
            db.execute("DELETE FROM event_outbox WHERE location_id=?", (location_id,))
            db.execute("INSERT OR IGNORE INTO installs(location_id, status, updated) VALUES(?, 'uninstalled', ?)", (location_id, now_iso()))
            db.execute("UPDATE installs SET access_enc=NULL, refresh_enc=NULL, expires_at=NULL, status='uninstalled', uninstalled_at=?, updated=? WHERE location_id=?",
                       (now_iso(), now_iso(), location_id))

    def company_locations(self, company_id):
        return [r[0] for r in self._all("SELECT location_id FROM installs WHERE company_id=?", (company_id,))]

    def due_installs(self):
        return [(r["location_id"], r["expires_at"]) for r in self._all("SELECT location_id, expires_at FROM installs WHERE status='connected'")]

    def put_company(self, company_id, access_enc, refresh_enc, expires_at):
        with self._tx() as db:
            db.execute("INSERT OR REPLACE INTO company_tokens VALUES(?,?,?,?,?)", (company_id, access_enc, refresh_enc, expires_at, now_iso()))

    def get_company(self, company_id):
        r = self._one("SELECT * FROM company_tokens WHERE company_id=?", (company_id,))
        return dict(r) if r else None

    def delete_company(self, company_id):
        with self._tx() as db:
            db.execute("DELETE FROM company_tokens WHERE company_id=?", (company_id,))

    # ---- domains ----
    def put_domain(self, location_id, domain, kind="email", selectors=()):
        """Phase 1: one email domain per business account; saving another replaces it (its history goes with it)."""
        sel = json.dumps([s for s in selectors][:MAX_SELECTORS])
        t = now_iso()
        with self._tx() as db:
            row = db.execute("SELECT id, domain FROM domains WHERE location_id=? AND kind=?", (location_id, kind)).fetchone() if kind == "email" else None
            if row and row["domain"] == domain:
                db.execute("UPDATE domains SET dkim_selectors=?, updated_at=? WHERE id=?", (sel, t, row["id"]))
                return row["id"]
            if row:
                db.execute("DELETE FROM checks WHERE domain_id=?", (row["id"],))
                db.execute("DELETE FROM record_state WHERE domain_id=?", (row["id"],))
                db.execute("DELETE FROM domains WHERE id=?", (row["id"],))
            return db.execute("INSERT INTO domains(location_id, domain, kind, dkim_selectors, created_at, updated_at) VALUES(?,?,?,?,?,?)",
                              (location_id, domain, kind, sel, t, t)).lastrowid

    def domain_of(self, location_id, kind="email"):
        r = self._one("SELECT * FROM domains WHERE location_id=? AND kind=? ORDER BY id LIMIT 1", (location_id, kind))
        if not r:
            return None
        d = dict(r)
        d["dkim_selectors"] = json.loads(d["dkim_selectors"] or "[]")
        return d

    def latest_check(self, domain_id):
        r = self._one("SELECT * FROM checks WHERE domain_id=? ORDER BY id DESC LIMIT 1", (domain_id,))
        return dict(r) if r else None

    def purge_checks(self, before_iso):
        """Retention: checks older than 90 days (the caller passes the cut-off)."""
        with self._tx() as db:
            return db.execute("DELETE FROM checks WHERE started_at<?", (before_iso,)).rowcount

    # ---- webhooks ----
    def claim_webhook(self, key, location_id=None):
        with self._tx() as db:
            n = db.execute("INSERT OR IGNORE INTO webhooks_seen(id, at, location_id) VALUES(?,?,?)", (key, now_iso(), location_id)).rowcount
        return n == 1

    def unclaim_webhook(self, key):
        with self._tx() as db:
            db.execute("DELETE FROM webhooks_seen WHERE id=?", (key,))

    # ---- scheduler ----
    def acquire_lease(self, name, holder, at, ttl):
        with self._tx() as db:
            db.execute("INSERT OR IGNORE INTO scheduler_lease(name, holder, until) VALUES(?,?,0)", (name, holder))
            n = db.execute("UPDATE scheduler_lease SET holder=?, until=? WHERE name=? AND until<=?", (holder, at + ttl, name, at)).rowcount
        return n == 1

    def release_lease(self, name, holder):
        with self._tx() as db:
            db.execute("UPDATE scheduler_lease SET until=0 WHERE name=? AND holder=?", (name, holder))

    def save_status(self, name, at, at_iso, renewed, failed, errors, last_error):
        with self._tx() as db:
            db.execute("INSERT OR REPLACE INTO scheduler_status VALUES(?,?,?,?,?,?,?)", (name, at, at_iso, renewed, failed, errors, last_error))

    def get_status(self, name):
        r = self._one("SELECT * FROM scheduler_status WHERE name=?", (name,))
        return dict(r) if r else None
