# CR-avc-golive-runbook-2026-12-08: AVC go-live runbook, an offline switch checker and a tested rollback (CR-AVC-GOLIVE)

Status: requested by DOM Architect for Gavriel (8 Dec 2026), Wave 1 request 6 ("AVC go-live runbook: one checklist to turn on FREEMIUM A with a rollback; rollback tested without paid AI"). Code, tests and docs only. **No deploy. No paid engine call anywhere, tests included. No network in tests.** Open ONE PR to main; do not push to main. **At most 2 rounds.** No flag, env, cap, price, Polar or host setting is turned on or changed. The PR never reads or writes `/opt/avc`, `mode.env` or Caddy; the checker reads only a file path given on its command line.

Who: DOM Architect, via Gavriel. Builds on main after #301 (TRACK-INTERNAL), COST-2 and CR-AVC-COPY-LEFTOVERS have merged, so every switch below exists.

## Why

Gavriel deploys and turns switches on, one Dvir yes at a time. Each go-live today is a hand-written list in a chat. Dvir's rule is zero ongoing work from him, and Gavriel is a bot: the steps, the checks and the way back must be in the repo and tested, so a bad switch can be undone in minutes without a paid run.

## Switches covered (all exist on main by then; names are the contract)

| Group | Switches | Depends on |
|---|---|---|
| G1 FREEMIUM A | `AVC_FREEMIUM_UI` | `AVC_TRACK` for counts (optional) |
| G2 TRACK-INTERNAL | `AVC_TRACK_INTERNAL`, `AVC_INTERNAL_TOKEN` (24+ chars), `AVC_TRACK_ORIGIN_KEY` (optional), `AVC_INTERNAL_REFS` | `AVC_TRACK=1`, `AVC_STATS_TOKEN` |
| G3 COST-1 / COST-2 | `AIVIS_ROUNDS`, `AIVIS_PROMPTS`, `AIVIS_GEMINI_MODE`, `AIVIS_ORDER_CAP_USD`, `AIVIS_HOLD_RATIO`, `AIVIS_ANSWER_POOL_DIR`, `AIVIS_POOL_DAYS` | `AIVIS_ALLOW_PAID` |
| G4 Monthly (B1) | `AVC_MONTHLY`, `AIVIS_MONTHLY_PRODUCT`, `AIVIS_MONTHLY_LINK`, `AIVIS_MONTHLY_PORTAL_URL`, `AIVIS_MONTHLY_PLAN_CAP_USD` | Polar product (Dvir's yes) |
| G5 Retention | `AVC_SUPPRESS_RETENTION` | `AVC_FINDINGS` |

If a name differs on main when you build, use main's name and list the difference in the PR description.

## Output 1: `ai-visibility-check/deploy/GO-LIVE.md`

One section per group, in the order above, each with exactly these headings:
1. **Dvir's yes needed** (what, one line each; e.g. G1: "free teaser + email gate on, and its wording").
2. **Before** (read-only checks: `golive_check.py` result, `/health` keys, current `/api/stats` day totals saved).
3. **Turn on** (the env lines to add, in order, with placeholders `<from Dvir>` for secrets; never a real value).
4. **Verify** (the exact `curl` requests and the expected status, header or `/health` key; no paid run; for G3/G4 the stub/test-mode order path from `scripts/testmode_order.py` only).
5. **Roll back** (the env lines to remove, restart command placeholder, and the checks that show main behaviour again).
6. **What a customer in flight sees** when rolled back (from the tests below, not guessed).
Plus a top section "Never" (no paid smoke run without Dvir's yes; never print a secret; never edit `/opt/avc` files except `mode.env` lines named here, and only by Gavriel).

## Output 2: `ai-visibility-check/deploy/golive_check.py`

`python3 golive_check.py --env <path>` reads a `KEY=VALUE` env file (comments and blanks allowed; never `source`d, never executed) and prints, for each group, `on` / `off` / `broken: <reason>`; exit 1 if any group is broken. It prints names only, never a value or a value's length. Broken means, at least:
- G1 on and `AVC_FREEMIUM_UI` is anything other than exactly `1` (e.g. `true`);
- G2 on and `AVC_INTERNAL_TOKEN` missing or under 24 chars, or `AVC_TRACK` not `1`, or `AVC_TRACK_ORIGIN_KEY` set but under 32 chars (main: `track.origin_key()` needs 32+; `AVC_INTERNAL_TOKEN` needs 24+);
- G3 `AIVIS_ORDER_CAP_USD` not a positive number, `AIVIS_HOLD_RATIO` not in (0, 1];
- G4 on and any of product, link or plan cap missing or invalid;
- G5 on and `AVC_FINDINGS` not on;
- any key from the table set twice in the file.
It imports nothing from the server (no side effects, no network) and reuses the validation functions of the modules only if they are pure; otherwise it re-states the rule and a test pins it to the module's behaviour.

## Output 3: rollback tests `ai-visibility-check/tests/test_golive.py`

For each group, with fake providers that raise if called and `AIVIS_ALLOW_PAID` unset, on the in-process test server used by existing tests:
1. **never-on** run: the public pages, `/health`, `/api/stats` (token set) and `assets/app.js` recorded.
2. **on, then off** run in the same process and store: every one of those responses equals the never-on run, except a listed set of keys or rows that are data written while on (the test lists them by name; e.g. TRACK counts already recorded stay).
3. **in flight**:
   - G1: a check run with the gate on, then the switch turned off before unlock: the poll and the unlock answer without a 500; record what the visitor gets (full result or "expired") and pin it.
   - G2: an internal-marked queued check finishing after the switch is turned off counts as main would.
   - G4: a cycle created with `AVC_MONTHLY=1`, switch turned off, then `order.refunded`: the cycle is marked refunded (the CR-AVC-COPY-LEFTOVERS B2 fix); `subscription.canceled` while off changes nothing and alerts once.
   - G5: switch turned off mid-purge (between two marks) leaves the store consistent and a second run with it on finishes the job.
4. `golive_check.py`: one fixture env file per "broken" rule, one fully on, one empty; output names only (a test greps the output for every fixture value and finds none).

## Flags and env

None new. The PR sets nothing on any host.

## Acceptance (the tests are the contract)

All of Output 3 green; `GO-LIVE.md` has the six headings for each of G1-G5 (a test parses the headings); `golive_check.py` exit codes and output as stated; all `ai-visibility-check` tests green; files touched only: `ai-visibility-check/deploy/GO-LIVE.md`, `ai-visibility-check/deploy/golive_check.py`, `ai-visibility-check/tests/test_golive.py`, `ai-visibility-check/tests/fixtures/golive/*`, one README link. No change to `site/` or `engine/` (if a test exposes a bug there, stop, describe it in the PR, and DOM writes a separate CR).

## Ordering

Last of the AVC chain: after #301, COST-2 and CR-AVC-COPY-LEFTOVERS (its G4 in-flight test needs the B2 fix). Touches no file the others touch. No overlap with #299.

## Before going live (not part of this PR)

Each group's "Dvir's yes needed" line, one at a time. Gavriel runs the steps; DOM never deploys.

## Out of scope

Any change to application behaviour; any real Polar, HighLevel or engine call; any VM change.

## DOM answer (8 Dec 2026)

DOM read this CR against CLAUDE.md and `main` (`434f15b8`). No conflict with the founder rules: docs, an offline checker and tests, no spend. DOM does not build it: one `@claude` run opens the one PR, **only after #301, COST-2 and CR-AVC-COPY-LEFTOVERS have merged** (on `main` today `AIVIS_ANSWER_POOL_DIR`, `AIVIS_POOL_DAYS`, `AVC_SUPPRESS_RETENTION` and the TRACK-INTERNAL names do not exist yet). Name this answer in the issue body as part of the definition of done.

**Five gaps, and DOM's choices:**
1. **When a group is "on".** `golive_check.py`: a group is `on` when its first switch (G1 `AVC_FREEMIUM_UI`, G2 `AVC_TRACK_INTERNAL`, G4 `AVC_MONTHLY`, G5 `AVC_SUPPRESS_RETENTION`) is set to any non-empty value, and G3 is `on` when `AIVIS_ALLOW_PAID` is set. A set value other than `1` is `broken`, not `off`, so `AVC_FREEMIUM_UI=true` cannot pass as off by mistake.
2. **G5 in flight.** The switch is read once per purge run (CR-AVC-COPY-LEFTOVERS answer, gap 4), so "turned off mid-purge" cannot happen. The test instead makes the store raise between two marks, then shows the store is consistent and a second run finishes. Retention now deletes only `bounced` marks (same answer, the conflict); the G5 "Dvir's yes" line says so.
3. **The repo is public.** `GO-LIVE.md` and the fixtures carry no IP, SSH host, user name, mailbox, token or key value; use `<vm>`, `<from Dvir>`, `<restart command>`. The public site name may appear. A test greps `GO-LIVE.md` and the fixtures for an IPv4 address and for `@` outside `{{SUPPORT_EMAIL}}`.
4. **G3 never needs a paid run to verify.** Its "Verify" uses `/health` keys and `scripts/testmode_order.py` in stub mode only. Any real-cost order stays a separate Dvir yes, named in the "Never" section.
5. **Code map and README.** Add `docs/internal/code-map.md` (rows for `deploy/GO-LIVE.md`, `deploy/golive_check.py`, `tests/test_golive.py`) and `ai-visibility-check/README.md` (the one link) to the files list.

## Architect update (9 Dec 2026, 22:4x IST): refreshed against main `9454ba4e`

DOM re-read this CR against main after #301/#308 (TRACK-INTERNAL), FREEMIUM A (#297), B1 (#300), COST-1 (#295), GEMINI-MEMORY (#293) and COST-2 (#315, `9454ba4e`) merged. Names in the table above are all correct on main. Still pending before the build issue opens: CR-AVC-COPY-LEFTOVERS (B2 refund fix, `AVC_SUPPRESS_RETENTION`) and CR-LEGAL-LINKS-GHL (#304). **This update overrides the text above where they differ.**

### U1. Corrections (the earlier text was stale)
1. `AVC_TRACK_ORIGIN_KEY` must be **32+ chars** (not 24). `AVC_INTERNAL_TOKEN` stays 24+. `AVC_TRACK_INTERNAL`, `AVC_TRACK` and `AVC_FREEMIUM_UI` are on only for the exact string `1`; any other non-empty value is `broken`.
2. **G3 "on"** is not `AIVIS_ALLOW_PAID`. G3 is `on` when any of `AIVIS_ROUNDS`, `AIVIS_PROMPTS`, `AIVIS_GEMINI_MODE`, `AIVIS_ANSWER_POOL_DIR` is set non-empty. The checker prints a separate info line `paid runner: on/off` for `AIVIS_ALLOW_PAID` (G3 depends on it, it is not part of G3).
3. **G3 broken rules** (these are runtime errors or silent fallbacks on main): `AIVIS_ROUNDS` not `full`, `single` or `adaptive` (main raises); `AIVIS_GEMINI_MODE` not `grounded` or `memory` (main raises); `AIVIS_GEMINI_THINKING` not `low`, `medium` or `high` (main raises); `AIVIS_PROMPTS` set but not a whole number 20 to 30 (main silently uses 30); `AIVIS_CONFIRM_MAX` set but not 0 to 30 (silently 8); `AIVIS_POOL_DAYS` set but not a whole number 0 to 365 (silently 7); `AIVIS_CLAUDE_MAX_TOKENS` set but not a whole number 1024 to 4096; `AIVIS_ANSWER_POOL_DIR` set but not an absolute path, or set with `AIVIS_POOL_DAYS=0`; `AIVIS_ORDER_CAP_USD` not a positive number; `AIVIS_HOLD_RATIO` not in (0, 1]. The checker never changes the cap; it only validates the number.
4. **G4** also needs: `AIVIS_MONTHLY_PRODUCT` a UUID, `AIVIS_MONTHLY_LINK` an `https://buy.polar.sh/polar_cl_...` URL, `AIVIS_MONTHLY_PLAN_CAP_USD` a positive number, `AIVIS_MONTHLY_PORTAL_URL` (optional) an `https://` URL on `polar.sh` or `*.polar.sh`, and the paid runner on. `AIVIS_GEMINI_MODE=memory` is recommended with G4 (B1 CR), as an info line, not an error.
5. **G5** (`AVC_SUPPRESS_RETENTION`): only `bounced` marks are deleted, 12 months after `suppressed_at` (CR-AVC-COPY-LEFTOVERS DOM answer). The "Dvir's yes needed" line says exactly that.

### U2. New output: the "deploy with everything off" section (Gavriel deploys `e76bd5fb` or later, all switches off)
The VM runs an 8 Dec main from before #297, #300 and #308. `GO-LIVE.md` gets a first section **"Deploy with everything off"** (before G1) with:
1. A table of **every** `AVC_*` and `AIVIS_*` name that `site/` and `engine/aivis/` read from the environment, with its **off value** (for every switch below: unset), what it does, and the group it belongs to. At least: `AVC_TRACK`, `AVC_TRACK_INTERNAL`, `AVC_TRACK_ORIGIN_KEY`, `AVC_INTERNAL_TOKEN`, `AVC_INTERNAL_REFS`, `AVC_STATS_TOKEN`, `AVC_FREEMIUM_UI`, `AVC_MONTHLY`, `AIVIS_MONTHLY_PRODUCT`, `AIVIS_MONTHLY_LINK`, `AIVIS_MONTHLY_PORTAL_URL`, `AIVIS_MONTHLY_PLAN_CAP_USD`, `AVC_SUPPRESS_RETENTION`, `AIVIS_ROUNDS` (off = unset = `full`), `AIVIS_PROMPTS` (unset = 30), `AIVIS_CONFIRM_MAX` (unset = 8), `AIVIS_GEMINI_MODE` (unset = `grounded`), `AIVIS_GEMINI_THINKING` (unset = `medium`), `AIVIS_CLAUDE_MAX_TOKENS` (unset = 2048), `AIVIS_ANSWER_POOL_DIR` (unset = off), `AIVIS_POOL_DAYS` (unset = 7), `AIVIS_BUYER_EMAIL`, `AVC_FINDINGS` and its caps. Names that already exist on the VM are listed as "existing, leave as is".
2. A **test that keeps the table honest**: a test scans `site/*.py` and `engine/aivis/*.py` for every `AVC_[A-Z0-9_]+` and `AIVIS_[A-Z0-9_]+` string used with `os.environ` and fails if one is missing from the table in `GO-LIVE.md`. (A new switch in a later PR then cannot ship without a runbook row.)
3. "What changes with everything off" (not byte-identical to the 8 Dec VM build, by design): the two new `/health` booleans and keys (`freemium_ui`, monthly), the CR-AVC-COPY-LEFTOVERS copy (thanks page sentence, the terms monthly sentence removed while `AVC_MONTHLY` is off, the HTML comments), the short legal URLs (CR-LEGAL-LINKS-GHL), and `/api/stats` keys added by #301. List each with the check that shows it (a `curl` and the expected text). Everything else equals the old build.
4. The check list after the deploy: `/health` keys, `golive_check.py --env <mode.env copy>` shows every group `off`, the legal URLs answer, `assets/app.js` equals the pre-deploy bytes.
5. Rollback of the deploy itself: the previous commit id placeholder and the restart command placeholder (Gavriel fills them; never a host or user name in the file).

### U3. Two in-flight cases the first draft missed
1. **G4 with live subscribers: follows B2 (Part L).** `docs/requests/CR-avc-freemium-b2-2026-12-09.md` Part L makes `AVC_MONTHLY` gate only new sign-ups and display: a customer who has paid is always served, so with the flag off an existing subscriber's renewal (`subscription_cycle` of a known subscription, with `AIVIS_MONTHLY_PRODUCT` still set), their cancel and refund events and their `/sub/<token>` page keep working; only a **new** sign-up is alerted and held (`MONTHLY PLAN OFF`). **Do not pin "flag off: a subscription payment is alerted and held" for existing subscribers.** The G4 in-flight tests assert the B2 behaviour instead (turn the flag off after cycle 1: cycle 2 still makes one order and run; a new sign-up is held with one alert; `order.refunded` marks the cycle). G4's "Roll back" text uses B2's three levers (unset `AIVIS_MONTHLY_LINK` stops new sign-ups; unset `AIVIS_MONTHLY_PLAN_CAP_USD` makes monthly runs wait with no spend; `AVC_MONTHLY` off hides the plan but keeps serving subscribers) and says: leave `AIVIS_MONTHLY_PRODUCT`, `_LINK`, `_PLAN_CAP_USD`, `_PORTAL_URL` set if the flag is turned off while subscribers exist. G4 also covers B2's new setting `AIVIS_MONTHLY_EFFECTIVE` (needed for the wording) and the `/health` key `monthly_public`; the checker validates `AIVIS_MONTHLY_EFFECTIVE` by the rule in the B2 CR.
2. **G3 pool on, then off.** Pool files stay on disk, are not read, none is written, and the order log and report are byte-identical to a never-pool run (no `pool_` fields, no answer-date line). With adaptive rounds and the pool on, real providers are built even when round 1 is fully pooled (the COST-2 build's choice), so G3 "Turn on" says the engine keys must be present; "Verify" uses the stub order only.

### U4. Ordering and files
Open this issue last: **copy-leftovers, then B2 (`CR-avc-freemium-b2-2026-12-09.md`), then this runbook** (CR-LEGAL-LINKS-GHL must have merged too). G4 depends on B2; if B2 has not merged, do not build G4's in-flight tests and say so. Files list unchanged, plus the "table keeps itself honest" test in `tests/test_golive.py`.

## DOM answer to the Architect update (9 Dec 2026)

DOM checked the update against main `1832e604`. The heading was "DOM update"; DOM renamed it "Architect update", since only DOM writes DOM sections. DOM accepts U1 to U4. They overrule the first text, and this answer overrules both where they differ. No conflict with the founder rules: the runbook turns nothing on, and every switch going on is still Dvir's yes.

**Facts check out on main:** `track.origin_key()` needs 32 or more characters and the internal token 24 or more. `AIVIS_ROUNDS`, `AIVIS_GEMINI_MODE` and `AIVIS_GEMINI_THINKING` raise errors. `AIVIS_PROMPTS` (20 to 30, else 30), `AIVIS_CONFIRM_MAX` (0 to 30, else 8), `AIVIS_POOL_DAYS` (0 to 365, else 7) and `AIVIS_CLAUDE_MAX_TOKENS` (1024 to 4096, else 2048) quietly fall back. These match `engine/aivis/config.py`.

Four gaps, DOM's choice for each:
1. **The table test (U2.2) cannot look for names "used with `os.environ`" only.** Main reads several names through constants (`FLAG`, `TOKEN_ENV`, `BYPASS_ENV`, `fc.OPENAI_KEY_ENV`, `config.ENV_KEYS`), and builds some from a prefix (`AIVIS_AGENCY_LINK_`, `AIVIS_AGENCY_PRODUCT_`, `AIVIS_COST_`, `AIVIS_MODEL_`, `AIVIS_RATE_`). The test must take **every** `AVC_[A-Z0-9_]+` and `AIVIS_[A-Z0-9_]+` string in `site/*.py` and `engine/aivis/*.py`. A name ending in `_` is a prefix and gets a single row such as `AIVIS_COST_<ENGINE>`. A matched string that is not an environment name goes on an explicit skip list in the test, with a reason on each line. About 55 names match today, so the table holds all of them, not only the "at least" list.
2. **Secret names.** Rows for keys and passwords (`AVC_SMTP_PASSWORD`, `AVC_*_TOKEN`, the provider keys) give the name and "existing, leave as is" (or "secret, from Dvir") only. They never give an example value, a length or a format hint beyond "24+ chars". The IPv4 and `@` grep from the first DOM answer stays.
3. **U3.1 pins main as it is.** The test pins what main does today with a subscription payment while `AVC_MONTHLY` is off. If that is not "alerted and held, nothing delivered", the PR changes no payment code: it pins the real behaviour, writes it in the runbook and says so in the PR. A refund or cancellation stays Dvir's yes for each order, done by hand in Polar.
4. **U2 deploy.** Write "What changes with everything off" against the commit Gavriel will really deploy. Per U4, that is after the copy-leftovers and legal-links PRs merge, not `e76bd5fb`. Deploying with every switch off spends no money and needs no yes from Dvir. Every switch going on later still does.

Order unchanged: open this issue last. Nothing needs Dvir now.

Addendum (DOM, 9 Dec 2026, to the Architect's U3.1 and U4 change in `e9bbd3c5`): accepted. Gap 3 above now reads "pin main as it is **after B2 has merged**": flag off, an existing subscriber is served (B2 Part L) and only a new sign-up is held with the `MONTHLY PLAN OFF` alert. The runbook still changes no payment code. Order: copy-leftovers, then B2, then this runbook. A refund or cancel in Polar is still done by hand. Nothing needs Dvir now.
