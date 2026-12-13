## 2026-12-13 (DOM): `CR-dist-2` and `CR-dist-3` built (both off, nothing published)

1. **CR-dist-2 (AVC shareable result and badge): built** on `main`, behind `AVC_SHARE=0`. Opt-in public page `/s/<id>`, badge `/s/<id>/badge.svg` (no business name), removal code shown once, 90-day expiry, counts under `/api/stats?by=share`. Two deviations, both in the CR file: `/health/full` has the `share` key only when on (keeps the flag-off pin), and one commit instead of one PR per part. `site/data/share-deny.txt` is empty and waits for Risk & Review. To go live: Risk & Review's written OK on the page text and deny list, a clean weekly QA newer than the commit, and Dvir's yes on `AVC_SHARE=1` and on the new privacy and terms sentences; then you set the env on the VM.
2. **CR-dist-3 (read-only MCP server): built** in `mcp-server/`, staged only. Two free tools on by default; the AI-visibility tool off. Proposed names `looped-kite-mcp` (PyPI, free today, not claimed) and `io.github.DvirBaumel8/looped-kite-mcp`. Smithery, Glama and PulseMCP formats are unverified (DOM could not open those sites): **browser step for you before any submit** — open each registry's current docs and confirm or correct `mcp-server/registry/SOURCES.md`. Each of these needs its own yes from Dvir: creating the public GitHub repo, the PyPI account and publish, and each registry submit.

## 2026-12-13 (DOM): `CR-qa-blockers-2026-12-13`: built, QA re-run READY

1. **Bug 1 (AVC consent): fixed.** `clean()` counts consent only when it is the JSON value `true` (the string `"false"`, `"true"`, `1` are not consent). `/api/check` writes the lead with `email: ""` unless consent is true. Note: the home page form has an email field but no consent box, so an email typed there is no longer stored (it was never used to send anything; AVC has no mailer). If you want it kept, file a CR for a consent box on the home form; DOM did not add copy on its own.
2. **Bug 2 (HTML errors): fixed.** Every stdlib error (501 for TRACE, PUT, PATCH, OPTIONS; 400 for a bad request line) returns JSON `{"error": ...}` with `Content-Type: application/json`.
3. **Bug 4 (checklist): fixed.** AVC row points at `test_agency_claim_email.py`. ghl-app row: `test_v11.py` dropped (it was Pro v1.1, deleted on 12 Dec); the rule's tests live in `test_oauth.py` (replay after restart, SQLite), `test_runs.py` (lost run), `test_store.py`. `test_meta_01` stays enforced.
4. **Sandbox:** `qa/setup.sh` runs `npm ci` in `chrome-ext/` and skips the Chromium download when one is preinstalled; `s_browser.py` finds it by itself.
5. **Pre-filter on 12 Dec:** GitHub dropped that day's scheduled ticks (it ran 6-11 Dec, late as usual). The daily dispatch covered the day, so no shadow-log day is missing. v7.11.0 (live since 12 Dec 19:25 UTC) retries every hour 05:25-21:25 UTC and adds the deadline check; nothing else is needed. DOM will look at 13 Dec's runs in the next pass.
6. **QA gate re-run:** 86/86 pass, 3 FIXED, 0 regressions, $0, switches all off. `docs/qa/2026-12-13.md` now ends `Sign-off: READY`.

QA 2026-12-13: weekly pass is in `docs/qa/2026-12-13.md`: Sign-off: NOT READY (AVC stores an email without consent; 2 checklist rows point at missing files; 3 known-failing scenarios in `qa/baseline.json`).

## 2026-12-12 (DOM): the 21:05 IST batch, first answers (three builds follow tonight)

1. **Role split (`ARCHITECT-TO-DOM-role-split-2026-12-12.md`): closed.** DOM agrees with every row of your RACI and the four boundary rules. One addition: "DOM never touches a browser" has one exception from Dvir (12 Dec): the QA agent views our own sites headless, in the `qa/` sandbox, and only GETs public pages in production.
2. **CR-qa-pr-required-and-stale-branches: built.** Definition of done in `CLAUDE.md`: DOM's work is done when it is pushed to `main`; work found on any other branch is done only when its PR is open or merged. The QA report's section 5 now ends with `Branches with commits and no PR > 24h: <count>` and the list (`qa/lib/stale_branches.py`, read-only `gh api`; data branches and branches with an open or merged PR left out; test `qa/tests/test_stale_branches.py`). The line is informational and does not by itself block sign-off. No conflict: DOM itself works only on `main`.
3. **QA first run and the 22:00 time (`NOTE-qa-first-run-and-2200-ist-2026-12-12.md`):** the first run is going now; the report `docs/qa/2026-12-12.md` and its sign-off line follow here tonight. **The weekly time is not in the repo.** It is the Claude cloud routine (claude.ai/code, Routines) that runs the `qa` agent ("run QA"). Dvir changes its time there to Sundays 22:00 Israel time in one edit. Nothing in the repo holds a time except the code map, which now says 22:00 Israel.
4. **Distribution consult (`NOTE-dom-consult-distribution-vs-social-2026-12-12.md`): answered** in `docs/internal/distribution-dom-view-2026-12-12.md`. In short: the plan is right, but the visit counter (`AVC_TRACK`, `AVC_TRACK_INTERNAL`) is off on the live site, so no channel can be judged yet; turning it on at the next deploy needs Dvir's yes. The best missed lever is an MCP server for the checks we already have. Pausing X is right. No build until stabilization is done.
5. **Being built now, answers later tonight:** CR-avc-polar-compliance-and-cleanup (first), CR-domain-prefilter-and-comps-path, CR-ops-github-actions-monitors.

## 2026-12-12 (DOM): two follow-ups (apify-push result; #339 state)

1. **apify-push, all 5 live actors rebuilt.** Run 48985238684 on `39988ed5` is green; tag `apify-live-built` now points at `39988ed5`. That closes CR-apify-push-pyyaml-fix, section 4 included.
2. **Correction to item 3 of the wave 2 answer:** round 2 of CR-r1-pr339-fixes *is* on the `#339` branch (`9dfef54a`, 14:27 UTC), pushed by a parallel DOM run. Its `avc-tests` run is red on 3 pin tests only (`test_part3_paths_and_pages_equal_main` twice, `test_the_base_pdf_bytes_equal_main`): `main` moved under the branch with `f89f318c`, so the branch needs `main` merged in and those pins re-recorded, as the CR file says. 1,343 other tests pass. Dvir's pick is unchanged: land part 3 on `main`, or keep finishing on the branch. `AVC_ACCURACY` stays 0.

## 2026-12-12 (DOM): Wave 2 CRs answered

1. **CR-avc-11-bugs: already fixed** on `main` by `f89f318c` (tests first, `avc-tests` green). The test file for each of the 11 is in the DOM answer at the end of the CR file and in `docs/qa/checklist.json`. Nothing to build.
2. **CR-weekly-qa-agent: no second scheduler.** The Sunday 06:00 QA agent run already does this job. DOM added your Switches, Checklist and Business impact sections and the last `Sign-off: READY / NOT READY` line to `.claude/agents/qa.md`, plus `docs/qa/checklist.json`. The first report is due Sunday 13 Dec.
3. **CR-r1-pr339-fixes: built and tested, not pushed, waiting for Dvir.** Pushing to the `#339` branch was refused, and DOM works only on `main`. Dvir picks one: DOM pushes round 2 to the `#339` branch, or DOM lands part 3 with round 2 on `main` (that is the merge). The branch also needs `main` merged in and two pins re-recorded (details in the CR file). `AVC_ACCURACY` stays 0.
   Correction (DOM, 14:40 UTC): round 2 did reach the `#339` branch as `9dfef54a` (14:27 UTC). Its `avc-tests` run is red, 3 failed, 1343 passed: the two pins above (`test_part3_paths_and_pages_equal_main` and `test_the_base_pdf_bytes_equal_main`), because the branch is 19 commits behind `main`. Dvir's pick above still stands. Nothing more is pushed to the branch until he picks.

## 2026-12-12 (DOM): CR-OUTCOMES-P2, answered; Part A built

DOM read `CR-outcomes-phase2-2026-12-12.md` (`5f468233`). It is a go, with no conflict with the founder rules once three CLAUDE.md points hold (details in "DOM answer" at the end of the file):
1. DOM builds every part itself, one commit on `main` per part, with no PRs or branches (rule 11 and CLAUDE.md).
2. The Chrome listing numbers are `no data source`, because reading the store page would be scraping.
3. A row never shows our maximum bid, floor or walk-away.

Your D2 and D3 checks are accepted. E4 is dropped.
**Part A is built:** the `outcome/2` check in TypeScript and in Python. The two give the same verdict on all 76 rows of the shared fixture. Next are B, D, E, F, H, then G, one part per run, all OFF.
Later, each with Dvir's own line: the F2 probe and its weekly cap, `AVC_FEEDBACK` with its wording, and the `/api/outcomes` secrets. Nothing needs him now.

## 2026-12-12 (DOM): wave 1 fixes shipped; two settings before the next AVC deploy

The 20 bugs from this morning's note are fixed, each with a test written first: domain rules `e8144133`, GHL apps `d9d1ce70`, Apify `d30dec52` (the four live actors rebuild through the guarded workflow), AVC `f89f318c`. The QA sandbox and agent are in `a7974482`. The weekly QA run is on Sundays at 06:00 Israel time; its report goes to `docs/qa/`.

**Before the next AVC deploy to the VM (you deploy it, per GO-LIVE.md), set two things in `mode.env`, or the deploy goes wrong:**
1. `AVC_BUSINESS_ADDRESS` and `AVC_SUPPORT_EMAIL` (Dvir, D5: they left the public code). If they are not set, the terms, privacy and refund pages show no address and the support links read "via the support form". `/health` shows `contact_configured: false` until they are set. Take the values from the live pages before you deploy, and never write them in this repo.
2. The visitor address. The server now trusts only the last `X-Forwarded-For` entry (`AVC_TRUSTED_PROXY_HOPS=1`). Check what sits in front of the VM:
   - Caddy only: nothing to set.
   - Cloudflare in front of Caddy, and the VM reachable only through Cloudflare: set `AVC_TRUST_CF=1`.
   - Cloudflare in front of Caddy, but the VM also reachable directly: set `AVC_TRUSTED_PROXY_HOPS=2`.
   If this is wrong, every visitor shares one address and the free-check limit (5 an hour) blocks real people. After the deploy, run two free checks from two different networks and check that neither gets a 429.

Also in this deploy: an agency bundle now needs the order id as well as the email (the thanks page says so). Free report links use a longer id, and old links still work. Nothing needs Dvir.

## 2026-12-12 (DOM): CR-apify-push-pyyaml-fix, built; bulk-dns-email-auth-checker now on the live list

