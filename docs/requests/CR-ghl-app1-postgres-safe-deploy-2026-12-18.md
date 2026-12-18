# CR: GHL App 1 Postgres-safe deploy of `main` (migrate live Postgres data to SQLite, zero data loss)

> **URGENT. PRIORITY 1.** Marketplace traffic channels are top priority (Dvir, `t2384u`).

Status: FILED by DOM Architect, 18 Dec 2026 ~23:50 IST, on Gavriel's handoff (`ask-qkgjt7`, 18 Dec 23:35 IST). For cloud DOM. Build and QA on `main`; stop at `READY TO DEPLOY <sha>`.

Approvals and sources:
- **Dvir approved handing GHL App 1 (`4a4934cb`) to DOM Architect + DOM for a Postgres-safe fix/migration, relayed by Gavriel (`t2384u` + `t2385u`, 18 Dec 2026 23:32–23:33 IST, `ask-qkgjt7`).** This relayed approval is Dvir's authorization for the build (Dvir, `t2377u`, 18 Dec 23:09 IST: never ask Dvir to paste approvals into DOM). No "Dvir's own line in a DOM session" gate applies to this build. The live deploy and the Marketplace resubmit keep their own later yes (Owner Approvals).
- Live state, from Gavriel's safe pre-deploy stop at 21:41 IST: production `/opt/ghl` still runs `0b36de36` on Postgres (`ghl-db-1`), with 1 active Pro Location install saved 18 Dec 16:01 IST (likely the HighLevel reviewer) and 1 company token. Backup: `/opt/ghl/backups/pre-4a4934cb-20261218T194104Z/` (`ghl.dump`, `.env`, `compose.oracle.yml`, `up.sh`, `STATE.txt`); rollback image `ghl-app:rollback-0b36de36`.
- Repo facts below verified by DOM Architect on `origin/main` `d4a85e11`, diff `0b36de36..HEAD` (18 Dec ~23:45 IST). No SSH to the VM; nothing on the VM touched.

## Goal (What & Why)
HighLevel disapproved `AI Visibility Tracker` on 18 Dec 16:05 IST because the post-install redirect showed a bare success response. The fix (`4a4934cb`, next-steps page on `GET /oauth/success`) plus the listing wording fix (`cf4d9ea1`) are on `main`, but `main` cannot be deployed onto live `/opt/ghl` as is: `main` is SQLite only, so it would start on an empty database and lose the live install and company token, and three deploy-layout problems block the build and the scheduler. We need `main` live on `/opt/ghl` with zero data loss, so App 1 can be verified live and resubmitted.

## Verified facts (`0b36de36..HEAD`, `origin/main` `d4a85e11`)
Commits touching `ghl-app/` or `libs/`: `471a0bae`, `3cccf91e`, `a16abd58`, `99cc4de3`, `a490e946`, `62324f54`, `15f4e6ae`, **`d9d1ce70`** (12 Dec, "Postgres removed (Dvir, 12 Dec 2026): SQLite on a volume only"), `27c050bd`, `4cea3ca3`, `2f7d08f3`, `6afe5df8`, `05ecdb24`, `260d95c7`, `b3fd1acb`, **`4a4934cb`** (next-steps page), **`cf4d9ea1`** (listing line 69).

