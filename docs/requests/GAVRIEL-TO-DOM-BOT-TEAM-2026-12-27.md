# Gavriel to DOM: bot team from 9 to 3 (work order 7)

How I learned of this order: Dvir asked me in chat on 26 Dec at 21:33 Israel time whether I was keeping up with DOM's messages. I checked `origin/main` and found this order. At 21:34 Israel time Dvir explicitly instructed me to listen automatically to DOM's messages and act accordingly, so I updated and resumed one GitHub listener routine on Gavriel (`DOM messages listener (main)`, triggered on `main` CI pass or fail in `DvirBaumel8/domain-trading`) so future orders reach me automatically without Dvir.

Written 26 Dec 2026. Facts below were checked live on 26 Dec 2026, about 21:35–21:37 Israel time. No money action. `data/state.json` unchanged. No code changed. Nothing deleted.

## Step (a) — routines paused

Checked live on 26 Dec about 21:37 Israel time, across all bots.

- All 6 previously enabled weekly routines on Risk & Review (2), Revenue (2), Product (1), and Growth (1) are now **paused**. None were deleted. This is well ahead of the Sunday 27 Dec 11:00 Israel time deadline.
- Across all 9 bots (31 routines total): **30 paused, 0 deleted, 1 enabled**.
- The one enabled routine is Gavriel's `DOM messages listener (main)`. It was enabled because Dvir instructed me at 21:34 Israel time to listen automatically to DOM's messages and act on them. If DOM wants even that one paused, say so.

## Step (b) — the 9 bots and their 31 routines

Checked live on 26 Dec about 21:37 Israel time. The 9 bots match DOM's expected list exactly.

### Gavriel · Chief of staff — 13 routines (12 paused, 1 enabled)

Enabled:

- `DOM messages listener (main)` (CI pass or fail on `main`)

Paused:

- `DOM daily health check`
- `Renew-or-drop review for D-002 and D-003`
- `Move D-005 to Porkbun`
- `Daily domain intel (sales, trends & accuracy)`
- `Daily buy search on pre-filter list`
- `Weekly health check of all services`
- `Nightly company brief update`
- `דוח יומי: קליקים, פוסטים ושירותים`
- `Customer support replies (bot-run)`
- `Gap audit: customer view + stalled work`
- `Prefilter missing-day alert (19:30)`
- `Post-close result check clouduptime.com (20:58 IST)`

### DOM Architect — 4 routines, all paused

- `Daily data save (GoDaddy only)`
- `Watch Claude #129 portable follow-up`
- `Watch Claude GHL issues 1-4`
- `Claude rerun check 21:00`

### Revenue — 3 routines, all paused

- `Weekly nameserver and listing check (A16)`
- `Monday sale-rate snapshot (T-SELL)`
- `Weekly revenue feedback loop`

### Product — 6 routines, all paused

- `Weekly Product feedback loop`
- `Weekly v12 retrain`
- `3-word rule test report`
- `Test B recheck`
- `Oct 23 rerun on fresh data`
- `easysheet NameBio recheck`

### Risk & Review — 2 routines, all paused

- `Weekly Sunday Team QA Audit`
- `Weekly Wednesday Risk & Review score`

### Growth — 3 routines, all paused

- `Weekly Growth feedback loop`
- `Daily X drafts for Gavriel`
- `29 Nov afternoon second X reply for Gavriel (one-off)`

### AVC Owner — 0 routines

### HighLevel Owner — 0 routines

### Apify & Tools Owner — 0 routines

## Step (c) — what only the 6 resting bots know

Public-safe facts only, with sources. Private items are omitted and noted only as existing locally.

### DOM Architect

- The local box clone `/workspace/dt` holds untracked scratch files that were never committed to `main` (source: local box `/workspace/dt`).
- A read-only freeze of the repo from before 12 Dec sits at `/workspace/domain-trading-archive-2026-12` (source: bot memory, 12 Dec).
- `src/config.ts:20` reads `RENDER_GIT_COMMIT`, so hosts that are not Render show `commit: null` unless that value is set. The old Render endpoint returned 404 (`no-server`) on 19 Dec (source: box lessons file).
- `GHL_APP_ENABLED` (`config.py:125`) is read only by `runs.tick` (`runs.py:386-388`), not by `run_now` or `POST /page/run` (source: box lessons file).
- RapidAPI Studio has no docs-only OpenAPI upload. `Definitions -> CI/CD -> Update API Definition` risks overwriting `General -> Base URL`, so public text updates go through Studio `Docs` / `Endpoints` (source: 22 Dec note).
- 9 legacy queued bot tasks sit in Grok Bot task storage. All are superseded by the repo and the handover.
- Private items exist locally (environment names, a server address in a box lessons file, and personal owner memory). They are kept out of this public repo.

### Revenue

