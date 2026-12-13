Status: done

# CR-avc-paid-quality-r3-2026-12-08: AVC paid report quality, round 3 (from the first real paid run)

Status: Dvir approved the paid test and asked for these fixes before real customers (via Gavriel, 8 Dec 2026). Code only. No deploy. No paid engine call, in the PR or in tests (CI blocks sockets). Open ONE PR to main; do not push to main. **At most 2 rounds.** **This PR changes no env, flag, cap, hold ratio, price, cost constant or host setting.** `AIVIS_ORDER_CAP_USD` stays as set on the host; `PAID_COST_PER_CALL` and `COST_PROFILE` in `engine/aivis/config.py` are not edited here (see "Cost" below).

Who: DOM Architect, via Gavriel. Builds on main (`ai-visibility-check/`).

## Why

The first real paid order went through the real intake and the signed webhook: ORD-261208-70d1ab (Kizeban Dental, Raleigh NC, dentist). Result: `ready`, not partial, 180 calls, $14.8739 spent against a $14.322 projection (+3.9%), 41 minutes. The report works, but four things would embarrass us in front of a paying customer. Root causes below come from the stored answers, the order log, the order store history and the VM container log, not from guesses; each item says what is proven and what is inferred.

The run's data is attached so every test can replay it at $0 (see "Fixtures"). Do not call any engine to test anything.

## Fixtures (already in this folder, copy them to the test fixtures)

Folder `docs/requests/CR-avc-paid-quality-r3-2026-12-08.assets/`:

- `raleigh-r3-answers.json`: the 180 stored answers of the run (provider, model, prompt, intent, repeat, text, citations, usage). 60 OpenAI, 60 Gemini, 60 Claude (14 of them blank).
- `raleigh-r3-order-log.json`: the order log of the run (per-call usage and cost, projection, pilot, hold).
- `raleigh-r3-name-labels.json`: hand-labelled strings for the 282 names the run could not match to the NPI register: `junk` (152, never a business), `real` (92, keep), `trim` (11, the business is inside the string), `split` (3, several businesses in one string), `either` (24, judgement calls: keeping or dropping both pass).

Copy them to `engine/tests/fixtures/golden/r3/` (new folder) in the PR, and add the case `raleigh-dental-r3` to the golden set for these tests only. Keep the existing `raleigh-dental` case and its pinned numbers exactly as they are. Tests must replay with `find_mentions(text, roster_names=[])` (no register, no network) and stored answers; they must not need the NPI register.

## R3-1. Names that are not businesses (customer-visible)

**What the customer sees.** The report says "named 443 other businesses" and has a section "Could not confirm; check these yourself" with 282 names. At least 152 of those 282 are not businesses: "Choosing one", "Front tooth", "Knocked-out tooth", "Monday–Friday", "Saturday–Sunday", "Overview", "Details", "Notes", "Timing", "Locations", "Insurance rarely covers whitening", "Ways to pay less", "Downtown Raleigh", "Southeast Raleigh", "Healthgrades", "Yelp", "WebMD", "Molar", "Premolar", "Top picks", "Raleigh, NC", "December 31, 2026", product names ("Opalescence Pro", "Zoom! Whitening"), advice sentences. The 161 register-matched names are fine. So the headline is inflated by about a third and the unconfirmed list looks careless.

**Root cause (proven).** `engine/aivis/parse.py`:
- `_extract` (line 53) takes every bold string and every bullet or numbered line as a candidate, and calls any of them a business name.
- `find_mentions` (line 242) keeps a candidate that does not match the register after one test only: `tidy_candidate` (line 112). That function is a deny-list of shapes (phone, price, street, hours with a digit, ratings, advice-start words, plural role words). Everything it does not recognise passes, and an unverified name that passes is counted.
- Measured on the run: **152 of 152 labelled junk strings pass `tidy_candidate` today.** The deny-list has no rule for: section headings written as a short Title Case phrase ("Overview", "Details", "Timing"); body parts and procedures ("Front tooth", "Molar", "IV sedation", "Bone grafting"); day or date words without a digit after them (the `HOURS` pattern at line 107 needs a digit, so "Monday–Friday" and "Saturday–Sunday" pass); neighbourhoods, areas, road names and "Raleigh, NC"; review and directory sites (Yelp, Healthgrades, WebMD, ThreeBestRated); product and brand names; sentences with a name inside ("Night & Day Dental for a weekday evening").
- `score.other_businesses` (`engine/aivis/score.py` line 127) counts every distinct label, verified or not, and `report_parts.summary` (line 102) prints `len(others)` as the headline. The "could not confirm" section prints all unverified labels.

