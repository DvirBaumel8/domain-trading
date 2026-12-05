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

    def installer(self, iid):
        r = self.db.execute("SELECT * FROM installers WHERE id=?", (iid,)).fetchone()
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
        return [r[0] for r in self.db.execute("SELECT target_url FROM trigger_targets WHERE installer_id=? ORDER BY workflow_id, trigger_id", (installer_id,))]

    # counts: rows that were started or finished, by status, in a period
    def count(self, where, args, statuses):
        q = ",".join("?" * len(statuses))
        return self.db.execute(f"SELECT COUNT(*) FROM scans WHERE {where} AND status IN ({q})", [*args, *statuses]).fetchone()[0]

    def spend_micro(self, month):
        return self.db.execute("SELECT COALESCE(SUM(cost_micro),0) FROM scans WHERE month=? AND status IN ('started','done','failed')", (month,)).fetchone()[0]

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
        r = self.db.execute("SELECT * FROM scans WHERE id=?", (scan_id,)).fetchone()
        return dict(r) if r else None

    def usage(self, installer_id, t):
        d, m = day_of(t), month_of(t)
        return {"day": self.count("installer_id=? AND day=?", (installer_id, d), ("done",)),
                "month": self.count("installer_id=? AND month=?", (installer_id, m), ("done",))}