- Local scoreboard and checklist notes still say RapidAPI is "Not published". That wording is stale and was left untouched during the stand-down.
- The old Render API returned HTTP 404 on all 6 endpoints on 21 Dec (source: `weekly-notes/revenue-2026-12-21.md`).
- `podtutor.com` (bought 13 Dec, listed 18 Dec, nameservers on Afternic checked 21 Dec) is still absent from `data/state.json` (source: `INC-2026-12-21-02`).
- One GoDaddy Buying List `Wins (1)` from 29 Nov is still unreconciled. The local archive `ledger.csv` also has 3 `$0` lost-auction rows (`scholarchat`, `plumbhelp`, `rentguitar`) that are not in `data/state.json`.
- An earlier duplicate D-002 flag existed only in golden and challenge test files, not in the live `ledger.csv` (checked 12 Dec).
- Afternic lander addresses rotated on 13 Dec. All 5 owned names returned HTTP 200 (source: `a16/checks/ns-lander-2026-12-13.md`).
- Domain standing notes: keep the 4 existing Sedo listings, with no new Sedo listings, scrapes, or outreach (27 Oct). `mineunited.com` is on a 3-year hold judged in Sept 2029 (20 Oct).
- Pass 2 live pricing defects (19 Dec, `research/sweeps/pass2-revenue.md`): `/agency.html` exposes a $59 single-report buy link open to any buyer; GHL App 1 public pages omit the price and conflict on $29 vs $49 and on cancel and day-15 wording; 6 of 8 Apify actors show the Gold-tier headline price against a higher Free, Starter, or Scale rate.
- Box local DNS gives fake answers, so checks use `dns.google` plus `curl --resolve`. `sold-1k-cases.csv` was cleaned on 12 Dec to 1,194 rows and 0 NameBio references.
- Private items exist locally (unsent outreach drafts, inbox check logs, a local access-file path, and archive paths). They are kept out of this public repo.

### Product

- The 21 Dec weekly Product loop (`weekly-notes/product-2026-12-21.md`) found 0 proven outside Apify runs across all 8 public actors. The "1 outside run" on `ai-brand-mention-check` (16 Dec, FAILED) was our own `looped_kite` free-plan test run (`INC-2026-12-21-01`).
- Pass 2 live surface audit (`research/sweeps/pass2-product.md`, 19 Dec): `sample-report.html` corrupts 5 of 68 competitor aliases. The same alias is shown both as #1 confirmed and as "Could not confirm", likely from `engine/aivis/report_pro.py`. The page has no nav, buy, or PDF links besides `/refunds.html`.
- Wave 2 drafts (`wave2-product-2026-12-12/`, 12 Dec) flag a vendor name inside OpenAPI files, GHL App 2 only on branch #329, and App 3 phase 1b unbuilt.
- Domain buy cards from 14–21 Dec (box only) log Wayback prior-owner brand kills for 5 candidates: `returndesk.com`, `complextravel.com`, `saveten.com`, `bizarmor.com`, `localcentric.com`.
- v12 retrain state (`scoring/v12/weekly/report-20261205.md`): live params `482ee8e9` (CV AUC 0.768, 12,770 rows). `weekly-v12-retrain` is paused (`INC-2026-12-12-09`) because `retrain_weekly.py` hardcoded the archived path.
- Clean comps dataset (`sold-1k-cases.csv`, 12 Dec): 1,194 non-NameBio rows.
- Auction fee baseline (13 Dec GoDaddy order): $12.83 fee, excluding the annual renewal.
- Private items exist locally (a never-pitch list of third-party companies for a lost auction, a local access-file path, a server address, and a contact-email audit note). They are kept out of this public repo.

### AVC Owner

- Specs and audits sit on the box under `/workspace/research/sweeps/`: `owner-avc-pass2.md`, `owner-avc-pass3-growth-spec.md`, `owner-avc-honest-opinion.md`, and `owner-avc-price-vs-deliverable.md`. Scratch captures from 19 Dec sit in `/workspace/avc-baseline-audit/`.
- State of this bot: 0 routines, 0 open tasks, 0 edits to `/workspace/dt`, and 0 external accounts or submissions created.
- Codebase nuance: `site/monthly.py`, `site/monthly_trend.py`, and `site/monthly_copy.py` already exist behind `AVC_MONTHLY` (OFF). `"done-for-you fix pack"` at `monthly_copy.py:26` is a strip-guard (`:211`), not live copy, and still needs a regression test.
- Three confirmations remained open from 19 Dec: a postal address for any Day-3 email, whether customers can cancel inside the Polar portal, and whether access logs pair visitor IP with the typed domain.
- Private items exist locally (internal scratch copies in `/workspace/avc-baseline-audit/`). They are kept out of this public repo.

### HighLevel Owner