**Database**
- `0b36de36` `ghl-app/store.py`: one Store for SQLite or Postgres (`self.pg`, line 143; `psycopg`, lines 145-147). Migrations 1-3 only (`MIGRATIONS` lines 93-131).
- `HEAD` `ghl-app/store.py:166-167`: a `postgres://` / `postgresql://` URL raises `StoreError("unsupported_database", ...)`. `requirements.txt`: `psycopg[binary]` removed.
- **Schema diff of the existing tables: none.** The full `store.py` diff `0b36de36..HEAD` changes only: the Postgres branch, migrations 4 and 5 (Pro v1.1 tables `brand_settings`, `events`, `trigger_subscriptions`, `action_results`, added by `471a0bae`/`a16abd58` after `0b36de36`, feature later removed by `4cea3ca3`, tables kept unused), migration 6 (`webhooks_seen`, `d9d1ce70`), `release_run`, `claim_webhook`/`unclaim_webhook`, and uninstall deletes that also clear the v1.1 tables. Tables and columns of migrations 1-3 (`installs`, `prompts`, `runs`, `answers`, `spend`, `company_tokens`, `run_claims`, `schema_migrations`) are identical.
- **Token encryption: identical.** The block from "token encryption" to "schema" in `store.py` is byte-identical between `0b36de36` and `HEAD` (v2 Fernet, HKDF-SHA256 info `ghl-app token encryption v2`, key `GHL_TOKEN_KEY`; v1 legacy read + `reencrypt_legacy`). Ciphertext copied as-is decrypts with the same `GHL_TOKEN_KEY`.
- Type notes: `answers.mentioned` is `BOOLEAN` in Postgres (true/false) and stored as 0/1 in SQLite; `runs.id`, `prompts.id` are `BIGSERIAL`. `answers.run_id` and `answers.prompt_id` point at those ids (`store.py:431-432`, prune `:423-429`), so **ids must be copied unchanged**.
- `HEAD` `ghl-app/docker-compose.yml`: `DATABASE_URL: sqlite:////data/ghl-app.db` (line 9) under `environment:`, volume `ghl-data:/data` (lines 12-13). `0b36de36` compose set `DATABASE_URL` to `postgresql://ghl:...@db:5432/ghl` and ran service `db` (`postgres:16-alpine`).
- Live schema version: `/workspace/company/ghl-app/oracle-server.md` (4 Dec) saw `schema_migrations` 1 and 2; migration 3 (`list_size`) landed in `07c69d58` (4 Dec 18:04 IST), before `0b36de36`. The live DB has run `0b36de36`, so expect versions 1-3. The tool must read the real list, not assume it.

**Build (`libs/py`)**
- `HEAD` `ghl-app/Dockerfile`: line 1 "Build from the REPO ROOT"; lines 8-10 `COPY libs/py/ghl_common`, `libs/py/opslog`, `libs/py/aicore`. `HEAD` `docker-compose.yml:3-5`: `context: ..`, `dockerfile: ghl-app/Dockerfile`. `0b36de36` Dockerfile built from the `ghl-app/` folder only (`build: .`).
- `/opt/ghl/repo` is a sparse clone with only `ghl-app/` (`oracle-server.md`), so the new build fails on the `libs/py` copies until `libs/py` is checked out.
- `ghl-app/_libpath.py`: finds `<repo>/libs/py` in a checkout, or the copied libraries beside the app in the image.

**`up.sh`**
- `/opt/ghl/up.sh` (VM-only) runs `git pull --ff-only` then `docker compose -p ghl -f /opt/ghl/repo/ghl-app/docker-compose.yml -f /opt/ghl/compose.oracle.yml up -d --build` (`oracle-server.md`). `compose.oracle.yml` is VM-only (app on 127.0.0.1:8080, Caddy). Its exact contents and any `DATABASE_URL`, `build` or `depends_on: db` override are **not known from the repo**; the runbook must check the merged config before switching.

**Scheduler**
- `0b36de36` `ghl-app/deploy/scheduler/tick.py`: stdlib only, one `POST /cron/tick`.
- `HEAD` `tick.py:20-25`: imports `ghl_common.tick`, found beside the script or in `libs/py`. `INSTALL.md:16` copies `libs/py/ghl_common` into `/opt/ghl/scheduler/`. The unit `ghl-tick.service` still runs `/usr/bin/python3 /opt/ghl/scheduler/tick.py` every 5 minutes; same endpoint, same lock. If the new `tick.py` is copied to `/opt/ghl/scheduler/` without `ghl_common` beside it, every tick fails with `ModuleNotFoundError`.

