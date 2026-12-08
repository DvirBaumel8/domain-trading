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
- G2 on and `AVC_INTERNAL_TOKEN` missing or under 24 chars, or `AVC_TRACK` not `1`, or `AVC_TRACK_ORIGIN_KEY` set but under 24 chars;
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
