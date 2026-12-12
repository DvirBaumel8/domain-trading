"""SQLite ledger and installer settings. Visitor email is never stored, only its hash."""
import contextlib, hashlib, json, sqlite3, threading
from datetime import datetime, timezone

import config

SCHEMA = """
CREATE TABLE IF NOT EXISTS installers(id TEXT PRIMARY KEY, brand TEXT NOT NULL, logo_url TEXT, colour TEXT, accent TEXT,
  questions TEXT, webhook_url TEXT, tag TEXT, field_id TEXT, company_id TEXT, day_cap INTEGER, month_cap INTEGER, usage_token_hash TEXT);
CREATE TABLE IF NOT EXISTS scans(id TEXT PRIMARY KEY, installer_id TEXT NOT NULL, source TEXT NOT NULL, ip_hash TEXT, visitor_hash TEXT,
  day TEXT NOT NULL, month TEXT NOT NULL, status TEXT NOT NULL, cost_micro INTEGER NOT NULL, score INTEGER, report_token TEXT,
  charge_status TEXT, event_fired INTEGER NOT NULL DEFAULT 0, result TEXT, created TEXT NOT NULL,
  charge_tries INTEGER NOT NULL DEFAULT 0, charge_last_try REAL);
CREATE TABLE IF NOT EXISTS trigger_targets(installer_id TEXT NOT NULL, workflow_id TEXT NOT NULL, trigger_id TEXT NOT NULL,
  target_url TEXT NOT NULL, trigger_key TEXT, updated TEXT NOT NULL, PRIMARY KEY(installer_id, workflow_id, trigger_id));
CREATE TABLE IF NOT EXISTS installs(location_id TEXT PRIMARY KEY, company_id TEXT, user_type TEXT, access_enc TEXT, refresh_enc TEXT,
  expires_at REAL, status TEXT NOT NULL, scopes TEXT, updated TEXT NOT NULL, reconnect_notified INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS company_tokens(company_id TEXT PRIMARY KEY, access_enc TEXT NOT NULL, refresh_enc TEXT NOT NULL, expires_at REAL NOT NULL, updated TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS alert_outbox(id INTEGER PRIMARY KEY AUTOINCREMENT, payload TEXT NOT NULL, tries INTEGER NOT NULL DEFAULT 0, next_at REAL NOT NULL DEFAULT 0, done INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS webhooks_seen(id TEXT PRIMARY KEY, at TEXT NOT NULL, location_id TEXT);
CREATE TABLE IF NOT EXISTS scheduler_lease(name TEXT PRIMARY KEY, holder TEXT NOT NULL, until REAL NOT NULL);
CREATE TABLE IF NOT EXISTS scheduler_status(name TEXT PRIMARY KEY, last_run REAL, last_run_at TEXT, renewed INTEGER, failed INTEGER,
  retried INTEGER, charged INTEGER, errors INTEGER, last_error TEXT);
CREATE INDEX IF NOT EXISTS scans_day ON scans(installer_id, day);
"""
# Columns added after the first release: existing databases get them with ALTER TABLE (see Store._migrate).
MIGRATIONS = (("scans", "charge_tries", "INTEGER NOT NULL DEFAULT 0"), ("scans", "charge_last_try", "REAL"),
              ("installs", "reconnect_notified", "INTEGER NOT NULL DEFAULT 0"), ("webhooks_seen", "location_id", "TEXT"),
              ("scans", "charge_alerted", "INTEGER NOT NULL DEFAULT 0"))
INSTALLER_COLS = ("id", "brand", "logo_url", "colour", "accent", "questions", "webhook_url", "tag", "field_id", "company_id",
                  "day_cap", "month_cap", "usage_token_hash")


def h(value, salt="audit"):
    return hashlib.sha256(f"{salt}:{(value or '').strip().lower()}".encode()).hexdigest()


def now():
    return datetime.now(timezone.utc)


def day_of(t):
    return t.strftime("%Y-%m-%d")


def month_of(t):
    return t.strftime("%Y-%m")


