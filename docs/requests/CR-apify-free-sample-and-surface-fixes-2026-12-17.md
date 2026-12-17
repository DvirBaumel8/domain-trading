# CR: Apify free-plan 1-row sample (ai-brand-mention-check) + customer-surface fixes on all 12 actors + preventive lints

Status: FILED by DOM Architect, 17 Dec 2026 ~20:45 IST, on Gavriel's handoff (17 Dec 20:28 IST). Build and QA only. **No push to the Apify Store.**

## Goal (What & Why)
- **INC-2026-12-17-02** (`/workspace/company/incidents-log.csv`, 17 Dec 2026): `ai-brand-mention-check` blocks free-plan users in code (`DEFAULT_FREE_PLAN_MAX_ROWS = 0`, one paid-plan note row), but the top-level `description` of `.actor/input_schema.json` only says "Enter your brand, its website and what it sells, then click Start". Apify's rule is that a general free-plan limit set by the developer must be stated in the top-level input schema description above the form (and in the README). Dvir found it and asked why a blocked option still shows in the form. **Dvir chose, 17 Dec 20:24 IST: free users get 1 small sample check on 1 cheap engine, stated at the top of the form.**
- **Apify customer-surface audit, 17 Dec 2026, all 12 actors:** listing and form texts hide free-plan limits, show real third-party brands/domains as examples, show an internal deploy note, or pre-tick a rights checkbox.
- **Prevent repeats:** the incident's preventive check is a lint over every actor. Today the real-domain lint covers only `proposals/` and the live `ai-brand-mention-check/README.md`.

Verified by DOM Architect on `origin/main` `ab44dc1e` (17 Dec 2026). Line numbers below are from that commit.

## Scope & Constraints

### Where the build lives (no accidental live push)
`.github/workflows/apify-push.yml` pushes on a merge to `main` that changes `apify-actors/bulk-domain-availability-checker/` or `apify-actors/domain-checkup-report/` (also sitemap-url-extractor, broken-link-auditor, bulk-dns-email-auth-checker). So:
- Put every changed actor file (all parts) under `apify-actors/proposals/surface-fixes-2026-12-17/<actor>/`, same relative paths as in the actor folder. Do **not** change any file under a live `apify-actors/<actor>/` folder in this CR.
- New lint tests go in `apify-actors/tests/` (this folder does not trigger apify-push). They must be able to run against the live folders (before) and the staged folders (after).
- Moving staged files into the live folders is a later, separate push step after the go-live gate below.

### Part 1: ai-brand-mention-check, 1-row free-plan sample (Dvir approved 17 Dec 20:24 IST)
Current code: `src/config.py:29` `DEFAULT_FREE_PLAN_MAX_ROWS = 0`, `:30` `FAKE_FREE_PLAN_MAX_ROWS = 6`, `:84-85` `is_paying()` reads `APIFY_USER_IS_PAYING == "1"`, `:88-99` `free_plan_max_rows()` / `max_rows()`; `src/runner.py:183-185` sends `cap == 0` to `_paid_plan_note` (`:163-169`), which writes one uncharged `skipped` / `paid_plan_required` row.

1. **Sample run.** For `APIFY_USER_IS_PAYING != 1`, outside fake mode, with the sample enabled: run exactly **1 question on ChatGPT only** (`gpt-6-luna`, `config.py:16`: the cheapest engine that returns answer text and citations; about $0.011-0.012 per run, estimate). Use the first question (custom or generated), with the user's category/location. Ignore the user's engine choice and question count for this run. The row is **not charged** (no `charged_event_name`).
2. **Clear status message.** The run ends SUCCEEDED. The status message and `SUMMARY` say plainly: this is a free-plan sample (1 question on 1 engine); upgrade to a paid Apify plan to use all engines and up to 60 rows. `SUMMARY.reason` = a new value such as `free_plan_sample`, so the usage report can count samples.
3. **Kill switch.** New env var `FREE_SAMPLE_ENABLED`; default on. `FREE_SAMPLE_ENABLED=0` returns exactly today's behaviour (the clean paid-plan note row, 0 provider calls).
4. **Tight free-run spend cap.** A free sample run gets its own provider spend cap, far below `DEFAULT_MAX_PROVIDER_COST` ($3.00, `config.py:26`): enough for one ChatGPT call plus one extractor call (estimates $0.015 + $0.001, `config.py:25`) and no more, e.g. $0.03. Above it the row fails with `budget_cap` and no further call is made. DOM picks the exact value and states it in the report.
5. **Unchanged:** paying runs, charges, prices, version, the spend guard for paying runs, and invalid-input failures.
6. **Fake mode / QA:** `qa/env/actors.env` sets `FREE_PLAN_MAX_ROWS=6` for the sandbox. It must keep working as today (6 rows in fake mode), or be updated with the reason stated. A test proves which.
7. **Form text.** `.actor/input_schema.json` top-level `description` (line 99) states the free-plan limit up front, per Apify's "Communicate limitations" rule, including "This limit is set by the Actor developer, not by Apify". Engines title (line 67) `"Engines"` -> `"Engines (free plan: ChatGPT sample only)"`. `README.md` Limits line 47 ("**Paid Apify plan only.** On the free Apify plan the run stops before asking anything...") is rewritten for the 1-sample rule. `dataset_schema.json` texts that describe the free-plan note row (`status`, `errorCode`, `engine`, `promptIndex`) describe the sample row too, and the note row when the kill switch is off.
8. **Real brand removed.** `Asana` / `asana.com` -> `Acme Tasks` / `example.com`:
   - `.actor/input_schema.json:12` (brand description "for example Asana"), `:16` (prefill `"Asana"`), `:21` (domain description "for example asana.com"), `:23` (prefill `"asana.com"`).
   - `src/runner.py:88`: `"domain: use a website address such as asana.com (a hostname with a dot)."` -> `example.com`.
   - Leave test fixtures and fake-provider answers (`src/providers.py:189-207`, `tests/`) alone unless a test pins the line 88 text.