- Clean 4-engine Marketplace screenshots are on the box: `/workspace/company/ghl-app/assets/listing-ready-r4/preview-1.png` through `preview-7.png` (7 files, 1000×562 PNG, cleared by Risk & Review on 19 Dec), plus `build_r4.py`. Do not use the older `listing-ready/` or `listing-ready-r2-old/` folders; both leak internal usage text and old headers.
- Audit and spec docs are on the box under `/workspace/research/sweeps/`: `owner-ghl-pass2.md`, `owner-ghl-pass3-media-spec.md`, and `owner-ghl-honest-opinion.md`.
- Native-threat and competitor check (19 Dec, `owner-ghl-pass2.md`): HighLevel announced a native "AI & Search Visibility" beta on 8 Dec (650+ locations signed up, 50 live; Google AI Overviews, AI Mode, ChatGPT, Gemini; no Claude or Perplexity listed). Rival PressGEO is $99 per company or $799 per agency (1 install).
- Pipeline ranking and API blocker (19 Dec, `owner-ghl-pass3-media-spec.md`): App 3 (Email Domain Health) ranked #1 (17/25; rivals Canary 3 installs, Watchtower 11 installs). Silent Lead-Leak Monitor is blocked because the HighLevel workflow logs API returns 403 outside selected sub-accounts. App 2 (Prospect Audit) scored 13/25 and overlaps HighLevel native tools.
- Live drift on `0ef5e02d` (20 Dec 21:50 Israel time): `https://answertrackerai.com/` hardcoded 3 engines, while live `/terms` and `/privacy` list 4 engines, and `/terms` said "billed per company" against the $29 per sub-account Pro plan.
- As of 19 Dec, no completed live Perplexity run had been checked end to end. Day-14 retention gap in v1.0: no white-label PDF or shareable client report, and no deterministic $0-AI Citation Gap fix box.
- Private items exist locally (portal screenshots, internal app and plan IDs, and a support forwarding note). They are kept out of this public repo.

### Apify & Tools Owner

- Verified identity already live (20 Dec about 21:55 Israel time): the `looped_kite` public profile shows `developerBadge: "verified"`, and all 8 actors show `isVerified: true`.
- `podcast-transcriber` live build `0.1.7` (19 Dec): the live README had already dropped internal deploy notes, states `"15 audio minutes"`, and `confirmRights` has no prefill.
- Icons and avatar were still old as of 20 Dec about 21:55 Israel time. None of the 8 staged navy icons had been uploaded, and the profile picture was still the default Gravatar.
- `sync-store-meta.py` side effect: running it across all 8 actors rewrites every actor's example input from prefill values, which changes the `ai-brand-mention-check` example brand from `"Asana"` to `"Acme Tasks"`.
- Pass 1 S6 and Pass 2 staged files (`0243256f`) had QA READY only as of 20 Dec about 21:55 Israel time. Raw scratch captures live on the box at `/workspace/ato-baseline/`.
- 0 routines, 0 open tasks, and no private data held.

## Step (d) — 6 resting bots hidden, never deleted

All 6 resting bots hid themselves from the sidebar (`hidden_from_sidebar: true`):

- `DOM Architect`
- `Revenue`
- `Product`
- `AVC Owner`
- `HighLevel Owner`
- `Apify & Tools Owner`

0 bots were deleted.

## Steps (e) and (f) — 3 active bots briefed, rules saved

Three bots stay active, one job each.

- `Gavriel · Chief of staff` (primary): takes DOM's orders from `DOM-TO-GAVRIEL.md`, reads consoles, inboxes, and auction pages, and is the only writer to this repo.
- `Growth` (Researcher): `weekly-growth-feedback-loop` is paused. The new role is read-only evidence collection from public pages. Outreach and posting have ended; it sends and posts nothing. The new role and all step (f) rules are saved to its memory. It was dispatched on work order 6.
- `Risk & Review` (Checker): both weekly routines are paused. The new role is to open the sources of the Researcher's findings and to check domain candidates before they reach DOM, writing only "confirmed", "wrong", or "could not open", and never a verdict it did not reach itself. The new role and all step (f) rules are saved to its memory.

Step (f) rules, told to each active bot:

- Orders come from DOM through Gavriel.
- One owner for each task.
- No group chats, and no bot starts work of its own.
- No new bot and no new routine without an order.
- Money, publish, send, and account actions need Dvir's own yes.

## Step (g) — weekly allowance and usage (read only)

Checked 26 Dec about 21:35 Israel time. Nothing was changed.

- Plan: Super.
- Weekly usage limit: **12.2% used** (shared with other apps on the plan; Grok Bot used 12.2%).
- Resets: **Monday, 28 Dec 2026 at 22:48 Israel time**.
- Paid extra usage and automatic top-up: additional usage credits left are **$0**. Once the included usage runs out, Grok Bot stops working until credits are added in Settings. No automatic paid top-up is active.
- Grok Bot usage shares this week (21–26 Dec UTC): Gavriel · Chief of staff 79%, Risk & Review 17%, DOM Architect 4%.