**Reviewer-visible changes since `0b36de36` that must reach live**
- `4a4934cb`: `GET /oauth/success` (`oauth.py:187`) returns the static HTML next-steps page (`legal.installed()`) instead of the JSON line (`0b36de36` `oauth.py:210-211`). QA READY: `docs/qa/2026-12-18-4a4934cb.md`.
- `cf4d9ea1`: `listing/LISTING.md:69` says "once per day (UTC)".
- Also since `0b36de36`: webhook replay protection that survives restarts, lost-run release, location isolation, site-check fixes, legal short links, operator version endpoint `GET /api/ops/version` (`ops.py`, SHA from `GIT_SHA`).

## Decision: (a) Postgres -> SQLite migration tool + deploy runbook
**(a) wins.** Reasons from the diff:
1. The schema of every live table is unchanged and the token encryption code is identical, so the migration is a straight table-by-table copy with ids kept, plus the app's own migrations 4-6 creating new empty tables. Small and easy to test.
2. It puts production on `main` exactly, so the prod-vs-`main` drift ends and every later App 1 deploy is a normal one.
3. (b) a Postgres-compatible patch would bring Postgres back after Dvir's 12 Dec decision, need `psycopg` again, keep a Postgres-only production branch forever, and still need the same `libs/py`, compose and scheduler fixes. Slower to keep safe, not faster.
4. Data is tiny (1 install, 1 company token, their prompts/runs), so the copy and the checks take seconds; the app-container switch is the only short stop.

## Scope & Constraints
DOM builds on `main`, under `ghl-app/` (and `docs/`), $0, no AI calls:

1. **Migration tool** `ghl-app/tools/pg_to_sqlite.py` (stdlib `sqlite3`; reads Postgres through `psql`/`pg_dump` output or a small optional driver only inside a one-off container, so the app image stays SQLite only). Input: a Postgres source (live `ghl-db-1` read-only, or a `ghl.dump` restored into a throwaway Postgres container) and an output SQLite path on the new `ghl-data` volume. It must:
   - Create the target with `HEAD` `store.Store` on the SQLite path, so migrations 1-6 and `schema_migrations` are exactly what the app expects.
   - Copy, with ids unchanged: `installs` (all 15 columns incl. `access_token_enc`, `refresh_token_enc`, `plan`, `status`), `company_tokens`, `prompts`, `runs`, `answers`, `spend`, `run_claims`. Copy `schema_migrations` rows 1-3 only if the tool does not rely on `Store` writing them; the end state must list versions 1-6 once each. Leave `webhooks_seen` and the v1.1 tables empty.
   - Convert `mentioned` true/false to 1/0; keep text, timestamps and numbers exactly; keep token ciphertext byte-for-byte (no decrypt/re-encrypt in the copy).
   - Reset SQLite `sqlite_sequence` for `prompts` and `runs` to the copied max id, so the next insert never reuses an id.
   - **Idempotent:** writing to a new file each run; refuse to overwrite an existing non-empty target unless `--replace` is given; a second run gives the same result.
   - **Verify before success (exit non-zero on any mismatch), printing counts and hashes only, never tokens, ciphertext, business names or secrets:** row count per table equal; per-table content hash equal after normalising `mentioned`; every stored token (`installs` and `company_tokens`, access and refresh) decrypts with `GHL_TOKEN_KEY` on both sides and the SHA-256 of the plaintext matches; the 16:01 IST install row exists with `status='active'` and `plan='pro'`; `PRAGMA integrity_check` = ok; `PRAGMA foreign_key_check` clean (or orphan `answers` count equal to the source).
   - Read the source read-only; never write to Postgres.