**Change.** Make the filter stricter by shape, not by a longer list of known bad words:
1. An unverified candidate (one with no register match) counts as a business only if it passes a positive test as well as the existing deny-list. Positive test, any of: it contains a business or trade word for the niche (the niche word lists already exist: `niches.py`; plus suffixes such as DDS, DMD, PLLC, PA, Orthodontics, Endodontics, Dentistry, Dental, Smiles, Clinic, Associates, Group, Studio, Center), or it is `Dr./Drs. <Name>` (a practitioner), or it is a proper name of 2+ capitalised words that is attributed to an address, phone, rating or website in the same list item. Judgement calls are allowed (`either`), but see the numbers below.
2. A new deny step runs first for all candidates, register-matched or not: day names and day ranges, months and dates, areas and road names (a place name with no business word), review and directory sites (`sources.DIRECTORIES` and `sources.REVIEWS` hosts and their names: Yelp, Healthgrades, WebMD, Google, Facebook, ThreeBestRated, Dentistry.com and so on), body parts and procedure words, a name that is only a trade or service phrase ("IV sedation", "Same-day crowns"), a candidate that is a sentence (verb or "for/to/on" tail), money and percent strings, and product brands listed in a small `PRODUCT_BRANDS` set (whitening products at least).
3. Trim before you count: a candidate with a trailing "for a weekday evening", "in Chapel Hill", "on Louisburg Road", ", 27607", ", Olde Raleigh" or a possessive tail keeps the business part only; "A / B" and "A, B & C Dental" split into two or more names when each side is a business. The `trim` and `split` maps in the labels file are the expected results.
4. A name that fails the positive test is dropped from the count, the headline and the list, not moved to a different list. (An optional private count in the order log, `dropped_candidates`, is fine and recommended: the number only, no names.)
5. Keep `tidy_candidate` and `find_mentions` signatures. The same filter feeds the HTML table, the PDF, `score.competitors`, the findings and the question rows, because they all read `other_businesses`.

**Acceptance (replay of `raleigh-r3-answers.json` with an empty register):**
- A1. None of the 152 `junk` strings is produced as a counted name. Zero, not "few".
- A2. At least 95% of the 92 `real` strings are still produced (87 or more). All 11 `trim` strings come out as their mapped name. All 3 `split` strings come out as their mapped names.
- A3. `either` strings may go either way; the test accepts both.
- A4. The existing golden cases keep their pinned numbers exactly (`raleigh-dental`, `raleigh-zero-mentions`, `raleigh-blank-engine`, `phoenix-hvac-often`, `synthetic-dental-often`) unless a change comes from a label that is clearly not a business, in which case the case's pin is updated in the same PR with the reason in the test.
- A5. The register-matched names are never dropped by the new positive test (a register match overrides it), but a register-matched day, area or site name is still not a business: add a test for one such name (use a stored register name that happens to equal an area).
- A6. The summary, HTML, PDF, findings and the "could not confirm" section all show the same count; this is an existing test (`test_report_accuracy`), keep it passing.
- A7. A new test per category (heading, body part, day range, area, directory site, product, sentence-with-name, trim, split) with 3 or more examples each from the labels file.

## R3-2. Claude answered 46 of 60

**What the customer sees.** "14 answers came back empty and were not counted." Claude's row reads 0/46. That is honest, but it is a quarter of one engine's answers missing.