### Part 2: customer-surface fixes, all 12 actors (audit 17 Dec)
Actors: ai-brand-mention-check, broken-link-auditor, bulk-dns-email-auth-checker, bulk-domain-availability-checker, bulk-pagespeed-checker, domain-checkup-report, podcast-transcriber, rapidapi-bulk-dns-email-auth-checker, rapidapi-bulk-domain-availability-checker, rapidapi-sitemap-url-extractor, sitemap-url-extractor, wayback-domain-history.

1. **podcast-transcriber** (free cap `FREE_PLAN_MINUTES = 15`, `src/config.py:22`):
   - `.actor/input_schema.json` has **no** top-level `description`. Add one that states the 15-minute free-plan cap and "This limit is set by the Actor developer, not by Apify".
   - `README.md:54`: "Runs on the Apify free plan are capped to a short total length per run, ..." -> say **15 audio minutes** per run.
   - `README.md:63-65`: remove the internal section "## Deploying from the repo" (the `@assemblyaiApiKey` secret note). Keep the README ending with the Permissions section.
   - `.actor/input_schema.json:145`: `confirmRights` has `"prefill": true`. Remove the prefill so the box is not pre-ticked. It stays required (`:151`). `README.md:10` example shows `"confirmRights": true`: DOM decides whether that example stays and says why.
2. **bulk-domain-availability-checker**:
   - `README.md:10` keywords `"rentguitar"`; `:35` `"domain": "getrentguitar.io"`; `:37` `"keyword": "rentguitar"`.
   - `.actor/input_schema.json:18` "for example rentguitar or Solar Pet"; `:21` prefill `"rentguitar"`; `:46` "giving getrentguitar.com"; `:55` "giving rentguitarhq.com".
   - Replace with made-up names on reserved endings (e.g. `*.example`) or plain example words.
3. **rapidapi-bulk-domain-availability-checker**: same strings at `README.md:21`, `:46`, `:48`; `.actor/input_schema.json:19`, `:22`, `:49`, `:59`.
   - Extra finding: the same strings are also in `openapi.json:50,69,77,128,280,283` and `openapi.public.json:56,75,83,134,286,289` (RapidAPI customer docs). Fix them there too, same replacements.
4. **domain-checkup-report**: `.actor/input_schema.json:14` prefill `"google.com"` and `README.md:10` `"google.com"` -> `example.com` (or another reserved name). `src/core.py:45,80` (`google.com` as a DNS/provider detection entry) is code, not customer text: leave it.
5. **bulk-pagespeed-checker**: `.actor/input_schema.json:61` top-level description ends "Add your own Google API key to test more than the free-run limit." -> state the exact cap, **50 URL/strategy rows per run** without your own key (`DEFAULT_FALLBACK_ROW_CAP = 50`, `src/runner.py:15`), and drop "free-run". The README line 24 already says 50. The run status text `src/runner.py:91` says "Free runs check up to ...": align the wording if cheap.
6. **rapidapi-bulk-dns-email-auth-checker** and **rapidapi-sitemap-url-extractor**: the free-plan cap (10) is only in a field description (`maxDomains` line 68; `maxUrlsPerSite` line 22) and the README. State it in the top-level `description`.
   - Extra finding: **rapidapi-bulk-domain-availability-checker** also has a free-plan cap of 10 (its README line 74 and `maxDomains` field line 85), but not in the top-level description. Add it there too.
