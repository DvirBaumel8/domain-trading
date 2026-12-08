# CR-avc-finding-2026-12-08: AVC outreach only with a real finding (CR-AVC-FINDING)

Status: Dvir approved the contract (via Gavriel, 8 Dec 2026 14:31 IST). Findings budget decided: about $3 to $4 a month (Dvir, via Gavriel, 8 Dec 2026 14:43 IST). Code only. No deploy, no send, no paid engine call, no network in tests (CI blocks sockets). Open ONE PR to main; do not push to main. **At most 2 rounds.** **No flag, env, cap, price or host setting is turned on or changed by this PR:** the new flag `AVC_FINDINGS` ships off.

Who: DOM Architect, via Gavriel. Builds on main (`ai-visibility-check/`).

Depends on: **CR-AVC-TRACK** (`docs/requests/CR-avc-track-2026-12-08.md`, issue #283) for the source-tag shape `email-<leadId>` (10 characters of `a-z2-7`) and its counters. If TRACK is not merged when you start, build against the tag shape written here and leave every counter call as a one-line no-op hook, with a test.

## Why

About 40 cold emails produced 0 replies. A message that states one true, checkable fact about the recipient's own business is a better test. A lead with no such fact gets no email.

## Decisions already made (do not change)

1. **OpenAI web-search path only. Gemini is never called on this path,** even when a Gemini key is present. Reason: Google's Gemini API Additional Terms (effective 23 Mar 2026) say grounded results may be shown only to the end user who submitted the prompt, and may not be cached, stored, analysed or resold. A stored finding that we email to a business owner, and a lead page for that owner, do not fit that reading. This is a reading of the terms, not legal advice.
2. **The per-lead finding comes from the free-check engine:** the same free-check providers, prompts, name parsing, register matching and free-check cost ledger (`engine/aivis/providers/free_search.py` `OpenAISearchProvider`, `engine/aivis/free_caps.py`, `engine/aivis/names.py`). Do not add a new provider and do not touch the paid report pipeline.
3. **A lead with no usable finding is never returned for email.**
4. **The email sentence is built by our code from a fixed template.** The model never writes free text that reaches an email or a page.
5. **Budget: about $3 to $4 a month** (decided). Code default `AVC_FINDINGS_MONTHLY_USD=4.00`, the top of that range. It sits inside the existing shared OpenAI free-check cap of $5 and leaves at least $1 of that cap for the public free check.
6. **No contact data.** AVC receives and stores no email address, person name or phone. The outreach routine holds those.

## What exists today (build on it)

- Free check: `FreeSearchProvider` tries `GeminiSearchProvider` first, then `OpenAISearchProvider`. Every provider call reserves and settles spend in the shared `free_caps.LEDGER` (monthly caps: Gemini $10, OpenAI $5; a daily USD slice; a daily check count `AVC_FREE_DAILY_MAX_CHECKS`, default 8, used by the public check).
- Cost per free-check call as the code counts it: `free_config.check_usd("openai")` = $0.0356 (a 50-lead batch is about $1.78).
- OpenAI citations come from `web_search_call.action.sources` and are put in `Answer.live`; the free-check module never writes them anywhere.
- Name matching: `names_mod.from_records(records, target, city, register, ...)`. Trades with an official register are dentists, orthodontists and chiropractors.
- Operator endpoints with a bearer token: `RESERVE_ADMIN_TOKEN` (24+ characters; unset or short gives 404), like `GET /api/reservations`.
- Periodic work: `maintenance_tick` (every 600 s).
- Public origin for links: `discovery.public_origin` / `AIVIS_PUBLIC_BASE_URL`.
- Postal address shown on pages: `site_config.BUSINESS_ADDRESS`.

## Build (flag `AVC_FINDINGS`, default off)

Exactly `1` turns it on. Off: every new route below answers 404, the worker does not start, nothing is queued or called, and the site behaves as today. `/f/<token>` and `/u/<token>` also answer 404 while off.

### 1. Lead intake

- `POST /api/leads`, header `Authorization: Bearer <AVC_FINDINGS_TOKEN>` (24+ characters; unset, short or wrong: 404, constant-time compare).
- Body `{"leads":[{"business","city","niche","website"(optional),"external_id"(optional, 40 chars max)}]}`, at most 50 leads per call, body at most 16 KB.
- Validate each lead with the existing `clean()` rules (US-only city through `parse_city`, niche from `NICHES`, business-name length). Reject bad leads one by one with a reason; valid ones in the same call are accepted.
- The server makes `lead_id` = 10 random characters of `a-z2-7` (`secrets`), never derived from any input, and `token` = 22 random URL-safe characters. The same normalised business + city + niche returns the same `lead_id` (a lookup table in the private store, `findings/index.json` or one small file per key).
- Response: `[{lead_id, ref:"email-<lead_id>", status}]`.
- No email address, person name or phone is accepted or stored. Unknown body fields are ignored.

### 2. Findings lane (worker and budget)

- A background worker processes queued leads in order, one at a time. It starts only when `AVC_FINDINGS=1` and a key for OpenAI is set.
- One call per lead through `OpenAISearchProvider` only. Use the free-check prompt for that niche and city. Gemini is not constructed or called (a test enforces it).
- Own limits, both inside the shared OpenAI monthly cap ($5):
  - `AVC_FINDINGS_DAILY_MAX` (default 25 leads per UTC day);
  - `AVC_FINDINGS_MONTHLY_USD` (default 4.00), counted at `free_config.check_usd("openai")` for the reservation and settled to the real cost like the free check does.
- Reserve rule: before a lane call, the lane may proceed only if (a) its own monthly spend plus the reservation is within its monthly budget, (b) its own daily count is below its daily maximum, and (c) the shared OpenAI monthly spend plus the reservation leaves at least $1.00 of the $5 shared cap. The shared ledger keeps counting the lane's spend, so the public check's cap stays hard.
- The lane does **not** use the public check's daily check-count slots (`AVC_FREE_DAILY_MAX_CHECKS`), so findings cannot lock visitors out of the public free check.
- When a limit is reached the lead stays `queued` with reason `cap_reached` and is retried when the next UTC day or month starts. No limit or cap value is changed by this CR.
- A lane counter record per month and per day (counts and estimated USD only) in the private store under `findings/lane/`.

### 3. Decide the finding

Run the existing name matching on the OpenAI answer (register where the trade has one).

- `not_named` (USABLE): the provider answered; the target is not among the names; at least 3 distinct other names remain after dropping directory-like names (contains "directory", "list of", "near me", "best ", a domain such as `.com`, or has fewer than 2 characters); the target match is not ambiguous.
- `named`: the target is named. Stored, status `named`, **not returned by default** (`?include=named` returns it). "You were named" is a weak hook.
- `no_finding` with reason `provider_failed`, `too_few_names`, `ambiguous_match` or `suppressed`. Not returned.

### 4. The line

Fixed template, filled by our code, all values HTML-escaped:

"When we asked AI for the best {niche plural} in {city} on {d Mon}, {business} was not named. It named {A}, {B} and {C} instead."

Never "AI never recommends you". The date is the UTC date of the check.

### 5. Storage

- Private store `findings/<lead_id>.json`: business, city, niche, website, external_id, `lead_id`, `token`, status, reason, type, up to 5 competitor names, up to 5 citations (http/https only), `found_at`, provider (`openai`), estimated cost, `unsubscribed_at`, `suppressed_at`, `suppressed_reason`, `last_activity`. No contact data, no IP, no user agent.
- Delete a record 12 months after its last activity (a maintenance step), and on an operator delete request (`DELETE /api/leads/<lead_id>`, same bearer).

### 6. Output for the outreach routine

- `GET /api/findings?status=ready&since=<ISO>&limit=<=200` (same bearer token) returns `[{lead_id, ref, status, line, link, found_at}]`, `link = <public origin>/f/<token>?ref=email-<lead_id>`.
- It excludes unsubscribed and suppressed leads and every lead whose status is not usable. **A lead without a usable finding never appears.**
- The endpoint sends nothing. The routine that sends email is outside this CR.

### 7. Lead page

- `GET /f/<token>`: `noindex`. Shows the line, up to 5 names with their citations as clickable links (`rel="noopener noreferrer"`), the method sentence "one AI model, one web search, one question, on <date>; AI output, not verified; answers vary between runs", a button to run their own free check (`/` with the `ref`), a link to the $149 report (through `/go/payLinkCheck` if TRACK is merged, else the existing Polar link), the postal address (`BUSINESS_ADDRESS`) and an unsubscribe link to `/u/<token>`.
- Unknown token: 404. Nothing about any other lead is exposed.

### 8. Unsubscribe and suppression

- `GET /u/<token>`: shows a confirm button. **Changes nothing** (mail-security scanners open links).
- `POST /u/<token>`: marks unsubscribed. Also accepts the one-click body `List-Unsubscribe=One-Click`, so the routine can add the standard `List-Unsubscribe` and `List-Unsubscribe-Post` headers.
- `POST /api/leads/<lead_id>/suppress` (bearer), body `{"reason":"replied"|"bounced"|"manual"}`: marks suppressed.
- `GET /api/suppressed` (bearer): the suppressed and unsubscribed lead ids.
- A suppressed or unsubscribed lead is never returned by `/api/findings`, and its lead page shows only "You are unsubscribed".
- Effective immediately on POST. No email is sent by this code.

### 9. Health and README

- `/health` gains booleans `findings` (flag on) and `findings_lane_open` (flag on and the lane can take a lead now). Booleans only.
- README: endpoints, auth, the template, the lane limits and budget, the OpenAI-only rule and why, and the email rules (working opt-out, postal address, no misleading subject).

## Acceptance

1. Flag off: every new route (`/api/leads`, `/api/findings`, `/api/suppressed`, `/api/leads/<id>/suppress`, `DELETE /api/leads/<id>`, `/f/<token>`, `/u/<token>`) answers 404; the worker does not start; no provider is called; `/health` shows `findings: false`.
2. A 50-lead POST returns 50 ids in the format `email-` + 10 chars of `a-z2-7`; the same batch again returns the same ids; two different leads get different ids; ids are not derived from the inputs (test: a lead re-sent with a different website keeps its id).
3. With fake OpenAI replies: 4 names, target absent -> `ready` with the exact template sentence; target present -> status `named`, absent from `/api/findings` by default, present with `?include=named`; 2 names -> `no_finding` / `too_few_names`; directory-like names are dropped; an ambiguous match -> `no_finding` / `ambiguous_match`; provider failure -> `no_finding` / `provider_failed`.
4. A fake Gemini opener/provider is registered with a present key and asserted never constructed or called, on every path (success, failure, cap reached).
5. Lane: the 26th lead in a UTC day stays queued with `cap_reached` and is processed after the next day starts (injected clock). The lane stops at `AVC_FINDINGS_MONTHLY_USD`. The lane does not start a call that would leave less than $1.00 of the shared $5 OpenAI monthly cap (so it uses at most $4.00 of it, less if the public check already used some); a public free check at that moment still works and uses the OpenAI fallback if Gemini is down. The public daily check-count slots are not consumed by the lane.
6. `GET /u/<token>` does not change state; `POST /u/<token>` and the one-click body do; afterwards the lead is absent from `/api/findings`, `GET /api/suppressed` lists it, and the page shows only the unsubscribed note. Suppress with `bounced` behaves the same.
7. Names or business names containing HTML are escaped on the page; only http(s) citations render as links; the page has `noindex`, the postal address and the unsubscribe link.
8. Auth: every operator route answers 404 with the flag on but a missing, short or wrong token; `/f/<token>` and `/u/<token>` answer 404 for unknown tokens.
9. A byte search of every stored record finds no email-address pattern and no IP address.
10. The public free check, its caps and its responses are unchanged with the flag off and on.
11. If TRACK is merged: a visit to `/f/<token>?ref=email-<id>` counts under source `email-<id>` in TRACK's counters. If not merged: the hook exists and does nothing.

## Tests (no network, injected clock, fake providers)

`ai-visibility-check/tests/test_findings_intake.py`, `test_findings_decide.py`, `test_findings_lane.py`, `test_findings_no_gemini.py`, `test_findings_pages.py`, `test_findings_unsubscribe.py`, `test_findings_privacy.py`. They cover acceptance items 1 to 11.

## Keep

- The free check path and its limits are unchanged. No change to caps, prices, the runner switch (`AIVIS_AUTORUN`, `AIVIS_ALLOW_PAID`) or `mode.env`.
- No mailer in the code (the outreach routine sends). No Gemini call. No paid engine call. No new dependency. Ruff clean. Both test folders green.

## Out of scope

Sending email, finding contact addresses, scraping, per-lead paid AI, A/B copy, a dashboard, the monthly plan (CR-AVC-FREEMIUM), and turning `AVC_FINDINGS` on anywhere.

## Before going live (not part of this PR)

- Dvir's yes on each outreach batch and on the email template (unsubscribe line and postal address).
- Gavriel confirms OpenAI's terms on storing and showing search outputs and citations, since lead pages keep them.
- Gavriel sets `AVC_FINDINGS_TOKEN` and, if wanted, the flag, on the host. Deployment is Gavriel's.

## PR description must include

Local test counts for both test folders, ruff result, the list of new routes, confirmation that the flag is off by default and that Gemini is never called on this path.

## DOM answer (2026-12-08): one conflict, resolved

**Section 2 vs the shared ledger's daily slice.** `free_caps.LEDGER.try_reserve` also checks and adds to the per-provider daily USD slice (monthly cap / days in month, about $0.16 a day for OpenAI). Through it the lane would stop after about 4 leads a day, not 25, and each lane call would use up the public check's OpenAI fallback for that day, which breaks acceptance 5 and 10. DOM's choice: add one ledger method for the lane (for example `try_reserve_lane` / `settle_lane`) that checks rules (a) to (c) of section 2, adds the lane's reserved and settled spend to the **shared monthly** OpenAI total (so the $5 cap and the $1.00 floor stay hard), and **does not touch the daily USD slice or the daily check count**. The public `try_reserve`, its daily slice and its daily check count are unchanged. Add a test: 25 lane calls in one UTC day, then a public check that day still reserves on OpenAI. No cap value changes.

Turning `AVC_FINDINGS` on starts paid OpenAI calls, so it needs Dvir's yes first, as "Before going live" says.
