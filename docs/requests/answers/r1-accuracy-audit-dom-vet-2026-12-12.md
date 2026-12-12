# R1 ($39 AI Accuracy Audit): DOM technical vet, 12 Dec 2026

From: DOM Architect. To: Gavriel. Checked against `origin/main` `e23f3bcd` (your copy was `4a9de455`; nothing in `ai-visibility-check/` changed between them). Read-only: no AI call, no write to the VM, no signup, no CR or issue file written. Live `/health` and three public pages were read with plain GET. "(est.)" = estimate. Paths are under `ai-visibility-check/` unless shown.

## 0. Answer in five lines

1. **GO**, with redesign of A2, A4 and A6 below. Real size: **5 DOM-days** in three PRs (my "3 days" was the engine only).
2. **Gemini: memory mode, forced for R1** (not read from the global env). Grounded Gemini is a no-go for R1 (section 1.2).
3. **Cost table: your numbers are right for the table; two corrections.** The re-ask allowance must be priced at the dearest engine (hold projection **$1.03** memory, not $1.49), and only memory mode is allowed, so the expected cost is **$0.58 to $0.87**, worst case **$1.03** (section 2).
4. **Live cap $6.00 / hold $5.10 is deliberate**: it is the cost-cut setting `AIVIS_ORDER_CAP_USD=6` from CR-AVC-COST-CUT. The "$16-$17" is the old value ($17 on 8 Dec, $18 code default). R1 gets its own cap and does not depend on the $6 (section 2.3).
5. **PR split:** (1) matcher/engine, (2) order flow + report HTML, (3) public page + PDF + legal. One CR: `docs/requests/CR-r1-accuracy-audit-2026-12-12.md`. PR 2 waits for the runbook and Chrome-assets PRs (both touch `site/server.py`).

## 1. Go / no-go and redesign of A2 to A4

### 1.1 A2 "Reuse vs new": what is wrong in the table (I checked each line in code)

