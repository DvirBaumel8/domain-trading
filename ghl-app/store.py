"""Data layer: one Store interface, SQLite only (file path from DATABASE_URL, default sqlite:///ghl-app.db). Never stores Google-Search-grounded Gemini output.

Retention: the newest 12 runs per location and engine are kept (a run is one engine's pass over the prompts).
Spend rows keep the global totals after an uninstall: delete_location only unlinks their location id.
Tokens (location and company) are encrypted at rest with the key GHL_TOKEN_KEY, read through config
(Fernet from the cryptography library; old v1 rows are re-encrypted on startup). get_store() is the one shared Store for the whole app.
"""
import base64, hashlib, hmac, json, os, sqlite3, threading
from datetime import datetime, timezone

import config

MAX_PROMPTS = 10
KEEP_RUNS = 12
MAX_EXCERPT = 300
# Google Search grounded Gemini output may not be stored or tracked (Gemini API terms). The Gemini caller is
# ungrounded and stores as "gemini"; "gemini_grounded" is a name no caller uses, so a future grounded call is refused.
BLOCKED_ENGINES = ("gemini_grounded",)
PLANS = ("free", "pro", "trial")
KEY_ENV = "GHL_TOKEN_KEY"


class StoreError(Exception):
    def __init__(self, code, message):
        super().__init__(message)
        self.code = code


def _now():
    return datetime.now(timezone.utc).isoformat()


# ---- token encryption -------------------------------------------------------
PREFIX = "v2:"          # v2 = Fernet (AES-128-CBC + HMAC-SHA256, from the cryptography library)
LEGACY_PREFIX = "v1:"   # v1 = old stdlib HMAC stream cipher; read-only, re-encrypted to v2 by reencrypt_legacy()


def _raw_key():
    raw = config.get()[KEY_ENV]
    if not raw:
        raise StoreError("no_encryption_key", f"{KEY_ENV} is not set; tokens cannot be stored")
    return raw


def _fernet():
    from cryptography.fernet import Fernet
    from cryptography.hazmat.primitives import hashes
    from cryptography.hazmat.primitives.kdf.hkdf import HKDF
    key = HKDF(algorithm=hashes.SHA256(), length=32, salt=None, info=b"ghl-app token encryption v2").derive(_raw_key().encode())
    return Fernet(base64.urlsafe_b64encode(key))


def encrypt(text):
    if text is None:
        return None
    return PREFIX + _fernet().encrypt(text.encode()).decode()


def _legacy_decrypt(blob):
    root = hashlib.sha256(_raw_key().encode()).digest()
    ek, mk = hmac.new(root, b"enc", "sha256").digest(), hmac.new(root, b"mac", "sha256").digest()
    try:
        raw = base64.urlsafe_b64decode(blob[3:])
        nonce, ct, tag = raw[:16], raw[16:-32], raw[-32:]
    except Exception:
        raise StoreError("bad_ciphertext", "stored token is malformed")
    if not hmac.compare_digest(tag, hmac.new(mk, nonce + ct, "sha256").digest()):
        raise StoreError("bad_ciphertext", "stored token failed authentication (wrong key?)")
    stream, i = b"", 0
    while len(stream) < len(ct):
        stream += hmac.new(ek, nonce + i.to_bytes(8, "big"), "sha256").digest()
        i += 1
    return bytes(a ^ b for a, b in zip(ct, stream)).decode()


def decrypt(blob):
    if blob is None:
        return None
    if blob.startswith(LEGACY_PREFIX):
        return _legacy_decrypt(blob)
    if not blob.startswith(PREFIX):
        raise StoreError("bad_ciphertext", "stored token is malformed")
    from cryptography.fernet import InvalidToken
    f = _fernet()
    try:
        return f.decrypt(blob[len(PREFIX):].encode()).decode()
    except (InvalidToken, ValueError):
        raise StoreError("bad_ciphertext", "stored token failed authentication (wrong key?)")


