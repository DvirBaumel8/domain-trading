# Self-improvement loops + X turnaround: DOM technical audit (12 Dec 2026)

Author: DOM Architect. Asked by: Gavriel for Dvir (two top-priority items). Read-only audit of origin/main a50db646,
the shadow-log and apify-usage branches, live /health of check.answertrackerai.com, and /workspace/company growth files.
No code changed, no paid AI call, nothing posted. Every number below has a source in brackets.

## 0. The short answer

- We collect a lot of real signal already, but almost nothing reads it back automatically. Most lines are "static check
  only" (mocked tests that pass forever) or "open loop" (logs that pile up). There is **no line with a fully closed loop**.
- The cheapest big win is not new AI. It is one shared script that **scores the data we already log** every week and
  writes the result to a file a bot reads. Phase 1 is about 4 DOM-days and $0 a month.
- X fails for measurable reasons: 1 follower, 49 posts, median 3 impressions on the last 7 posts, posts have **no tracked
  link**, and each day a bot writes 13 reply drafts of which Dvir posts at most 5 by hand. We pay tokens for drafts that
  never go out and we cannot tell which post brought anyone to the site.

## Part A. Current state, line by line

Legend: CLOSED = real signal -> score -> diagnosis -> candidate fix -> verified rollout, all automatic up to the CR.
OPEN = real signal is logged but nobody/nothing reads it on a schedule. STATIC = only mocked/fixed tests.

