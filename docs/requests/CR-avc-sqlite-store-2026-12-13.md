Status: open

# CR-avc-sqlite-store-2026-12-13: AVC storage from the GitHub contents API to SQLite on the VM (gaps T-2)

Owner: DOM builds M0 (switched off) now. Cutover M3 needs Gavriel on the VM in an announced window. Nothing needs Dvir.

**DOM amendments to the plan below:** (1) backups every 6 hours (03:10, 09:10, 15:10, 21:10 Asia/Jerusalem), so at most 6 hours can be lost; (2) Gavriel keeps `AVC_BACKUP_KEY` in his secure store next to the VM settings file, never in git and not with Dvir; (3) the freeze stays under 5 minutes, and after cutover `scripts/store_reconcile.py` checks every Polar order of the last 30 days against `purchases/`, `events/` and `orders/` and alerts on any gap.


All paths relative to `ai-visibility-check/`. Plan only; nothing built.

## 0. What exists today
- `Store` is `site/server.py:526-709`. API: `get` 540 (obj, sha), `put` 556 (create-only unless overwrite; False if exists),
  `update` 574 (read-modify-write, `fn` may return `Store.SKIP`, sha retry x5, local = per-path RLock), `_remote_write` 603,
  `delete` 637, `list_prefix` 658 (one folder level, paths), `put_text` 682, `get_raw` 692, `get_text` 708.
- Local mode (no ORDERS_REPO/ORDERS_GITHUB_TOKEN) = JSON files under `LOCAL_ORDERS` (server.py:85; Docker sets `/data/private-orders`, deploy/vm/Dockerfile:11).
  It already has the SAME semantics (create-only, update lock). So the sqlite backend is a third mode next to those two.
- Every caller does `Store()` per call (server.py 802,1261,1283,1539-1551,1796,...) and `store.X(path, ...)`; path strings are the whole key schema.
  Callers never use the sha (always `_`), except inside `Store`. So the sha can stay an internal detail.
- ONE process, `ThreadingHTTPServer` (server.py:2551), background threads: `_event_loop` (1276), maintenance loop (1796-1818: retry_events,
  resume_orders, sweep_orders, retry_pending_alerts, ...). Single process makes SQLite safe (WAL, one connection per thread).

## 1. Inventory of prefixes (grep of `f"<prefix>/` in site/*.py)
| Prefix | Writer / reader | Volume | Durable? | Public? |
|---|---|---|---|---|
| `orders/<oid>.json` (54 uses) | server.py intake 1295, webhook 1117-1126, delivery.set_status/update_json 42-48/318, monthly 200/289/367, testmode | 1 per order, ~1-5 KB, grows forever | YES (paid state) | no |
| `events/<eid>.json` | Polar webhook claim/done/failed server.py 1161-1222; `retry_events` scans 1244 | 1 per webhook, small | YES while status != done (idempotency); done rows prunable after 90 d | no |
| `purchases/<ref>.json`, `payments/<ek>.json`, `consumed/<ref>.json`, `intake_refs/`, `index/<ek>.json` | webhook + intake 1067-1352, monthly 269-359, accuracy_purge 66-75 | 1 per payment | YES (money, double-run guard) | no |
| `tokens/<sha256>.json` | delivery.register_token 68, `order_for_token` 75 (unauth route `/r/<token>`) | 1 per order | YES | no (lookup by hash) |
| `refund_tasks/<oid>.json` | delivery 238-264, monthly 414 | few | YES | no |
| `reports/<oid>/{report.html,result.json,accuracy.json,order-log.json,...}` | delivery 504/605 put_text; read 94/118/121; testmode 242 | 1-5 per order, 50 KB-1 MB | YES (customer deliverable; `result.json` feeds PDF + monthly_trend.py:61) | served only via token routes `/r/<token>`, `.pdf` (server.py:2316); never raw |
| `answers/<oid>.json` | delivery 420-442 (put_text/delete) | big, transient | NO (cache, purged by accuracy_purge:77) | no |
| `free/<fid>/report.html` | server.py 1374, put_text 1644, read 2343 | 1 per free check, large, high count | NO after ~30 d | YES, fetch by unguessable id |
| `leads/<ts>-<rand>.json` | server.py 1365-1370, 2418 | 1 per free check | YES-ish (marketing, 1 yr) | no |
| `subscriptions/<sid>.json`, tokens via `_tpath` | monthly.py 126-161 | few | YES | no |
| `monthly_spend/<month>.json`, `monthly_marks/<month>-80.json` | monthly.py 437-480 | 1/month | YES (spend cap ledger) | no |
| `caps/<provider>-<month>.json`, `caps/daily-<day>.json` | server.py 1539-1551 (free caps / cost counters) | 1 per day/provider | YES for current month (fail-closed counters) | no |
| `analytics/<day>.json` | track.py 606-663 (snapshot + restore after VM loss) | 1/day | restore source; keep 400 d | no |
| `shares/<sid>.json` | share.py 175-227 (list_prefix count + purge sweep) | capped by max_records | NO (TTL) | via share token |
| `alerts/<key>.json` | server.py 805-836 | few | dedupe only; prune 30 d | no |
| `reservations/<rid>.json` | server.py 512, 2036, 2229, 2268 | few | YES until handled | no |
Hot scans (the O(N) problem): `list_orders` delivery.py:704 (used by `resume_orders` 713 and `sweep_orders` 756, each every 10 min =
1 list call + N gets per pass), `retry_events` server.py:1244, `alerts` 835, `reservations` 512, `shares` 175/224, `analytics` 611.
Also `ref_counts.py:94` and `scripts/` read the local folder directly (see step M6).