# ---- schema -----------------------------------------------------------------
# {ID} becomes an autoincrement primary key per backend.
MIGRATIONS = [
    (1, [
        """CREATE TABLE installs (
            location_id TEXT PRIMARY KEY, company_id TEXT, business_name TEXT, business_website TEXT,
            business_category TEXT, business_city TEXT,
            access_token_enc TEXT, refresh_token_enc TEXT,
            installed_at TEXT NOT NULL, trial_started_at TEXT, status TEXT NOT NULL DEFAULT 'active')""",
        """CREATE TABLE prompts (
            id {ID}, location_id TEXT NOT NULL, text TEXT NOT NULL)""",
        "CREATE INDEX prompts_loc ON prompts(location_id)",
        """CREATE TABLE runs (
            id {ID}, location_id TEXT NOT NULL, started_at TEXT NOT NULL, engine TEXT NOT NULL,
            status TEXT NOT NULL, cost_usd DOUBLE PRECISION NOT NULL DEFAULT 0)""",
        "CREATE INDEX runs_loc ON runs(location_id, engine, started_at)",
        """CREATE TABLE answers (
            run_id BIGINT NOT NULL, prompt_id BIGINT NOT NULL, engine TEXT NOT NULL,
            mentioned BOOLEAN NOT NULL, position INTEGER, competitors TEXT NOT NULL,
            excerpt TEXT NOT NULL, sources TEXT NOT NULL)""",
        "CREATE INDEX answers_run ON answers(run_id)",
        """CREATE TABLE spend (
            date TEXT NOT NULL, engine TEXT NOT NULL, usd DOUBLE PRECISION NOT NULL)""",
    ]),
    (2, [
        "ALTER TABLE installs ADD COLUMN expires_at BIGINT",
        "ALTER TABLE installs ADD COLUMN user_type TEXT",
        "ALTER TABLE installs ADD COLUMN scopes TEXT",
        "ALTER TABLE installs ADD COLUMN plan TEXT NOT NULL DEFAULT 'trial'",
        """CREATE TABLE company_tokens (
            company_id TEXT PRIMARY KEY, access_token_enc TEXT, refresh_token_enc TEXT, expires_at BIGINT)""",
        """CREATE TABLE run_claims (
            location_id TEXT NOT NULL, run_key TEXT NOT NULL, claimed_at TEXT NOT NULL,
            PRIMARY KEY (location_id, run_key))""",
        "ALTER TABLE spend ADD COLUMN location_id TEXT",
        "CREATE INDEX spend_date ON spend(date)",
    ]),
    (3, [
        "ALTER TABLE answers ADD COLUMN list_size INTEGER",     # names listed in the answer; NULL for older rows
    ]),
    (4, [      # Pro v1.1 tables. Additive and empty until GHL_PRO_V11_ENABLED is turned on.
        """CREATE TABLE brand_settings (
            location_id TEXT PRIMARY KEY, brand_name TEXT NOT NULL DEFAULT '', logo_url TEXT NOT NULL DEFAULT '',
            recipient TEXT NOT NULL DEFAULT '', send_opt_in INTEGER NOT NULL DEFAULT 0, send_day INTEGER NOT NULL DEFAULT 1,
            watch TEXT NOT NULL DEFAULT '[]', last_sent_period TEXT, unsubscribed_at TEXT, updated_at TEXT NOT NULL)""",
        """CREATE TABLE events (
            id {ID}, location_id TEXT NOT NULL, event_key TEXT NOT NULL, type TEXT NOT NULL, payload TEXT NOT NULL,
            created_at TEXT NOT NULL, delivered_at TEXT, UNIQUE (location_id, event_key))""",
        """CREATE TABLE trigger_subscriptions (
            location_id TEXT NOT NULL, trigger_key TEXT NOT NULL, target_url TEXT NOT NULL,
            PRIMARY KEY (location_id, trigger_key))""",
        """CREATE TABLE action_results (
            id {ID}, location_id TEXT NOT NULL, created_at TEXT NOT NULL, payload TEXT NOT NULL)""",
    ]),
    (5, [      # Pro v1.1 polish: events remember which targets got them; the installer's optional postal-address line
        "ALTER TABLE events ADD COLUMN delivered_to TEXT",
        "ALTER TABLE brand_settings ADD COLUMN postal_address TEXT NOT NULL DEFAULT ''",
    ]),
    (6, [      # webhook replay protection that survives a restart
        "CREATE TABLE webhooks_seen (id TEXT PRIMARY KEY, at TEXT NOT NULL)",
    ]),
]
V11_TABLES = ("brand_settings", "events", "trigger_subscriptions", "action_results")
BRAND_FIELDS = ("brand_name", "logo_url", "recipient", "send_opt_in", "send_day", "watch", "last_sent_period",
                "unsubscribed_at", "postal_address")