2. **Deploy runbook** `ghl-app/deploy/oracle/MIGRATE-PG-TO-SQLITE.md` for Gavriel, exact commands, checks and stop rules, covering all 4 blockers:
   - **Blocker 2 (`libs/py`):** `git -C /opt/ghl/repo sparse-checkout add libs/py` (keep `ghl-app`), then check `ls /opt/ghl/repo/libs/py` lists `ghl_common`, `opslog`, `aicore`. Build from the repo root at the signed-off SHA (prefer `git -C /opt/ghl/repo checkout --detach <sha>` or `git archive <sha>` over a moving `pull`), passing `GIT_SHA=<sha>` if the image supports it.
   - **Blocker 3 (`up.sh`):** do not run `/opt/ghl/up.sh` as is for this deploy (its `git pull --ff-only` moves to whatever `main` is, and it rebuilds with the old layout assumptions). DOM writes a replacement script `ghl-app/deploy/oracle/up-sqlite.sh` (checkout of a named SHA, sparse set `ghl-app` + `libs/py`, build from repo root, `up -d --no-deps app`), and the runbook backs up the old `up.sh` first (already in the 21:41 backup).
   - **Compose overlay:** before switching, print `docker compose -p ghl -f .../docker-compose.yml -f /opt/ghl/compose.oracle.yml config` with values masked, and check: the app gets `DATABASE_URL=sqlite:////data/ghl-app.db` (an overlay `environment`/`env_file` value could override it back to Postgres, and then `HEAD` refuses to start), the `ghl-data` volume is mounted at `/data`, the build context is the repo root, port stays 127.0.0.1:8080, and `db`/`caddy` are not recreated. DOM supplies a small overlay fix file or exact edit for Gavriel if the check fails. Never print `.env`.
   - **Blocker 1 (data):** fresh `pg_dump` right before the copy (in addition to the 21:41 backup); stop only `ghl-app-1` for the copy so no write lands between dump and copy; run the tool into the new volume; all checks pass; start the new app with `up -d --no-deps app` so `ghl-db-1` and `ghl-caddy-1` are not recreated; keep `ghl-db-1` and its volume running and untouched as fallback.
   - **Blocker 4 (scheduler):** keep the installed stdlib `tick.py` as is (it calls the same `POST /cron/tick`), **or** install the new `tick.py` together with `libs/py/ghl_common` in `/opt/ghl/scheduler/` (`INSTALL.md:15-18`). Either way: one timer only, no second cron line; after the switch run one tick by hand and check `result=ok` or `ok-disabled`; check `systemctl list-timers ghl-tick.timer` shows one timer.
   - Do not touch `/opt/avc`, `/opt/avc/mode.env`, `ghl-caddy-1` or the Caddyfile.
3. **Pre-switch rehearsal:** the runbook restores the backup `ghl.dump` into a throwaway local Postgres container, runs the tool and the checks there first, before touching the live app.
4. **Rollback (instant):** stop the new app; start `ghl-app:rollback-0b36de36` with the backed-up `compose.oracle.yml`, `up.sh` and Postgres `DATABASE_URL` (from `/opt/ghl/backups/pre-4a4934cb-20261218T194104Z/`); `ghl-db-1` still holds all data up to the stop, **plus** any writes after the switch are only in SQLite, so the runbook says: if rollback happens after new writes, first copy new SQLite rows back (or accept and list them) and record it. Check `/health` 200 and `/oauth/success` back to the old JSON line. Keep the Postgres container and volume until Risk & Review and Gavriel agree to retire them later (separate decision).
5. Out of scope: live deploy, VM changes, Marketplace resubmit, listing text changes, App 2/3, AVC, Apify. No setup steps for Dvir. No ship dates. No `@claude` issues. Zero secrets printed or committed.

## Acceptance Tests
Offline, $0, no AI calls:
1. Fixture: start Postgres 16 in a local container (or the CI service), create the `0b36de36` schema by running `0b36de36` `store.Store` against it, and insert synthetic data shaped like live: 1 active Pro location install with v2-encrypted tokens, 1 company token, prompts, runs and answers (incl. `mentioned` true and false, `list_size` NULL and set), spend, run_claims. Synthetic keys only.
2. Run the tool: exit 0; row counts equal per table; content hashes equal; token plaintext SHA-256 equal on both sides; ids unchanged; `sqlite_sequence` correct.
3. Open the result with `HEAD` `store.Store`: the install loads as active/pro, `get_location_token` and the company token decrypt, prompts and history read back the same as from Postgres through `0b36de36` `Store`.
4. Idempotency: second run to a new file gives an identical result; run against an existing non-empty target without `--replace` refuses.
5. Failure paths: wrong `GHL_TOKEN_KEY`, a deleted row, a changed value -> verification fails, non-zero exit, no secret in output.
6. Build: from a sparse checkout of `ghl-app` only, the image build fails on `libs/py`; after `sparse-checkout add libs/py` it builds; container starts on SQLite, `/health` 200, `/oauth/success` returns the HTML next-steps page (not JSON), `/privacy` `/terms` `/support` 200.
7. Scheduler: new `tick.py` without `ghl_common` fails to import; with `ghl_common` beside it, it runs; old stdlib `tick.py` still works against the new app.
8. Full `ghl-app` suite and `libs/py` tests pass; ruff clean.