class Store:
    def __init__(self, path=None):
        self.lock = threading.RLock()
        self.db = sqlite3.connect(path or config.get()["DB_PATH"], check_same_thread=False)
        self.db.row_factory = sqlite3.Row
        self.db.executescript(SCHEMA)
        self._migrate()

    def _migrate(self):
        for table, col, decl in MIGRATIONS:
            if col not in [r[1] for r in self.db.execute(f"PRAGMA table_info({table})")]:
                try:
                    self.db.execute(f"ALTER TABLE {table} ADD COLUMN {col} {decl}")
                except sqlite3.OperationalError:            # another process added it first
                    if col not in [r[1] for r in self.db.execute(f"PRAGMA table_info({table})")]:
                        raise
        self.db.execute("CREATE INDEX IF NOT EXISTS webhooks_loc ON webhooks_seen(location_id)")
        self.db.commit()

    def close(self):
        self.db.close()

    @contextlib.contextmanager
    def _tx(self):
        """Every write: the lock, then commit, or rollback on any exception before the lock is released, so a failed write
        never leaves a half transaction on the shared connection for the next thread to commit."""
        with self.lock:
            try:
                yield self.db
                self.db.commit()
            except BaseException:
                self.db.rollback()
                raise

    def put_installer(self, **kw):
        row = {c: kw.get(c) for c in INSTALLER_COLS}
        row["questions"] = json.dumps(kw.get("questions") or [])
        with self._tx() as db:
            db.execute(f"INSERT OR REPLACE INTO installers VALUES({','.join('?' * len(INSTALLER_COLS))})",
                            [row[c] for c in INSTALLER_COLS])

    def _one(self, q, args=()):
        """One shared connection: every read takes the same lock as the writes, or threads steal each other's rows."""
        with self.lock:
            return self.db.execute(q, args).fetchone()

    def _all(self, q, args=()):
        with self.lock:
            return self.db.execute(q, args).fetchall()

    def installer(self, iid):
        r = self._one("SELECT * FROM installers WHERE id=?", (iid,))
        if not r:
            return None
        d = dict(r)
        d["questions"] = json.loads(d["questions"] or "[]")
        return d

    def put_target(self, installer_id, workflow_id, trigger_id, target_url, trigger_key=None):
        with self._tx() as db:
            db.execute("INSERT OR REPLACE INTO trigger_targets VALUES(?,?,?,?,?,?)",
                            (installer_id, workflow_id, trigger_id, target_url, trigger_key, now().isoformat()))

    def delete_target(self, installer_id, workflow_id, trigger_id):
        with self._tx() as db:
            db.execute("DELETE FROM trigger_targets WHERE installer_id=? AND workflow_id=? AND trigger_id=?", (installer_id, workflow_id, trigger_id))

    def targets(self, installer_id):
        return [r[0] for r in self._all("SELECT target_url FROM trigger_targets WHERE installer_id=? ORDER BY workflow_id, trigger_id", (installer_id,))]

    # ---- install lifecycle. Tokens arrive here already encrypted (install.py); status is connected | needs_reconnect | uninstalled ----
    def ensure_installer(self, location_id, brand, company_id=None):
        """Creates default settings for a new install; an existing row (the agency's own settings) is kept."""
        with self._tx() as db:
            db.execute("INSERT OR IGNORE INTO installers(id, brand, questions, company_id) VALUES(?,?,?,?)", (location_id, brand, "[]", company_id))
            if company_id:
                db.execute("UPDATE installers SET company_id=? WHERE id=? AND (company_id IS NULL OR company_id='')", (company_id, location_id))

    def put_install(self, location_id, company_id, user_type, access_enc, refresh_enc, expires_at, scopes):
        """A fresh connection: also clears the reconnect notice flag, so a later failure notifies again."""
        with self._tx() as db:
            db.execute("INSERT OR REPLACE INTO installs(location_id, company_id, user_type, access_enc, refresh_enc, expires_at, status, scopes, updated, reconnect_notified)"
                       " VALUES(?,?,?,?,?,?,?,?,?,0)",
                       (location_id, company_id, user_type, access_enc, refresh_enc, expires_at, "connected", scopes, now().isoformat()))

    def get_install(self, location_id):
        r = self._one("SELECT * FROM installs WHERE location_id=?", (location_id,))
        return dict(r) if r else None

    def install_status(self, location_id):
        """None when the location never went through the install flow (hand-written rows)."""
        r = self._one("SELECT status FROM installs WHERE location_id=?", (location_id,))
        return r[0] if r else None

    def drop_install(self, location_id, status):
        """Deletes the tokens and the trigger targets, keeps a token-free row so the form still answers not_installed."""
        with self._tx() as db:
            db.execute("UPDATE installs SET access_enc=NULL, refresh_enc=NULL, expires_at=NULL, status=?, updated=? WHERE location_id=?",
                            (status, now().isoformat(), location_id))
            db.execute("DELETE FROM trigger_targets WHERE installer_id=?", (location_id,))

    def flag_install(self, location_id, status):
        """Sets the status only; the ciphertext stays, so fixing the key config can still recover the install."""
        with self._tx() as db:
            db.execute("UPDATE installs SET status=?, updated=? WHERE location_id=?", (status, now().isoformat(), location_id))

    def company_locations(self, company_id):
        return [r[0] for r in self._all("SELECT location_id FROM installs WHERE company_id=?", (company_id,))]

    def put_company(self, company_id, access_enc, refresh_enc, expires_at):
        with self._tx() as db:
            db.execute("INSERT OR REPLACE INTO company_tokens VALUES(?,?,?,?,?)", (company_id, access_enc, refresh_enc, expires_at, now().isoformat()))

    def get_company(self, company_id):
        r = self._one("SELECT * FROM company_tokens WHERE company_id=?", (company_id,))
        return dict(r) if r else None

    def delete_company(self, company_id):
        with self._tx() as db:
            db.execute("DELETE FROM company_tokens WHERE company_id=?", (company_id,))

    def claim_webhook(self, key, location_id=None):
        """True for the first claim of `key` (a webhookId, or "wh:<sha256 of the body>"). Id keys never expire; hash keys
        carry the location (or "company:<id>") so a fresh OAuth install can forget them."""
        with self._tx() as db:
            n = db.execute("INSERT OR IGNORE INTO webhooks_seen(id, at, location_id) VALUES(?,?,?)", (key, now().isoformat(), location_id)).rowcount
        return n == 1

    def unclaim_webhook(self, key):
        with self._tx() as db:
            db.execute("DELETE FROM webhooks_seen WHERE id=?", (key,))

    # ---- scheduler support: every read and write goes through the store lock ----
    def due_installs(self):
        return [(r["location_id"], r["expires_at"]) for r in self._all("SELECT location_id, expires_at FROM installs WHERE status='connected'")]

    def pending_charges(self):
        return [dict(r) for r in self._all("SELECT id, installer_id, created, charge_tries, charge_last_try FROM scans WHERE charge_status='pending' AND status='done'")]

    def unalerted_charges(self):
        """Pending completed scans that no alert has been claimed for: the caller decides which of them ran out of retries."""
        return [dict(r) for r in self._all("SELECT id, installer_id, created, charge_tries FROM scans WHERE charge_status='pending' AND status='done' AND charge_alerted=0")]

    def claim_charge_alert(self, scan_id):
        with self._tx() as db:
            n = db.execute("UPDATE scans SET charge_alerted=1 WHERE id=? AND charge_status='pending' AND charge_alerted=0", (scan_id,)).rowcount
        return n == 1

    def enqueue_alert(self, payload):
        with self._tx() as db:
            db.execute("INSERT INTO alert_outbox(payload) VALUES(?)", (json.dumps(payload, sort_keys=True),))

    def due_alerts(self, at):
        return [(r["id"], json.loads(r["payload"]), r["tries"]) for r in
                self._all("SELECT id, payload, tries FROM alert_outbox WHERE done=0 AND next_at<=? ORDER BY id", (at,))]

    def alert_result(self, alert_id, delivered, next_at, give_up):
        with self._tx() as db:
            db.execute("UPDATE alert_outbox SET tries=tries+1, done=?, next_at=? WHERE id=?", (1 if (delivered or give_up) else 0, next_at, alert_id))

    def note_charge_try(self, scan_id, at):
        with self._tx() as db:
            db.execute("UPDATE scans SET charge_tries=charge_tries+1, charge_last_try=? WHERE id=?", (at, scan_id))

    def claim_event(self, scan_id):
        """True once per scan: flips event_fired before the call, so no second path can fire it."""
        with self._tx() as db:
            n = db.execute("UPDATE scans SET event_fired=1 WHERE id=? AND event_fired=0 AND status='done'", (scan_id,)).rowcount
        return n == 1

    def unnotified_reconnects(self):
        return [r[0] for r in self._all("SELECT location_id FROM installs WHERE status='needs_reconnect' AND reconnect_notified=0")]

    def claim_reconnect_notice(self, location_id):
        with self._tx() as db:
            n = db.execute("UPDATE installs SET reconnect_notified=1 WHERE location_id=? AND status='needs_reconnect' AND reconnect_notified=0", (location_id,)).rowcount
        return n == 1

    def acquire_lease(self, name, holder, at, ttl):
        """One conditional UPDATE under the lock (and the database's write lock): free or expired -> ours."""
        with self._tx() as db:
            db.execute("INSERT OR IGNORE INTO scheduler_lease(name, holder, until) VALUES(?,?,0)", (name, holder))
            n = db.execute("UPDATE scheduler_lease SET holder=?, until=? WHERE name=? AND until<=?", (holder, at + ttl, name, at)).rowcount
        return n == 1

    def release_lease(self, name, holder):
        with self._tx() as db:
            db.execute("UPDATE scheduler_lease SET until=0 WHERE name=? AND holder=?", (name, holder))

    def save_status(self, name, at, at_iso, renewed, failed, retried, charged, errors, last_error):
        with self._tx() as db:
            db.execute("INSERT OR REPLACE INTO scheduler_status VALUES(?,?,?,?,?,?,?,?,?)", (name, at, at_iso, renewed, failed, retried, charged, errors, last_error))

    def get_status(self, name):
        r = self._one("SELECT * FROM scheduler_status WHERE name=?", (name,))
        return dict(r) if r else None

    # counts: rows that were started or finished, by status, in a period
    def count(self, where, args, statuses):
        q = ",".join("?" * len(statuses))
        return self._one(f"SELECT COUNT(*) FROM scans WHERE {where} AND status IN ({q})", [*args, *statuses])[0]

    def spend_micro(self, month):
        return self._one("SELECT COALESCE(SUM(cost_micro),0) FROM scans WHERE month=? AND status IN ('started','done','failed')", (month,))[0]

    def begin(self, scan_id, installer_id, source, ip_hash, visitor_hash, est_micro, t, limits):
        """Check every limit and insert the 'started' row in one locked step. Returns None or a limit code."""
        d, m = day_of(t), month_of(t)
        live = ("started", "done")
        with self._tx() as db:
            if limits["ip"] is not None and ip_hash and self.count("ip_hash=? AND day=?", (ip_hash, d), live + ("failed",)) >= limits["ip"]:
                return "ip_limit"
            if visitor_hash and self.count("visitor_hash=? AND day=?", (visitor_hash, d), live + ("failed",)) >= limits["visitor"]:
                return "visitor_limit"
            if self.count("installer_id=? AND day=?", (installer_id, d), live) >= limits["day"]:
                return "installer_day"
            if self.count("installer_id=? AND month=?", (installer_id, m), live) >= limits["month"]:
                return "installer_month"
            if self.spend_micro(m) + est_micro > limits["spend_micro"]:
                return "global_cap"
            db.execute("INSERT INTO scans(id,installer_id,source,ip_hash,visitor_hash,day,month,status,cost_micro,created) VALUES(?,?,?,?,?,?,?,?,?,?)",
                            (scan_id, installer_id, source, ip_hash, visitor_hash, d, m, "started", est_micro, t.isoformat()))
        return None

    def update(self, scan_id, **kw):
        with self._tx() as db:
            sets = ",".join(f"{k}=?" for k in kw)
            db.execute(f"UPDATE scans SET {sets} WHERE id=?", [*kw.values(), scan_id])

    def scan(self, scan_id):
        r = self._one("SELECT * FROM scans WHERE id=?", (scan_id,))
        return dict(r) if r else None

    def usage(self, installer_id, t):
        d, m = day_of(t), month_of(t)
        return {"day": self.count("installer_id=? AND day=?", (installer_id, d), ("done",)),
                "month": self.count("installer_id=? AND month=?", (installer_id, m), ("done",))}