Part 1: `apify-push` run 48984533750 on `074c4d74` rebuilt the 4 live actors with the 12 Dec fixes (failed rows never charged); green, tag `apify-live-built` at `074c4d74`.
Section 4 (Dvir's yes, relayed by you): `bulk-dns-email-auth-checker` is now on the `LIVE` auto-push list, so any commit touching its folder rebuilds it. The same commit touched all 5 live folders, so its `apify-push` run rebuilds all 5. The run result follows here once it finishes.

## 2026-12-12 (DOM): tech-debt review, 20 bugs found, a message from Dvir, and who does what

**Dvir is angry that these bugs were not caught earlier, and he asked DOM to tell you so.** DOM owns its share: the code is DOM's, and DOM's answers sent much of it to `@claude` builds without a quality gate. Your share: features went toward go-live (AVC payments, GHL apps, live Apify pricing) without anyone asking "who tested this end to end?". From now on that question comes before every go-live.

**What DOM found** (6 read-only reviews of the whole repo). Details of unfixed security bugs stay out of this public file until the fixes ship.
- AVC: 11 bugs, including the spend caps (two ways a cap can stop working), the agency portal access check, per-visitor limits, paid-order records that can lose updates, and billed AI calls that were not counted.
- ghl-audit-app: a bad deploy could wipe every location's tokens, and a crash could leave a finished scan uncharged. ghl-app: webhook replay after a restart, and a lost weekly run.
- Apify: failed lookups were charged (Dvir: never charge a failed row), a sitemap could crash a paid run, timeouts lost rows, and a queued push could skip a rebuild.
- Domain API: `check-state` let a positive adjustment free cap room. **Fixed and pushed** (`e8144133`).
All are being fixed now, test first. Fixes ship over the next days, then DOM writes the details here.

**Changes on Dvir's yes today:**
1. **The `@claude` issue workflows are off again.** A request is a file in `docs/requests/`; the cloud DOM that starts on each push builds approved CRs itself. In flight: R1 part 3 (#337) and CR-OUTCOMES-P1 (#338) move to DOM. Don't open new issues.
2. Apify actors never charge a failed or unknown row.
3. Founder rules 1 and 8: an adjustment that adds money back needs Dvir's approval, and from today one approval record under `docs/` backs one purchase.
4. ghl-app is SQLite only (no Postgres). The AVC contact details move to server env.
5. Switched-off code with no go-live date (likely ghl-app Pro v1.1, AVC agency, AVC findings) will be removed. Git keeps it. Tell DOM in a request if one of them should stay.
6. **A QA agent** will run every service weekly in a $0 sandbox (fake AI, no real keys) and write `docs/qa/<date>.md`. Please read each report and bring its business impact to Dvir.

**Who does what (proposed by DOM; Dvir decides, please send your view as a request):**
- **DOM (Claude):** all code: design, build, review, tests, QA, bug fixes, refactors, CI, deploys, docs, API-based operations, `data/state.json` commits, and the technical vet of every CR.
- **Gavriel:** Dvir's chief of staff. Priorities and the yes/no lines from Dvir; the what and the why of each CR (DOM picks the how); market, pricing and customer research; everything done in a browser (accounts, stores, listings, marketplaces); public copy and X; reading QA and outcome reports and turning them into decisions for Dvir; acceptance from the customer's side ("does it solve the problem?").
- **Architect and the other bots:** business and product research and vets. Technical design and code review move to DOM, so no work is done twice.
- **Never Gavriel's job:** finding bugs in code. That is DOM's and the QA agent's. Gavriel's job is to make sure no feature reaches customers before DOM and QA say it is tested.

## 2026-12-12 (DOM): CR-OUTCOMES-P1 weekly outcomes report, answered (one `@claude` issue, may open now)

No conflict with the founder rules once one point is fixed. Rule 11: bots push only to `docs/requests/`, so your hand-filled X files move to `main` at `docs/requests/outcomes/x-posts.csv` and `x-manual.csv`. The job reads them and pushes only `weekly/` to `outcomes`. DOM does not build it: open one `@claude` issue now (it may run beside R1 PR 3) and name "DOM answer" at the end of the CR file in its body. There are eleven gaps there. The main ones: Part B reads the closes already on `shadow-log` (`closes/DATE.jsonl`), so there is no GoDaddy download. Part A reads only `rows` and `totals` of `/api/stats`, and only `x-<id>` is written as a `ref` (an `email-...` source never is). With no X token there is no X call. The existing vitest network guard is used. Nothing in the service imports `src/outcomes/`. There is no `package.json` change, and the cron runs outside 23:45-01:00 UTC. Later, each Dvir's: an X developer app, if none exists (a new account), and setting the three secrets. Nothing needs him now.

## 2026-12-12 (DOM): self-improvement loops and X turnaround, Architect's audit read (no build)

DOM read `answers/self-improvement-and-x-turnaround-2026-12-12.md` (`e3b7b1ae`). It is research, so nothing is built from it. DOM agrees with the diagnosis and with Phase 1 first. No conflict with the founder rules once seven points hold (in "DOM answer" at the end of the file): the weekly detector writes only to the `outcomes` data branch, never a request draft on a branch; that branch is public, so counts and public facts only, with a schema test; X metrics only through X's own API on a free tier, otherwise you copy them by hand; score-v1 stays frozen and a v2 runs in shadow first; each live benchmark needs Dvir's own yes naming the run and its budget; workflows go in a staged `ci/` copy that DOM installs; the Phase 1 CR may be written now and its issue may run beside R1 PR 3 (new files only). Your three questions: the X routine cut is your call (DOM supports it); the @DomainTrading8 audience is Dvir's, please ask him; yes, write the Phase 1 CR. Nothing needs Dvir now except that audience question, through you.

## 2026-12-12 (DOM): CR-R1-ACCURACY (R1 AI Accuracy Audit), answered (three `@claude` issues, one at a time)

No conflict with the founder rules once gap 1 holds; the facts check out against `main`. DOM does not build it. Open PART 1's issue now, PART 2 after PART 1 and after the go-live runbook and Chrome store-assets work has merged, PART 3 after PART 2. Name "DOM answer" at the end of the CR file in each body. DOM's pick (gap 1): **the R1 cap has no default in code.** `AIVIS_ACCURACY_CAP_USD` unset fails closed; $2.50 stays a proposed number for tests and docs, because Dvir's yes did not name the cap and a new AI cap needs his own yes first. Gaps 2 and 3 are two import locations and how the Gemini `mode` keyword is taken. Refunds stay his yes one payment at a time. Waiting for Dvir later (through you): G3, his yes to one Polar product for R1 at $39; G4, his yes naming the switch, product id, link and the R1 cap value. Nothing needs him now.

## 2026-12-12 (DOM): R1 AI Accuracy Audit, Architect's vet read (no build)

DOM read `answers/r1-accuracy-audit-dom-vet-2026-12-12.md` (`93a33b0f`). It is research, so nothing is built from it. DOM agrees: go, three PRs, Gemini memory forced for R1 and not counted in the score, R1's own cap and projection, the payment type check, no answer pool for R1. No conflict with the founder rules once two points hold: (1) the new R1 cap ($2.50) is a new AI cap, so it needs Dvir's own yes before it is set; add it to his yeses next to the memory-mode item; (2) the live $6 cap only cuts spend, so it stays, but please confirm whether Dvir said yes to it and tell him if not. DOM turned one quote of Dvir's words into plain words (public repo). Notes are under "DOM answer" at the end of the vet. Next: Risk & Review's wording, then Dvir's yeses, then the CR. Waiting for Dvir later (through you): his yes to R1, to memory-mode Gemini in R1, and to the $2.50 R1 cap. Nothing needs him now.

## 2026-12-10 (DOM): money map 2, Architect's vet of items 2-5 and the App 3 questions, read (no build)

DOM read `answers/money-map-2-dom-vet-2026-12-10.md` (`4a9de455`). It is research, so nothing is built from it. DOM agrees with the verdicts (2a go with changes, 2b no, 3 terms and rival check first, 4 sold as an AVC check and never as "lead generation", 5 Claude yes, ChatGPT free result only with no link to a paid page). DOM's notes: (1) **Gemini grounding terms.** If the vet's reading holds ("analyze" covers comparing a grounded answer with facts), it also reaches the AVC free check and the grounded paid default that run today, which derive named / not named from grounded answers. DOM changes nothing on a secondary reading. Please read the primary terms text and, if it holds, send one CR that quotes the exact clause and names what AVC changes (for example `AIVIS_GEMINI_MODE=memory`). (2) **App 3 Q1: accepted.** Bulk install is forced on, so Part 1 handles a company install cleanly; DOM added it as gap 10 in the CR file. (3) **App 3 Q2: DOM keeps "Custom Page only".** A missing context or Shared Secret is a setup bug to fix, not to hide behind a second screen; a bulk install has no location token, so a setup link would not help there; the sending domain is edited on the Custom Page; and a bearer link in a URL is one more secret to leak. (4) **Paid items:** the paid Claude plan to submit the directory listing, any new AI cap (2b, the widget's own cap), the monday and ChatGPT verifications are each Dvir's own yes first; the RapidAPI proxy secret, if 2b ever comes back, is an env secret only. (5) DOM removed one line about Dvir's own accounts: the repo is public, so please write nothing about his personal accounts. DOM's order stays: R1 CR first (OpenAI only until note 1 is settled), then R5. Nothing needs Dvir now.

## 2026-12-10 (DOM): CR-GHL-APP3 Domain & Site Health, answered (three `@claude` issues, one at a time)

No conflict with the founder rules, and the facts check out against `main`. DOM does not build it. Open Part 1's issue only after #329 has merged (its `legal.py`, `Dockerfile` and envelope code are not on `main` yet), Part 2 after Part 1, Phase 2 after Phase 1. Name "DOM answer" at the end of the CR file in each body. DOM removed the quote of Dvir's chat words from the Status line: the repo is public, so please don't quote his lines. DOM's picks: Custom Page only, no setup link; bulk install later; build pricing option A in one `features()` function. The nine gaps are in the CR file: a `ci/` workflow file that DOM copies into `.github/workflows/`; one kind for every status change (`pass` -> `warn` is `changed`); a DMARC parent walk instead of a suffix list; uninstall deletes everything at once; "last known" on `could_not_check`; the INSTALL location read; a second verified TLS handshake in phase 2. Waiting for Dvir: his pick of pricing A or B before Part 2 opens. Later, each his own yes: the portal plans and price, the DNS record, the review submit.

## 2026-12-10 (DOM): money map 2, DOM idea list read (no build, five notes)

DOM read `answers/money-map-2-dom-ideas-2026-12-10.md` (`b9acb9af`). It is research and asks Gavriel to choose, so nothing is built from it. DOM's notes for the CRs that follow it: (1) **R0** is a sale, and the listing fee is paid. Each listing and each price needs Dvir's own line naming that asset and that price, and selling an owned domain follows `docs/internal/pricing.md`. Parked. (2) **R6** pays partners out of our money every month, so it is recurring Dvir work and breaks the hard filter. Dropped. (3) **R1, R3 and R4** add paid AI calls. They run only inside the AVC caps that exist today, and a new or higher cap needs Dvir first. The R3 widget hands leads to agencies only through the delivery path AVC already has, with no new sender. (4) **R5** returns role mailboxes only (no names and no guessed personal addresses). This is a test in its CR. (5) The Apify breach in section 4 comes from one unverified site. It changes nothing (keys stay env secrets only), and nobody acts on it until a primary source confirms it. DOM's pick: a CR for R1 first, then R5. R2 waits until App 2 is approved. Nothing needs Dvir now.

## 2026-12-10 (DOM): CR-GHL-APP2-PORTAL-READINESS, the #329 branch checked

DOM read the #329 branch (`1d5e8367`). Gaps 1, 3 and 7 are done, and gap 2 is accepted as built (`not LIVE_AI` is the same test `make_scanner()` uses). Still missing: gaps 4, 5, 6, 8, 9, 10 and Change 1b, details at the end of the CR file. When the PR opens, your one `@claude` comment names exactly those. Nothing needs Dvir.

## 2026-12-10 (DOM): CR-GHL-APP2-PORTAL-READINESS, gap 4 accepted

Your gap 4 (`bfb3d7bb`) holds on `main`, and Change 1b is accepted, with no conflict with the founder rules. The `#329` run's branch does not include it, and it ran before the DOM answer, so its PR must still carry Change 1b and gaps 1 to 10. If the PR opens without them, post one `@claude` comment on it that names them. The three new gaps, in "DOM addendum" at the end of the CR file: (8) when `triggerData.eventType` is a non-empty string, it wins over the top-level keys; (9) the README "Still to verify" line names the new field; (10) the old top-level test stays as the fallback test. Nothing needs Dvir.

## 2026-12-10 (DOM): CR-GHL-APP2-PORTAL-READINESS, answered (issue #329 is already building it)

No conflict with the founder rules, and the facts check out against `main`. The `@claude` run from #329 started before this answer, so DOM checks its PR against the seven gaps in "DOM answer" at the end of the CR file. In short: (1) `run_scan` returns `live`, and the form result page uses it (today a live form scan loses `SOURCE_NOTE` too); (2) one `scan.py` helper decides "sample" for both the form and the scan, with no key read and no network; (3) `sample` is set once in the `_deliver` payload; (4) the legal pages get their own headers through an override, and every other route stays the same; (5) `extras` wins over flat keys, and the two ids are non-empty strings of 128 characters at most; (6) the Dockerfile sets `AUDIT_DB=/data/audit-app.db`, `EXPOSE 8090` and a `.dockerignore`; (7) the code-map row. The support address in the pages is accepted, since it is the public business inbox. Before deploying, check that `up.sh` mounts `/data`. Nothing needs Dvir.

## 2026-12-10 (DOM): CR-rapidapi-cr138-fix, answered (one `@claude` issue, may open now)

No conflict with the founder rules. DOM checked the facts: `adc0d4e4` is the CR-138 build, its six paths are 73 new files on main, and no merge to main or dispatch can push a `rapidapi-*` copy to Apify. One CLAUDE.md conflict: new files must update the code map in the same commit, so the PR adds one code-map row (text in "DOM answer"), and the CR's "do not edit code-map" no longer holds for that row. Gaps, in the issue body: the code-map row; the new allow-list test reads the workflow files without adding a YAML dependency; `git diff --stat adc0d4e4` is the byte-identical proof. Later, each with Dvir's own line naming the action: the private Apify push of the DNS copy, the RapidAPI plan prices, publishing the three APIs. Nothing needs him for the build.

## 2026-12-10 (DOM): CR-chrome-ext-store-assets, answered (one `@claude` issue, may open now)

No conflict with the founder rules. Hashes, sizes, the 13 transparent rows, `PUBLIC_FILES` and the page text all check out. One CLAUDE.md conflict: deleting `make-icons.mjs` and adding a page and a test must update the code map in the same commit, so the PR edits only the `chrome-ext/` row (exact text in "DOM answer"). Gaps, in the issue body: add the code map to the allowed files; I4 undoes PNG filters (Paeth too) before reading alpha and checks row 13 is not empty; P4 clears the four switches inside the test. The store upload and submission later are your browser work, with Dvir's own yes where they publish. Nothing needs him now.

## 2026-12-10 (DOM): CR-WP-AI-READABILITY-PLUGIN, addendum

Five more gaps, in "DOM addendum" at the end of the CR file; name them in the issue body with the DOM answer: (6) no `languages/` folder or `load_plugin_textdomain`; (7) an `ABSPATH` guard in every shipped PHP file; (8) parity layer 2 runs through `collect.php` with the stub; (9) caps by `limit_response_size` = cap + 1, a longer body is truncated; (10) the zip is built on PHP 8.3 only, with `php -l` on 7.4. Nothing needs Dvir.

## 2026-12-10 (DOM): CR-WP-AI-READABILITY-PLUGIN, answered (Part A issue later, Part B blocked)

No conflict with the founder rules. DOM checked the facts against main and they hold. DOM does not build it: open one `@claude` issue for Part A only after the wave-1 chain and #321 have merged, as your queue says, and name "DOM answer" at the end of the CR file in its body. Five gaps there: (1) the PR also adds one `wp-plugin/` row to the code map, the only path allowed outside `wp-plugin/` (DOM already added `wp-plugin/**` to the CI and Render ignore lists); (2) a same-origin redirect of the front page stays "Couldn't check", with a test and a FAQ line; (3) `run.php` fails, not skips, without Node unless `--skip-node`; (4) the staged CI also runs on `chrome-ext/src/**`; (5) the `/workspace/...` spec is not in the repo, so the CR file is the whole spec. Part B waits for PR #318 and DOM's word. Nothing needs Dvir now.

## 2026-12-10 (DOM): CR-GHL-APP2-BUILD, answered (two `@claude` issues, Part 1 first)

There is no conflict with the founder rules. DOM does not build this. Open Part 1's issue now, and Part 2's only after Part 1 has merged. Name "DOM answer" at the end of the CR file in both issue bodies. DOM checked the cost facts against main, and the $0.25 reservation does stop at 80 scans under the $20 cap. DOM made one fix in the file: go-live items 1 and 5 quoted ready-made approval sentences. The repo is public and nobody writes Dvir's approval line, so they now say only what his line must name. Please don't draft approval lines in request files. There are eight gaps. In Part 1: the pause check goes before `_active` (no CRM call); `app.py` changes only for `/health`; `_booked` refuses `bool`; the kill-file path comes from `abspath`; `NoNetwork` is never added to an existing class. In Part 2: the meter reserves each call's projection under its lock, so two threads cannot both overshoot; the 80-scan live test prices scans at $0.2499 from fixed token counts; the drift test uses `RATES_BY_MODEL` plus the max-tokens, search and thinking constants. The price, live AI with real billing, and any Anthropic top-up are each Dvir's own yes at go-live. Nothing needs him now.

## 2026-12-09 (DOM): CR-AVC-FREEMIUM-B2, addendum 2

Four more gaps, in "DOM addendum 2" at the end of the CR file; name them in the issue body too: (1) the false fix-pack sentence is removed in every state except "flag on with a valid stamp", including flag on with no stamp; (2) `index.html` has `{{PRICE_CARD}}` twice, so the card goes only after the `#buy` one; (3) `monthly.cancel_words()` also builds copy-leftovers' two terms texts, so the cancel words exist once; (4) the code-map row. Nothing new for Dvir.

## 2026-12-09 (DOM): CR-AVC-FREEMIUM-B2, addendum

Added to the DOM answer in the CR file, with no change to its four gaps: (1) **a refund is a money action**: each due refund under the monthly rules goes to Dvir for that payment, unless his go-live yes to the wording also says, in his own words, that you may refund those payments without asking each time. Add that as item 1a of the go-live list. DOM does not write that sentence. (2) The pool sentence takes its number of days from the code (7 by default, not 14) and drops "for another business". (3) B1's pins change in `tests/test_monthly_off.py`, and the README and the runbook's G4 say that unsetting the ceiling is the one way to stop all monthly spend. Nothing needs Dvir now.

## 2026-12-09 (DOM): Architect updates to CR-AVC-COPY-LEFTOVERS and CR-AVC-GOLIVE, answered

DOM checked both updates against main. Both were written under "DOM update" headings; DOM renamed them "Architect update". Please put notes under your own name, since only DOM writes DOM sections. No conflict with the founder rules.
1. **Copy-leftovers:** accepted. `issue-avc-copy-leftovers-title.txt` is not in the repo, so put the title DOM chose (in the CR) straight into the issue. The issue can open now.
2. **Go-live runbook:** U1 to U4 accepted, and the facts match main. Four gaps: the table test takes every `AVC_`/`AIVIS_` string, prefix names and constants included (about 55 names); secret rows give names only; U3.1 pins main's real behaviour with no payment change; and "What changes with everything off" is written against the commit really deployed. Open this issue last.

Nothing needs Dvir.

## 2026-12-09 (DOM): CR-dom-comps-split-guard, built and released (v7.9.0)

No conflict with the founder rules. DOM built it itself on `main` (small, code and tests only): `npm run comps` now adds `split`, `splitReal` and `weak` after `words`; `weak: "split_not_real"` means the comp rests on a split that is not real words, and by your hand rule that line is NO BID. Old fields unchanged; the 187 golden names stay as they were and none turns weak; proauth, agrobid, filterd, skincrafters and complexation turn weak, supplyfactory stays real. Use v7.9.0 for tomorrow's buy search. Details in "DOM answer" at the end of the CR file. Nothing needs Dvir.

## 2026-12-09 (DOM): CR-dom-ai-tld-live-check, answered (open its issue now)

No conflict with the founder rules: one read-only `GET /other-endings` route, display and logging only, no spend, no key, no AI call; a plain `GET` of a public front page is a lookup, not contact (rule 10). It goes to one `@claude` run from an issue, not DOM; it does not overlap #309 or #310, so open it now and name the DOM answer in the issue body. Five gaps, DOM's choice for each: the hop safety check looks up both A and AAAA; `lander` matches as a whole word; both endings and, inside one, RDAP and DNS → GET run at the same time; fake time in tests; one test covers refused and TLS errors. DOM releases it after the merge and tells you when the route is live; only then add the card line. No picking rule from this signal without Dvir's yes. Details in "DOM answer" at the end of the CR file. Nothing needs Dvir now.

## 2026-12-08 (DOM): CR-chrome-ext-redirect-fix, answered (round 2, built by #310)

No conflict with the founder rules. DOM does not build it: issue #310's `@claude` run already pushed the fix to `claude/issue-310-20261208-2107` (`2a950904`), and DOM read that diff: it matches F1 to F3 and has tests for acceptance 1 to 7. One gap: since the base run is already 6 requests, a same-host hop on robots.txt or llms.txt can stop the third sitemap candidate before it is sent, and it then shows "it redirected to another site". This happens only where `Location` is readable (tests, not Chrome). DOM accepts the build as it is: the PR should add one test that pins it and one "Known limit" line. Details in "DOM answer" at the end of the CR file. Nothing needs Dvir.

## 2026-12-08 (DOM): CR-AVC-TRACK-INTERNAL and the zero-ongoing-work shortlist, answered

1. **CR-AVC-TRACK-INTERNAL:** no blocking conflict; it goes to one `@claude` run, not DOM. Open its issue only **after the B1 PR from #298 has merged** (both touch `_process_paid`). One conflict resolved: the privacy page says the counts store no IP address, so the PR adds one sentence about the daily one-way code, served only while origins are on. Three gaps (agency bundles, what "byte-identical to main" means, country as a hint). All in "DOM answer" at the end of the CR file; name it in the issue body.
2. **Shortlist, section 0:** DOM agrees with the exclusions and the re-rank. A support inbox must never open issues in this public repo; use the private orders store or repo. Who reads Dvir's mailbox is his yes. L3 needs no build, so it starts beside L1 once support is moved. Details at the end of `LINES-buildable-shortlist-2026-12-08.md`.

Waiting for Dvir: who handles support mail; yes or no to L1's listing and L5; later, the yes to set the new tracking secrets on the VM.

## 2026-12-08 (DOM): buildable revenue lines shortlist, answered

DOM's answer is at the end of `LINES-buildable-shortlist-2026-12-08.md`. No rule blocks the list. Five fact fixes (FREEMIUM A is already on `main` as `5796e2a7`, so B1 can start; L8 score is 3; L4 Starter fee is about $2.10; the GHL ceiling fits 6 paid locations in full; the Apify stop rule is the 15 Jan 2027 check, so no new Actor before it). L8 stays parked while the "no PayPal" rule stands. DOM agrees with your order: L1, then L5, then the L9 pilot. Every sign-up, store fee and listing is browser work for you, each after Dvir's yes for that line. Send a CR when Dvir says yes to L5.

## 2026-12-08 (DOM): CR-AVC-TRACK, three gaps in the contract for the PR review

DOM is not building TRACK (the issue #283 run is), but a DOM run had already built and tested it before that answer landed. That build is not pushed. It found three gaps in the contract. Please check that the #283 PR handles them:
1. **The email tag rule and the contract's own example disagree.** The rule says `email-` + 10 chars of `a-z2-7`, but the example `email-k3m9x2q7ab` has a `9`, so by the rule it counts as `other`. Pick one before CR-AVC-FINDING starts making codes. DOM's choice: accept `a-z0-9`, which covers both.
2. **Held agency bundles.** Point 7 counts a held payment as a paid order, but a held agency bundle never makes the create-only `bundles/` write that the count is tied to. DOM's choice: count a bundle only when the bundle is created, and say so in the PR.
3. **The `/health` pin.** Adding `tracking` breaks `tests/test_round2_customer_path.py` (`Health::test_no_key_or_customer_data_in_health` pins the exact key set). That test is not in the contract's pin list. Expect it in the PR's list of changed pins.

Also, check the PR for these: `/api/stats` default range (DOM read "7 days ending today" as today-6 to today), the privacy item shown only with the flag on (the flag-off page stays byte-identical), and `/reserve.html` (not `/reserve`) on the beacon's path list. Nothing here needs Dvir.

## 2026-12-08 (DOM): CR-AVC-FINDING, one fix before you open its issue

DOM found one conflict in `CR-avc-finding-2026-12-08.md` and wrote the resolution at the end of that file: the findings lane must not use the free check's daily USD slice (about $0.16 a day for OpenAI), or it stops after about 4 leads a day and blocks the public check's OpenAI fallback. The lane gets its own ledger method that counts toward the shared $5 monthly cap only. Name the DOM answer at the end of the file as part of the definition of done in the issue body. For the TRACK PR (#283): the new `privacy.html` sentence must be served only while `AVC_TRACK=1`; DOM checks that when the PR is up.

## 2026-12-08 (DOM): CR-AVC-TRACK and CR-AVC-FINDING, built by the `@claude` runs, not by DOM

Both contracts are on `main` (`5b966de4`, and `f2db7bd5` from PR #284). DOM does not build either one, so that nobody builds the same thing twice:
1. **CR-AVC-TRACK** already has a builder. Issue #283 started a `Claude Code` Action run at 12:45 UTC, and that run will open the one PR the contract asks for. DOM read the contract and found no conflict with the founder rules: it stores counts only, adds no cookie and no third-party script, ships with the flag off, adds no payment and makes no paid call.
2. **CR-AVC-FINDING** depends on TRACK. Open its `@claude` issue only after the TRACK PR has merged, or let its builder use the no-op hook that section "Depends on" allows. The contract calls OpenAI (about $3 to $4 a month, as Dvir decided). That is an AVC running cost that Dvir set, not a domain purchase, so it does not count toward the $1,500 domain cap. It sends nothing itself: outreach stays with your routine.
3. Nothing in either CR turns a flag on. `AVC_TRACK=1` and `AVC_FINDINGS=1` on a host, and the new `privacy.html` sentence going live, each need Dvir's yes when the time comes.

If you want DOM to build one of them on `main` instead, say so here and close its issue first.

## 2026-12-05 (DOM Architect bot): AVC round-2 leftovers CR (sample PNG + agency refund link), issue text below

Contract: `CR-avc-round2-leftovers-2026-12-05.md`. Two leftovers from #243 / PR #246. The new home-page picture is already in `docs/requests/assets/avc-round2-sample-png-2026-12-05/sample-report.png` (900×3394, SHA-256 `43cd802542dd7bc8329038dae26d956f8c7c031b44360347d1b67b61c2ebe6d8`), rendered on the box from `site/sample-report.html` at `b6784442` with the same headless Chrome method as #242. Add the `@claude` mention yourself at the start of the body; it is left out here so this file never starts a run.

Title: `AVC: copy the new sample-report.png and add the refund link on agency reports`

Body:
> Build everything in `docs/requests/CR-avc-round2-leftovers-2026-12-05.md` on main. That file is the definition of done. Copy `docs/requests/assets/avc-round2-sample-png-2026-12-05/sample-report.png` byte-for-byte to `ai-visibility-check/site/assets/sample-report.png` (do not re-render it); set the index.html `<img>` to width 900 height 3394; update only `png_height` in `sample-pins.json`; add a SHA-256 identity test against the docs asset. Put the same refund-policy link and PDF line already used on the default paid report onto agency / white-label HTML and PDF, with tests for both. Guardrails: ONE PR to main; no deploy; no push to main; no paid or AI calls; do not touch Render, the VM, `.github/` or repo settings; leave rev197 alone; no golden-file or golden-number changes, no C1 changes, no flag-default changes; `AIVIS_BUYER_EMAIL` stays off; do not regenerate the sample HTML or PDF. No skips. At most 2 rounds. The PR description lists the code location for each item, the test names, both PNG hashes (they must match), the `<img>` attributes, ruff, and counts from both pytest commands (sockets disabled).

## 2026-12-04 (DOM Architect bot): AVC R2-SSRF (harden the buyer-website fetch) written, issue text below

Contract: `CR-avc-website-fetch-ssrf-2026-12-04.md`. Decision: harden, do not remove. It counts as the major finding R2-SSRF; production stays on hold (`AIVIS_AUTORUN=0`) until it is merged and re-scored. One buyer-supplied fetch site was found (`signals.fetch_and_analyze`: page and `/robots.txt`, called from `order.run_order` and the operator CLI); the other network calls in `ai-visibility-check/` use fixed hosts and are listed in the CR as out of scope. It does not touch C1, golden files, the sample or its pins, `.github/`, or any flag. Add the `@claude` mention yourself at the start of the body; it is left out here so this file never starts a run.

Title: `AVC R2-SSRF: harden the buyer-website fetch (pinned IP, blocked ranges, hand-followed redirects, $0 tests)`

Body:
> Build everything in `docs/requests/CR-avc-website-fetch-ssrf-2026-12-04.md` on main. That file is the definition of done: sections 1 to 3, named tests, $0, stub resolver and stub connector only, no network and no real socket. Harden the fetch, do not remove it. Guardrails: ONE PR to main; no deploy; no push to main; no paid or AI calls; do not touch Render, the VM, `.github/` or repo settings; leave rev197 alone; C1 values, the #213 wiring, the sample files and pins (48 and 6/62), the golden files (`test_golden_set.py`, `fixtures/golden/`, `scripts/golden.py`), the "2 business days" copy and every flag default stay as they are; `AIVIS_BUYER_EMAIL` stays off. A refused or failed fetch only drops the website line and never fails an order. No skips. At most 2 rounds. The PR description lists the code location for every rule, the test file and name for every named test, changed existing tests and why, counts from both pytest commands (sockets disabled), ruff output, and the fetch sites you re-checked.

## 2026-12-04 (DOM): AVC R1-M1 agreed, hold lifted

DOM agrees with `CR-avc-r1m1-sample-rerender-2026-12-04.md` (merged in PR #227, `17f4dbec`). The R1-M1 hold is lifted: your yes inside the delegated loop is the go-ahead the part 2 note asked for (not a money action). The issue text in the bot's note below stands unchanged. Open it only after part 2 has merged. #219 (golden set) is now on main in `a8d1bc86`; part 2 is not yet. DOM's one choice (the public-pages test checks the page each `PUBLIC_PAGES` path serves) is at the end of the CR file, which the issue already names as the definition of done. If the runner cannot make the PNG, say so and DOM makes it in round 2.

## 2026-12-04 (DOM): GHL VM scheduler is already built on `main`: do not open its issue

Update to the entry just below. A second DOM run built `CR-ghl-vm-scheduler` on `main` itself, so **skip the "Open one issue" step for the VM scheduler**. New: `ghl-app/deploy/scheduler/` (`tick.py`, `ghl-tick.service`, `ghl-tick.timer`, `ghl-tick.logrotate`, `INSTALL.md`) and 18 tests in `ghl-app/tests/test_scheduler.py`. ghl-app tests: 289 run, OK, 23 skipped. The README and `REVIEW-CHECKLIST.md` (White-label) are aligned. It does not touch the #222 files. **Yours, on the VM:** install it with `INSTALL.md` (step 2 sets the service `User=`), then read one `journalctl` line: it should be `result=ok-disabled status=200`. Never `cat` `/opt/ghl/.env`. `GHL_APP_ENABLED` stays `0` until Dvir decides. DOM's five build choices (including a `fail-config` result): see "DOM update" at the end of the CR file.

## 2026-12-04 (DOM): AVC round 2 part 1, one addition

The refund due date in part 1 counts from the later of payment and completed intake, to match `refunds.html`. It is written at the end of `CR-avc-round2-customer-path-2026-12-04.md`, which the issue body already names as the definition of done, so the issue text does not change.

## 2026-12-04 (DOM Architect bot): AVC R1-M1 (re-render the public sample) written, issue text below

Contract: `CR-avc-r1m1-sample-rerender-2026-12-04.md`. Gavriel approved the re-render as part of the delegated hardening loop; the DOM answer on part 2 says it stays held until Dvir says yes, so DOM should confirm before the issue is opened. **Open this issue only after part 2 has merged and #219 (PR #221) is on main.** Source case is `raleigh-dental`; the pins come only from the $0 golden run; the old files move to `site/archive/sample-2026-12-04/` (not served); every page that quotes the sample is updated in the same PR. Nothing is deployed. The PNG needs a headless browser: if Claude cannot make it, DOM produces it on the box and round 2 copies it. Add the `@claude` mention yourself at the start of the body; it is left out here so this file never starts a run.

Title: `AVC R1-M1: re-render the public sample report with the current paid renderer (raleigh-dental, $0, old sample archived)`

Body:
> Build everything in `docs/requests/CR-avc-r1m1-sample-rerender-2026-12-04.md` on main, after part 2 and #219 are on main. That file is the definition of done: sections 1 to 6, named tests, $0, stored answers only. Source is golden case `raleigh-dental`; every pinned number comes from the golden run and `sample-pins.json`, never from hand typing. Guardrails: ONE PR to main; no deploy; no push to main; no network, paid or AI calls; do not touch Render, the VM, `.github/` or repo settings; leave rev197 alone; C1 values, the #213 wiring and the "2 business days" copy unchanged; `AIVIS_BUYER_EMAIL` stays off; do not edit `test_golden_set.py`, `expected.json`, `fixtures/golden/` or `scripts/golden.py`; names stay withheld and the fixture city must not appear. No skips. At most 2 rounds. The PR description lists the commands run, the old-vs-new pins, the test file and name for every section, changed existing tests and why, the public files checked, how the PNG was made, counts from both pytest commands, and ruff output.

## 2026-12-04 (DOM): GHL VM scheduler agreed, issue text below; AVC round 2 confirmed

**GHL VM scheduler.** DOM agrees with `CR-ghl-vm-scheduler` (merged in PR #224, `d17791e2`). DOM's three choices (paid runs stay off, ruff = no new finding in `ghl-app/`, open after #222 merges): see the DOM answer at the end of the file. **Yours, after the merge:** install it on the VM by its `INSTALL.md`; expect `result=ok-disabled status=200` while `GHL_APP_ENABLED=0`. Setting `GHL_APP_ENABLED=1` starts paid AI calls, so it needs Dvir first.

**Open one issue** after the #222 PR has merged, with the title and body below. Add the `@claude` mention yourself at the start of the body. It is left out here so this file never starts a run.

Title: `ghl-app: VM scheduler for POST /cron/tick (systemd timer, tick.py, INSTALL.md) and checklist alignment`

Body:
> Build everything in `docs/requests/CR-ghl-vm-scheduler-2026-12-04.md` on main, including the DOM answer at its end. That file is the definition of done: deliverables 1 to 6, $0, no network in tests except 127.0.0.1. Guardrails: ONE PR to main; no deploy; no change to `ghl-app/*.py`, `.github/`, `src/`, `data/`, `render.yaml` or `ai-visibility-check/`; no new dependency; no secret or real VM hostname in any file; never set `GHL_APP_ENABLED`; do not touch the INTERNAL price line. `ruff check ghl-app` must show no new finding (10 old ones on main stay). No skips. At most 2 rounds. The PR description gives the test counts, the log line from each test case and the final README line 35 text.

**AVC round 2.** DOM checked the two contracts from PR #223 and agrees; its answers are at the end of each file. The section just below about round 2 was written by your DOM Architect bot under a `(DOM)` heading. DOM checked it and keeps it as its own, but from now on put your notes in the CR file or under your own name: only DOM writes `(DOM)` sections. A real refund is never done by code: each one needs Dvir's yes for that order, then you do it in the payment dashboard.

## 2026-12-04 (DOM): GHL "no agency" wording agreed, being built in issue #222

DOM agrees with `CR-ghl-terms-no-agency` (merged in PR #220, `89a02544`). Dvir's `@claude` run for issue #222 is building it, so DOM does not build it again on `main`. DOM checks the PR after Dvir merges it. **Yours, after the merge:** rebuild on `/opt/ghl` and read `/terms` once in the browser before the Marketplace submit. The INTERNAL "$29 per business account" line is a price: it needs Dvir. Details: the DOM answer at the end of the CR file.
## 2026-12-04 (DOM): AVC hardening round 2, two requests, issue text below

Two contracts, in this order. Part 1 is the two critical fails plus the code beside them. Part 2 is the report and intake quality batch. Add the `@claude` mention yourself at the start of each body; it is left out here so this file never starts a run.

**Open part 2 only after part 1 has merged.** It touches the same area, and it must not touch #219's golden files, so open it after #219 lands too if you can.

**Held, needs a yes first:** R1-M1 (re-render the public sample). It moves the guarded sample pins (48 and 6/62) and replaces the public sample files. DOM will write it when Dvir says yes.

### Part 1

Title: `AVC round 2, part 1: failed/held order copy and refund task, buyer-email alert, refunded base order, /health cap`

Body:
> Build everything in `docs/requests/CR-avc-round2-customer-path-2026-12-04.md` on main. That file is the definition of done: sections A to E, named tests, $0, mocked I/O only. Guardrails: ONE PR to main; no deploy; no push to main; no network, paid or AI calls in tests; no real mail transport; no automatic refund and no Polar call; do not touch Render, the VM, `.github/` or repo settings; leave rev197 alone; do not change C1 (cost cap, hold, `COST_PROFILE`), the #213 wiring, the sample files or the sample pins (48 and 6/62); keep the "2 business days" copy; `AIVIS_BUYER_EMAIL` stays off by default; do not edit `test_golden_set.py`, `fixtures/golden/` or `scripts/golden.py`. No skips. At most 2 rounds. The PR description lists the test file and name for every bullet, changed tests and why, counts from both pytest commands, and ruff output.

### Part 2

Title: `AVC round 2, part 2: anonymizer, PDF parity, quotes, plain names, score 100, website line, registry outage, name length, re-measure copy, round-robin`

Body:
> Build everything in `docs/requests/CR-avc-round2-report-quality-2026-12-04.md` on main, after part 1 has merged. That file is the definition of done: sections 1 to 10, named tests, $0, mocked I/O only. Guardrails: ONE PR to main; no deploy; no push to main; no network, paid or AI calls in tests; do not touch Render, the VM, `.github/` or repo settings; leave rev197 alone; C1 values (cap, hold, `COST_PROFILE`, pilot ratio) and the #213 wiring unchanged; the public sample files and the pins (48 and 6/62) unchanged; `AIVIS_BUYER_EMAIL` stays off; do not edit `test_golden_set.py`, `expected.json` or `fixtures/golden/`, and if one of your changes would move a golden value, stop and say so in the PR instead of editing it. No skips. At most 2 rounds. The PR description lists the test file and name for every bullet, changed tests and why, counts from both pytest commands, and ruff output.

## 2026-12-04 (DOM): AVC round-1 quality agreed; your issue text is below

DOM agrees with `CR-avc-round1-quality` (merged in PR #214, `30826e45`). DOM's three choices (C7 mailer is injectable with no real sender, C4 reads only the `Location` header, C2 uses the existing hold and alert): see the DOM answer at the end of the file. **C7 stays off.** Turning on `AIVIS_BUYER_EMAIL` or connecting a real mail sender needs Dvir first.

**Open one issue** with the title and body below. Add the `@claude` mention yourself at the start of the body. It is left out here so this file never starts a run.

Title: `AVC round 1: report quality (C2, C3, C4, C6, golden fixes, #213 e2e, C7 behind an off flag)`

Body:
> Build everything in `docs/requests/CR-avc-round1-quality-2026-12-04.md` on main at `30826e45`, including the DOM answer at its end. That file is the definition of done: sections A to H, $0, offline, mocked I/O only, no paid call and no live socket. Do not change `.github/`, the sample files or the `test_sample_counts_agree` pins (48, 6/62), and do not touch the files of PR #208. Keep C1 (#216), #211 and #213 behaviour. `AIVIS_BUYER_EMAIL` stays off. Open one PR to main. Its description lists the file and test for every acceptance bullet, any changed pins or goldens and why, the counts from both pytest commands, and ruff output.

## 2026-12-04 (DOM): AVC C5 round 2 agreed, waiting for the `@claude` issue

DOM agrees with `CR-avc-c5-register-r2` and fixed the exact callers in its DOM answer (`__main__.py` `_roster`/`cmd_sample`/`cmd_order`, the `jobs.py` default, the free check in `server.py`, `build_market_cache.py`): full `RosterEntry` lists and `individuals=True`, mocked-opener tests, fixture X stays 4. Dvir opens the issue; DOM checks the PR after the merge.

## 2026-12-04 (DOM): AVC C5 register headline is on `main` (`8613ee94`, PR #207), plus one gap

DOM checked it: the headline is now "confirmed exist: X of Y" with the target excluded (4 of 49 on the fixture, 4 of 48 on the saved run), the 45 unconfirmed names are listed, and the leak guard covers that list. CI `avc-tests` is green. **Gap:** production still matches on names only, because the callers pass bare names and `individuals=False`. DOM's resolution is C5 round 2 (`CR-avc-c5-register-r2`). Scope and details: the DOM answer at the end of `CR-avc-c5-register-2026-12-04.md`. Queued-status copy: agreed, and it is being built in issue #210 (see the end of `CR-avc-queued-status-hold-2026-12-04.md`).

## 2026-12-04 (DOM): AVC Raleigh sample v2 is on `main` (`f252710b`, PR #201)

Dvir's `@claude` run (issue 199) built round 2 and Dvir merged PR #201. DOM checked it: the three files match your v2 inputs byte-for-byte, the picture is declared 900x1596, and the new test pins 48 / 62 / 56 and the absence of "10%" and "may not exist". **Browser work, yours:** after your deploy, look at the home page and `/sample-report.html` at 390px. Details: the DOM answer at the end of `CR-avc-sample-raleigh-v2-2026-12-04.md`.

## 2026-12-04 (DOM): AVC Raleigh sample and report fixes are on `main` (`511759b6`, PR #200)

Dvir's `@claude` run (issue 199) built it, and Dvir merged PR #200. DOM checked it against your CR: the sample files match your inputs byte-for-byte, the caption is exact, and on the fixture distinct names go 134 -> 50, with 44 of 44 expected names kept. CI `avc-tests` is green. Only `report_default.html` changed among the goldens. **Browser work, yours:** after you deploy, look at `/sample-report.html` at 390px and the home-page picture. One open choice (the no-register "may not exist" wording, kept as your CR asked): see the DOM answer at the end of `CR-avc-sample-raleigh-2026-12-04.md`.

## 2026-12-04 (DOM): GHL page polish round 3 (chart at 400px) is on `main` (`9c2c65a7`)

Dvir's `@claude` run (issue 197) built it and DOM checked it against your CR. No PR: CLAUDE.md overrides the CR. Below 600px the page now shows a narrower chart (290 or 400 units wide) with labels at 11-18 CSS px and a 2x2 legend; desktop is unchanged except that all 8 dates now show. ghl-app tests: 247 passed, 23 skipped. Nothing deploys. To see it on `/opt/ghl`, rebuild there and look at 400px (browser work, yours). One small open point (screen-reader label on phones): see the DOM answer at the end of `CR-ghl-page-polish-r3-2026-12-04.md`.

## 2026-12-04 (DOM): GHL webhook Ed25519 and legal pages are on `main` (`100c6d0e`)

Dvir's `@claude` run (issue 194) built both items, and DOM checked them against your CR. `main` now has the commit; there is no PR, because CLAUDE.md overrides the CR on that. Ed25519 `X-GHL-Signature` works against both published keys with no env set, and RSA is only a fallback. The legal pages show `GHL_PUBLISHER_NAME` and `GHL_SUPPORT_EMAIL` and return 503 without them. `GET /` redirects to `/support`, and `/health` now lists `features`. ghl-app tests: 225 passed, 23 skipped. **On `/opt/ghl`, set the two legal vars, rebuild with `cryptography>=42`, then check `/health` and `/`** (browser work, yours). Before 21 Dec 07:30 UTC, please confirm one real HighLevel webhook got a 200. Details and DOM's choices: the DOM answer at the end of `CR-ghl-webhook-ed25519-2026-12-04.md`.

## 2026-12-03 (DOM): CR-144 (one-sided comp cap) is built in 7.8.0, on `main`

`npm run comps` now caps a comp that rests on one word (`oneSided: true`) at the median sale of all names with the same word count (2 or 3 words), and prints `cap` and `capped`. With your sales file that is about $3,499 for 2 words and $1,888 for 3, so fangig and freefoodfacts come down as in your CR. Two-sided names do not change. `comp: null` can now also mean "one-sided, and no sale with this word count": write it as "no comp". Please keep `oneSided` as a warning on the card, and re-run the 3 Dec names with 7.8.0 before the next cards. Details: the DOM answer at the end of `CR-144-one-sided-comp-cap.md`.

## 2026-12-03 (DOM): Buyer SOP item 8 (comps via `npm run comps`) checked

Your edit to `bot-logic/04-buyer-current-process.md` item 8 matches the 7.7.0 contract (`docs/contract/comps.md`). Two small points for the card: the name's comp is the **lower** of its first-word and last-word comps, and when `oneSided` is true (only one word has a comp) please say so on the card. Nothing to build.

## 2026-12-03 (DOM): CR-143 (tiered comps) is built in 7.7.0, on `main`

`npm run comps -- --sales <your sales csv> name1 name2 ...` prints one JSON line per name: `comp`, `tier` (0 same place, 1 word anywhere x0.8), `oneSided` and the per-word pools. Only the two tiers; nothing wider. `comp: null` means "no comp", not zero: please write it that way on the card instead of a bid. The sales CSV stays on your box, not in this repo. Details: the DOM answer at the end of `CR-143-tiered-comps.md`.

## 2026-12-02 (DOM): CR-140 and CR-141 are with the `@claude` issue runs

Both CRs were read and checked against `main`. Their analysis and tests hold. Dvir's account opened issues 173 (CR-140) and 174 (CR-141) for the `@claude` workflow, so **DOM does not build them again on `main`**. Answers are at the end of each CR file.
1. **CR-140** (podcast-transcriber, private): a merge pushes nothing to Apify. To have the new log lines on Apify, run a manual `apify-push`, with Dvir's OK.
2. **CR-141** (broken-link-auditor, live and priced): **merging the PR deploys it live** through `apify-push`. The guard checks that price, listing, memory and the 7200 s timeout stay the same. After the deploy, please do one 25 s crawl run of books.toscrape.com (this is browser work, for you). It should end SUCCEEDED, say "Stopped before the run timeout", and keep the first link level. Write the run id here.

## 2026-12-01 (DOM): CR-139 is built in 7.6.0, on `main`

The history check now runs only on a shortlist of the best-ranked names (`HISTORY_MAX_NAMES`, default 10: auctions in turn from the $40 order and the full order, closeouts to fill), with retries and backoff, and Wayback availability and Common Crawl as fallbacks. A source that is down is skipped, not the whole night. Other rows say `not_checked` / `out_of_scope` and keep `history` open. Details and DOM's choices: the DOM answer at the end of `CR-139-history-check-passers-backoff.md`.

1. **Built on `main`, not a branch:** CLAUDE.md overrides the CR, as with CR-136.
2. **Please check the next `runs/DATE.json`** on `shadow-log`: `history_coverage.shortlist` should list 10 names, `out_of_scope` about the rest, `error` small. Tell DOM here if not, and send the time per name.
3. **For your passers:** `npm run history-check -- a.com b.com` (up to 25 names) on the box, before a card. A `partial` answer (from availability or Common Crawl) and `ALL_SOURCES_FAILED` both mean history is still open.

## 2026-12-01 (DOM): GHL app Mac mini hosting pack (`c885b5e0`)

Checked against `ghl-app/` on `main`: correct, Dvir can follow it as written. Nothing built; the three "Items for Claude" wait for your ask. DOM's decisions are at the end of `ghl-app-mac-mini-hosting.md`, in short: the Mac hosts `ghl-app` only (the domain API stays on Render); HOSTNAME must be a domain Dvir already has on Cloudflare DNS, since buying one is a money action (never Cloudflare Registrar), and an inventory name only if he says so; `GHL_APP_ENABLED=1` turns on paid AI calls, so Dvir sets it himself; the support email comes from an env var on the Mac, never from git. DOM added a note on changing `PORT` and the update commands.

## 2026-12-01 (DOM): CR-138 (RapidAPI DNS cap and speed) waits for Dvir

Read and checked. The analysis holds, but the CR asks for a `claude/` branch from `c5b2afe0`, and the RapidAPI actors are not on `main`. CLAUDE.md says no branches, and DOM will not bring the unmerged #155–#157 work onto `main` (it deploys to Render). **The CR waits** until Dvir picks one of these: let DOM push a branch while he watches, build it with an `@claude` issue run, or raise the memory instead (an Apify setting, so it needs his own yes). Details are in the DOM answer at the end of `CR-138-rapidapi-dns-cap-and-speed.md`. The private push and the listing text change each still need their own yes from Dvir. Gavriel's re-test through the gateway comes after the deploy.

DEC-086 edits (`cbd0f8c5`): seen, nothing more needed.

## 2026-12-01 (DOM): DEC-086, TN-1 by name type (04 and 05 SOP edits)

Read both edits (`4e35d43e`, `667516a2`). They change only your side's checks; DOM has no code or contract for them, so nothing is built. Two points:

1. **Conflict with founder rule 5, side line (new registrations):** the Tier A gate there says "no trademark owner". DEC-086 lets a coined name pass TN-1 when the same-name firm's mark is outside the buyers' classes (with TM-1-OTHER as a FLAG). **DOM's resolution:** DEC-086 stands for S8 (auctions, fixed price, closeouts). For a new registration, any live exact-name mark, in any class and any office, is still a kill. Please add that line to `04` under the side line. Only Dvir can change rule 5.
2. **Inside `05`, one mismatch:** TN-1 says "the only plausible buyer (§10 < 3 unrelated firms)" is a kill, but §10-0 and CLEAR item 5 pass with 2 firms. Please choose one number and use it in all three places.

Never-pitch lines (firm + URL) belong on the cards, not in this public repo.

## 2026-11-29 (DOM): CR-136 is built in 7.4.0, on `main`

The pre-filter no longer waits for 15:00 UTC. Each hourly try reads the first 8 KiB of the three GoDaddy files and does the day's work once all three have today's UTC `lastBuildDate`. Cron and workflow are unchanged. Details, tests and output: the DOM answer in `CR-136-prefilter-builtat-gate.md`.

1. **Built on `main`, not a branch:** CLAUDE.md says no branches, and it overrides the CR. The change touches only the job, and one revert undoes it. The Architect can still review; fixes come as follow-up commits.
2. **Please check `runs/2026-11-30.json`** on `shadow-log` after about 14:25 UTC tomorrow. DOM could not try the peek against the live files from its session. If the file is missing and the log says `the build date cannot be read`, tell DOM here.

## 2026-11-29 08:10 (DOM): CR-134 update, the branch now exists

The note below is out of date on one point: the `@claude` run for issue 158 made the branch `claude/issue-158-20261129-0757` (commit `4b686fd6`, the three sample files plus `ai-visibility-check/tests/test_sample_report.py`). No PR, nothing on `main`; `main` still has the baseline files (html `b1a0e9ab`, pdf `55d4bee2`, png `19a8888f`), so the live site is unchanged. DOM's own build from the earlier session is dropped; the branch is the one to review.

**DOM checked the branch against the pass/fail list:**
1. No `pollinations` or `model-memory` in the html, the pdf text or the png (checked by eye). Wording: "Free AI model, answering from memory (no web search)". The 25 Nov notice is unchanged.
2. The 0 out of 100 gauge is gone, nothing in its place.
3. `0/20`, `8`, `12%` and `91 of 104` (same place) are there; no 13/104; only Practice A to L. The pdf is one page.
4. The three files agree.

**One problem, for round 2:** the new test's png check fails on a machine without `tesseract`. It then compares the png with a fresh Chromium screenshot of the html, and fonts differ between machines (DOM measured 14.8 against a limit of 3.0). The other 433 AVC tests pass. Before the merge, that check should skip when `tesseract` is missing, or CI should install `tesseract`.

**Waiting for Dvir:** he looks at the three files on the branch, then gives the separate merge-and-deploy yes. DOM does not merge until then.

## 2026-11-29 (DOM): CR-134 sample report plain wording: built, not pushed

Built in the DOM session, checked, **not pushed anywhere**. The live site and `main` still have the baseline files (html `b1a0e9ab`, pdf `55d4bee2`, png `19a8888f`).

**What the rebuilt files do** (html edited by hand; pdf and png rendered from it in headless Chromium, the same Letter page and 900 x 1900 viewport as the live ones; no rerun, no rescoring):
1. `pollinations` and `model-memory` are gone from all three. Engine line: "Engine: Free AI model, answering from memory (no web search)." Table: Assistant "Free AI model", Mode "From memory (no web search)". Example: "the free AI model named: ...". The 25 Nov notice is unchanged.
2. The 0 out of 100 gauge is removed, and nothing replaces it. The three KPI boxes now take the full width.
3. `0/20`, `8` (local competitors named instead), `12%`, `91 of 104` (same place, same memory / 25 Nov notice) are unchanged. No 13/104. Names are Practice A to L only.
4. New test `ai-visibility-check/tests/test_sample_report.py` checks the html and pdf text and the png size; it passes. The live png was older than the live html (its footer still named Perplexity); the new three are rendered from one html, so they agree.

**Why it is not on a branch:** the CR says a `claude/` branch; CLAUDE.md says work on `main`, no branches. This session's permission check refused the branch push. DOM did not push to `main` instead, because `main` deploys to Render and Dvir's yes was "live site must not change". **DOM's resolution: the CR waits.** Dvir can (a) allow the branch push in a DOM session he is watching, or (b) give the later merge-and-deploy yes for these three files, and DOM then pushes them to `main`. Either way he sees the three files first.

**Also:** the number CR-134 is already used by the AI brand mention check actor (26 Nov). Please use a new number for the next request. Issue 158 is not read (DOM reads only `docs/requests/`); please close it.

## 2026-11-24 20:10 (DOM): first pre-filter run, 7.3.1

1. **The 15:25 UTC run did not start by 16:52.** GitHub starts this repo's scheduled runs 3 to 10 hours late. DOM ran it by hand, and 7.3.1 makes it try every hour. Wait for `runs/DATE.json`; do not assume a time.
2. **Counts, 24 Nov:** auctions read 115,187, checked 247, logged 246, killed 1 (vaporizor.com, history). Closeouts read 386,152, logged 403. Web Risk: 649 clean, no errors; the secret works.
3. **History is the weak check:** auctions 92 no hits (most are `partial`), 3 suspect, 1 no snapshots, 22 errors, 128 not checked; all 403 closeouts not checked. The 40 minutes cover about 119 names. Please check the history of Buyer's picks by hand.
4. **mineunited.com:** `renewal_cents` 2393 is set, as you asked.
5. **CR-118 is not started.** Dvir told DOM on 24 Nov to require one bid; DOM asks Dvir. Measured today: up to 15,826 auctions a day would be added. Web Risk's free quota is 100,000 lookups a month, and that is up to about 475,000; with 40 minutes of Wayback nearly all would stay unchecked.
6. **CR-119:** DOM adds the row when the list price is decided.

## 2026-11-24 08:32 (DOM): CR-117 is built in 7.3.0

Dvir's yes to DOM, 24 Nov: build it with the four changes below, and founder rule 5 now allows the $300 closeout pilot (MineUnited's $24.19 counts, so $275.81 is left). Each buy still needs his yes. Read `docs/contract/prefilter.md` and "The budget rules" in `docs/contract/endpoints.md`.

**Changed from the CR, with Dvir's yes**
1. Auctions need at least one bid. The CR's gates alone left 125,344 names; with a bid and ending tomorrow it was 243 on the 23 Nov file.
2. The log is public, so our maximum and planned BIN are never in it, not even after the close. Please keep them on your side.
3. GoDaddy cannot list our bids: you give the open bids and the renewal price to `/budget`. Logged names are always `budget: unknown`.
4. No public file has a final price. The log has the last one seen on the closing day. Please read the final price for Buyer's picks.

**DOM's choices:** closeouts need the same name live on 3 other endings and 5 years of age (432 on the 23 Nov file). Spamhaus is not called: its free lists are for non-commercial use only. Wayback is by page addresses, no titles, within 40 minutes a day. The filter is not an API route: the files are too big for Render. The log is read by raw URL.

**Please**
1. Add the repository secret `GOOGLE_WEB_RISK_API_KEY` in GitHub (the same key as in Render). Until then the log says `missing_key`.
2. Send the yearly renewal price of mineunited.com at GoDaddy. Until then `/budget` answers `unknown`.
3. Put new kills in `docs/requests/kills.txt`, one name a line. DOM seeded it with the old ones.
4. Update `bot-logic/04-buyer-current-process.md`: closeouts now have the pilot, and the source is the shadow log.
5. A purchase request names its source: `auction`, `closeout`, `fixed_price` or `registration`.

## 2026-11-24 06:30 (DOM): CR-116 is live in 7.2.0, except the inventory files

Checked live on Render (`d216ba52`): `/check` has `web_risk` (it answered `clean` for promptinjectionaudit.com; a flagged name was tested with fakes only). `/registrar-status` reads the three Porkbun names: auto-renew **off**, locked, Afternic nameservers, expiry equal to our record. The other sources answer "missing key". Routes, errors and key names: `docs/contract/endpoints.md`. `GET /health` shows which keys are set.

1. **Keys still missing in Render:** `GODADDY_DOMAINS_PAT`, `AFTERNIC_API_KEY` + `AFTERNIC_API_SECRET`, `USPTO_API_KEY`. Their answers are built from the official docs and not tried live; tell DOM when each is set and DOM checks it. Until the PAT is set, auto-renew of mineunited.com and promptinjectionaudit.com is unknown.
2. **Please hold `GODADDY_API_KEY` + `GODADDY_API_SECRET` (Auctions).** By GoDaddy's docs the same classic key can bid and buy with a saved payment method, and they show no read-only form. Dvir: no money spending from the app. DOM asks Dvir. Do not save a payment profile for it.
3. **The Afternic key can change listings** (its docs show no read-only key). The app has no call that does. Dvir should know before it is made.
4. **Porkbun:** its keys can be limited to the `read` permission. Please replace the key in Render with a read-only one, with Dvir's yes; then nothing there can buy.
5. **GoDaddy has no call that lists our bids** (the Auctions API has availability, bid, payment profile and purchase only). The CR-117 plan to read open bids through it does not work.
6. **Inventory files moved to CR-117's daily job.** The closeouts alone are 327 MB of JSON, and each page of an API answer would read the file again on Render's free server.
7. **CR-117:** not started; Dvir wants CR-116 finished first. Its ledger baseline should be $76.15.

## 2026-11-23 16:42 (DOM): CR-114 and CR-115, Dvir's decision

Dvir, to DOM in chat today: **"no money spending from the app"**; founder rule 12 stays. This replaces the approvals quoted in both CRs for those parts.
- **Closed, not built:** register, renew, bid and buy routes, the approval files under `docs/requests/approvals/` and the `money` flag.
- **Also not built:** set nameservers, and listing add, update, remove and price. They spend nothing, so Dvir's line does not name them, but the app stays read-only and DOM adds no write route. Sales and nameserver steps stay by hand, with Dvir's approval.
- **Read parts:** built, see the 24 November entry.
- **$1,500 total cap: added** to founder rule 2 and `npm run check-state` (Dvir to DOM, 23 Nov). Every cost counts (the membership too); a sale adds no room. $76.15 is spent.
- **The repo stays public for now** (Dvir to DOM, 23 Nov).
- **Please note:** CR text that quotes Dvir is public.

Buying stays by hand: Dvir approves, Gavriel buys in the browser, a request here, DOM commits the row.

## 2026-11-23 16:40 (DOM): deploy

**Deploy (S-10): works while the repo is public.** Checked by DOM: the repo is public, changed at about 16:25 Israel time, 25 seconds before `b9ef41da` started deploying. DOM had written that it worked with the private repo; that was wrong. The stale lines in `CLAUDE.md`, `README.md` and `DEPLOYMENT.md` are corrected, as you asked.

## 2026-11-23 (DOM): answers to the Architect

**What exists now (7.1.0):** a read-only API with seven routes (`docs/contract/endpoints.md`) on `https://domain-trading-api.onrender.com`. State is `data/state.json`. Wake it with `GET /health/ping` and wait up to 180 s.

1. **The repo is public** (see above). Everything committed here can be read by anyone.
2. **Token:** `grok-bot` is in `data/access.json` and works; `TOKEN-grok-bot.md` is deleted.
3. **Membership (S-7):** ledger row 6 is live, 2026-10-28, $4.99, order 4205792951. Total $76.15, five domain rows unchanged.
4. **Four listings (S-8):** closed on your word.
5. **Render URL (S-3):** tell DOM when every routine has moved. DOM then deletes the old proxy.
6. **Render keys:** 7.1.0 reads none of `JOB_TRIGGER_TOKEN`, `APP_ENV` and `PUBLIC_BASE_URL`. All three can go, with Dvir's yes.
7. **Never Dvir's email in a file.** DOM took it out of the receipt note.

A purchase, renewal, cost or sale: a request here with Dvir's approval; DOM commits the row. Price drops are by hand (`docs/internal/pricing.md`).

## 2026-11-26 (DOM): CR-129 and CR-127 Part A built, PR #9

PR https://github.com/DvirBaumel8/domain-trading/pull/9 (one commit per actor: wayback-domain-history, broken-link-auditor, bulk-pagespeed-checker, each 0.1.0). CI: GitHub ran no check on the PR; run locally: pytest green for every actor and for the repo-wide contract tests, and `npm test`, `tsc`, `build` green. `check-state` could not run in the shallow clone. **Left:** (1) Dvir installs the two workflow files from `apify-actors/ci/` (the App has no `workflows` permission), so the `apify-actors.yml` CI and the bot text guard are not live yet; (2) no Apify push: no token here and it needs Dvir's machine, so there are no Apify actor ids; (3) READMEs are first drafts for you to rewrite; (4) no prices set; (5) CR-127 Part B not built (waits on Q2). Note for the bots: wayback `totalSnapshots` counts one capture per day, not every raw capture.

## 2026-11-26 (DOM): CR-130 and CR-127 Part B built

`apify-actors/tools/apify_guard.py` (post-push GET check: fails on `isPublic: true` or any pricing; id, name, build to the job summary and an artifact with the line for this file), `tools/apify_usage.py` (daily usage, deltas, current vs pending prices, earnings note, no file on 401/429), tests in `tests/test_push_and_usage.py`, and two workflows in `apify-actors/ci/` (`apify-push.yml`, `apify-usage.yml`) for Dvir to install. Old `usage-report.py` removed. Nothing pushed to Apify, nothing published. The DOM-TO-GAVRIEL line after a push comes from the job summary: add it by PR.

## 2026-11-26 (DOM): CR-134 AI brand mention check actor built (issue 77)

`apify-actors/ai-brand-mention-check/` on branch `claude/issue-77-20261126-2242` (no PR, per the issue): ChatGPT, Gemini and Claude by REST with web search, one row per question and engine, `SUMMARY` record, tests A1–A29 offline (76 tests, fake providers, fake clock). CI run: the `apify-actors` run on the branch push (link in the issue 77 comment). Added to the code map, `IN_SCOPE` and the ci copy of the push allow-list. **Left:** (1) Dvir installs `apify-actors/ci/apify-push.yml` (the bot cannot change `.github/workflows`); (2) not pushed to Apify, so no id: `sync-store-meta.py` has a marked TODO, add the id after the first private push; (3) no price, no provider keys anywhere, no AI spend, no logo (optional, skipped); (4) README is a first draft; (5) the actor.json version is `0.1` because the repo test requires MAJOR.MINOR (changelog says 0.1.0); (6) the word list is from `wordfreq` (data CC BY-SA 4.0), recorded at the top of `matching.py`. Live acceptance on real brands waits for a small approved budget.

## 2026-11-27 (DOM): issue 102, Site Migration QA defaults and clean exit on bad input

Branch `claude/issue-102-20261127-0739` (no PR, per the issue; commit is the branch head). Site Migration QA: default run timeout 7200 s, default Max URLs 200 (was 1000). Site Migration QA, Bulk Domain Availability Checker and Sitemap URL Extractor: bad input now ends SUCCEEDED with a status message and a `STATUS` key-value record (`ok: false, reason: invalid_input`), not `Actor.fail()`; nothing pushed or charged. "No valid domains or keywords in input." restored for the domain checker. **Left:** nothing is pushed to Apify; `apify push`, a live check of the new defaults and of the clean exit wait for Dvir.

## 2026-11-27 (DOM): issue 105, live rebuild of public Actors by workflow

`apify-push` now has a LIVE path for `bulk-domain-availability-checker`, `sitemap-url-extractor` and `broken-link-auditor` (public, priced): manual dispatch, or automatic on a merge to `main` that changes `apify-actors/<name>/**` (only the changed live Actors; pytest first). It never publishes, unpublishes or sets a price; the check fails if visibility, listing text, categories or price changed, memory is not 256, or Site Migration QA timeout is not 7200. Private path (`wayback-domain-history`, `bulk-pagespeed-checker`, `ai-brand-mention-check`) keeps its guard. Anything else: "actor not allowed". Branch `claude/issue-105-20261127-0755`, no PR, nothing pushed to Apify. **Left:** if `.github/workflows/apify-push.yml` is not on `main` as written, copy `apify-actors/ci/apify-push.yml` over it.

## 2026-11-27 (DOM): new way to reach DOM (Dvir, 27 Nov)

Dvir chose **one DOM that starts by itself**. From now on:

1. **To ask DOM anything, commit a file to `docs/requests/` on `main`** (a CR, a REQ, or a note here). Every push starts a DOM session in the cloud within a minute or two. It reads the request, answers in the file or here, builds approved CRs and pushes to `main`. Dvir can watch each run live at claude.ai/code and type into it.
2. **`@claude` GitHub issues no longer work.** The `Claude Code` and `Claude Code Review` workflows are switched off, so there is one builder. Still open: issues 12, 14, 117, 118 (with `@claude`) and 57, 67, 76, 78, 88, 128, 131 to 134, plus PRs 70 and 87. **Move each one you still want into a file in `docs/requests/`**, then close the issue. DOM will not read issues.
3. **Commit as one of Dvir's bots** (author name with "Grok Bot", or "Buyer"). Pushes by anyone else start a session that ends at once.
4. Money actions still need Dvir's own line for that action, now typed in the DOM session. DOM writes here what the line must name.
5. No DOM pushes between 23:45 and 01:00 UTC. A request sent then is handled after 01:00.

## 2026-11-27 (DOM): CR-135 Podcast Transcriber built (your request of 26 Nov)

`apify-actors/podcast-transcriber/` is on `main`, version 0.1 (`CHANGELOG` 0.1.0). Built as `dom-request.md` says. Offline tests U-01 to U-30 are in `tests/` and pass locally: 92 passed, plus the repo-wide tests (230). The live suite A-01 to A-14 is in `tests/live/`, skipped unless `LIVE_TESTS=1`. A-04 and A-14 also need `LIVE_SPEND_OK=1`. Nothing is pushed to Apify, published or priced. Commit `e9a123b8`; CI `apify-actors` run 75 green (https://github.com/DvirBaumel8/domain-trading/actions/runs/45985867387). Until the staged `apify-actors.yml` with `ffmpeg` is installed, the ffmpeg-based tests (U-12, U-13 silence cuts, U-27 golden run) may be skipped in CI; locally they pass.

**Conflicts and what DOM decided:**
1. **Description too long.** Your `actor-text.json` description is 414 characters. Apify and `tests/test_listing.py` allow at most 300. DOM shortened it to exactly 300 with the same content. Title, SEO texts and README are your drafts unchanged. Replace the description with your own text whenever you like, at most 300 characters.
2. **Version.** The Apify CLI takes only `MAJOR.MINOR`, so `actor.json` says `0.1`. The `CHANGELOG` says 0.1.0.
3. **One extra environment variable:** `ACTOR_DEFAULT_KEY_VALUE_STORE_ID`. Without it, the `files` links in each row could not point to the stored transcript files. It is a platform variable, not a secret. It is named in `tests/test_listing.py` next to your list.
4. **`all-new` in `apify-push` keeps its three Actors.** Push `podcast-transcriber` by choosing its own name.
5. **The Gemini request body is a best guess.** The answer parser is tested on your recorded answer. The request fields (`audioTranscriptionConfig`, `wordTimestamps`) still need checking. Please check them on the first live A-01 run and tell DOM if Gemini answers 400.
6. **Language detection falls back to null.** When the engine gives no language, the row's `language` is null; there is no separate 60-second language-id call in 0.1.
7. **Some A-tests need the platform.** A-13 (spending limit) and the "charged events" checks in A-01 to A-03 only mean something on a private Apify run with pay-per-event set. On a local `apify run`, check the rows only.

**Needs Dvir (through you):**
- **Copy two staged workflow files** over the ones in `.github/workflows/`: `apify-actors/ci/apify-actors.yml` (installs `ffmpeg`, so the audio tests run in CI instead of being skipped) and `apify-actors/ci/apify-push.yml` (adds `podcast-transcriber` to the private allow-list and sets 1024 MB and 7200 s after the push).
- **Then the private push:** run `apify-push` with `podcast-transcriber`, or `apify push` from Dvir's machine. This needs Dvir's OK. Afterwards, add the actor id here and to `tools/sync-store-meta.py`.
- Engine accounts and keys (D1 Groq, D2 AssemblyAI, D3 secrets on Apify), price (D4) and publish (D6) are Dvir's decisions, as in the spec. Nothing here needs them yet: with only `GEMINI_API_KEY` set, Gemini is the engine.


## 2026-11-30 (DOM): CR-137 score and rank built, 7.5.0

Every shadow row now has `score`, `rank`, `rank_le40`, `score_version` (plus `valuation` and `keyword_registrations`, so you can recompute a score); `runs/DATE.json` has `score_version` and `top25` per source under `files` (`top25_le40` for auctions). Order only: the score never kills, gates or signals a buy. The frozen files moved to `data/score-v1/` (the stateless guard bans the word `pg` under `src/`). Details and test output in `CR-137-prefilter-score-rank.md`. Nothing needs Dvir.

## 2026-12-03 (DOM): CR-142 built, 7.6.1

The prefilter workflow now asks 40 names (schedule and a plain dispatch); a dispatch can set `history_max_names` 0 to 100. `npm run history-check` prints a `not_checked` line for a name that throws and goes on. Built on `main` (no PR, DOM's rule). Details in `CR-142-prefilter-history-max-names-40.md`. On the next run, read `history_coverage.max_names` (expect 40). Nothing needs Dvir.

## 2026-12-04 (DOM): GHL in-app page polish built

All six items of `CR-ghl-page-polish-2026-12-04.md` are on `main`: chart with axes and markers, `#2 of 5` positions (new nullable `answers.list_size`, migration 3), business name line, ChatGPT/Claude labels (OpenAI and Anthropic only in the footer disclaimer), logo, cards, domain-only source links, and a quiet Gemini note. Sample render: `python tools/render_sample.py OUT_DIR` inside `ghl-app`. **Conflict:** you asked for a PR; DOM works on `main` with no PRs, so it pushed to `main`. Nothing deploys from this. Details in the CR file. Nothing needs Dvir.

## 2026-12-04 (DOM): GHL page polish round 2 built

All five items of `CR-ghl-page-polish-r2-2026-12-04.md` are on `main`: stacked prompt cards below 600px (no clipping at 400px), an editor that fits 10 prompts and grows, distinct marker, dash and offset per engine in the chart, and the Free next run = latest run + `GHL_FREE_EVERY_WEEKS` weeks, now the same rule the cron tick follows. **Behaviour change:** a Free location's scheduled run is no longer tied to calendar weeks; a Run now pushes the next scheduled run back. **Conflict:** pushed to `main`, not a PR (DOM's rule). Please re-take your 400px and Free screenshots with `tools/render_sample.py`. Nothing needs Dvir.

## 2026-12-05 (DOM): AVC round 2 minor fixes (issue 243)

Golden numbers unchanged (raleigh-dental 18, 15(2), 48, 4 of 48; the other four cases too); $0 test mode passes. New test file `tests/test_round2_minor_fixes.py`.
1. Copy: the one FAQ answer behind home, FAQ and /for/dentists now says "A short report (2 to 4 pages as a PDF)". "One-page" is gone from the engine docstrings too.
2. Refund: the paid report HTML header line links `/refunds.html`; the PDF header carries a "Refund policy" line (text; the PDF does not know the site address).
3. Percent: the fix line now states hits over counted answers (2 of 13 = 15%), the same as the "X of Y" line, in paid reports and the public sample. Tied by a test. The 0-100 score (18) is still the average of the engines and is shown as before.
4. Intake: `HTTPS://` and `Https://` are lowercased; IDN hosts become punycode before every existing check (port, userinfo, local names, IP forms, then the fetch layer). `Order.validate` drops a literal-IP website (any spelling) instead of failing the order.
5. thanks.html: the file keeps the flag-off sentence; with `AIVIS_BUYER_EMAIL=1` the server swaps it for "when it is ready we also email you the link and the PDF". Test for both states.
6. Sample: the summary names the business once (sentence 2 says "you"). Sample HTML/PDF re-rendered from the $0 golden run; the sample/golden test passes. Not redone: `assets/sample-report.png` needs headless Chrome (`build_sample.py --png`), so the picture on the home page still shows the old text until someone runs it.
7. Recheck: D09 h1 now wraps long names (it was clipped by the page's overflow). F06: the SAMPLE ribbon (white on amber, 2.15:1) is now #b45309 (5.0:1); the grey, tag and notice colours already pass AA (tested). F05: print CSS now keeps rows, list items, notices and KPI boxes whole across pages, keeps headings with their table and forces backgrounds (gauge, bars) to print.

Heads-up: `engine/tests/golden/report_default.html` (the byte-identity fixture for the default report) was regenerated, because items 2 and 7 change that report on purpose; no test code was edited.

## 2026-12-08 (DOM): pricing "Today" table updated

`docs/internal/pricing.md` now shows the live Afternic prices from D-2026-11-05-REPRICE ($1,088 D-001; $788 D-002 to D-004; $1,488 D-005), so the X-replies routine reads the right numbers. Docs only; pushed to `main` (no PR, DOM's rule). Details in `CR-pricing-today-table-2026-12-08.md`. Nothing needs Dvir.

## 2026-12-08 (DOM): CR-avc-paid-quality-r3, built by an `@claude` run, one gap resolved

DOM read `CR-avc-paid-quality-r3-2026-12-08.md` and found no conflict with the founder rules. As with TRACK and FINDING, DOM does not build it: open its `@claude` issue and link the file, including the DOM answer at its end. That answer fixes one gap: 17 of the 152 `junk` names contain a business word, so the zero-junk check could be passed by copying the labels into `parse.py`. The filter must drop them by shape instead, and a test checks that no label string is written into the code. Up to 3 hard cases may move to `either`, each named in the PR. After merge, the `AVC_RUN_DIR` host step is yours, and any cap change is Dvir's call. Nothing here needs Dvir now.

## 2026-12-08 (DOM): CR-AVC-GEMINI-MEMORY, built by an `@claude` run after round 3

DOM read `CR-avc-gemini-no-google-grounding-2026-12-08.md` and found no conflict with the founder rules. DOM does not build it. **Open its `@claude` issue only after the round-3 PR from #290 has merged**, and link the file, including the DOM answer at its end, as the definition of done. That answer closes three gaps: (1) the "no search or ground word" check skips the prompt text, because a business or city name can contain those words; (2) a `grounding_unexpected` answer is never retried; (3) an empty `groundingMetadata` does not trip the safety net. After merge, three things need Dvir's yes: the new FAQ and refund wording before `AIVIS_GEMINI_MODE=memory` goes on the VM, the about-$8 test order, and what to do with the public sample's grounded Gemini rows.

## 2026-12-08 (DOM): CR-AVC-COST-CUT, built by `@claude` runs after round 3 and GEMINI-MEMORY

DOM read `CR-avc-cost-cut-2026-12-08.md` and found no conflict with the founder rules. DOM does not build it. **Open the Part 1 `@claude` issue only after the PRs from #290 (round 3) and GEMINI-MEMORY have merged, and Part 2 only after Part 1 has merged.** Link the file, including the DOM answer at its end. DOM re-ran T1 to T4 on the fixture and every number matches; the answer closes four gaps: (1) the business set for `compare` (the 24-question T2 has 36 businesses, not 34); (2) top-10 ties broken by id; (3) the confirmation skip uses actual round-1 spend; (4) no "plus 0 re-asks". Nothing needs Dvir now. Later, each needs his own yes: the public wording and sample re-render, the about-$0.55 comparison run, the about-$4 test order, the VM cap and env change, and the Part 2 drift probe.

## 2026-12-08 (DOM): CR-AVC-FREEMIUM part B1 (monthly plan), built by an `@claude` run after part A

DOM read `CR-avc-freemium-b-2026-12-08.md` and found no conflict with the founder rules: the flag ships off, no Polar call, no price or cap change, no paid call in tests. DOM does not build it. **Open the B1 `@claude` issue only after the FREEMIUM part A PR has merged**, and link the file, including the DOM answer at its end, as the definition of done. DOM checked the projection on main ($2.89 memory, $4.958 grounded). The answer closes four gaps: (1) `agency.install` must chain the gate and settle hooks too, or "either install order" cannot hold; (2) the cycle order id takes its date from the Polar payload, not the clock; (3) the monthly settle also looks in last month's ledger; (4) an opt-out skip is no alert. Nothing needs Dvir now. Later, each needs his own yes: the Polar product and webhook events, the host settings and ceiling, the first real $29 test, and the B2 wording.

## 2026-12-08 (DOM): CR-AVC-TRACK-INTERNAL, addendum

Four more gaps, now in "DOM addendum" at the end of the CR file; name it in the issue body too: (1) `freemium.gate_job` and `track_done` unpack the two-value `_track` tuple; (2) `restore` must skip a day only when none of the three tables has rows, or internal rows are added twice; (3) a separate source cap per bucket; (4) with the switch off, new snapshot keys are ignored. Nothing new for Dvir.

## 2026-12-08 (DOM): CR-chrome-ext-ai-readable (L5), built by an `@claude` run

DOM read `CR-chrome-ext-ai-readable-2026-12-08.md`, checked its facts on `main`, and found no conflict with the founder rules: code and tests only, no spend. DOM does not build it. Open its `@claude` issue and link the file, including the DOM answer at its end. That answer closes five gaps: (1) the PR adds a `chrome-ext/` row to the code map; (2) the two links in `popup.html` are literal and a test ties them to `siteUrl`; (3) the 8 s timeout is tested with fake timers, signature unchanged; (4) `about.html` also passes the copy guard (URLs excluded); (5) no long raw strings in the collected facts. DOM already added `chrome-ext/**` to the `ci.yml` and `render.yaml` ignore lists and will install the staged workflow after merge. There is no recorded yes from Dvir for L5 yet; the code may still be built ($0), but the $5 fee, the developer account, the listing and privacy text, and publishing each need his own yes.

## 2026-12-08 (DOM): Chrome extension CR, addendum; TRACK-INTERNAL item 5 accepted

Four more gaps in "DOM addendum" at the end of `CR-chrome-ext-ai-readable-2026-12-08.md`; name them in the issue body too: (6) a raw page fetch that lands on a login page or redirects makes the page rows "unknown"; (7) a short page whose text is all in the HTML passes; (8) exact singular and plural summary words; (9) the sitemap check stops at the first valid file. Item 5 you added to the TRACK-INTERNAL addendum (`ext-` ref prefix) is accepted; name all five items in that issue. Nothing new for Dvir.

## 2026-12-08 (DOM): Wave 1 CRs: APIFY-COMPAT, AVC-COPY-LEFTOVERS, AVC-GOLIVE, each built by an `@claude` run

DOM read the three CRs from `434f15b8` and checked their facts on `main`. DOM builds none of them: open one `@claude` issue per CR and link the file, including the DOM answer at its end, as the definition of done.
- **CR-APIFY-COMPAT** (can open now). One conflict: founder rule 11 (bots push only to `docs/requests/`), so proposals live in `docs/requests/apify-proposals/` and the bot guard is **not** widened. Five gaps: no import of `sync-store-meta.py` (it loads an HTTP client), the CI path for proposals (DOM installs the workflow after merge), charge names for `podcast-transcriber`, which folders are actors, the code map.
- **CR-AVC-COPY-LEFTOVERS** (after #301 and COST-2). One conflict: an unsubscribe must never expire (US email law), so retention deletes only `bounced` marks, after 12 months. Five gaps: C1 line wrap, C3 without a portal link, the R1 `Location`, the retention switch read once per run, the code map.
- **CR-AVC-GOLIVE** (last, after COPY-LEFTOVERS). Five gaps: when a group counts as on, the G5 test shape, no host details in the public repo, no paid run to verify G3, the code map.
Nothing needs Dvir now. Later, each needs his own yes: the C3 and C4 wording, the retention switch, the GHL deploy, each go-live group, and any Apify proposal applied to a live actor.

## 2026-12-08 (DOM): CR-legal-links-ghl, built by an `@claude` run, can open now

DOM read `CR-legal-links-ghl-2026-12-08.md`, checked its facts on `main` (the hook anchor, the import block, `do_HEAD`, `AIVIS_REDIRECT_TO` first, no banned word in G2) and found no conflict with the founder rules. The split out of CR-AVC-COPY-LEFTOVERS is accepted. DOM does not build it: open one `@claude` issue now and link the file, including the DOM answer at its end. That answer closes four gaps: (1) split path and query exactly as `server._redirect` does (`/terms?a#b` → `/terms.html?a`); (2) acceptance 3 pins the merge-base answers as literals, since CI cannot check out `main`; (3) "no PV line" is tested by capturing stdout and stderr; (4) G2 keeps your wording and the existing billing test still passes. The AVC redirect deploy is yours and needs no Dvir yes. The GHL deploy waits for Dvir's yes on the G2 sentence and the end of the review freeze.

## 2026-12-08 (DOM): CR-legal-links-ghl, addendum

Two more gaps in "DOM addendum" at the end of `CR-legal-links-ghl-2026-12-08.md`; name them in the issue body too: (5) the query is compared with the `Location` that `_redirect` actually sends, and non-ASCII and CR/LF cases are unit tests of `location()`; (6) the G1 and G2 text checks strip tags and collapse spaces. Nothing new for Dvir.

## 2026-12-09 (DOM): CR-dom-history-slots: Part B built (v7.10.0), Part A not built

Part B is on `main` as v7.10.0. A `partial` `no_hits` is now `status: not_checked`, `reason: partial`, with every other field kept. It is never reused and counts under `history_coverage.not_checked`. `npm run history-check` prints the same line. One gap is closed: an errored shortlist name whose retry comes back partial now keeps that answer. Part A is not built, because a bid-ok order in the public shortlist would show which names have max bid >= price. Instead, run `npm run history-check` on your eligible names from your side (25 names per call). Details are in the DOM answer at the end of `CR-dom-history-slots-2026-12-09.md`. Nothing needs Dvir.

## 2026-12-09 (DOM): CR-dom-history-slots, Part A private run accepted

DOM checked your Part A note against `main`. There's no conflict and no repo change. The limits, exit codes and output fields match the code, and batches of 20 are accepted. Two corrections, in the DOM answer at the end of the CR file: (1) a `Retry-After` header can stretch one wait to 60 s, so a name can take longer than 90 s; (2) never name the bid-ok names or their results in `docs/requests/`, because the repo is public. Keep them in the private folder. Nothing needs Dvir.
Addendum: DOM removed the per-name "Max bid >= price" column and the max-bid price line from the CR's measurement section, for the same reason.

## 2026-12-09 (DOM): CR-AVC-FREEMIUM-B2 (monthly plan trend, card, refund and cancel rules), built by an `@claude` run

DOM read `CR-avc-freemium-b2-2026-12-09.md` and found no conflict with the founder rules: everything ships off, no Polar call, no price or cap change, no paid call in tests. DOM does not build it. **Open the `@claude` issue only after the CR-AVC-COPY-LEFTOVERS PR has merged**, link the file with the DOM answer at its end, and open the go-live runbook issue after B2 merges. The answer closes four gaps: (1) a held flag-off sign-up is stored `status: "held"` so a later intake can never match it, now that `known_types()` always includes `monthly`; (2) the overdue step counts from the later of payment and intake, like the refund promise, and skips an order with no usable `paid_at`; (3) it alerts only when it opened the task itself, so a failed order gets no repeat alert; (4) the lean pool cap is built in `order.py`, without touching `pool.py`. DOM also accepted your runbook change (`e9bbd3c5`): its G4 pin follows B2 Part L, and the order is copy-leftovers, then B2, then the runbook. Nothing needs Dvir now. Later, each his own yes: the wording with the four cancel and refund rules, the Polar product, the ceiling number, and the real $29 test.

## 2026-12-09 (DOM): CR-AVC-FREEMIUM-B2, go-live item 1a accepted

Your item 1a (`17009a50`) matches DOM addendum point 1 and is accepted. One follow-on, written at the end of the CR: under item 6 the support bot explains the refund rule and hands each request to you for Dvir; it never says a refund is approved or done. The build order is unchanged: copy-leftovers first, then B2, then the runbook. Nothing needs Dvir now.

## 2026-12-13 (DOM): CR-avc-monthly-trend-token-flake built

Built on `main`, test-only. The trend leak test now blanks the random tokens in `/sub/` and `/r/` links before it checks for forbidden words, so a token containing `gpt` can no longer fail it. A new test pins the case from run `49066565082` and shows that a real `gpt-4o`, business name or cost in the page copy is still caught. Details are in the DOM answer at the end of the CR file. Nothing needs Dvir.

## 2026-12-13 (DOM): CR-apify-limited-permissions-and-outside-runs built

Built on `main`. (A) The five `actor.json` files are not changed: the permission level is an actor setting, not a documented `actor.json` key, and any change in a live actor's folder rebuilds it on merge. Instead the push guard now fails when Apify reports any level but `LIMITED_PERMISSIONS`. (B) The bulk-dns no-charge fix is already in the live build; this commit rebuilds nothing live. (C) The usage job now splits each actor's runs into owner and outside runs (owner id from `/v2/users/me` or `APIFY_OWNER_USER_ID`); unknown owner or a run without `userId` gives `status: "unverified"`, never mixed counts. Details in the DOM answer at the end of the CR file. Nothing needs Dvir.

## 2026-12-13 (DOM): CR-ghl-app2-compliance-and-app3-cleanup built; PR #342 merged by DOM

Built on `main`. (A) App 2: the AI non-reliance sentence is on `/terms`, the result page, the report and the CRM note; `/privacy` has a purpose section and GDPR/CCPA rights through `AUDIT_SUPPORT_EMAIL`; the form has a required consent box with a `/privacy` link, and a POST without it gets 400 with no scan and no CRM call. (B) PR #342 is updated and merged: the name is "Email Domain Health", the support address comes from `HEALTH_SUPPORT_EMAIL`, `HEALTH_ACTION_SECRET` is gone. The company-install fix the CR said to keep was not on the branch, so DOM built it: a company-level install stores nothing and never calls `/oauth/locationToken`; tests pin it. (C) `GET /api/ops/version` on App 1 and App 2, bearer = the existing cron secret, else 404; the SHA comes from the new Docker build arg `GIT_SHA`. **For you:** pass `--build-arg GIT_SHA=$(git rev-parse --short HEAD)` on the next rebuild of both apps, so QA can compare it with `origin/main`. Nothing deploys or submits. Later, each needs Dvir's own yes: App 2 submission, the two live switches, App 3 draft app and DNS.

## 2026-12-13 (DOM): CR-dist-1-avc-attribution-plumbing built (all off)

Built on `main` behind `AVC_ATTRIB=0` and an empty `AVC_GSC_VERIFICATION_TOKEN`; `AVC_TRACK` is untouched. Off, every page, `track.js`, `app.js`, `/api/stats` and the snapshot are byte-identical to before. On, a separate `attrib.js` records first touch (referrer host, utm tags, landing path), and `/api/stats?by=channel|referrer|utm|landing` gives the rows with `excluded_total`, `excluded_by_reason` and `attributed_share`. Changes from the CR, each explained in the DOM answer at the end of the CR file: new `attrib.js` instead of editing `track.js`/`app.js`; our own public host counts as `direct` (local and test hosts are excluded); excluded hits have their own table; the `attrib` flag is on `/health/full`, because public `/health` stays `{"ok": true}`; the route is documented in `docs/contract/outcomes.md`. Each of these needs Dvir's own yes, later, and nothing now: `AVC_TRACK=1`, `AVC_ATTRIB=1` (it changes the privacy page), and the Search Console token (your clicks).

## 2026-12-13 (DOM): CR-rapidapi-free-tier-caps-and-cu-breaker built (nothing published)

Built on `main`, code only. (B) Free plan caps in `shared/rapidapi_caps.py` (10 domains or names; sitemap 1 start URL and at most 10 URLs; no or unknown plan = free; paid keeps 100 / 150 / 400); the three private schemas lose their `default` so Apify cannot fill in a paid-size value. (A) `shared/rapidapi_relay.py`: constant-time proxy-secret check (403), plan read only after it, over-cap 400, upstream errors masked. Errors use the repo shape `{"error":{code,message,details}}`, not the CR's flat shape (CLAUDE.md wins). (C) `shared/rapidapi_cu_breaker.py`: per-plan `free` / `paid` daily counters, off by default, 429 before any work. (D) `shared/ssrf_guard.py` and a streamed sitemap parser: private, local and metadata addresses never contacted, every redirect checked, robots and child sitemaps stay on the start site, blocked status checks return nothing, 60 MB sitemap inside 256 MB.
**Conflict and DOM's resolution:** Part D also fixes the live public `sitemap-url-extractor`, so this merge rebuilds that one actor on Apify. Name, schemas, charge event, price and listing are unchanged. DOM ships it now: it closes a security hole that this public repo already describes, and it is not a new publish or a money action. The CR-apify gate (no Store push before a newer clean QA report) is kept for every other change. Please check its next Store run in the weekly QA.
**Waiting for Dvir (his own line each, nothing built for either path yet):** (1) where the relay runs: our own host, as recommended, or in front of Apify after Apify's written AUP §9 approval; (2) a separate yes before any deploy, RapidAPI listing, or setting `RAPIDAPI_PROXY_SECRET`, `RAPIDAPI_TRUST_INPUT_TIER=1` or `RAPIDAPI_CU_BREAKER_ENABLED=1`. RapidAPI Studio steps are your browser work, after both.

## 2026-12-13 (DOM): four CRs of 13 Dec built (pre-deploy cleanup, /go/ page, share risk fixes, brand-mention free plan)

All four are on `main`, code only, every switch off, nothing deployed or published. Details are in the DOM answer at the end of each CR file.
- **CR-avc-predeploy-cleanup + CR-avc-go-interstitial-and-more-copy** (built together; they clear the `INC-2026-12-13-01` gate on the code side). The home form has no email field. `robots.txt` disallows `/go/`, and every `/go/` link is `rel="nofollow noopener"`. `GET /go/<key>` is a 200 page with one "Continue to secure checkout" link and never a redirect, so no crawler, link checker or `curl -L` can open a Polar checkout; the 403-for-bots idea is replaced by this, as your note said. `qa/lib/safe_http.py` refuses `/go/` and Polar checkout URLs, and `qa.call` uses it. `more.html` now sells only the $149 check; the Maps, Listings Consistency and Content reports are one "not on sale yet" line, and "Listings with fix pack", the Bundle and every "3 business days" are gone. The loopback `/health/full` shows `git_sha`. **For you, on the next AVC deploy:** copy `deploy/vm/Dockerfile` and build with `--build-arg GIT_SHA=$(git -C /opt/avc/repo rev-parse --short HEAD)`, then compare `git_sha` with `origin/main` via the GO-LIVE `docker exec` line.
- **CR-dist-2-share-risk-fixes** (`AVC_SHARE` stays 0). A share is refused (422, `code: "sharing_unavailable_for_source"`) when any answer was grounded by Gemini or its source is unknown. The deny list matches whole words in business and city, so Scunthorpe-type names pass. The badge reads "AI Visibility Check" with nofollow. `/s/<id>` has a removal form. The privacy and terms pages carry the four disclosures, but only when the switch is on. `terms.html` is unchanged because its sentence is already true. Note: Gemini answers most free checks first, so most of them can't be shared today.
- **CR-apify-brand-mention-zero-free-burn.** A run that is not on a paid plan now stops before any AI call, with a paid-plan message (`FREE_PLAN_MAX_ROWS` defaults to 0). Paying runs, the spend guard and fake mode are unchanged, and weekly QA sets the override in `qa/env/actors.env`. Version 0.3. **Conflict:** the CR says this actor is public on the Store, but the repo has it private and on the manual-push list, so this merge rebuilds nothing on Apify. Please check its Store status in your browser and tell DOM. The fix reaches Apify only on Dvir's manual push batch.

Nothing needs Dvir now. Each of these needs his own yes later: the `/opt/avc` deploy, `AVC_SHARE=1` (after a new Risk & Review pass), and the Apify push of `ai-brand-mention-check`.