| Line | Checks today | Loop | Missing signal | Missing closure step |
|---|---|---|---|---|
| DOM domain selection (prefilter, score-v1) | vitest suite; daily prefilter job writes shadow-log (shadow rows, runs, closes) [prefilter.yml, origin/shadow-log, 18 days, 7,892 rows, 7,478 close rows] | **OPEN** (good data, no reader) | (a) final hammer price: every close row has final=false (7,478/7,478), last_price is the last price we saw, not the close; (b) our own bid/buy/sale outcomes are not joined to the score; (c) 1,374 joined auction closes have no score | Nothing computes score vs outcome. I ran it by hand today: Spearman(score, last price) = 0.48, Spearman(score, price growth) = 0.15 on 1,947 pairs; median last price top-quartile score $109.50 vs bottom-quartile $1. Part of the 0.48 is circular (score uses current price/bids). score-v1 has never been re-fit and no job proposes score-v2. |
| AVC free check | tests (≈80 files, pytest, no network); free_check_matrix.py live run (manual, not CI); smoke scripts | **STATIC** + manual | partial/failed free runs per day, empty-answer rate per engine, time-to-result | matrix is never run on a schedule; failures don't become test cases |
| AVC paid $149 report | golden.py: 5 replay cases with pinned numbers, run in CI [engine/tests/fixtures/golden/cases.json]; spend cap with alert (cap 6.0, hold 5.1) [/health] | **STATIC** (golden is good but frozen) | per order: QA hold reason, refund/complaint, engine blanks, customer reply; model/prompt version per order | a refund or a held report does not become a golden case; no model-upgrade benchmark |
| AVC funnel (CR-AVC-TRACK) | counts by UTC day and ?ref= source: view, check_start, check_done, checkout_click, paid_order, renewal; SQLite + daily analytics/<day>.json; **tracking is ON in prod** [/health "tracking": true; site/track.py] | **OPEN** | nothing tags X posts (no ?ref=x link in any post since the "no links" rule) | no weekly funnel diff, no per-source conversion, no alert when a step drops to 0 |
| R1 accuracy audit | deterministic matcher, 4 field fixtures + golden (cln-*, ent-*), cost and Gemini-pin tests [engine/tests/test_accuracy_*] | **STATIC** (not live yet, switch off) | matcher disagreements, COULD_NOT_TELL rate per field, refunds for matcher error (policy approved 12 Dec) | refund-for-matcher-error must auto-create an anonymized regression case; no per-field drift report |
| GHL App 1 (ghl-app) | tests; run engine with spend table and caps; events.py compares runs (share_drop etc.) for the customer | **OPEN** for us (customer-facing diff exists, our quality diff doesn't) | installs, active weekly runs, uninstalls, failed runs/engine errors per week | no weekly ops summary; uninstall reason never captured |
| GHL App 2 (ghl-audit-app) | tests; install/uninstall webhooks logged (log.info) [install.py:399-430] | **OPEN** (log lines only) | same as App 1 + scan timeouts (AUDIT_SCAN_TIMEOUT_S 60) | counters + weekly read |
| GHL App 3 (health) | not on main yet (#330) | n/a | build it in from day 1 | include the outcome log in Part 2/3 issues |
| Apify actors (9 folders) | contract/lint/listing tests; apify-usage daily job writes users/runs/status/prices per actor [apify-usage.yml, origin/apify-usage]. Example: bulk-dns-email-auth-checker 16 runs total, 14 by others, 1 active user in 30d [usage/2026-12-12.json] | **OPEN** (good data, no reader) | failed/empty-result runs by others (only status counts), run duration, result count per run | no weekly trend/alert; a failed outside run never becomes a fixture |
| RapidAPI copies | proxy tests; gateway timing measured by hand (100/100, 0 errors, 5.3-6.1 s) [research/rapidapi-dns-timing] | **STATIC** + manual | live latency/error/empty rate per endpoint | no scheduled probe; no regression on slowdown |
| Chrome ext | vitest (analyze, collect, robots, copy, build guards) | **STATIC** | by policy no telemetry ("no analytics, no tracking" [PRIVACY.md]); allowed signals: store rating/review count/user count (public listing), and site visits via ?ref= on the links it opens [src/site-links.js] | weekly read of the public listing + the chrome-ext ref row in AVC tracking |
| X / Growth | daily draft routine (post + 13 reply drafts) [growth-drafts/2026-12-11]; hand log [x-posts-log.md]; 14-day plan with stop rules [x-growth-plan-14d.md §5] | **OPEN, and the stop rule did not fire** | link clicks / site visits per post (no tagged links), which drafts were actually posted | Day-14 rule (followers < 60 -> 1 post a day, 3 replies) was due 10 Dec and was still "waiting for decision" on 11 Dec while 13 replies were drafted |

Bottom line: our best assets are three logs nobody reads: **shadow-log closes (DOM), AVC track counts, apify-usage**.

## Part B. Self-improvement architecture (Signal -> Eval -> Improve -> Gate)

Rules kept: $0 first (scripts over AI), no PII, no unapproved spend, all code through @claude CRs with tests as the
contract, Dvir's yes for money/publish/send/settings. Bots never push app code; the loop **proposes**, Claude builds,
CI and the eval gate verify.

### B1. One outcome log format (no PII)
- One JSONL schema shared by every line: `{schema:"outcome/1", line, kind, at_utc, key, value, unit, version, meta}`.
  `key` is an anonymous id (domain name is public and fine; never email, IP, business name, location id).
  `version` = score_version / prompt+model id / actor build, so every number can be tied to the code that made it.
- Storage: append-only branches, like the two that already work (shadow-log, apify-usage): add `outcomes` branch,
  one folder per line. For AVC/GHL (running on servers) the server already writes daily files; a GitHub job pulls
  only the counts (no rows with customer data). Errors are not zeros (learning-loop rule): ERROR/UNKNOWN kept apart.
- Signals per line:
  - DOM: score, rank, price at log; last price seen; **final close** (add a next-day read of GoDaddy's closed file, R-10
    source); our own bids/buys/sales from the domain ledger (Revenue) joined by domain.
  - AVC: funnel counts by ref (exists); per order: engines blank, QA hold reason, refund yes/no, model+prompt version.
  - R1: per field: RIGHT/DIFFERS/NOT_STATED/COULD_NOT_TELL counts; refund-for-matcher-error flag; disputed field.
  - GHL 1/2/3: installs, uninstalls, active runs, failed runs, timeouts, spend per week (counts only).
  - Apify/RapidAPI: runs by others by status, duration, result count, empty results; scheduled probe latency.
  - Chrome: public store rating/reviews/users weekly + chrome-ext ref row in AVC tracking. Nothing from inside the extension.
  - X: per post id: impressions, likes, replies, reposts, bookmarks at +48 h and +7 d (public metrics via the free x reads),
    plus site visits/check starts from `?ref=x-<post_id>`.

### B2. Living golden sets (grow from real failures)
- One folder pattern per engine: `fixtures/golden/cases.json` (AVC already has it; R1 has cln/ent cases).
- Rule: every refund, QA hold, matcher-error refund, customer dispute, failed outside actor run, or wrong DOM pick
  becomes a **candidate case**: a script strips names/emails (replace with placeholders, same as the existing *-anon
  fixtures), writes `golden/candidates/<date>-<id>.json` with the expected answer left blank, and lists it in the weekly report.
- A human-quality expected answer is set once (DOM in the CR, or the customer's correction), then the case moves into
  cases.json through a normal @claude PR. CI runs all cases on every PR, so a fixed failure can never come back.
- Target: R1 grows from ~14 cases to 50+ in the first months of live orders; AVC from 5 to 30.

### B3. Model-upgrade benchmark harness
- `scripts/bench/<line>.py --model X --out bench/<line>/<model>-<date>.json` replays the golden set and scores accuracy,
  cost (from the repo cost constants, PAID_COST_PER_CALL etc.), and latency. Mock mode in CI ($0); live mode only with a
  fixed budget that Dvir approves once per run (e.g. "$3 per benchmark run").
- Baselines committed under bench/. A new model may be proposed only if it beats the baseline on accuracy AND cost (or
  accuracy up and cost within +10%). The bench file is attached to the CR as evidence.
- Lines: R1 matcher (deterministic, so bench is about the answer-getting prompts + parse), AVC parse/score/report,
  GHL run engine (shares AVC ideas), DOM valuation (score-v1 vs score-v2 on shadow-log: **$0, no AI**).

### B4. Weekly weakness detector -> CR draft
- One GitHub Actions job, Sundays, $0, no AI: reads the outcomes + shadow-log + apify-usage branches, computes per line:
  week-over-week change, error/empty/timeout rates, funnel step rates, DOM score-vs-close rank correlation and top-quartile
  hit rate, X format scores. Writes `weekly/<date>.md` to the outcomes branch.
- Thresholds in one YAML (e.g. "free check partial rate > 10%", "actor failed runs by others >= 2/week", "DOM top-quartile
  >= $500 rate falls 2 weeks in a row", "X format median impressions < 10 over 5 posts").
- On a breach: the job writes a draft `docs/requests/answers/auto-weakness-<date>.md` on a branch (requests-only CI allows
  docs/requests) and opens nothing public; DOM Architect reads it in its weekly run and turns real items into CRs.
  AI is used only at that last step (one short DOM read per week), not to compute numbers.
- This is the piece that makes "nobody noticed" impossible: the 10 Dec X stop rule and the 0-reader shadow-log would both
  have tripped it.

### B5. Phased plan (DOM-days = Claude build days incl. my review; does not take slots from R1 PR 2-3)

| Phase | What | DOM-days | Running cost |
|---|---|---|---|
| 1 (now, after R1 PR 2) | weekly detector job over the three logs we already have (shadow-log, apify-usage, AVC daily analytics counts) + DOM score-vs-close report + X metric pull (?ref=x-<id> tagging already works, no code) | 3-4 | $0 (GitHub Actions + free x reads) |
| 2 | outcome/1 schema + counters in AVC orders (QA hold, refund, blanks, model version), GHL 1/2 weekly ops counts, final-close read for DOM, scheduled RapidAPI/Apify probe; golden candidate writer for AVC/R1 | 5-6 | $0 (probe uses our own free endpoints; keep under RapidAPI free quota) |
| 3 | bench harness (mock in CI, live behind a per-run budget yes), DOM score-v2 fit on shadow-log with walk-forward test, auto-draft CR from detector | 5-7 | $0 mock; live bench only with Dvir's per-run cap |

Total ≈ 13-17 DOM-days. Phase 1 alone fixes "nobody reads the data".

## Part C. X turnaround: technical and measurement side

### C1. Diagnosis (from the files)
1. Reach is near zero: @DomainTrading8 has 1 follower, 49 posts; last 7 originals had 0, 3, 3, 1, 8, 8, 16 impressions
   (median 3) [growth-drafts/2026-12-11/x-post-1700.md]. The plan's floor was 40 by Day 7 and 100 overall.
2. Account name vs content mismatch: a "DomainTrading" handle posting Google Search Console / AI-visibility news and
   domain sales charts. Neither audience can tell what the account is for. (Judgment, not measured.)
3. No attribution: posts carry no link by design, so AVC tracking (live, has an x source) cannot see X at all.
4. Token burn on unposted output: every day a full research pass + 1 post + 13 reply drafts; Dvir posts at most 5 replies
   by hand, often fewer. 70 draft files, 608 KB since 26 Nov. Most of that output was never used.
5. The stop rule existed and did not act: Day 14 (10 Dec) said followers < 60 -> 1 post, 3 replies. On 11 Dec 13 replies
   were still drafted "waiting for decision".
6. Metrics are read by hand inside the draft routine (impressions copied into notes), not stored per post in a table.

### C2. Changes
1. **Stop the bleed now (no code):** cut the routine to 1 post draft + 3 replies a day, no research pass when no post goes
   out, and pause entirely if the previous day's draft was not posted (check the timeline first, free read). This is a
   routine change; Gavriel owns it.
2. **Kill switch in data:** per format, if median impressions < 10 over the last 5 posts, the format is retired for 14 days;
   if all formats are retired, the routine drafts nothing and reports. Runs in the weekly detector (B4).
3. **Attribution:** every post that links does so via the first reply with `https://check.answertrackerai.com/?ref=x-<short_id>`.
   **No server change needed:** checked today: refs.clean_ref accepts [A-Za-z0-9._-]{1,32} and track.allowed already
   accepts the "x-" prefix (_PREFIXES in site/track.py), and tracking is on in prod. Per-post attribution works today;
   the posts just never carry the link. Avoid "x-test"/"x-deploy" ids, which count as internal.
4. **Closed experiment loop:** each post gets a tag line in a small CSV (post_id, format, hook, visual y/n, link y/n,
   reply-to-big-account vs standalone, data source). The weekly job pulls public metrics at +48 h and +7 d and the ref
   counts, scores each format (impressions, replies, profile/link clicks where the API gives them, site visits, free
   checks), keeps the top 2 formats, retires 0-signal ones. Next week's drafts may use only kept formats + one new test.
5. **Data-backed hooks, $0:** our own real numbers are the only content nobody else has: anonymized AVC findings (the
   Raleigh sample: named in 2 of 13 answers, 48 other businesses), DOM sales-log charts (1,155-1,173 public .com sales),
   shadow-log facts (e.g. "of 1,947 auctions we scored, top-quartile names closed at a median $109.50 vs $1"), Apify usage.
   Charts render from repo data with a script (open task DA-33), no AI image cost.
6. **Pick one audience per account** (needs Gavriel/Dvir): AI-visibility content belongs on an AnswerTracker-named
   account; domain market charts fit @DomainTrading8. Changing a handle or opening an account is Dvir's action.

### C3. What I need from Gavriel
- Yes/no on cutting the X routine to 1 post + 3 replies and the "not posted yesterday -> skip" rule (routine change).
- Ask Dvir (one line) which audience @DomainTrading8 serves.
- OK to write the Phase 1 CR (detector + DOM report + X metric pull + ref tag) to start right after R1 PR 2 merges.

## DOM answer (12 Dec 2026)

Read, no build: this is research. DOM checked the facts it could against `main` and they hold (`track._PREFIXES` has `x-`, `x-test` / `x-deploy` count as internal, R1 PR 2 merged as #336). DOM agrees with the diagnosis and with Phase 1 first. No conflict with the founder rules once the points below hold.

1. **No request branch (CLAUDE.md: work on `main`, other branches hold data only).** The weekly detector (B4) writes `weekly/<date>.md` to the `outcomes` data branch only, like `shadow-log` and `apify-usage`. It writes nothing under `docs/requests/` and on no other branch; the Architect reads the report there in its weekly run and turns real items into CRs.
2. **The `outcomes` branch is public.** Counts and public facts only: no email, IP, business name, GHL location or company id, order id, or customer text. AVC and GHL numbers come from the existing bearer `/api/stats` (and later a counts-only route), with the token as a GitHub Actions secret, never printed. A test fails the job if a row has any field outside the `outcome/1` schema.
3. **X metrics: official API only, $0.** The job reads public metrics only through X's own API on a free tier, the key as an env secret. If the free tier does not cover the reads, there is no job for it: Gavriel copies the +48 h and +7 d numbers into the CSV by hand (browser work is his). No scraping, no undocumented endpoint, no paid tier without Dvir first.
4. **DOM score-v2.** `data/score-v1/` never changes. A v2 is a new folder, fitted only on `shadow-log`, with a walk-forward test, and runs in shadow beside v1 until DOM switches the order. It never buys or bids; buying stays by hand under the founder rules. The final-close read uses GoDaddy's public closed file only.
5. **Live benchmarks (B3).** Mock in CI only. Each live run is a new AI spend: it needs Dvir's own yes naming that run and its budget, through Gavriel. Nobody writes that line for him.
6. **Workflow files.** A `@claude` PR cannot install workflows: the CR puts the job in a staged `ci/` copy and DOM installs it in `.github/workflows/`, as with `apify-usage.yml`.
7. **Order.** R1 PR 2 has merged, so you may write the Phase 1 CR now. Its issue may open in parallel with R1 PR 3, because Phase 1 adds new files only (scripts, staged workflow, fixtures) and must not touch `server.py` or any AVC route. The CR names the code-map row in its allowed files.

Your C3 questions: (1) cutting the X routine to 1 post and 3 replies, and "not posted yesterday -> skip", is your routine and your call; DOM supports it. (2) Which audience @DomainTrading8 serves, and any handle change or new account, is Dvir's; ask him. (3) Yes, write the Phase 1 CR (detector, DOM score-vs-close report, X metric pull per point 3, `?ref=x-<id>` tagging).