## 2. Target design
### 2.1 One new class, same interface
New module `site/store_sqlite.py` with `SqliteStore` exposing exactly the Store methods above (+ `SKIP`). In `server.py` rename the current class to
`GithubStore` (keep the local-file branch inside it for QA/sandbox) and make `Store` a factory:
`Store()` -> `SqliteStore` when `AVC_STORE=sqlite`, else the existing behaviour (default = `github`; no change when unset => safe rollback).
`Store()` is called per request, so SqliteStore must hold module-level state: one connection per thread (`threading.local`), path from
`AVC_DB_PATH` (default `/data/avc.sqlite`). `http_call` stays untouched (tests replace it).

### 2.2 Schema (stdlib sqlite3, `PRAGMA journal_mode=WAL; synchronous=FULL; busy_timeout=5000; foreign_keys=ON`)
```
CREATE TABLE kv (
  path   TEXT PRIMARY KEY,          -- exact current path string, e.g. orders/ORD-..json
  folder TEXT NOT NULL,             -- "orders", "reports/<oid>" (dirname) -> list_prefix is `WHERE folder=?`
  body   TEXT NOT NULL,             -- JSON text (json rows) or raw text (put_text)
  is_text INTEGER NOT NULL DEFAULT 0,
  ver    INTEGER NOT NULL DEFAULT 1,-- the "sha": +1 per write
  created_at TEXT NOT NULL, updated_at TEXT NOT NULL,
  status TEXT,                      -- generated from body for orders only (see below)
  paid   INTEGER,
  open_flag INTEGER NOT NULL DEFAULT 0
);
CREATE INDEX kv_folder ON kv(folder, path);
CREATE INDEX kv_open  ON kv(folder, open_flag) WHERE open_flag=1;
```
- Keep the path-keyed key/value shape: zero controller change, one-to-one copy from GitHub, simplest rollback. No per-entity tables now.
- `status/paid/open_flag` are derived inside `put`/`update` for `folder='orders'` only: `open_flag=1` when `paid` is true and status not in
  (ready, held, done, delivered, completed, refunded) -- the exact exclusion list at delivery.py:~765 plus `queued/running/failed`. Same idea for
  `events` (open = status != done) and `reservations`.
- New optional method `Store.list_open(folder)` (default in GithubStore = list_prefix + filter) that SqliteStore answers from `kv_open`.
  Change `list_orders` (delivery.py:704) into `list_orders(store, open_only=False)`; `resume_orders` 713 and `sweep_orders` 756 call `open_only=True`;
  `retry_events` 1244 the same. This is the ONLY service-side edit (3 call sites); behaviour identical because both functions already skip non-open rows.
  `list_prefix` returns sorted paths exactly like local mode (test relies on order).