**Root cause (proven in part, one step inferred).**
- `engine/aivis/providers/paid.py` line 112: `max_tokens` is fixed at **1024** for Claude, with web search on (`max_uses` is 2, `config.py` line 33).
- All 14 blank answers have `text == ""` and **1,082 to 1,153 output tokens** (`usage.output_tokens`); the 46 good Claude answers have a median of 1,015 and a maximum of 1,090. The limit is 1,024 but the usage reads higher, so Claude's output count includes more than the visible text (the search queries and tool blocks; inferred from these numbers). The model spends the whole budget before it writes any final text. 27 of the 46 non-blank Claude answers also used 1,000 or more output tokens, and 8 of the 46 end without a full stop (cut mid-sentence), so some "good" answers are truncated too. OpenAI's median is 585 tokens and Gemini's 2,330 (its limit is different), so only Claude is boxed in.
- The provider code reads only `type == "text"` blocks (lines 116-119), so a response made only of search blocks gives `""` and is stored as a blank answer, with the cost settled (14 blanks cost $0.833, 5.6% of the order).
- **Not a refusal, not a timeout, not an HTTP error:** all 180 calls returned `ok` in the log (`reasons: {"ok": 180}`); a timeout would raise and be retried.
- **Retrying the same call would mostly fail.** The blanks are tied to the question, not random: of the 8 questions that had any blank, 6 were blank in both repeats, and the repeated calls have identical input and output token counts (10 of 30 question pairs). A plain retry costs about $0.06 and would most likely return the same blank.
- Inferred, not proven: the code never stores `stop_reason`, so we cannot show "max_tokens" directly. This PR stores it so the next run proves it.

**Change.**
1. Store the response shape on every Claude answer in `usage` (names and numbers only, never text): `stop_reason`, and `block_types` (a list such as `["server_tool_use","web_search_tool_result","text"]`). Add them to the order log per call. Do the same for OpenAI and Gemini where the response has a finish reason (`finish_reason`/`status`), as one extra string.
2. Raise Claude's limit: `config.CLAUDE_MAX_TOKENS` default **2048**, override with env `AIVIS_CLAUDE_MAX_TOKENS` (a whole number from 1024 to 4096; anything else falls back to 2048). The paid provider uses it for the first call.
3. One retry, only for a Claude call that came back with no text **and** `stop_reason == "max_tokens"` (or a missing stop reason with no text): same prompt, `max_tokens` doubled up to 4096. Rules:
   - the retry goes through the same `BudgetGuard.reserve` and `settle`, so it counts against the order cap and a cap stop still produces the partial report;
   - at most 10% of the engine's planned answers per order (6 for a 60-answer engine); beyond that, a blank stays blank;
   - a retry is not made at all when the remaining cap room is less than 2x that engine's `projected()` cost;
   - the retried answer replaces the blank in the records and keeps its repeat index; both calls are in the order log's `usage.calls` with a `retry: true` flag on the second. `new_calls` counts both.
   - no retry for any other engine.
4. Add `blank_by_engine` (count and share per engine) to the order log. When any engine's blank share is over 10% of its planned answers, send one operator alert through the existing alert path (order id, engine name and numbers only). Do not change when an order is held or delivered. (Today `jobs.check_quality`, `engine/aivis/jobs.py` line 66, counts blank records as answered, so a 23%-blank engine passes the 80% rule; leave it, because failing a paid order after the money is spent is worse than delivering with a disclosed gap. The alert is the new safety net.)