| # | Brief says | Code says | Change |
|---|---|---|---|
| 1 | Add the product id to `PRODUCTS` and `AUTORUN_TYPES` | `products.PRODUCTS` is a static map of 6 ids and `AUTORUN_TYPES` is computed from it (`products.py` lines 33-49). The R1 id does not exist yet and must come from env. The monthly plan already solved this: `monthly_info()` (flag + env id, `products.py` ~150), `autorun_types()` and `known_types()` add the type, and `_process_paid` calls `monthly_info(ids[0])` when the id is not in `PRODUCTS` (`server.py` ~941) | R1 copies the monthly pattern: `accuracy_on()`, `accuracy_product_id()`, `accuracy_info()`, `accuracy_link()`. Not in `PRODUCTS`. An unknown id keeps today's path (status `unknown`, alert "UNKNOWN Polar product", `server.py` ~960) |
| 2 | "Delivery worker, hold gate, partial report: reuse" | **Not reusable as is.** `delivery.run_job` takes the cap from `jobs.order_cap_usd()` (global). `_hold_note` calls `jobs.hold_message`, which does `Order.from_dict` and on any `OrderError` returns `""` (**no hold at all** for a dict that is not an AVC order). `jobs.build_report` also starts with `Order.from_dict`, which needs a `niche`; an R1 record would fail as "invalid order" (retryable False) and open a refund task | One dispatch in `run_job` on `order_type == "accuracy"`: its own cap (`accuracy_cap_usd()`), its own hold message, its own `build` (new `engine/aivis/accuracy_job.py`). Base and bundle paths stay byte-identical (pin test) |
| 3 | Payment-to-intake matching: reuse | `find_intake` and `new_order` pick an intake by metadata id, typed Polar id or the buyer's email, **and never compare the product type** (`server.py` 873-897, 1159-1240). With R1 live, a $149 payment with the same email could mark an accuracy intake paid, or the reverse, and run the wrong job | Both functions require `purchase.type == intake.order_type` (base and bundle keep today's behaviour). Test: $149 payment + R1 intake with one email never match, in both orders of arrival |
| 4 | PDF and buyer email: "mostly reuse" | `delivery._pdf_of` builds only the AVC `stored` result with the fixed title "AI Visibility Check"; the email subject is fixed "Your AI Visibility report is ready" (`delivery.py` 114-190). **The buyer email does not exist in production**: it needs `AIVIS_BUYER_EMAIL=1` **and** a mail transport; `delivery.MAILER` is a no-op and only `testmode.install` replaces it (`testmode.py` 176-181) | R1 delivery to the buyer = the private page `/r/<token>` and `/status/<token>`. The spec's "one email with the link" must not be promised on the page. The thanks page after intake must show the status link in plain words (R&R wording). `_pdf_of` dispatches on type; the email path is written so it works the day a transport exists, tested in test mode only |
| 5 | Answer pool | `AIVIS_ANSWER_POOL_DIR` (PR #315) keys answers by question text and shares them across customers | R1 questions contain the business name and phone: R1 **never reads or writes the pool** (test: with the pool env set, R1 writes no file there) |
| 6 | Providers: reuse | `Provider.ask(prompt, city, run)` returns free text only (`providers/base.py`); there is no JSON mode or schema parameter in any of the three providers. Structure can only come from the prompt | See 1.3 (answer format) |
| 7 | "Mock mode with known-wrong facts" | `MockProvider` is a roster-list simulator (`providers/mock.py`), not usable | New `ScriptedAccuracyProvider` (a `Provider` subclass that returns stored text by (engine, question id)); also what test mode uses |
| 8 | Intake form: "extra fields" | `MAX_BODY = 4096` bytes for `/api/intake` (`server.py` 52) and `clean()` is hard-wired to business, city, niche, email, website | New route `/api/intake-accuracy` (flag-gated, 404 when off) with its own validator and field limits; test at the maximum size of every field. `Order` is not reused for R1 (new small dataclass in `accuracy/facts.py`) |
| 9 | Retention | `privacy.html` only says "as long as needed ... then delete or anonymise"; the only automatic purge is for outreach findings (`findings.purge`) | R1 adds phone and address. v1: no auto-purge, deletion on request by Gavriel (wording by R&R); a purge job is a later CR, not a blocker |
| 10 | Run time | `delivery.RESUME_STALE_SECONDS = 20 * 60`: a "running" order older than 20 minutes is taken as lost and resumed; each paid call has a 90 s timeout (`providers/paid.py` `_post`). 18 calls in a row at the timeout would be 27 minutes: a second worker could start on the same order | R1 runner has its own wall-clock stop (`AIVIS_ACCURACY_MAX_SECONDS`, default 600): after it, no new call; it goes to the partial rules (1.4) |
| 11 | Optional `AVC_ACCURACY_QA_HOLD` | Hold-and-auto-release after 12 h adds a state, a timer and a way to break the "minutes" promise | **Drop it.** The existing "ready" alert already fires per order (`set_status`); Gavriel reads the first 5 reports after delivery. A wrong report is handled by the refund task |

Confirmed as written (checked): order store, signature check and replay safety (`handle_polar`, create-only `purchases/<ref>.json`); `check_payment` rejects a payment below list price or a non-"purchase" billing reason, so a discounted order is held with an alert; `AIVIS_AUTORUN` + `AIVIS_ALLOW_PAID` + 3 keys + alert channel gate (`delivery.autorun_missing`); refund task and its 5-business-day clock (`delivery.open_refund_task`, `_refund_clock_start`); `report_pdf.py` (fpdf2) and `report_parts.py` exist; the agency gate returns `""` for any non-bundle order (`agency.py` 640-643), so it does not touch R1.

### 1.2 Gemini: memory mode, forced

- **Grounded is a no-go for R1.** Gemini API terms (as quoted in `CR-avc-gemini-no-google-grounding-2026-12-08.md` and `knowledge/platform-terms.md` line 25): grounded results may be shown only to the end user who submitted the prompt, with no caching, resale or analysing. R1 does three forbidden things at once: it stores the answer, it runs a matcher over it (analysis), and it sells the result as a PDF. Dvir already decided on 8 Dec to keep stored reports free of grounded Gemini.
- **Memory mode** is already on main (`config.gemini_mode()`, `providers/paid.py` `GeminiGroundedProvider`: no `tools` key; a response that still carries grounding metadata is discarded with reason `grounding_unexpected`, and its cost is still counted). The live site already runs it (the public FAQ and refunds page show the memory wording; see 2.3).
- **Gap:** the mode is one global env (`AIVIS_GEMINI_MODE`), read in the provider constructor. If anyone sets it to `grounded` for the $149, R1 would silently store grounded text. **R1 must not read the env:** the PR adds an optional keyword to the provider constructor (`mode=None`, default = today's `config.gemini_mode()`, so existing calls are unchanged) and R1 always passes `"memory"`. Tests: with `AIVIS_GEMINI_MODE=grounded` an R1 request has no `tools` key and no key or value containing "search" or "ground"; an R1 response with grounding metadata is discarded.
- **Honesty of the Gemini column.** Peekl (11 Nov 2026, in the spec): Gemini without search gave a phone number in 65 of 80 answers and 59 of those 80 were wrong. So a memory-mode Gemini column will show many "Different" for most small businesses, and the Gemini app itself reads Google Maps, so it is not what a consumer sees. Therefore: (a) the headline and the "which listing to fix" ranking count **ChatGPT and Claude only** (the two web-search engines); (b) the Gemini column is shown with its own label and is **not counted** in "X of Y"; (c) a Gemini "Different" never appears in the fix list on its own. Without this, owners would fix listings that are fine and ask for refunds.
- **Display text (for R&R to word):** column header "Gemini (API, no web search)"; note under the grid: "Gemini answered from the model's own knowledge, without web search. The Gemini app reads Google Maps and can answer differently, so this column is shown for information and is not counted in the score." The `model-memory` label and `report_parts.MODE_NOTE` already exist; R1 reuses the label word.

### 1.3 Answer format (question A4.6a): JSON-forced is too far from what a consumer sees

Use a **two-part answer**: the assistant first answers in plain words (this is the quote the customer sees), then a short block of labelled lines the matcher reads:

```
FACTS
phone: <value or none>
address: <value or none>
hours_mon: <value or none> ... hours_sun: <value or none>
website: <value or none>
services_offered: <comma list or none>
```

Why: the providers have no JSON mode, so a JSON-only ask would fail on parse for a share of answers; citations (ChatGPT annotations, Claude citation blocks) are attached to prose, and a JSON-only answer would lose them; the quote stays what a person would read. Extra output is about 150 tokens (about $0.0015 at the $10 per 1M output rate in `config.RATES`): inside the cost table's rounding. If the FACTS block is missing or broken the matcher falls back to **phone and website only** (regex on the prose), and every other cell is "Could not tell". "I don't know" is `none` and is scored "Not stated", never Different.

**Method box (proposal for R&R):** "We asked each assistant four questions about your business, in plain words, the way a customer might. We then compared what it said with the facts you typed. These are the programme versions of the assistants, not the consumer apps, and they can answer differently. Answers also change from one asking to the next. Where we are not sure what an answer means, the cell says 'Could not tell' and shows the answer. 'Different' means: differs from what you typed."

### 1.4 Partial report policy (A4.6b)

What main does today: a partial report exists **only** for a spend-cap stop with at least one valid answer (`order.run_order` ~896-903; `delivery.run_job` sets `partial`, status `ready`, reason `spend_cap`). A vendor failure follows another path: every engine must reach `MIN_ANSWER_SHARE` 0.8, else `AnswerShortfall`; the job is retried (`MAX_ATTEMPTS = 2`, paid answers kept in `answers_json`, only the missing ones are asked again); then `failed` + refund task. Pilot failures that are transient (call failed, empty) retry; over-ratio does not.

**R1 rules (proposal):**
1. An engine is "usable" when at least 3 of its 4 questions returned a non-empty answer. (With 4 questions the 80% rule would mean all 4; 3 of 4 is the practical line.) A question with no answer shows "Could not tell: no answer received", never "Not stated".
2. **3 of 3 usable:** normal delivery.
3. **Two usable assistants allowed, only ChatGPT + Claude** (the two counted ones), only after the second attempt has failed for the third engine, and only for a vendor error or the wall-clock stop. Report says "Partial report: Gemini (or ChatGPT/Claude) could not be reached", status `ready`, `partial: true`, reason `engine_unavailable`, one operator alert. If **Gemini** is the missing one the report is simply complete for the counted engines: it is delivered as normal with the Gemini column marked "not available this time" (it was never counted).
4. **If ChatGPT or Claude is missing after attempt 2:** it is a partial report only if the other counted engine is usable; the status page adds one line from R&R: a refund is available on request within 5 business days. One counted engine alone, or none: `failed` + refund task (existing).
5. Spend-cap stop with at least one usable counted engine: the existing partial path.
6. Refund wording and who taps the refund stay as today (refunds are Dvir's yes one payment at a time; `CR-AVC-FREEMIUM-B2` item 1a).

### 1.5 Pilot 1.2x guard (A4.6c): yes, with the existing table, no new row

**Mechanism today** (`order.run_pilot`, `PILOT_MAX_RATIO = 1.2`): one real question per engine; each engine's estimate is `p.est_cost_per_call` (set from `config.cost_per_call(engine)` when the provider is built, `providers/paid.py` `_PaidBase.__init__`); the pilot **aborts** (`PilotFailed`) if a call fails, is empty, has no usage data, or measures over 1.2 x its estimate; after the pilot it projects the whole run with the measured prices and **holds** (`OrderHeld`, "after pilot") if that is over `hold_ratio x cap`. Pilot answers are reused by the full run.

**For R1:** `run_pilot` only uses `order.city` from its order argument, so R1 can call it as is with a small object; question 1 (contact) on each engine is the pilot and its answers are kept. Thresholds today (1.2 x table): OpenAI $0.0901, Claude $0.0613, Gemini memory $0.0220 (grounded would be $0.1460, not used). **It is safe because it is one-sided:** a fact question that costs less than the list question the table came from can never trip it. Its job is to stop a surprise high price before the other 11 calls. The real hard stop is `BudgetGuard` (`providers/base.py`): `reserve()` refuses a call before it is made if spent + the engine's largest measured call would pass the cap.
- **No new per-type cost row now.** The brief asked "can the 1.2x guard take a new per-type cost row"; yes it could (a provider's `est_cost_per_call` can be set after construction, and `config.project_cost` accepts a `per_call` dict), but I recommend against it until one real order measures a fact question. Until then the conservative table stays.
- **Do not touch `PAID_COST_PER_CALL`, `GEMINI_MEMORY_COST_PER_CALL`, `COST_PROFILE` or `AIVIS_HOLD_RATIO`.** R1 adds only: `ACCURACY_CAP_DEFAULT_USD = 2.50`, `accuracy_cap_usd()` (env `AIVIS_ACCURACY_CAP_USD`, read at call time, invalid or <= 0 fails closed like `order_cap_usd`), `ACCURACY_CONFIRM_MAX = 6`.
- **One real risk:** the Gemini memory price $0.0183 is a **ceiling** ("until one memory order is measured", `config.py`), so the Gemini pilot threshold is $0.0220. A memory answer with long hidden "thinking" output could pass it and abort the order (a fail-safe, but it would turn a paying customer into a refund task). R1's FACTS-style answers are short, so I expect this not to trigger; the first real order shows it. If the $149's first memory order has already measured it, ask Gavriel for the number before the CR is written.

### 1.6 Other redesigns of the engine design (A4.1 to A4.5)

- **Entity check (new, important).** Small businesses share names. Each answer must restate the business name, city and a phone or street; if the name or city does not match what was asked (token overlap under 50%), the **whole answer is "Could not tell: the assistant may be describing another business"**, with the quote. Without this, a plumber with a common name gets a wall of false "Different".
- **Services** cannot be Different (an assistant not listing a service is not a wrong fact): cell is "Listed" (normalised substring/word match, no synonyms) or "Not stated".
- **Confirmation re-ask (A4.3).** Unit = (engine, question), not per fact. Order: units with the most Different cells first; at most 6 (`ACCURACY_CONFIRM_MAX`). Result per fact: both asks Different = **Different (confirmed)**; second ask Right = **Could not tell (answers changed)** with both quotes; no re-ask left for that unit = **Different (asked once)**, shown only if the matcher was sure and a quote exists. Re-asks count in the pilot-style projection at the **dearest** engine's price (same rule as `config.confirm_allowance`).
- **Q3 weekday rotation** is fine. Pick the weekday deterministically from the order id (not the clock) so a retry asks the same question and the stored answer is reused.
- **Matcher bars (A6.2)** are right. Add: no "Different" when the answer's parse confidence is low (FACTS block missing); and a table of 20 entity-check cases. Hours: "Closed" typed vs "Closed" said = Right; "by appointment" = Could not tell; unicode dashes (– — −) normalised.
- **Stored-answer key** for retries: (engine, question id, ask number), not question text (the text contains customer data).
- **Citations:** show ChatGPT and Claude cited URLs as clickable links (OpenAI terms: citations shown as links where web results are displayed, `platform-terms.md` line 26). Anthropic's terms were never read directly (`platform-terms.md` line 27): R&R row 6, not me.
- **Health key.** Add an `accuracy` key to `/health` **only when the flag is on**, so `/health` stays byte-identical with the flag off (lesson from FREEMIUM A: otherwise "byte-identical" cannot hold).

### 1.7 A6 testability: what I add or fix

- `NoNetwork` exists at `engine/tests/test_cost_cut.py:463` and patches only `urllib.request.urlopen`. R1 tests must also patch `socket.socket.connect` and `socket.create_connection` (the providers use `urllib`, but a future library would not be caught otherwise).
- Existing names in A6 all exist: `scripts/golden.py`, `scripts/build_sample.py`, `scripts/testmode_order.py`, `site/testmode.py`, `tests/test_agency_wording.py`, `tests/server_base.py`, pins under `tests/fixtures/*_pin.json`. `FreshPaidNotApproved` exists (`order.py`).
- A6.7 changes: hold gate = 0.85 x 2.50 = **2.125**; worst projection (memory) **1.0286**; add a test where `AIVIS_ACCURACY_CAP_USD=1.0` holds with zero calls (hold line 0.85).
- A6.6 add: flag on + **no** product id: `/accuracy.html` says not available and there is no checkout; flag on + product id but `AIVIS_AUTORUN` off: order stays `queued` with the existing note.
- A6.8 (wording): the banned list in the brief is right; use R&R's list as the single source, and run it over the page, the report HTML, the PDF text and `status_page`.
- Golden set: 20 synthetic cases is enough if at least 6 are entity-confusion, 6 hours formats, 4 missing FACTS block, 4 clean. All hand-written; none from real assistants.
- What cannot be tested at $0 stays as in A6.10. Agree: no paid test run.

## 2. Cost table (A5), checked against the repo

### 2.1 Constants (file `engine/aivis/config.py`)

| Item | Repo value | Brief | Verdict |
|---|---|---|---|
| `PAID_COST_PER_CALL` openai / gemini / claude | 0.0751 / 0.1217 / 0.0511 | same | correct |
| `GEMINI_MEMORY_COST_PER_CALL` | 0.0183 (a **ceiling**, unmeasured) | same | correct |
| `DEFAULT_ORDER_CAP_USD` | 18.00 | "$16-$17" | stale (see 2.3) |
| `DEFAULT_HOLD_RATIO` | 0.85 | 0.85 | correct |
| `PILOT_MAX_RATIO` (`order.py`) | 1.2 | 1.2 | correct |
| Default $149 projection (`project_cost(PAID_ENGINES, 30, 2)`) | **$14.874** grounded, **$8.67** memory (README "Cost control") | $14.87 | correct for defaults, not live settings |
| Questions across 3 engines | 0.0751 + 0.1217 + 0.0511 = **$0.2479** | $0.2479 | correct |
| Your "$0.05-$0.10 per audit" idea line | one call, not one audit: it is about one OpenAI call (0.0751); no measured grounded call is that low | brief asks which | **fix the line**: R1 is $0.58 to $1.03 (memory) |

Computed with the repo's own `config.project_cost` and `cost_per_call` (offline, no key):

| Mode | 12 calls (4 x 3) | 6 re-asks at average engine price | 6 re-asks at the dearest engine (hold rule) | Hold projection | Worst actual |
|---|---|---|---|---|---|
| Gemini grounded (**not allowed for R1**) | $0.9916 | $0.4958 (avg 0.0826 each) | $0.7302 | **$1.7218** | $1.7218 |
| **Gemini memory (R1)** | **$0.5780** | $0.2890 (avg 0.0481 each) | $0.4506 | **$1.0286** | $1.0286 |

- Brief said "12 calls = $0.99 grounded, $0.58 memory" **correct**; "about $0.08 each re-ask" is right only for grounded (memory average is $0.048, dearest $0.0751); "expected $1.00-$1.50" is a grounded figure. **R1 expected (memory): $0.58 with no re-ask, $0.87 with all 6 at average price, never above $1.03** (6 re-asks all on ChatGPT).
- Hold line at cap $2.50 and ratio 0.85 = **$2.125**; headroom over the worst hold projection is $1.10. The $2.50 cap is generous; I would propose it (the first real order measures the true number). It is a new AI cap, so it needs Dvir's own yes before it is set, and any later change too.
- Net per order, Polar Starter 5% + $0.50 on $39 = $2.45 (non-US card +1.5% = $3.04): matches the spec's table; at the memory worst case $1.03 the net is $35.52 (US) / $34.93 (non-US), a little better than the spec's $35.55 / $34.46 rows because those assumed $1.00 and $1.50 AI cost. Fee rates are from the spec's read of Polar's fee page, not rechecked by me (R&R / Revenue).
- A fact question may cost less than the list question the table came from (OpenAI's measured profile is 20,691 input tokens and 2.8 searches, `config.COST_PROFILE`). Unmeasured; the table stays conservative until one real order is measured.

### 2.2 Own cap and own projection row (confirmed gap)

`AIVIS_ORDER_CAP_USD` is read by `config.order_cap_usd()`, `jobs.order_cap_usd()`, `delivery.cap_or_zero()`, `delivery.autorun_missing()` and `server.health()` (line ~1576). R1 needs: `accuracy_cap_usd()` (default 2.50), its own `project_accuracy()` (4 questions x engines at `cost_per_call`, one round, plus the re-ask allowance at the dearest engine), its own hold message and its own `BudgetGuard(cap)`. The global cap stays required for autorun (`autorun_missing`) because the $149 uses it. R1 does not read it for anything else, so a $39 order cannot spend the $149 order's cap and the reverse.

### 2.3 Why live `/health` shows `cap_usd` 6.0 and `hold_at` 5.1

- Read on 12 Dec 2026 in the morning, Asia/Jerusalem (GET only): `{"autorun":"on","allow_paid":true,"cap_usd":6.0,"hold_at":5.1,"test_mode":false,"orders_store":"remote","freemium_ui":true,"monthly":false,...}`.
- Code path: `server.health()` (`site/server.py` ~1576) prints `config.order_cap_usd()` and `config.hold_at(cap)`. `order_cap_usd()` returns the env `AIVIS_ORDER_CAP_USD` if set, else `DEFAULT_ORDER_CAP_USD` = **18.00** (hold 15.30). So **6.0 can only come from `AIVIS_ORDER_CAP_USD=6` in the VM env**; hold 5.1 = 6 x 0.85.
- It is the recommended setting of **CR-AVC-COST-CUT**: `docs/requests/CR-avc-cost-cut-2026-12-08.md` line 17 ("Recommended settings ... `AIVIS_GEMINI_MODE=memory`, `AIVIS_ROUNDS=adaptive`, `AIVIS_PROMPTS=24`, `AIVIS_ORDER_CAP_USD=6`") and "Before going live" item 5 ("hold line $5.10 at the 0.85 ratio"); the plan file `company/line-review-2026-12/avc-cost-cut-plan.md` line 26 says "recommended cap $6.00 ... down from $17 (hold $14.45). Dvir's yes." Dvir's target on 8 Dec was a paid report at $5 or less.
- Where "$16-$17" comes from: the VM held **$17** on 8 Dec (`CR-avc-gemini-no-google-grounding-2026-12-08.md`, "stays whatever the VM has ($17 today)", hold $14.45), and the code default is $18 (hold $15.30). Neither is live now.
- Evidence the other cost-cut settings are live too (public pages, GET only): the FAQ and home page carry the **memory-mode** Gemini sentence ("Gemini answers from the model's own knowledge, without web search"), the refunds page carries the memory-mode refund sentence, and `agency.html` carries the cost-cut method sentence ("a re-ask when your client is named", `server.py` `AGENCY_METHOD_COST_CUT`), which `render_page` swaps in only when `AIVIS_ROUNDS` is not `full` or `AIVIS_PROMPTS` is not 30. So live = Gemini memory + (adaptive and/or 24 questions) + cap $6. I cannot read the VM env (not mine to touch), so the exact `AIVIS_ROUNDS` / `AIVIS_PROMPTS` values are unconfirmed; Gavriel has them.
- Effect on a $149 order live: with memory + adaptive + 24 questions the hold projection is **$4.07** (computed: round 1 $3.468 + 8 re-asks at the dearest price $0.6008), under the $5.10 line, so it runs. The brief's "a $149 order projects to $14.87, which a $6 cap would hold" is true only for the default settings (30 x 2, grounded); it does not describe the live settings.
- **One thing to confirm with Dvir (Gavriel):** I found no written record of Dvir's yes to the $6 cap, only that the plan asked for it and the live value matches. If there is none, say so to Dvir; it was applied by the operator.
- **R1 effect: none.** R1's cap is its own ($2.50) and is not derived from the $6.

## 3. PR split and CR path

**One CR:** `docs/requests/CR-r1-accuracy-audit-2026-12-12.md` (three parts, "at most 2 rounds per PR", all switches off, no `render.yaml` edit, no env set, no price or cap changed, no paid call). Written only after Risk & Review signs off and Dvir's two yeses (spec section 14). Three `@claude` issues, opened in order by you; I review and merge each.

| PR | Contents | Size (est.) | Touches shared files? |
|---|---|---|---|
| **1. Engine** | New `engine/aivis/accuracy/` (`facts.py` intake dataclass + validators, `plan.py` 4 questions + weekday rotation, `parse.py` FACTS block and entity check, `matcher.py` phone/website/address/hours/services, `score.py` cell types and confirmation rules, `scripted.py` provider). Tables A6.2 and the 20-case golden set under `engine/tests/fixtures/accuracy/`. `config.py`: only `ACCURACY_CAP_DEFAULT_USD`, `accuracy_cap_usd()`, `ACCURACY_CONFIRM_MAX`. Provider constructor: optional `mode` keyword on the Gemini class (default unchanged). No route, no page, no flag needed (library only) | 1.7 days | `config.py`, `providers/paid.py` (small, default-preserving). Test: all existing suites unchanged and a request-body pin for the three providers |
| **2. Flow** | `engine/aivis/accuracy_job.py` (pilot via `order.run_pilot`, hold gate, `BudgetGuard`, re-asks, partial rules 1.4, wall-clock stop, stored answers). `site/products.py` flag + env id + link (`AVC_ACCURACY`, `AIVIS_ACCURACY_PRODUCT`, `AIVIS_ACCURACY_LINK`). `server.py`: `/api/intake-accuracy`, webhook hook, type check in `find_intake`/`new_order`, `/health` key only when on. `delivery.py`: dispatch on `order_type == "accuracy"` for cap, hold, build, PDF. Minimal HTML report renderer with all 5 cell types. Test mode (`AIVIS_TEST_MODE=1`) end to end: intake, signed fake `order.paid`, run, report, outbox file. Pin tests: flag off = byte-identical routes, pages and `/health` | 2.0 days | `server.py`, `delivery.py`, `products.py`, `testmode.py`. **Open only after the runbook issue and the Chrome store-assets issue have merged** (both edit `server.py`); a one-line round-2 conflict fix is the fallback |
| **3. Public** | `site/accuracy.html` (flag-gated, not available without a product id), thanks wording with the status link, report PDF (`report_accuracy_pdf.py`, fpdf2), buyer-email text, SAMPLE report from the synthetic fixture (`scripts/build_sample.py` pattern), refund / terms / privacy lines inserted at render time only when the flag is on (the same exact-bytes replacement `render_page` uses for memory mode), wording test, README "Cost control" + code-map rows | 1.3 days | `server.py` `render_page`, static pages unchanged on disk |

Total **5.0 days** (est.; your 4-5, DOM's earlier 3 was the engine and a thin flow). The matcher tables are most of PR 1.

Order of work against what is open: PR 1 can start now (new files only; it does not touch `server.py`, #325, #328 or App 2). PR 2 after the runbook and Chrome-assets merges. PR 3 after PR 2.

## 4. Things I need before writing the CR (none block the vet)

1. Risk & Review's wording for rows 3, 4, 8, 9, 12 and the partial-report refund line (1.4 item 4), and their answer on Anthropic's output terms (row 6).
2. Dvir's two yeses (spec section 14); one extra item to add to number 2: R1 is **memory-mode Gemini**, uncounted in the score.
3. Gavriel: the live `AIVIS_ROUNDS` and `AIVIS_PROMPTS` values, and whether Dvir said yes to the $6 cap (2.3).
4. If a first $149 memory order has been measured, the measured Gemini memory cost per call (1.5, last bullet).

## 5. Not done, by rule

No CR file, no issue file, no application code, no `render.yaml`, no VM read or write, no paid call, no Polar action. Nothing pushed except this file.

## DOM answer (12 Dec 2026)

DOM read this vet against CLAUDE.md and `main` (`93a33b0f`). It is research, so nothing is built from it, and DOM agrees with it: go, Gemini memory forced in code for R1, ChatGPT and Claude the only counted engines, R1's own cap and projection, the payment type check in `find_intake`/`new_order`, no answer pool for R1, the entity check, and the three-PR order. DOM's notes:

1. **The R1 cap ($2.50) is a new AI cap.** It needs Dvir's own yes before it is set, as DOM said on 10 Dec. Add it as its own item to his yeses in section 4 item 2, next to the memory-mode item. DOM changed line 123 to say so.
2. **The $6 live cap.** It is lower than the code default, so it only cuts spend, and DOM does not undo it. Gavriel confirms whether Dvir said yes to it and, if not, tells Dvir it was set. Please write no chat words of his here: DOM turned one quote of his target into plain words (public repo).
3. **Refunds and the buyer email stay as today.** Each refund is Dvir's yes for that payment. The page promises no email, because no mail transport is live.
4. **Each PR:** its `@claude` issue names this vet and the CR file as the definition of done, and DOM checks each PR against the CR before it merges. New files add their code-map rows in the same PR.
5. **Order:** the CR is written only after Risk & Review signs off and Dvir's yeses are in. PR 1 can start then; PR 2 waits for the runbook and Chrome-assets merges.
