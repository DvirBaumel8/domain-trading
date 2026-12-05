"""SQLite ledger and installer settings. Visitor email is never stored, only its hash."""
import hashlib, json, sqlite3, threading
from datetime import datetime, timezone

import config

SCHEMA = """
CREATE TABLE IF NOT EXISTS installers(id TEXT PRIMARY KEY, brand TEXT NOT NULL, logo_url TEXT, colour TEXT, accent TEXT,
  questions TEXT, webhook_url TEXT, tag TEXT, field_id TEXT, company_id TEXT, day_cap INTEGER, month_cap INTEGER, usage_token_hash TEXT);
CREATE TABLE IF NOT EXISTS scans(id TEXT PRIMARY KEY, installer_id TEXT NOT NULL, source TEXT NOT NULL, ip_hash TEXT, visitor_hash TEXT,
  day TEXT NOT NULL, month TEXT NOT NULL, status TEXT NOT NULL, cost_micro INTEGER NOT NULL, score INTEGER, report_token TEXT,
  charge_status TEXT, event_fired INTEGER NOT NULL DEFAULT 0, result TEXT, created TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS trigger_targets(installer_id TEXT NOT NULL, workflow_id TEXT NOT NULL, trigger_id TEXT NOT NULL,
  target_url TEXT NOT NULL, trigger_key TEXT, updated TEXT NOT NULL, PRIMARY KEY(installer_id, workflow_id, trigger_id));
CREATE TABLE IF NOT EXISTS installs(location_id TEXT PRIMARY KEY, company_id TEXT, user_type TEXT, access_enc TEXT, refresh_enc TEXT,
  expires_at REAL, status TEXT NOT NULL, scopes TEXT, updated TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS company_tokens(company_id TEXT PRIMARY KEY, access_enc TEXT NOT NULL, refresh_enc TEXT NOT NULL, expires_at REAL NOT NULL, updated TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS webhooks_seen(id TEXT PRIMARY KEY, at TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS scans_day ON scans(installer_id, day);
"""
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

    def close(self):
        self.db.close()

    def put_installer(self, **kw):
        row = {c: kw.get(c) for c in INSTALLER_COLS}
        row["questions"] = json.dumps(kw.get("questions") or [])
        with self.lock:
            self.db.execute(f"INSERT OR REPLACE INTO installers VALUES({','.join('?' * len(INSTALLER_COLS))})",
                            [row[c] for c in INSTALLER_COLS])
            self.db.commit()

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
        with self.lock:
            self.db.execute("INSERT OR REPLACE INTO trigger_targets VALUES(?,?,?,?,?,?)",
                            (installer_id, workflow_id, trigger_id, target_url, trigger_key, now().isoformat()))
            self.db.commit()

    def delete_target(self, installer_id, workflow_id, trigger_id):
        with self.lock:
            self.db.execute("DELETE FROM trigger_targets WHERE installer_id=? AND workflow_id=? AND trigger_id=?", (installer_id, workflow_id, trigger_id))
            self.db.commit()

    def targets(self, installer_id):
        return [r[0] for r in self._all("SELECT target_url FROM trigger_targets WHERE installer_id=? ORDER BY workflow_id, trigger_id", (installer_id,))]

    # ---- install lifecycle. Tokens arrive here already encrypted (install.py); status is connected | needs_reconnect | uninstalled ----
    def ensure_installer(self, location_id, brand, company_id=None):
        """Creates default settings for a new install; an existing row (the agency's own settings) is kept."""
        with self.lock:
            self.db.execute("INSERT OR IGNORE INTO installers(id, brand, questions, company_id) VALUES(?,?,?,?)", (location_id, brand, "[]", company_id))
            if company_id:
                self.db.execute("UPDATE installers SET company_id=? WHERE id=? AND (company_id IS NULL OR company_id='')", (company_id, location_id))
            self.db.commit()

    def put_install(self, location_id, company_id, user_type, access_enc, refresh_enc, expires_at, scopes):
        with self.lock:
            self.db.execute("INSERT OR REPLACE INTO installs VALUES(?,?,?,?,?,?,?,?,?)",
                            (location_id, company_id, user_type, access_enc, refresh_enc, expires_at, "connected", scopes, now().isoformat()))
            self.db.commit()

    def get_install(self, location_id):
        r = self._one("SELECT * FROM installs WHERE location_id=?", (location_id,))
        return dict(r) if r else None

    def install_status(self, location_id):
        """None when the location never went through the install flow (hand-written rows)."""
        r = self._one("SELECT status FROM installs WHERE location_id=?", (location_id,))
        return r[0] if r else None

    def drop_install(self, location_id, status):
        """Deletes the tokens and the trigger targets, keeps a token-free row so the form still answers not_installed."""
        with self.lock:
            self.db.execute("UPDATE installs SET access_enc=NULL, refresh_enc=NULL, expires_at=NULL, status=?, updated=? WHERE location_id=?",
                            (status, now().isoformat(), location_id))
            self.db.execute("DELETE FROM trigger_targets WHERE installer_id=?", (location_id,))
            self.db.commit()

    def company_locations(self, company_id):
        return [r[0] for r in self._all("SELECT location_id FROM installs WHERE company_id=?", (company_id,))]

    def put_company(self, company_id, access_enc, refresh_enc, expires_at):
        with self.lock:
            self.db.execute("INSERT OR REPLACE INTO company_tokens VALUES(?,?,?,?,?)", (company_id, access_enc, refresh_enc, expires_at, now().isoformat()))
            self.db.commit()

    def get_company(self, company_id):
        r = self._one("SELECT * FROM company_tokens WHERE company_id=?", (company_id,))
        return dict(r) if r else None

    def delete_company(self, company_id):
        with self.lock:
            self.db.execute("DELETE FROM company_tokens WHERE company_id=?", (company_id,))
            self.db.commit()

    def claim_webhook(self, webhook_id):
        with self.lock:
            n = self.db.execute("INSERT OR IGNORE INTO webhooks_seen VALUES(?,?)", (webhook_id, now().isoformat())).rowcount
            self.db.commit()
        return n == 1

    def unclaim_webhook(self, webhook_id):
        with self.lock:
            self.db.execute("DELETE FROM webhooks_seen WHERE id=?", (webhook_id,))
            self.db.commit()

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
        with self.lock:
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
            self.db.execute("INSERT INTO scans(id,installer_id,source,ip_hash,visitor_hash,day,month,status,cost_micro,created) VALUES(?,?,?,?,?,?,?,?,?,?)",
                            (scan_id, installer_id, source, ip_hash, visitor_hash, d, m, "started", est_micro, t.isoformat()))
            self.db.commit()
        return None

    def update(self, scan_id, **kw):
        with self.lock:
            sets = ",".join(f"{k}=?" for k in kw)
            self.db.execute(f"UPDATE scans SET {sets} WHERE id=?", [*kw.values(), scan_id])
            self.db.commit()

    def scan(self, scan_id):
        r = self._one("SELECT * FROM scans WHERE id=?", (scan_id,))
        return dict(r) if r else None

    def usage(self, installer_id, t):
        d, m = day_of(t), month_of(t)
        return {"day": self.count("installer_id=? AND day=?", (installer_id, d), ("done",)),
                "month": self.count("installer_id=? AND month=?", (installer_id, m), ("done",))}