**Acceptance (fake HTTP opener, no network):**
- B1. A fake Claude response with only search blocks and `stop_reason: "max_tokens"` is a blank answer with `stop_reason` and `block_types` stored; with a text block, a normal answer.
- B2. The request body sent by the provider carries `max_tokens` 2048 by default, the env value when valid, 2048 when invalid.
- B3. A blank with `max_tokens` is retried once at doubled `max_tokens`; the retried text replaces the blank; both calls are logged; the settled cost is the sum.
- B4. No retry in these cases: empty text with a stop reason other than `max_tokens` (for example `end_turn`: log it only); the 10% retry budget is used up; the cap room is short; any OpenAI or Gemini answer.
- B5. A cap hit during a retry still returns the partial report path (existing behaviour) and never exceeds the cap; add one test.
- B6. Replay of `raleigh-r3-answers.json`: `blank_by_engine` for Claude is 14 of 60 (23%), the alert is sent once with numbers only, the report text is unchanged for this fixture.
- B7. Order log fields `stop_reason`, `block_types`, `retry` exist in the golden pins for new runs only; stored golden answers without them still load.

## R3-3. The advice is generic

**What the customer sees.** Three fixes: "give each service its own page", "claim your listing on yelp.com, healthgrades.com, reddit.com", "earn real mentions". They would read the same for any dentist with a 0 score.

**Root cause (proven).** `engine/aivis/reasons.py` `build_findings` (line 66) is a fixed set of templates keyed on three inputs only: the cited-domain type mix (`_source_fixes`, line 24), the buyer's website signals, and the score band. For this run:
- No website was given (`website_line` is empty, `signals` is None), so all three website fixes (robots, schema, city text) are skipped; the report does not say it skipped them or why.
- The evidence base is thin: `evidence.unresolved` is **1,276** Gemini redirect links and only **707** resolved citations (OpenAI and Claude), because `sources.MAX_LOOKUPS` is 25 (line 13). The "82% practice websites" line is therefore not about Gemini at all, and the report does not say so.
- `sources.REVIEWS` (line 19) includes `reddit.com`, so the listing fix tells a dentist to "claim and complete your listing on reddit.com". `dentistsranked.com` (11 cites) is classed as a practice website, not a directory.
- `build_findings` never uses what the run knows best: who was named instead and how often (top share 20%), which questions and question types had the most competitors and no answer naming the business (all seven intents are 0), the per-engine zero (0/46, 0/60, 0/60), and which sites AI cited most for those questions. The "443" in the third fix is the inflated count of R3-1.

**Change (no AI call; all from the stored run):**
1. Keep the existing fixes and their evidence grades, but add up to two run-specific findings, ahead of the generic ones, each with an "Observed:" line that has numbers from this run:
   - a "who AI names instead" finding: the top 3 cleaned competitor names with their share of answers, and the one site type (practice site, review site, directory) AI cited most in the answers that named them, with the count. No competitor is named unless it passed R3-1.
   - a "where you are missing" finding: the 2 question types (intents) with the most answers that named other businesses and none that named this one, with one example question for each, using the existing `question_rows` data.
2. When the score band is under 20 and no website was given, add one finding that says plainly: we did not read your website; add it on the order or reply to the report email and the next check will include the website checks. Never invent a website problem.
3. Fix source classes: remove `reddit.com` from the hosts a fix tells the buyer to "claim"; list it only as "also cited". Move the ranking and listing aggregators found in this run (`dentistsranked.com`, `threebestrated.com`, `expertise.com` already listed) into `DIRECTORIES`.
4. Add one honest line under "Where AI got its picks" when more than 25% of citations could not be resolved: "N of M cited sources could not be read (Gemini redirect links); this list covers the rest." Do not raise `MAX_LOOKUPS` and do not add any lookup in this PR (the Gemini grounding question is open with Dvir).
5. Findings stay at 5 or fewer, every one with an "Observed:" line, no site named that the run did not cite, no promise of a ranking.

**Acceptance (replay of `raleigh-r3-answers.json`):**
- C1. The findings include the top competitor's cleaned name and its share, and one question-type finding with a real question text from the run.
- C2. No finding says "claim ... reddit.com"; `dentistsranked.com` has type `directory`.
- C3. With no website given and a score under 20, one finding states the website was not read; with a website the sentence is absent.
- C4. The unresolved-sources line appears for this fixture (1,276 of 1,983) and not for a fixture where it is under 25%.
- C5. Every finding has an "Observed:" line; none names a host that is not in `evidence.domains`; count is 5 or fewer.
- C6. A report where the business is named in every answer (`keep_it_up`) is unchanged.