INSTALL_FIELDS = ("company_id", "business_name", "business_website", "business_category", "business_city",
                  "trial_started_at", "status", "expires_at", "user_type", "scopes", "plan")
_INSTALL_COLS = ("location_id", "company_id", "business_name", "business_website", "business_category",
                 "business_city", "access_token_enc", "refresh_token_enc", "installed_at", "trial_started_at",
                 "status", "expires_at", "user_type", "scopes", "plan")


class Store:
    def __init__(self, url=None):
        url = url or config.get()["DATABASE_URL"]
        if url.startswith(("postgres://", "postgresql://")):
            raise StoreError("unsupported_database", "Postgres is not supported; DATABASE_URL must be a sqlite:/// path")
        self._lock = threading.RLock()
        path = url[len("sqlite:///"):] if url.startswith("sqlite:///") else url
        self.conn = sqlite3.connect(path or ":memory:", check_same_thread=False)
        self._migrate()
        if config.get()[KEY_ENV]:
            self.reencrypt_legacy()

    # -- plumbing
    def _sql(self, q):
        return q

    def _exec(self, q, args=()):
        cur = self.conn.cursor()
        cur.execute(self._sql(q), args)
        return cur

    def _tx(self, fn):
        with self._lock:
            try:
                out = fn()
                self.conn.commit()
                return out
            except BaseException:
                self.conn.rollback()
                raise

    def _migrate(self):
        ident = "INTEGER PRIMARY KEY AUTOINCREMENT"

        def go():
            self._exec("CREATE TABLE IF NOT EXISTS schema_migrations (version INTEGER PRIMARY KEY, applied_at TEXT NOT NULL)")
            done = {r[0] for r in self._exec("SELECT version FROM schema_migrations").fetchall()}
            for version, stmts in MIGRATIONS:
                if version in done:
                    continue
                for s in stmts:
                    self._exec(s.replace("{ID}", ident))
                self._exec("INSERT INTO schema_migrations (version, applied_at) VALUES (?, ?)", (version, _now()))
        self._tx(go)

    def reencrypt_legacy(self):
        """Re-encrypt every v1 (old cipher) token column to v2 (Fernet). Returns the number of values converted."""
        cols = (("installs", "location_id"), ("company_tokens", "company_id"))

        def go():
            n = 0
            for table, pk in cols:
                for key, a, r in self._exec(f"SELECT {pk}, access_token_enc, refresh_token_enc FROM {table}").fetchall():
                    if not any(v and v.startswith(LEGACY_PREFIX) for v in (a, r)):
                        continue
                    n += sum(1 for v in (a, r) if v and v.startswith(LEGACY_PREFIX))
                    self._exec(f"UPDATE {table} SET access_token_enc=?, refresh_token_enc=? WHERE {pk}=?",
                               (encrypt(decrypt(a)), encrypt(decrypt(r)), key))
            return n
        return self._tx(go)

    def close(self):
        self.conn.close()

    def schema_version(self):
        with self._lock:
            return self._exec("SELECT MAX(version) FROM schema_migrations").fetchone()[0]

    # -- installs
    def upsert_install(self, location_id, access_token=None, refresh_token=None, **fields):
        bad = set(fields) - set(INSTALL_FIELDS)
        if bad:
            raise StoreError("bad_field", f"unknown install fields: {sorted(bad)}")
        at, rt = encrypt(access_token), encrypt(refresh_token)  # before any write: fails closed without a key

        def go():
            exists = self._exec("SELECT 1 FROM installs WHERE location_id=?", (location_id,)).fetchone()
            if not exists:
                self._exec("INSERT INTO installs (location_id, installed_at) VALUES (?, ?)", (location_id, _now()))
            sets = dict(fields)
            if access_token is not None:
                sets["access_token_enc"] = at
            if refresh_token is not None:
                sets["refresh_token_enc"] = rt
            if sets:
                cols = ", ".join(f"{k}=?" for k in sets)
                self._exec(f"UPDATE installs SET {cols} WHERE location_id=?", (*sets.values(), location_id))
        self._tx(go)

    def save_install(self, location_id, company_id, access_token, refresh_token, expires_at, user_type, scopes):
        """Create or update an install with its (encrypted) tokens; expires_at is epoch seconds."""
        self.upsert_install(location_id, access_token, refresh_token, company_id=company_id,
                            expires_at=int(expires_at) if expires_at is not None else None,
                            user_type=user_type, scopes=scopes, status="active")

    def get_install(self, location_id, with_tokens=False):
        with self._lock:
            cur = self._exec(f"SELECT {', '.join(_INSTALL_COLS)} FROM installs WHERE location_id=?", (location_id,))
            row = cur.fetchone()
        if not row:
            return None
        d = dict(zip(_INSTALL_COLS, row))
        a, r = d.pop("access_token_enc"), d.pop("refresh_token_enc")
        if with_tokens:
            d["access_token"], d["refresh_token"] = decrypt(a), decrypt(r)
        return d

    def set_plan(self, location_id, plan):
        """Set the stored plan (free|pro|trial). False if the location is not installed. Idempotent."""
        if plan not in PLANS:
            raise StoreError("bad_plan", f"plan must be one of {PLANS}")

        def go():
            if not self._exec("SELECT 1 FROM installs WHERE location_id=?", (location_id,)).fetchone():
                return False
            self._exec("UPDATE installs SET plan=? WHERE location_id=?", (plan, location_id))
            return True
        return self._tx(go)

    def update_location(self, location_id, name=None, website=None, city=None, category=None):
        """Update business fields of an installed location; None leaves a field as is. False if not installed."""
        sets = {k: v for k, v in (("business_name", name), ("business_website", website), ("business_city", city),
                                  ("business_category", category)) if v is not None}

        def go():
            if not self._exec("SELECT 1 FROM installs WHERE location_id=?", (location_id,)).fetchone():
                return False
            if sets:
                cols = ", ".join(f"{k}=?" for k in sets)
                self._exec(f"UPDATE installs SET {cols} WHERE location_id=?", (*sets.values(), location_id))
            return True
        return self._tx(go)

    @staticmethod
    def _loc(d):
        """Install row -> the location dict the run engine uses."""
        return {"id": d["location_id"], "agency_id": d["company_id"], "name": d["business_name"] or "",
                "website": d["business_website"] or "", "category": d["business_category"] or "",
                "city": d["business_city"] or "", "plan": d["plan"] or "trial", "installed_at": d["installed_at"],
                "active": d["status"] == "active"}

    def get_location(self, location_id):
        d = self.get_install(location_id)
        return self._loc(d) if d else None

    def list_locations(self):
        with self._lock:
            rows = self._exec(f"SELECT {', '.join(_INSTALL_COLS)} FROM installs ORDER BY installed_at, location_id").fetchall()
        return [self._loc(dict(zip(_INSTALL_COLS, r))) for r in rows]

    # -- company (agency) tokens
    def save_company_token(self, company_id, access_token, refresh_token, expires_at):
        at, rt = encrypt(access_token), encrypt(refresh_token)

        def go():
            self._exec("DELETE FROM company_tokens WHERE company_id=?", (company_id,))
            self._exec("INSERT INTO company_tokens (company_id, access_token_enc, refresh_token_enc, expires_at) "
                       "VALUES (?, ?, ?, ?)", (company_id, at, rt, int(expires_at) if expires_at is not None else None))
        self._tx(go)

    def get_company_token(self, company_id):
        with self._lock:
            row = self._exec("SELECT access_token_enc, refresh_token_enc, expires_at FROM company_tokens "
                             "WHERE company_id=?", (company_id,)).fetchone()
        if not row:
            return None
        return {"company_id": company_id, "access_token": decrypt(row[0]), "refresh_token": decrypt(row[1]),
                "expires_at": row[2]}

    # -- prompts
    def add_prompt(self, location_id, text):
        text = (text or "").strip()
        if not text:
            raise StoreError("empty_prompt", "prompt text is empty")

        def go():
            n = self._exec("SELECT COUNT(*) FROM prompts WHERE location_id=?", (location_id,)).fetchone()[0]
            if n >= MAX_PROMPTS:
                raise StoreError("prompt_cap", f"at most {MAX_PROMPTS} prompts per location")
            return self._exec("INSERT INTO prompts (location_id, text) VALUES (?, ?) RETURNING id",
                              (location_id, text)).fetchone()[0]
        return self._tx(go)

    def list_prompts(self, location_id):
        with self._lock:
            rows = self._exec("SELECT id, text FROM prompts WHERE location_id=? ORDER BY id", (location_id,)).fetchall()
        return [{"id": i, "text": t} for i, t in rows]

    def replace_prompts(self, location_id, texts):
        """Replace all prompts of a location in one transaction (empty list = back to the defaults)."""
        texts = [(t or "").strip() for t in texts]
        texts = [t for t in texts if t]
        if len(texts) > MAX_PROMPTS:
            raise StoreError("prompt_cap", f"at most {MAX_PROMPTS} prompts per location")

        def go():
            self._exec("DELETE FROM prompts WHERE location_id=?", (location_id,))
            for t in texts:
                self._exec("INSERT INTO prompts (location_id, text) VALUES (?, ?)", (location_id, t))
        self._tx(go)
        return self.list_prompts(location_id)

    def delete_prompt(self, location_id, prompt_id):
        self._tx(lambda: self._exec("DELETE FROM prompts WHERE location_id=? AND id=?", (location_id, prompt_id)))

    # -- run claims (atomic: one (location, run key) is claimed once, ever)
    def claim_run(self, location_id, run_key):
        """True if this call claimed the key; False if it was already claimed."""
        def go():
            cur = self._exec("INSERT INTO run_claims (location_id, run_key, claimed_at) VALUES (?, ?, ?) "
                             "ON CONFLICT (location_id, run_key) DO NOTHING", (location_id, run_key, _now()))
            return cur.rowcount == 1
        return self._tx(go)

    def release_run(self, location_id, run_key):
        """Undo claim_run when the run produced nothing (no answers, no cost), so the next tick may try again."""
        self._tx(lambda: self._exec("DELETE FROM run_claims WHERE location_id=? AND run_key=?", (location_id, run_key)))

    # -- webhook replay protection (persisted: a restart forgets nothing)
    def claim_webhook(self, key):
        """True for the first claim of `key` (a webhookId, or "wh:<sha256 of the signed body>")."""
        def go():
            cur = self._exec("INSERT INTO webhooks_seen (id, at) VALUES (?, ?) ON CONFLICT (id) DO NOTHING", (key, _now()))
            return cur.rowcount == 1
        return self._tx(go)

    def unclaim_webhook(self, key):
        self._tx(lambda: self._exec("DELETE FROM webhooks_seen WHERE id=?", (key,)))

    def has_run(self, location_id, run_key):
        with self._lock:
            return bool(self._exec("SELECT 1 FROM run_claims WHERE location_id=? AND run_key=?",
                                   (location_id, run_key)).fetchone())

    # -- runs and answers
    @staticmethod
    def _check_engine(engine):
        if (engine or "").strip().lower() in BLOCKED_ENGINES:
            raise StoreError("engine_blocked", f"{engine} output is never stored")

    def add_run(self, location_id, engine, status="done", cost_usd=0.0, started_at=None, answers=()):
        """Insert a run with its answers (dicts: prompt_id, mentioned, position, list_size, competitors, excerpt, sources), then prune."""
        self._check_engine(engine)
        for a in answers:
            self._check_engine(a.get("engine", engine))

        def go():
            run_id = self._exec("INSERT INTO runs (location_id, started_at, engine, status, cost_usd) "
                                "VALUES (?, ?, ?, ?, ?) RETURNING id",
                                (location_id, started_at or _now(), engine, status, float(cost_usd))).fetchone()[0]
            for a in answers:
                self._exec("INSERT INTO answers (run_id, prompt_id, engine, mentioned, position, list_size, competitors, excerpt, sources) "
                           "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                           (run_id, a["prompt_id"], engine, bool(a["mentioned"]), a.get("position"), a.get("list_size"),
                            json.dumps(list(a.get("competitors") or [])), (a.get("excerpt") or "")[:MAX_EXCERPT],
                            json.dumps(list(a.get("sources") or []))))
            self._prune(location_id, engine)
            return run_id
        return self._tx(go)

    def _prune(self, location_id, engine):
        old = self._exec("SELECT id FROM runs WHERE location_id=? AND engine=? ORDER BY started_at DESC, id DESC",
                         (location_id, engine)).fetchall()[KEEP_RUNS:]
        for (rid,) in old:
            self._exec("DELETE FROM answers WHERE run_id=?", (rid,))
            self._exec("DELETE FROM runs WHERE id=?", (rid,))

    def _answers(self, run_id):
        rows = self._exec("SELECT prompt_id, mentioned, position, list_size, competitors, excerpt, sources FROM answers "
                          "WHERE run_id=? ORDER BY prompt_id", (run_id,)).fetchall()
        return [{"prompt_id": p, "mentioned": bool(m), "position": pos, "list_size": n, "competitors": json.loads(c),
                 "excerpt": e, "sources": json.loads(s)} for p, m, pos, n, c, e, s in rows]

    def history(self, location_id, n):
        """{engine: [run, ...]} with the last n runs per engine, newest first, each with its answers."""
        out = {}
        with self._lock:
            engines = [r[0] for r in self._exec("SELECT DISTINCT engine FROM runs WHERE location_id=? ORDER BY engine",
                                                (location_id,)).fetchall()]
            for eng in engines:
                rows = self._exec("SELECT id, started_at, status, cost_usd FROM runs WHERE location_id=? AND engine=? "
                                  "ORDER BY started_at DESC, id DESC LIMIT ?", (location_id, eng, int(n))).fetchall()
                out[eng] = [{"run_id": i, "started_at": s, "engine": eng, "status": st, "cost_usd": c,
                             "answers": self._answers(i)} for i, s, st, c in rows]
        return out

    def trend(self, location_id):
        """Mention rate per run, oldest first: [{run_id, started_at, engine, rate, answered}]. Runs with no answers are skipped."""
        with self._lock:
            rows = self._exec(
                "SELECT r.id, r.started_at, r.engine, COUNT(a.run_id), "
                "COALESCE(SUM(CASE WHEN a.mentioned THEN 1 ELSE 0 END), 0) "
                "FROM runs r JOIN answers a ON a.run_id = r.id WHERE r.location_id=? "
                "GROUP BY r.id, r.started_at, r.engine ORDER BY r.started_at, r.id", (location_id,)).fetchall()
        return [{"run_id": i, "started_at": s, "engine": e, "rate": round(m / t, 4), "answered": t}
                for i, s, e, t, m in rows]

    # -- spend
    def add_spend(self, date, engine, usd, location_id=None):
        self._tx(lambda: self._exec("INSERT INTO spend (date, engine, usd, location_id) VALUES (?, ?, ?, ?)",
                                    (date, engine, float(usd), location_id)))

    def spend_total(self, month_prefix=None, location_id=None):
        q, args, where = "SELECT COALESCE(SUM(usd), 0) FROM spend", [], []
        if month_prefix:
            where.append("date LIKE ?")
            args.append(month_prefix + "%")
        if location_id:
            where.append("location_id=?")
            args.append(location_id)
        with self._lock:
            r = self._exec(q + (" WHERE " + " AND ".join(where) if where else ""), tuple(args))
            return float(r.fetchone()[0])

    def spend_by_location(self, month_prefix):
        """{location_id: usd} for the month (rows without a location id are left out)."""
        with self._lock:
            rows = self._exec("SELECT location_id, SUM(usd) FROM spend WHERE date LIKE ? AND location_id IS NOT NULL "
                              "GROUP BY location_id", (month_prefix + "%",)).fetchall()
        return {r[0]: float(r[1]) for r in rows}

    # -- Pro v1.1: brand settings, report sends, events, subscriptions, action results
    def get_brand(self, location_id):
        with self._lock:
            row = self._exec(f"SELECT {', '.join(BRAND_FIELDS)} FROM brand_settings WHERE location_id=?",
                             (location_id,)).fetchone()
        if not row:
            return None
        d = dict(zip(BRAND_FIELDS, row))
        d["send_opt_in"] = bool(d["send_opt_in"])
        d["watch"] = json.loads(d["watch"] or "[]")
        return d

    def save_brand(self, location_id, **fields):
        """Create or update the brand row; only the given BRAND_FIELDS change."""
        bad = set(fields) - set(BRAND_FIELDS)
        if bad:
            raise StoreError("bad_field", f"unknown brand fields: {sorted(bad)}")
        if "watch" in fields:
            fields["watch"] = json.dumps(list(fields["watch"]))
        if "send_opt_in" in fields:
            fields["send_opt_in"] = 1 if fields["send_opt_in"] else 0

        def go():
            if not self._exec("SELECT 1 FROM brand_settings WHERE location_id=?", (location_id,)).fetchone():
                self._exec("INSERT INTO brand_settings (location_id, updated_at) VALUES (?, ?)", (location_id, _now()))
            sets = {**fields, "updated_at": _now()}
            self._exec(f"UPDATE brand_settings SET {', '.join(f'{k}=?' for k in sets)} WHERE location_id=?",
                       (*sets.values(), location_id))
        self._tx(go)

    def list_brands(self):
        """[(location_id, brand dict)] for every brand row."""
        with self._lock:
            ids = [r[0] for r in self._exec("SELECT location_id FROM brand_settings ORDER BY location_id").fetchall()]
        return [(i, self.get_brand(i)) for i in ids]

    def claim_report(self, location_id, period):
        """Atomic: True once per (location, period); False if that period was already sent (or is being sent)."""
        def go():
            cur = self._exec("UPDATE brand_settings SET last_sent_period=? WHERE location_id=? "
                             "AND (last_sent_period IS NULL OR last_sent_period<>?)", (period, location_id, period))
            return cur.rowcount == 1
        return self._tx(go)

    def release_report(self, location_id, period, previous):
        """Undo claim_report after a failed send, so the next tick may try again."""
        self._tx(lambda: self._exec("UPDATE brand_settings SET last_sent_period=? WHERE location_id=? AND last_sent_period=?",
                                    (previous, location_id, period)))

    def unsubscribe(self, location_id):
        """Stop the monthly email for good until the installer opts in again. False if there is no brand row."""
        def go():
            cur = self._exec("UPDATE brand_settings SET send_opt_in=0, unsubscribed_at=?, updated_at=? WHERE location_id=?",
                             (_now(), _now(), location_id))
            return cur.rowcount == 1
        return self._tx(go)

    def add_event(self, location_id, event_key, type_, payload):
        """Insert an event once per (location, event_key). True if new, False if it was already stored."""
        def go():
            cur = self._exec("INSERT INTO events (location_id, event_key, type, payload, created_at) VALUES (?, ?, ?, ?, ?) "
                             "ON CONFLICT (location_id, event_key) DO NOTHING",
                             (location_id, event_key, type_, json.dumps(payload), _now()))
            return cur.rowcount == 1
        return self._tx(go)

    def list_events(self, location_id=None, pending=False):
        q = "SELECT id, location_id, event_key, type, payload, created_at, delivered_at, delivered_to FROM events"
        where, args = [], []
        if location_id:
            where.append("location_id=?"); args.append(location_id)
        if pending:
            where.append("delivered_at IS NULL")
        with self._lock:
            rows = self._exec(q + (" WHERE " + " AND ".join(where) if where else "") + " ORDER BY id", tuple(args)).fetchall()
        return [{"id": i, "location_id": l, "event_key": k, "type": t, "payload": json.loads(p), "created_at": c,
                 "delivered_at": d, "delivered_to": json.loads(dt or "[]")} for i, l, k, t, p, c, d, dt in rows]

    def mark_delivered(self, event_id):
        self._tx(lambda: self._exec("UPDATE events SET delivered_at=? WHERE id=?", (_now(), event_id)))

    def mark_target_delivered(self, event_id, url):
        """Remember that one target got this event (so a retry never posts to it again)."""
        def go():
            row = self._exec("SELECT delivered_to FROM events WHERE id=?", (event_id,)).fetchone()
            got = json.loads((row and row[0]) or "[]")
            if url not in got:
                got.append(url)
                self._exec("UPDATE events SET delivered_to=? WHERE id=?", (json.dumps(got), event_id))
        self._tx(go)

    def save_subscription(self, location_id, trigger_key, target_url):
        def go():
            self._exec("DELETE FROM trigger_subscriptions WHERE location_id=? AND trigger_key=?", (location_id, trigger_key))
            self._exec("INSERT INTO trigger_subscriptions (location_id, trigger_key, target_url) VALUES (?, ?, ?)",
                       (location_id, trigger_key, target_url))
        self._tx(go)

    def delete_subscription(self, location_id, trigger_key):
        self._tx(lambda: self._exec("DELETE FROM trigger_subscriptions WHERE location_id=? AND trigger_key=?",
                                    (location_id, trigger_key)))

    def list_subscriptions(self, location_id):
        with self._lock:
            rows = self._exec("SELECT trigger_key, target_url FROM trigger_subscriptions WHERE location_id=? ORDER BY trigger_key",
                              (location_id,)).fetchall()
        return [{"trigger_key": k, "target_url": u} for k, u in rows]

    def add_action_result(self, location_id, payload):
        return self._tx(lambda: self._exec("INSERT INTO action_results (location_id, created_at, payload) VALUES (?, ?, ?) "
                                           "RETURNING id", (location_id, _now(), json.dumps(payload))).fetchone()[0])

    def get_action_result(self, result_id, location_id):
        with self._lock:
            row = self._exec("SELECT payload, created_at FROM action_results WHERE id=? AND location_id=?",
                             (int(result_id), location_id)).fetchone()
        return {**json.loads(row[0]), "created_at": row[1]} if row else None

    # -- uninstall
    def delete_location(self, location_id):
        """Delete a location's rows. The company token goes too once no install of that company is left."""
        def go():
            row = self._exec("SELECT company_id FROM installs WHERE location_id=?", (location_id,)).fetchone()
            company_id = row[0] if row else None
            self._exec("DELETE FROM answers WHERE run_id IN (SELECT id FROM runs WHERE location_id=?)", (location_id,))
            for t in ("runs", "prompts", "run_claims", *V11_TABLES, "installs"):
                self._exec(f"DELETE FROM {t} WHERE location_id=?", (location_id,))
            self._exec("UPDATE spend SET location_id=NULL WHERE location_id=?", (location_id,))
            if company_id and not self._exec("SELECT 1 FROM installs WHERE company_id=?", (company_id,)).fetchone():
                self._exec("DELETE FROM company_tokens WHERE company_id=?", (company_id,))
        self._tx(go)

    def delete_company(self, company_id):
        """Company-level uninstall: delete the company token and every location of that company."""
        with self._lock:
            ids = [r[0] for r in self._exec("SELECT location_id FROM installs WHERE company_id=?", (company_id,)).fetchall()]
        for loc in ids:
            self.delete_location(loc)
        self._tx(lambda: self._exec("DELETE FROM company_tokens WHERE company_id=?", (company_id,)))

    def count_rows(self, location_id):
        """Rows still held for a location (installs, prompts, runs, answers); 0 after delete_location."""
        with self._lock:
            n = 0
            for t in ("installs", "prompts", "runs", "run_claims", *V11_TABLES):
                n += self._exec(f"SELECT COUNT(*) FROM {t} WHERE location_id=?", (location_id,)).fetchone()[0]
            n += self._exec("SELECT COUNT(*) FROM answers WHERE run_id IN (SELECT id FROM runs WHERE location_id=?)",
                            (location_id,)).fetchone()[0]
            return n


def open_store(url=None):
    return Store(url)


_shared = None
_shared_lock = threading.Lock()


def get_store():
    """The one shared Store, created lazily from DATABASE_URL."""
    global _shared
    with _shared_lock:
        if _shared is None:
            _shared = Store(config.get()["DATABASE_URL"])
        return _shared


def set_store(store=None):
    """Replace the shared Store (tests); None resets it so the next get_store() opens a new one."""
    global _shared
    with _shared_lock:
        _shared = store


def handle_todo(req):
    # TODO: replace with the real route (owned by another issue).
    return 501, {"error": {"code": "not_implemented", "message": "store is not built yet", "details": {}}}


def register(routes):
    """routes maps (METHOD, path) -> handler(req) -> (status, json-able dict)."""
    routes[("GET", "/store/todo")] = handle_todo