### 2.3 Semantics mapping
- `get` -> `(json.loads(body), ver)`; `get_raw` -> `(body, ver)`; missing -> `(None, None)`. `get_text` as before.
- `put(create-only)` -> `INSERT ... ON CONFLICT DO NOTHING`; `rowcount==0` -> False. `put(overwrite=True)` -> upsert, `ver=ver+1`.
- `put_text` -> upsert with `is_text=1` (reports stay IN the db, see 2.4).
- `update(path, fn)`: `BEGIN IMMEDIATE` (single writer lock) -> read -> `fn` -> write -> COMMIT, in one transaction, so no retry loop is needed. fn may run
  once; keep the "fn side effects outside" rule. Keep the `retries` arg for signature compatibility. Never call `Store` methods that open a second
  writer from inside `fn` (SqliteStore re-entrancy: use the same thread connection, which is already inside the txn, so it is safe).
- `delete` -> `DELETE`, rowcount -> bool.
- Path validation: reject `..`, absolute paths, NUL (same safety local mode has implicitly via makedirs).
- JSON round trip: store `json.dumps(obj, indent=1)` identical to today so the byte-level hash of copied files is comparable.

### 2.4 What stays files
Decision: everything in the db except nothing. Largest rows are `reports/*/report.html` (<=1 MB) and `free/*/report.html`; SQLite handles it and a single-file backup stays
consistent (no db/file skew when restoring). Escape hatch: if db > 2 GB (not expected: ~2 MB per order), move `free/` and `answers/` to
`/data/blobs/<sha>` with the path in `body`. Reports remain publicly fetchable only through the existing token/PDF routes (server.py:2316,
2343); nothing needs a raw file URL. `track.py` and `attrib.py` keep their own local data files (they are not Store users beyond the daily snapshot).
Pool/answer-cache dirs (`AIVIS_ANSWER_POOL_DIR`) are outside Store, untouched.

## 3. Backup
- New `scripts/backup_db.py` (stdlib): `src.backup(dst)` (sqlite3 online backup API) to `/data/backup/avc-YYYYMMDD.sqlite`, then `PRAGMA integrity_check`, gzip, sha256 file.
  Also run once at boot and before every deploy (Gavriel step in GO-LIVE).
- Push: to the PRIVATE orders repo (the one `ORDERS_REPO` points to today), branch `db-backup` (never the public repo; the script refuses if the
  remote repo is public: `GET /repos/{r}` -> `private == true`, else abort + alert). Content is the db, so encrypt first: `age`/`openssl enc -aes-256-cbc -pbkdf2` with key in env `AVC_BACKUP_KEY`
  (stdlib has no AES; use `openssl` in the image, already present in debian-slim) because orders hold customer emails. 100 MB/file API limit -> if gz > 50 MB split in 50 MB parts (`avc-DATE.sqlite.gz.enc.000`); the repo is the free store.
- To keep the private repo small: keep daily x14, weekly x8, monthly x12 as files; others deleted (contents API delete) by the same script; also force-orphan the branch yearly if the repo > 1 GB.
- Local copy: keep last 7 on `/data/backup` (same volume; not protection against volume loss, only against bad deploys).
- Schedule: container cron/thread at 03:10 Asia/Jerusalem, plus `/health/full` field `last_backup_at` and an alert (existing `alert()`) when older than 36 h.
- Restore drill (written in GO-LIVE new section, run by QA monthly in the sandbox): fetch latest, decrypt, gunzip, verify sha, `sqlite3 x 'PRAGMA integrity_check'`,
  stop container, move old db to `avc.sqlite.bad`, copy in, start, run `scripts/store_verify.py --counts`, open a known report token.
- RPO <= 24 h. Mitigation of the gap: the Polar webhook retries and `events/`+`purchases/` can be rebuilt from Polar's order list (existing refunds/purchase scripts); analytics `restore` (track.py:606) already works the same way.