## R3-4. "event worker error: RuntimeError" and the failed-write risk

**What was seen.** About half a second after the run started, the container log printed `event worker error: RuntimeError`. The order ran fine.

**Root cause (proven from the code and the order store history; the HTTP status is inferred).** It is **not** TRACK (#285 does not touch this path; TRACK's own errors are `track flush failed` and `ref hit not logged`, see R3-5). It is the Polar webhook event worker, which has been in `site/server.py` since #124:
- `_event_loop` (line 949) logs `event worker error: <type>` when `run_event` raises. `run_event` (line 917) catches its own failures and logs `event failed`, so the only line that can raise out of it is the last one, **line 945**: `store.put(f"events/{eid}.json", {"status": "done", ...}, overwrite=True)`, which sits outside the `try`. Only `event worker error` was printed, not `event failed`, which matches line 945.
- `Store.put` (line 404-414) raises `RuntimeError("orders store write failed (<status>)")` on any status other than 200/201, and for an overwrite it treats 409 and 422 as errors too. It has no retry. The orders store is the GitHub contents API, and GitHub answers 409 when two commits to the same branch race. At that second the delivery worker was writing `orders/ORD-261208-70d1ab.json` (status `running`, commit 12:46:18 UTC). The status code itself is not logged, so this is the most likely status, not a proven one.
- The store history confirms the effect: the event record was created (claimed) at 12:46:05 UTC and set to `done` only at **13:05:14 UTC**, 19 minutes later, after two further commits at 13:05:12 and 13:05:14. That is the 10-minute maintenance pass (`retry_events`, line 960) taking the stale claim (`EVENT_CLAIM_TTL` 900 s) and re-running it. The re-run is safe: the purchase record was already `done`, so it answered `duplicate` and started nothing twice.
- Harmless here, but the same missing retry is a real risk in the money path. `site/delivery.py` line 453: `except Exception as e: set_status(store, oid, "failed", alert, "publish/run error " + type(e).__name__, ...)`. If the same kind of write error hits `store.put_text` when publishing the finished report (line 432), a paid, finished $14 run is marked **failed** (a refund task is opened) and, on this path, the paid answers are not kept (`_keep_answers` is only called in the other except branches), so the next attempt pays again.

**Change.**
1. `Store.put` and `Store.put_text` (remote): retry 409, 422 (overwrite only) and 5xx/429 up to 4 attempts with short waits (0.3, 0.6, 1.2 s plus jitter), re-reading the file's sha before each overwrite attempt; create-only writes keep returning False on 409/422 as today. The final error message keeps the status number (`orders store write failed (409)`), which is not a secret.
2. `_event_loop` logs the status number from the exception text and the event id's first 8 characters: `event worker error: RuntimeError (store write 409)`. No payload, no email.
3. `run_event`: put the final `done` write inside its own `try`; on failure retry once, then log `event done-marker failed` and leave the record claimed for `retry_events` (the existing safety net).
4. `delivery.py` publish step: write the paid `answers.json` to the private store (`_keep_answers`) **before** publishing the report files, and in the `except Exception` branch keep the answers too (so a publish failure never throws away paid answers). A store error while publishing must not open a refund task on the first occurrence: set the order to `queued` with a plain note and let `resume_orders` retry (the existing attempt and spend limits still apply and the kept answers mean the retry asks nothing new).
5. Do not change `EVENT_CLAIM_TTL`, `MAX_EVENT_TRIES` or the claim rules.

**Acceptance (fake `http_call`, no network):**
- D1. A fake store that answers 409 twice and then 200 on an overwrite succeeds on the third attempt, re-reading the sha each time; 409 on a create-only write returns False without retry.
- D2. A fake store that fails every write raises `RuntimeError` with the status in the text after 4 attempts.
- D3. `run_event` with a failing `done` write does not raise out of the worker; the record stays claimed; a second `run_event` returns `duplicate` and starts nothing.
- D4. A publish-time write error after a successful paid run leaves the order `queued` (not `failed`), no refund task, the paid answers stored, and the retry makes zero engine calls (fake providers assert that).
- D5. The worker log line includes the status and no email, payload or token.

## R3-5. TRACK counters cannot be written on the VM (found while investigating; do this first)

**What was seen (read-only, VM container log, 8 Dec after 15:30 IST).** The container (uid 10001, `avc`) logs `track flush failed: OperationalError` (10 times) and `ref hit not logged: PermissionError` (2 times) as soon as `AVC_TRACK=1` is on. `/app/site/data` is `drwxrwxr-x root root`: the app user cannot write there. TRACK's sqlite file (`track.py` line 15 and 34, `DB_NAME`) and `ref-hits.jsonl` (`refs.py` line 45) are written under `DATA` (`server.py` line 44, `site/data`), and `track.data_dir` points at it (`server.py` line 74). The only writable, persistent place in the container is the `/data` volume. So no visit or click is being counted, and the next outreach batch would run blind. `/health` is fine, so nothing else shows it.

**Change.** One new env var `AVC_RUN_DIR`: a writable folder for the files the server creates at run time (`track.sqlite3`, `ref-hits.jsonl`, `free-checks/`, anything else it writes under `site/data`). Default is today's `site/data`, so nothing changes where it is unset. Read-only data (`markets/`, `answer-index/`) stays in `site/data`. When the folder cannot be written, log one line at startup with the folder name only (`run dir not writable`) and `/health` adds `"run_dir_writable": false`. Document in README and `.env.example` (commented). The host side (not part of the PR; Gavriel does it): create the folder on the volume owned by uid 10001, set `AVC_RUN_DIR=/data/run` in the VM `.env`, recreate the container.

**Acceptance:** E1. With `AVC_RUN_DIR` set to a temp folder, a counted event writes the sqlite file and the ref-hit line there, and nothing under `site/data`. E2. Unset: unchanged paths. E3. A read-only folder: no crash, one startup log line, `run_dir_writable` false in `/health`, requests still served. E4. The privacy tests of TRACK keep passing (counts only).

## Cost (no change to caps or constants in this PR)

Numbers from this run (`raleigh-r3-order-log.json`):

| | per call, measured | per call, in `config.py` | 60 calls, measured | 60 calls, config |
|---|---|---|---|---|
| OpenAI | $0.0751 | $0.0637 | $4.507 | $3.822 |
| Gemini | $0.1217 | $0.1247 | $7.301 | $7.482 |
| Claude | $0.0511 | $0.0503 | $3.066 | $3.018 |
| Total | | | **$14.874** | $14.322 |

- OpenAI is under-estimated by 18%. The pilot projection ($12.75 from 3 calls) was 14% under the real total. The hold check uses the config constants ($14.322), which pass the $14.45 hold (cap $17) by $0.13.
- **Do not edit the constants in this PR.** If they were re-measured today, the projection would be about $14.9 to $15.2, over the $14.45 hold, and every order would be held at the $17 cap. That is a cap decision for Dvir (for example cap $18, hold $15.30 at the default ratio), taken by Gavriel on the host, after this PR. Say so in the PR text.
- R3-2 adds, at most: +$0.010 per Claude call that now uses its extra tokens (up to 41 of 60 calls: +$0.41), plus up to 6 retries at about $0.07 (+$0.42). Worst case +$0.85 per order; expected +$0.3 to +$0.5. From $14.87 that is $15.2 to $15.7, under a $17 cap. The 14 blanks already cost $0.83 and bought nothing, so most of the extra buys back answers that were paid for and thrown away.
- R3-1, R3-3, R3-4 and R3-5 add no paid call.

## Out of scope (do not touch)

Prompts and questions; engines or models; `AIVIS_ORDER_CAP_USD`, `AIVIS_HOLD_RATIO`, `AIVIS_AUTORUN`, `AIVIS_ALLOW_PAID`, `mode.env`; prices; Polar; the buyer email (`AIVIS_BUYER_EMAIL`, stays off); the Gemini grounding display question; the free-check engine's own name list (`providers/free_search.py`, `names.py`); FREEMIUM and FINDING code paths; any run-time of the 41-minute order (a later CR); the free sample report.

## Conflicts and order

- `site/server.py` is touched in three small places: `Store.put`/`put_text` (about lines 390-480), `run_event`/`_event_loop` (about lines 917-957) and the `DATA` and `health()` lines. CR-AVC-FINDING (#289) is merged. CR-AVC-FREEMIUM part A (docs/requests/CR-avc-freemium-a-2026-12-08.md) will touch `POST /api/check`, `app.js`, `index.html` and the free-check result in `server.py`; those hunks do not overlap. Merge this one first, then rebase FREEMIUM on it.
- The report engine files here (`parse.py`, `score.py`, `reasons.py`, `sources.py`, `report_parts.py`, `providers/paid.py`, `config.py`, `jobs.py`) are not touched by FREEMIUM A or FINDING.

## Tests and CI

- Every new test runs offline with fakes; no socket, no engine key, no register download. Existing suites stay green (`ai-visibility-check/tests`, `ai-visibility-check/engine/tests`, Python 3.12).
- Replay tests use `raleigh-r3-answers.json` and `raleigh-r3-name-labels.json` only.
- Update `docs/internal/code-map.md` and the README for the new env vars (`AIVIS_CLAUDE_MAX_TOKENS`, `AVC_RUN_DIR`). Both are optional, defaults documented.

## PR text must say

What changed per item (R3-1 to R3-5), the five acceptance results with the numbers (junk produced 0 of 152, real kept N of 92, Claude blank 14 of 60 in the replay, and so on), that no env, cap, constant or host setting was changed, and that the cost constants are deliberately untouched with the numbers above.

## DOM answer (8 Dec 2026)

Who builds: the `@claude` Action, from an issue that links this file, the same way TRACK (#283) and FINDING (#287) were built. That run opens the one PR this contract asks for. DOM does not build it on `main`, so nobody builds it twice. No conflict with the founder rules: no domain money, no cap or constant edited, no deploy, no paid call in tests. Raising Claude's `max_tokens` and the retry add up to about $0.85 to a paid order once deployed; that is an AVC running cost under the $17 order cap Dvir already set, and the deploy itself still needs his yes.

One gap, and DOM's resolution:
1. **A1 (zero junk) can be met by copying the labels into the code.** 17 of the 152 `junk` strings contain a business word that passes the positive test ("Best Dedicated Emergency Clinic", "Cosmetic Dentistry & Smile Makeovers", "Dental & Hygiene Schools", "Endodontists", "Lead Dentist", "Student Clinic", "The Dental Market", "Top-Rated Endodontists in Raleigh", "Dr. Laurie Chapman uses 3D iTero digital scanners", "Ultradent Boost", "Waterlase® laser dentistry" and others). DOM's choice: the filter drops them by shape (a "Best/Top/Top-Rated" heading prefix, a plural trade or role word with no proper name, a "Dr. <Name>" followed by a verb, a generic "<trade> <noun>" with no proper name), and product brands go in `PRODUCT_BRANDS`. No other string from the labels file may appear as a literal in `parse.py`; add a test that checks this. A junk string that no shape rule can catch without dropping a `real` one ("The Dental Market" is the likely one) may move to `either`. The PR names each move and gives the reason; at most 3.
2. Order inside the PR: R3-5 first, as the contract says. Merge this PR before FREEMIUM part A rebases.

Host steps after merge (Gavriel, with Dvir's yes): `AVC_RUN_DIR=/data/run` on the VM, the folder owned by uid 10001, then recreate the container. Any cap change (the $18 / $15.30 idea in "Cost") is Dvir's own decision and is not part of this PR.
