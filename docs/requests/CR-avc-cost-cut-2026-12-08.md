Status: done

# CR-avc-cost-cut-2026-12-08: AVC paid report at $5 or less (CR-AVC-COST-CUT, two PRs)

Status: contract for Claude. Dvir's target (8 Dec 2026, via Gavriel): **at most $5 per paid report, measured, with no visible drop in quality.** The first real paid order, ORD-261208-70d1ab (Raleigh dentist, 30 questions x 2 repeats x 3 engines = 180 calls), cost **$14.87**: OpenAI $4.51, Gemini $7.30, Claude $3.07. Code, tests and copy only. **No deploy. No paid engine call anywhere. No network in tests** (CI blocks sockets). Open ONE PR per part, to main; do not push to main. **At most 2 rounds per PR.** **Every new behaviour is behind a config switch that defaults to today's behaviour. Do not set any env, cap, price, flag or host setting; the owner flips them.**

Who: DOM Architect, via Gavriel. Builds on main (`ai-visibility-check/`, engine in `engine/aivis`). Analysis with all numbers and sources: `/workspace/company/line-review-2026-12/avc-cost-cut-plan.md` (DOM box; the numbers this contract needs are repeated below).

## How this fits the two CRs already on main (read both; do not redo their work)

- **CR-AVC-GEMINI-MEMORY** (`CR-avc-gemini-no-google-grounding-2026-12-08.md`) already owns Gemini without Google Search: the switch `AIVIS_GEMINI_MODE=grounded|memory`, the memory cost row (`GEMINI_MEMORY_COST_PER_CALL = 0.0183`, a ceiling), the provider, the `model-memory` label and mode note, stored-answer mode matching, and the FAQ and `refunds.html` wording (render-time replacement). **This CR adds no Gemini switch, no provider change and does not touch the refunds page or the FAQ.** It only assumes `config.cost_per_call("gemini")` is mode-aware. If that CR is not on main when you start, do not build any of it: in tests set `AIVIS_COST_GEMINI=0.0183` (the existing override) where a test needs the memory price, and say so in the PR; after it merges the combined test uses `AIVIS_GEMINI_MODE=memory`.
- **CR-avc-paid-quality-r3** (issue #290) raises Claude's `max_tokens` to 2048 and adds one capped retry; its own cost section estimates **+$0.41 per 60 Claude calls plus up to 10% retries at about $0.07**. This CR's numbers are given both without and with that change. This CR does not touch the Claude class or any retry loop. r3 says "do not edit the cost constants"; this CR refreshes them after r3 as the first re-measure (the pilot's 1.2 ratio covers r3's +13% on Claude).
- Overlap is textual only: `config.py` and `order.py` (different functions). Whoever merges second rebases inside its 2 rounds; do not widen scope.

## Why

Measured split of the $14.87 (`usage` in the order log): Gemini's 442 Google Search queries at $14 per 1,000 are $6.19 (42% of the order). That is the GEMINI-MEMORY CR's job (about $8.7 per report after it). The second repeat round is half of everything left. All 30 questions are generic (none names the customer), so the same answers could also serve other customers in the same city and trade. To reach $5 for the first customer in a city and trade, three more things are needed: one round instead of two (this CR, adaptive), 24 questions instead of 30 (this CR, a switch), and, at volume only, reuse (Part 2).

**Recommended settings** (Gavriel flips them after Dvir's yes): `AIVIS_GEMINI_MODE=memory`, `AIVIS_ROUNDS=adaptive`, `AIVIS_PROMPTS=24`, `AIVIS_ORDER_CAP_USD=6`.
Measured-basis cost for a first customer in a city and trade (per-call: OpenAI 0.0751, Gemini memory 0.0183, Claude 0.0511; after r3 Claude about 0.0579 plus up to 2 retries at about 0.07):

| Setting | Round 1 | Hold projection (round 1 + 8 confirmation calls priced at the dearest engine) | Actual with 8 confirmation calls spread over the engines |
|---|---|---|---|
| 24 questions, today's Claude | $3.47 | $4.07 | $3.85 |
| 24 questions, after r3 | $3.63 (+$0.14 retries) | $4.23 | $4.17 |
| 30 questions, today's Claude (information) | $4.33 | $4.94 | $4.72 |
| 30 questions, after r3 (information; over $5 in the worst case) | $4.54 (+$0.21) | $5.14 | $5.14 |

So 30 questions fit under $5 only before r3; with r3, 24 questions is the setting that stays under $5 with room. Quality bars for it are in Tests.

## Decisions already made (do not change)

- Gemini stays in the paid report without Google Search (Dvir, 8 Dec 15:32): CR-AVC-GEMINI-MEMORY. OpenAI and Claude keep web search. Models unchanged (`gpt-6.2-sol`, `gemini-4-hydrogen`, `claude-sonnet-5-5`); cheaper tiers are prepared as data only.
- Same prompt generator and seed rule. Monthly plan stays $29 with the light re-check (`lean`, 20 x 1 x 3); it gets cheaper through the Gemini switch only.
- Cap and hold values are Dvir's; this CR only makes the code correct for new values and states the recommended ones.

## What exists today (build on it)

`config.py` (`PAID_COST_PER_CALL`, `COST_PROFILE`, `RATES_BY_MODEL`, `project_cost`, `usage_cost`, `order_cap_usd`, `hold_ratio`, `hold_at`), `order.py` (`TIERS = {"check": (30, 2), "lean": (20, 1), "free": ...}`, `tier()`, `plan_prompts`, `run_pilot`, `run_order`, `log["expected"] = n * r`, `MIN_ANSWER_SHARE`), `audit.run_audit(n_prompts, repeats, seeded, records_out)`, `score.score_audit` (Wilson), `report_pro.py` (Method footer, sample notice), `prompts.generate_prompts`, `engine/tests/test_cost_c1.py` and `test_cost_estimate_guard.py` (the price-back guard), `engine/tests/golden/`.

# PART 1: COST-1 (open after r3 (#290) and CR-AVC-GEMINI-MEMORY have merged; FREEMIUM A can run in parallel)

Why that order: all three rewrite parts of `config.py` and `order.py` (this one edits the very cost rows GEMINI-MEMORY adds a neighbour to), and building on merged code removes the rebase from the 2 rounds, the same rule the GEMINI-MEMORY CR set. If the owner prefers speed over a rebase, COST-1 may start in parallel with GEMINI-MEMORY (then use the `AIVIS_COST_GEMINI=0.0183` test fallback above).

## Build, all behind switches (env read at call time, like the existing `AIVIS_*`)

### 1. Measured price table (data, defaults behave as before)
Replace `PAID_COST_PER_CALL` and `COST_PROFILE` for the grounded rows with the **8 Dec measurement** (60 calls per engine, `order-log.json` of ORD-261208-70d1ab): openai 0.0751 (in 20,691, out 573, searches 2.8), gemini grounded 0.1217 (in 231, out 2,426, searches 7.37), claude 0.0511 (in 15,134, out 1,017, searches 1.07). Keep `AIVIS_COST_<ENGINE>` as the override; they must price back within 1% (existing guard). Leave the Gemini memory row to its CR. Defaults then project **60 x 0.2479 = $14.87** (was $14.32): update the pins that said 14.32 and list them in the PR. **Deploy warning for the PR text: with the old $17 cap the default projection ($14.87) is over the $14.45 hold line, so this PR must be deployed in the same step as the cap and switch changes (see "Before going live").**
Add rates for candidate models as **data only** in `RATES_BY_MODEL`, each with the official source URL and date 8 Dec 2026 in the comment: `gpt-6.1-terra` ($1.00 / $5.00, search $10 per 1,000; https://platform.openai.com/docs/pricing), `gpt-6-luna` ($0.10 / $0.50), `claude-haiku-5-5` ($0.10 / $0.50 for prompts up to 100,000 tokens, search $10 per 1,000; https://platform.claude.com/docs/en/about-claude/pricing), `gemini-3.5-flash-lite` ($0.30 / $2.50, grounding $14 per 1,000; https://ai.google.dev/gemini-api/docs/pricing). Do not add `gemini-3.8-flash` (its price doubles on 1 Jan 2027). Nothing selects them by default; `AIVIS_MODEL_*` can.

### 2. `AIVIS_ROUNDS` = `full` (default) | `single` | `adaptive`
- `full`: exactly today (`TIERS`, 2 rounds for `check`).
- `single`: 1 round for the `check` tier. `lean` is unchanged.
- `adaptive`: round 1 always (n questions x 1 x engines). Then a **confirmation round**: for each engine, the questions whose round-1 answer named the customer's business (the matching `score_audit` uses), re-asked once with `repeat=1`, in question order, round-robin across engines, **at most `AIVIS_CONFIRM_MAX` calls in total (default 8; whole number 0 to 30, else 8)**. Never re-ask a blank. The confirmation runs only if the projection that includes the full allowance (priced at the dearest engine's per-call cost) stays within the hold line and the cap; otherwise skip it and write `confirm_skipped: "hold"` in the order log.
- **The headline uses round 1 only**: "named in X of Y answers", the score, the by-engine and by-question tables and the range. Confirmation answers are stored with `round: 2`, are not counted in `total_answers` and not in the answer-share rule (`log["expected"]` and `MIN_ANSWER_SHARE` use the round-1 count n x 1 x engines), and appear as one separate line: "Asked again where you were named: named again in k of m." (omitted when m = 0). Reason: re-asking only where a business was named would bias its rate upward.
- Projection for `adaptive` = round 1 + `AIVIS_CONFIRM_MAX` calls at the dearest engine's cost, so the hold gate sees the worst case. The order log records `rounds`, `round1_calls`, `confirm_calls`, `confirm_max`, `confirm_skipped`.
- Keep the confirmation selection a pure function (suggested `select_confirmations(round1_records, is_customer, cap)`), so it is testable without providers.

### 3. `AIVIS_PROMPTS` (default 30; whole number 20 to 30, else 30)
Overrides the question count for the `check` tier. The generator draws sequentially, so a smaller n is exactly the first n questions of the 30 (verified for Raleigh dentist: the first 24 equal `generate_prompts(..., 24)`); add a test that fails if a generator change breaks that prefix property. The count used goes to the order log and the report's method line.

### 4. Method line says what was done, only when it differs from today
In `full` with 30 questions the report is byte-identical to main. Otherwise the Method footer (`report_pro.py` around lines 400-405) and the markdown report add one sentence built from the run record: "This report used N questions in 1 round per assistant, plus K re-asks where you were named; answers collected on <date>." No fixed "30" or "2 repeats" is printed by code.

### 5. Offline compare tool (`python -m aivis compare --baseline A.json --candidate B.json`)
Reads two stored answer sets (the anonymised baseline format or `answers.json`), no network, no keys. Over the businesses named in 5% or more of the baseline's counted answers it prints: mean and worst absolute difference in share (points), top-10 agreement (of 10), counted answers per engine. Exit code 0 always (it reports, a person decides). The same function is used by the tests. It is how the owner checks Gemini memory and any cheaper model after a paid comparison run.

### 6. Cap and hold stay config
No code assumes $17 or $14.45. Test: a $6.00 cap and ratio 0.85 give a hold line of $5.10; the recommended settings project $4.07 (24 questions, hold basis) and run; the default config (grounded, `full`, 30) projects $14.87 and is held with zero calls and zero spend.

### 7. Copy that would become false when `adaptive` or `AIVIS_PROMPTS` is on
Use the same render-time exact-bytes replacement mechanism as CR-AVC-GEMINI-MEMORY (`render_page()`), applied only when `AIVIS_ROUNDS != full` or `AIVIS_PROMPTS != 30`; with the defaults every page is byte-identical to main. If that mechanism is not on main yet, build the small helper once in a way that CR can reuse and say so in the PR.
- `site/agency.html:13` "Fixed questions, repeats and 95% ranges" becomes "Fixed questions, 95% ranges, and a re-ask when your client is named". **Public wording: needs Dvir's yes before the switch is flipped.**
- The frozen sample (`site/sample-report.html`, `.pdf`, `.png`, built by `scripts/build_sample.py`) says "A paid report asks 30 questions with 2 repeats per assistant, so its ranges are much tighter." and the home captions (`site/index.html:45`, `:60`, pinned in `tests/test_sample_raleigh.py:11`) say "3 AI assistants with live web search". The pdf and png cannot be replaced at render time, so **do not edit them here**. They are one open decision for Dvir together with the grounded Gemini rows already listed in the GEMINI-MEMORY CR: re-render the sample from one real order at the new settings (about $3.5 to $4.2 of AI cost, not the $8 that CR assumed; needs Dvir's yes). List both sentences in the PR text as part of that decision.
- Do not change `terms.html`, `more.html`, `reserve.html`, `report_parts.py:134`.

## Acceptance (PART 1)

1. **Defaults unchanged.** With none of the new env set: the order runs 180 calls, the report and every page are byte-identical to main for all golden cases (golden pins do not change), the projection is $14.87 +/- 0.05, and the existing tests pass except the pins that said 14.32 (listed).
2. **Recommended settings project at most $5.** With `AIVIS_GEMINI_MODE=memory` (or `AIVIS_COST_GEMINI=0.0183` if that CR is not merged), `AIVIS_ROUNDS=adaptive`, `AIVIS_PROMPTS=24`: round 1 = 72 calls, round-1 projection **$3.47 +/- 0.05**, hold projection including the full confirmation allowance **$4.07 +/- 0.05**; both <= $5.00. With `AIVIS_PROMPTS` unset (30) the same settings project $4.33 and $4.94 (information). Under `AIVIS_ORDER_CAP_USD=6` the recommended settings run; with the switches unset the same cap holds the order before any call (`OrderHeld`, zero calls, zero spend).
3. **Run tests with fake providers** priced from the measured table: a customer never named makes exactly 72 calls, 0 confirmation calls, spends $3.47 +/- 0.05; a customer named in 40 round-1 answers makes exactly 72 + 8 calls (round-robin: 3 OpenAI, 3 Gemini, 2 Claude), spends $3.85 +/- 0.05 and never more than the $4.07 projection; a customer named in 3 answers makes 72 + 3 calls; the headline "named in X of Y" equals the round-1 count (not the sum) and Y counts round 1 only; `confirm_skipped: "hold"` when the allowance would pass the hold line; blanks are never re-asked; `log["expected"]` is the round-1 count and a run with all round-1 answers present passes the 80% rule.
4. **Prefix property** (switch 3) and **count in the report** (switch 4).
5. **Quality replay on the baseline fixture** (see Tests).
6. **Method line**: identical bytes in `full` with 30; the sentence appears with the right numbers otherwise; no fixed "30" or "2 repeats" constant is printed by `engine/aivis`.
7. **Copy**: pages byte-identical with defaults (hash against main); with the switches on, the agency line is replaced; the sample files and captions are untouched.
8. `ruff` clean; all existing tests pass; run under `pytest --disable-socket` as in CI.

## Tests (new files `engine/tests/test_cost_cut.py`, `engine/tests/test_cost_cut_quality.py`, and one site test next to the existing site tests; replays and fakes only)

Copy `docs/requests/avc-cost-cut/raleigh-paid-180-anon.json` (anonymised copy of this order: per call engine, model, question, round, blank, named business ids, usage) to `engine/tests/fixtures/golden/raleigh-paid-180-anon.json`. Its `pins` block is the expected: 180 calls, 14 blank, 166 counted, 162 distinct named, total $14.8739 (openai 4.5069, gemini 7.3007, claude 3.0664). Add a leak guard like the golden set's (no business name, URL, token or order id).

- **T1 cost replay.** Price every call of the fixture with `usage_cost` and the fixture's rates: total within $0.01 of the pin, each engine within $0.01. Then price the designs from the fixture's per-call averages: `full` grounded $14.87, `single` grounded $7.44, `full` memory (0.0183) $8.67, `single` memory with 24 questions $3.47, each +/- $0.05.
- **T2 noise floor.** On the counted answers take the businesses named in 5% or more of answers (34 for 30 questions). Round 1 vs round 2 (two independent passes): mean absolute difference in share **<= 2.0 points** (measured 1.35) and worst **<= 5.0** (3.6); top-10 agreement **>= 7 of 10** (8). Same on the first 24 questions: mean <= 2.0 (measured 1.47), worst <= 5.0 (4.55), top-10 >= 7 (8).
- **T3 one round of 24 keeps the picture.** Round 1 of the first 24 questions vs both rounds of all 30 (same 34 businesses): mean gap **<= 1.8 points** (measured 1.31), worst **<= 5.0** (4.14), top-10 agreement **>= 8 of 10** (9). One round of 30 vs both rounds: mean <= 1.5 (0.67), worst <= 3.0 (1.81), top-10 >= 8 (10).
- **T4 the Gemini bar** (for the owner's comparison run; pinned so nobody moves it by accident). On the fixture, remove all Gemini answers (a stand-in for a memory Gemini that adds nothing): `compare` against all three engines gives mean gap about 2.2 points, worst about 8.9, top-10 about 7 of 10 (OpenAI + Claude, 30 x 2). A real memory-mode Gemini run must **beat** this bar; documented, not asserted against a live run.
- **T5 confirmation selection** (pure function) on the fixture's round-1 records with each of the 34 businesses (their `biz-NNN` ids) as the customer: calls = min(pairs named in round 1, 8), never a blank, round-robin across engines, deterministic order; the headline computed from round 1 only equals the round-1 share to 4 decimals every time.
- **T6 hold** (acceptance 2 and switch 6) and **T7 defaults byte-identical** (acceptance 1) across all golden cases.
- **T8 estimate guard**: the existing price-back test covers the refreshed rows within 1%.
- **T9 copy** (acceptance 7).
- **T10 no network, no paid call**: patch the provider HTTP openers to raise; fake providers only.

## Out of scope (PART 1)

Part 2. Turning any switch on. Cheaper model tiers as defaults. Gemini mode, provider, labels, FAQ and refunds wording (CR-AVC-GEMINI-MEMORY). Claude blanks, `max_tokens`, retries, the competitor name filter, the advice, the worker error (r3). The frozen sample and its captions (Dvir's decision, above). Free check and the findings lane. Polar, prices, the VM, Render.

## Before going live (not part of this PR; owner and operator steps, Dvir's yes first)

1. Merge COST-1 together with GEMINI-MEMORY and r3, and **deploy them in one step with the env change below** (the refreshed table makes the default projection $14.87, over the $14.45 hold at the $17 cap, so a deploy without the env change holds every order).
2. Dvir's yes on the public wording (agency line; the GEMINI-MEMORY copy; the sample decision).
3. One paid comparison run, **about $0.55** (30 Gemini calls in memory mode, the same Raleigh dentist questions as the baseline; range $0.34 to $0.90; needs Dvir's yes). `aivis compare` against the baseline's Gemini answers: the three-engine picture with the new Gemini answers must be at least as close to the baseline as removing Gemini (T4). If not, memory Gemini is not good enough for the default and the answer is a later search-context CR (Tavily, needs Dvir's yes).
4. One internal test order at the recommended settings (expect about $3.8 to $4.2; must be <= $5.00). If above, take reserve steps in order: a cheaper OpenAI model after its own compare (terra $1.55 for 30 calls, luna $0.91, Claude haiku $0.38; each needs Dvir's yes), then `AIVIS_PROMPTS=20`.
5. VM env, Gavriel's change: `AIVIS_GEMINI_MODE=memory`, `AIVIS_ROUNDS=adaptive`, `AIVIS_PROMPTS=24`, `AIVIS_ORDER_CAP_USD=6` (hold line $5.10 at the 0.85 ratio). Roll back by unsetting.

## PR description must include

The per-design cost table (T1), the T2 to T4 numbers, the list of updated pins, the diff of the Method line for the two cases, the deploy warning, and ruff and test counts.

# PART 2: COST-2, the answer pool (open after Part 1 and r3 are merged)

Business need: the 30 (or 24) questions never name the customer, so the second and later customers in the same city and trade can reuse the first one's answers and pay only for what is theirs (nothing today). **Upside only; the $5 target is met by Part 1.** At today's volume (0 paid orders) most customers will be first in their city and trade.

## Build (switches `AIVIS_ANSWER_POOL_DIR` default empty = off, `AIVIS_POOL_DAYS` default 7; 0 = off)

1. **Pool key**: engine, exact model id, mode (`web-search` or `model-memory`), question text, round, schema version. City and trade are inside the question text. Entry = stored answer text, citations as stored today, usage of the original call, collected-at timestamp. No customer data and no business name (the questions contain none).
2. **Never pool a Google-grounded answer** (mode `web-search` on the Gemini engine), whatever the switches say: storing and re-showing those is the exposure the GEMINI-MEMORY CR removes. Test: not written, not read.
3. **Read before ask** in `run_order` (paid, after the hold gate, before the pilot): for every (engine, question, round) with an entry no older than `AIVIS_POOL_DAYS`, seed it like `_load_stored` does (marked `reused`, re-parsed and re-scored with the current parser and this customer's name). Reused answers cost $0 and are not billed against the cap; the projection counts only the calls still to make (a fully pooled order projects $0 and still produces the report). Never reuse an entry older than the window, across engines, or across models or modes.
4. **Write after ask**: each new paid answer is written to the pool as it arrives (after the existing early-save), so a cap stop still pools what was paid for. Newer entries replace older; this code deletes nothing.
5. **Report**: show the answer date and, when answers were reused, "answers collected on <date> for businesses in your city and trade"; never imply they were made for this customer on that day. A monthly re-check never reuses the subscriber's own last month (30 days > the 7-day window).
6. **Freshness window**: 7 days to start. No day-to-day drift has been measured (the only repeat data is minutes apart). The window may go to 14 after a drift probe: OpenAI only, 30 calls, about $2.25, at about +7 and +14 days, compared with the baseline at the 1.35-point noise floor (needs Dvir's yes). Not part of this PR.
7. Optional brand probes (`AIVIS_BRAND_PROBES`, default 0): 2 extra questions naming the business, 1 round, 3 engines, never pooled, about $0.29 per customer; build only if the owner asks; tests only for the switch being off.
8. `order-log.json` records `pool_hits`, `pool_misses`, `pool_oldest_days`.

## Acceptance (PART 2)

- Pool off (default): byte-identical behaviour and zero file writes.
- Cold pool, window 7: the first customer pays all calls; a second customer (different business name, same city and trade, 3 days later by an injected clock) makes **0 engine calls** (fake providers that raise if asked), spends $0, and the report differs only in the business-specific scoring and the answer-date line.
- 8 days later (injected clock): all entries are stale; full cost again; stale entries are not deleted.
- A different model id, mode, question text or round never hits. A Gemini grounded answer is never written or read. Two orders for different cities never share an entry.
- A cap stop after 40 calls leaves exactly those 40 in the pool.
- No network, no paid call.

## Out of scope (PART 2)

A pool shared across hosts (VM and Render each have their own directory), expiry jobs, any change to the free check, turning the pool on.

## DOM answer (8 Dec 2026)

Who builds: the `@claude` Action, from one issue per part that links this file, as for TRACK, FINDING, round 3 (#290) and GEMINI-MEMORY. DOM does not build it on `main`, so nobody builds it twice. **Open the Part 1 issue only after the round-3 PR from #290 and the GEMINI-MEMORY PR have merged** (the order this file asks for; it removes the rebase from the 2 rounds). Open Part 2 only after Part 1 has merged.

No conflict with the founder rules: no domain money, no cap, price, flag or host setting changed, no deploy, no paid call in tests. AVC spend is not the $1,500 domain cap. The fixture is clean for this public repo (only `biz-NNN` ids, generic questions and usage; DOM checked). DOM re-ran T1 to T4 on the fixture: total $14.8739, and every measured number matches once the business set is defined as in gap 1.

Four gaps, and DOM's resolution:
1. **Which businesses `compare` measures.** The 5% set must come from the answers being compared as one whole, not from one side. `compare(baseline, candidate, keys_from=None)`: by default the set is the baseline's counted answers; tests may pass `keys_from`. T2 uses `keys_from` = both rounds of the questions in play: 30 questions gives 34 businesses, mean 1.35, worst 3.61, top-10 8; 24 questions gives **36** businesses (not 34), mean 1.47, worst 4.55, top-10 8. T3 and T4 use the 34 from all 180 calls (1.31 / 4.14 / 9; 0.67 / 1.81 / 10; no Gemini 2.17 / 8.95 / 7). The bars in Tests stay as written.
2. **Top-10 ties.** Rank by share, then by id, so the top 10 is deterministic.
3. **How `confirm_skipped: "hold"` is reached.** The start gate already prices round 1 plus the full allowance, so an order that passes it would always confirm. The confirmation check therefore uses **actual round-1 spend** plus the allowance at the dearest engine's per-call cost, against the hold line and the cap. The test reaches the skip with fake providers whose round-1 usage costs more than projected. An order held at the start is `OrderHeld` (zero calls), not `confirm_skipped`.
4. **Method line with no re-asks.** When K = 0 (or the mode is `single`), drop the "plus K re-asks where you were named" clause; never print "plus 0 re-asks".

Waiting for Dvir, each a separate yes, none now: the agency wording and the sample re-render (with GEMINI-MEMORY's copy), the about-$0.55 Gemini comparison run, the about-$4 internal test order, any cheaper model, the cap and env change on the VM (one step with the deploy), and in Part 2 the about-$2.25 drift probe.