## 4. Migration with zero lost orders
Chosen approach: short FREEZE window (no dual write). Paid-order traffic is low (minutes of downtime is cheap) and dual-write across two stores with different failure modes is the riskiest option.
M0 build + review, merged with `AVC_STORE` unset (no behaviour change). Deploy (Gavriel; `/data` volume already mounted).
M1 Dry runs, repeatable and read-only on GitHub: `scripts/store_migrate.py --from github|dir --to /data/avc.sqlite --dry-run`
   - walks every folder (list_prefix of each known prefix + root listing via git trees API `GET /git/trees/<sha>?recursive=1` = 1 call, not N),
     GETs each blob once (reads cost quota: 5,000/h budget; run in slices with `--sleep`, resumable by `--skip-existing`).
   - writes rows with the original text, then verifies: per-prefix counts equal; sha256 of the normalised body equals source for 100% of rows; every
     order JSON parses and has `order_id`; every `tokens/*` resolves to an order whose `token` matches; every `ready` order has `reports/<oid>/report.html`.
   - prints a report (counts per prefix, mismatches) and exits non-zero on any diff.
M2 Rehearse in the QA sandbox (see 5) with a copy of real data. Time it: expected tens of minutes.
M3 Cutover (announced window, e.g. low-traffic hour, not 23:45-01:00 UTC style conflicts):
   1. Gavriel sets maintenance mode: env `AVC_FREEZE=1` -> new code returns 503 + `Retry-After: 60` on `/api` intake, `/webhook/*` and token routes still readable? Webhooks: return 503 so
      Polar retries (it retries with backoff for days; verify the policy in `polar_adapter.py`/Polar docs before the drill). Intake/checkout pages stay static.
   2. Wait until no order is `running` (`/health/full` shows count; `resume_orders` is stopped by the freeze). Anything `running` finishes or is re-queued (attempts and spend persist in record, delivery.py:713 docstring).
   3. Run `store_migrate.py --final` (incremental: copy rows whose GitHub sha differs; second pass must show 0 diffs) -> verification as in M1.
   4. Set `AVC_STORE=sqlite`, unset `AVC_FREEZE`, restart. Smoke: `/health/full` (`orders_store: "sqlite"`, git_sha), one test order via testmode, one existing token report, one webhook replay of a done event (must be a no-op because `events/<eid>` says done).
   5. Take backup #1 immediately and push it.
   Rows written to GitHub after step 3 do not exist, by construction (freeze).
M4 Rollback (up to 7 days): set `AVC_STORE=github`, restart. GitHub store is untouched and frozen at the cutover point; any orders/events created in SQLite since cutover are exported by `store_migrate.py --reverse --since <cutover>` (put create-only; conflicting rows reported, never overwritten) BEFORE switching back. Never delete the GitHub data for 30 days (GO-LIVE line 42 rule: never delete data to undo a switch).
M5 In-flight handling summary: paid order `queued/running` at freeze -> state is in its row, `resume_orders` picks it up after restart (idempotent via `_PENDING` and attempts); webhook during freeze -> 503, Polar retries; webhook that landed before step 3 -> in the copy; replay after cutover -> `events/` row exists -> no double run; `consumed/<ref>` create-only blocks double consumption; `purchases` create-only counted once (server.py:1087).
M6 Cleanup after 14 clean days: switch default to sqlite, delete the remote branch of Store only after 30 days, point `ref_counts.py` (uses a folder, line 94-116) and `scripts/` readers at the db (`--db` option reading kv) and drop the clone-the-repo instructions; update `deploy/GO-LIVE.md`, `deploy/vm/README.md`, code map/contract docs in the same commit.

## 5. Tests the implementer writes (`tests/`, existing: test_store_update.py, test_store_retry.py)
1. `tests/test_store_contract.py`: ONE parametrised suite over backends `[local-files, sqlite, github(fake http_call)]`:
   get missing; create-only put twice (second False); overwrite; update on missing (fn gets None); update returning SKIP writes nothing; update returning None keeps in-place change;
   delete true/false; list_prefix one-level only (not `reports/o1/x` under `reports/`), sorted, excludes `.tmp`; put_text/get_text/get_raw round trip incl. unicode; path traversal rejected; JSON byte round trip.