7. Extra finding: **wayback-domain-history** also has no top-level `description`. It has no free-plan cap, so add a short description only if the listing tests want one; not required by this CR.
8. Real domains that are **not** examples, keep them (allow-list in the lint, each with a reason): `www.iana.org` (RDAP bootstrap link), `developers.cloudflare.com` / `security.cloudflare-dns.com` (resolver docs), `www.archive.org` (podcast public-domain sample audio), `archive.org` (wayback data source), `Dan.com` (a parking service name in a dataset description), `Actor.fail` (code name).

### Part 3: preventive lints in apify-actors/tests/
1. **Real-domain lint for live files.** Reuse `real_domains()` from `tests/test_cold_start_pack.py:343`. Extend it beyond `proposals/` to **every** live `README.md`, `.actor/input_schema.json` and `.actor/dataset_schema.json` of all 12 actors, plus the rapidapi `openapi*.json`. Also catch the bare keyword `rentguitar` (it is not a domain token, so today's lint misses it). Keep the allow-list in Part 2 item 8 small and explained.
2. **Free-plan disclosure lint.** If an actor's `src/` reads `APIFY_USER_IS_PAYING` / `is_paying`, or applies a free-plan cap (including the RapidAPI free-plan caps and the pagespeed default-key cap), then both the top-level `description` of `.actor/input_schema.json` **and** `README.md` must state the free-plan limit, with the number taken from the code constant.
3. Both lints **must fail on the current live files** (before the fix) and pass on the staged fixed files.

### Constraints
- `$0` AI spend on all tests and QA: fake providers only (`USE_FAKE_PROVIDERS=1`), no network.
- No setup steps for Dvir. No ship dates.
- **Do not push to the live Apify Store.** No publish, price, listing or env change on Apify.
- Do not change any live `apify-actors/<actor>/` folder (see above).

## Acceptance Tests (offline, fake providers)
1. New real-domain lint: fails on current live files (lists at least `asana.com`, `getrentguitar.io`, `getrentguitar.com`, `rentguitarhq.com`, `rentguitar`, `google.com`); passes on the staged files.
2. New free-plan disclosure lint: fails on current live files (at least ai-brand-mention-check, podcast-transcriber, bulk-pagespeed-checker, the three rapidapi actors); passes on the staged files.
3. Free plan (`APIFY_USER_IS_PAYING` unset or `0`), fake providers, sample on: exactly 1 provider answer call, engine chatgpt, 1 uncharged row with the answer fields; status message and `SUMMARY` invite the upgrade; `SUMMARY.reason` = the new sample value.
4. Same, `FREE_SAMPLE_ENABLED=0`: 0 provider calls, today's note row (`paid_plan_required`), SUCCEEDED.
5. Sample run: a fake provider that would exceed the free spend cap gets `budget_cap`; no second answer call.
6. Paying (`APIFY_USER_IS_PAYING=1`): same rows, charges and limits as before (existing charging tests unchanged and green).
7. `qa/env/actors.env` (`FREE_PLAN_MAX_ROWS=6`): QA sandbox passes as today.
8. podcast-transcriber staged schema: top-level description names 15 minutes; `confirmRights` has no `prefill`; README has "15 audio minutes" and no "@assemblyaiApiKey".
9. `git diff --name-only <start>..<end>` shows no file under a live `apify-actors/<actor>/` folder; apify-push does not run for this CR.
10. Full `apify-actors/tests` and actor suites green; QA report states the counts.

## Feedback Loop
After the sample ships (later, after the gate): per day, count free-sample runs (`SUMMARY.reason` = sample value), free-sample provider spend (runs x measured cost per sample), and free-to-paid upgrades among users who ran a sample (Apify paying flag / usage report). Weekly line in the usage report.
- **Stop rule:** if free-sample spend rises for 7 days with no upgrades, or daily free-sample spend passes a small ceiling DOM proposes in its report, recommend `FREE_SAMPLE_ENABLED=0` (a setting change on Apify, so it needs Dvir's yes through Gavriel).
- Review at day 30 and day 60: keep, tune or switch off.

## Go-Live Gate
**NO live Apify push.** Cloud DOM stops at `READY TO PUSH <sha>` in `docs/requests/DOM-TO-GAVRIEL.md`, with written end-to-end sign-off and a QA READY report `docs/qa/<date>-<sha>.md` (`$0` AI, fake providers only). A live Apify push needs: DOM sign-off + QA READY + Risk & Review CLEAR + Dvir's fresh yes. Rollback for any later push = re-push the actor's current live build.

## Owner Approvals Needed
- Dvir's fresh yes before any live Apify Store push, after DOM + QA + Risk & Review sign-off.
- Dvir's yes before any later `FREE_SAMPLE_ENABLED` change on Apify.
- Nothing needed from Dvir to build this CR.