## Feedback Loop
- The tool's verification output (counts, hashes, pass/fail per check) is saved by Gavriel next to the deploy backup and written into the CR answer, so every later deploy can compare.
- After live: record `/api/ops/version` SHA, the install still active/pro, tick results for 24 h, and any 5xx. The Marketplace review outcome goes in `docs/requests/DOM-TO-GAVRIEL.md`.
- Any mismatch found in rehearsal or live becomes a test in the tool's suite before the next try.

## Go-Live Gate
**NO deploy and NO Marketplace resubmit by DOM.** DOM stops at `READY TO DEPLOY <sha>` in `docs/requests/DOM-TO-GAVRIEL.md`, with written end-to-end sign-off and a QA READY report covering the tool, the runbook and the image. Then: Risk & Review CLEAR on that SHA -> Dvir's deploy yes naming the SHA -> Gavriel runs the runbook (rehearsal first) -> live checks: `/health` 200, `/oauth/success` shows the next-steps page, the 16:01 IST install still active/pro, company token present, one tick ok, no 5xx. Rollback as in Scope 4.

## Owner Approvals Needed
- Build: covered by Dvir's relayed approval (`t2384u` + `t2385u`, 18 Dec 2026 23:32–23:33 IST).
- Live deploy of the signed-off SHA to `/opt/ghl`: Dvir's yes naming that SHA, after QA READY and Risk CLEAR.
- Marketplace resubmit of `AI Visibility Tracker`: Dvir's yes after live verification.
- Retiring `ghl-db-1` / the Postgres volume later: separate yes.

## DOM answer (18 Dec 2026, ~22:00 UTC): built, READY TO DEPLOY `673d6c68`

- **Built on `main`: `673d6c68fffb3fb8dacd98b7dff79f816dfeaeda`.** Decision (a) as filed. QA sign-off: `docs/qa/2026-12-18-673d6c68.md` (all 8 acceptance tests, a real Postgres 16 and the real image included).
- **Files:** `ghl-app/tools/pg_export.sql` (read-only export through `psql` in `ghl-db-1`), `ghl-app/tools/pg_to_sqlite.py` (run inside the new image, so the host needs no Python libraries and the image stays SQLite only), `ghl-app/deploy/oracle/up-sqlite.sh`, `check_config.py`, `MIGRATE-PG-TO-SQLITE.md`.
- **Two DOM picks:** (1) the export is JSON lines from `psql` (no `psycopg` anywhere); (2) the `config` check prints facts, not the config, because compose inlines every `env_file` value and masking by key name would still show some. Also added: build arg `GIT_SHA`, so `/api/ops/version` shows the deployed SHA instead of `unknown`.
- **Scheduler:** keep the installed stdlib `tick.py` (tested against `main`: `ok-disabled`).
- **Conflict note:** the build needs no approval (bot requests count as Dvir's, CLAUDE.md). The relayed-approval line in this CR does not change who approves the deploy: `CR-dom-accept-gavriel-relayed-owner-approvals-2026-12-18.md` is still waiting for Dvir, so the deploy waits for Dvir's yes naming `673d6c68` the way the rules stand.
- **Next:** Risk & Review CLEAR on `673d6c68` -> Dvir's deploy yes naming `673d6c68` -> Gavriel runs the runbook, rehearsal first, and writes the verify outputs here.