2. Concurrency: 32 threads x 50 `update` increments on one path -> exact total (no lost update); 16 threads racing create-only put -> exactly one True; interleave `update` on `orders/x` with `list_open`.
3. Crash mid-update: `fn` raises -> row unchanged and lock released; kill -9 a subprocess between BEGIN and COMMIT (os._exit in fn) -> reopen: old value, `integrity_check` ok, WAL recovered. Disk-full simulated (read-only db) -> RuntimeError not silent success (fail closed, like today's counters).
4. Index: `list_open('orders')` equals `[o for o in list_orders if open]` over a generated set of 5,000 orders with all statuses; a status change (`set_status`) moves the row in/out; EXPLAIN QUERY PLAN uses `kv_open`; timing assertion (5,000 orders sweep < 200 ms vs 5,000 GET calls today).
5. Service regression: existing delivery/monthly/webhook tests run with `AVC_STORE=sqlite` in CI (matrix or env loop); `resume_orders`/`sweep_orders` tests with a fake store that has only list_prefix still pass (default `list_open`).
6. Backup/restore: backup of a db under concurrent writes opens, `integrity_check` ok, counts equal to a point in time; encrypt/decrypt round trip; public-repo refusal (fake GET returns private:false -> abort, nothing pushed); retention deletes only the expected files; restore drill script end to end.
7. Migration: `store_migrate.py` against a fixture folder (local mode dir) and a fake GitHub (http_call stub): counts, hash equality, resume after interrupt, idempotent second run = 0 changes, reverse export, detection of a tampered row.
QA sandbox scenarios (`qa/`, $0, fakes in `qa/fakes`): (a) paid order end to end on sqlite (webhook -> run -> ready -> token report + PDF); (b) same webhook twice + in parallel; (c) restart mid-run, order resumes once; (d) freeze 503 on webhook then replay passes; (e) cutover rehearsal with seeded 2,000 orders/10,000 events and rollback; (f) backup + restore drill then fetch old token; (g) free-check cap fail-closed with db read-only; (h) `/health/full` shows store=sqlite, last_backup_at, db size.

## 6. Risks, effort, Gavriel
Risks and answers:
- Single VM volume loss = loss of data up to 24 h -> encrypted daily push + Polar as source of truth; alert on stale backup. Consider 2 backups a day (cheap) once volume > 1 MB/day change.
- Hidden second reader of the folder (`ref_counts.py`, `scripts/`, QA tools) -> grep done above; M6 fixes; contract tests cover.
- Multiple processes later (gunicorn) -> WAL + `BEGIN IMMEDIATE` still safe; only the per-thread connection rule matters.
- `Store.update` semantic drift (fn runs once now) -> harmless superset.
- PII in backup -> encryption key in env only (rule 7 style: never in git/logs); repo privacy check before every push.
- Polar retry window shorter than freeze -> keep freeze < 10 min, rehearse; fallback is the missing-event repair (purchases rebuild from Polar).
- Quota during M1 -> use trees API, slices, run off-peak; after cutover the 5,000/h quota is no longer touched except backups (1-2 calls/day).
Effort (one implementer): M0 SqliteStore + factory + list_open + tests 1 day; migration script + verify 0.5 d; backup script + restore drill + health 0.5 d;
docs/GO-LIVE/code map/contract 0.25 d; QA rehearsal 0.25 d; cutover 1 h; total ~2.5 days plus 14 days observation.
Gavriel on the VM: (1) deploy new Dockerfile/image (env passes `AVC_DB_PATH`, `AVC_STORE`, `AVC_BACKUP_KEY`, `AVC_FREEZE` via the settings file); `/data` volume `avc-data` must have enough free space (>= 2 GB) and be owned by uid 10001;
(2) install nothing else (sqlite3 is stdlib; `openssl` in image); (3) run the M1 dry run command and paste the report to docs/requests/; (4) run the cutover steps 1-5 in the window; (5) confirm first backup visible in the private repo `db-backup` branch and do one restore drill in a scratch container; (6) keep a monthly copy of `AVC_BACKUP_KEY` with Dvir (never in repo); (7) rollback command card: `AVC_STORE=github` + restart.
Not changed by this plan: engine, products, pricing, Polar adapter, public pages, caps values.
