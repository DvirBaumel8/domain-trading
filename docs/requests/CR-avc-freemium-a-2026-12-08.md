# CR-avc-freemium-a-2026-12-08: AVC free teaser and email gate (CR-AVC-FREEMIUM part A), plus TRACK follow-ups

Status: Dvir approved the idea (via Gavriel, 8 Dec 2026 14:31 IST). **Part A only. No money:** no price, no Polar product, no monthly plan, no paid engine call. Code only. No deploy, no send, no network in tests (CI blocks sockets). Open ONE PR to main; do not push to main. **At most 2 rounds.** **No flag, env, cap, price or host setting is turned on or changed by this PR:** the new flag `AVC_FREEMIUM_UI` ships off.

Who: DOM Architect, via Gavriel. Builds on main (`ai-visibility-check/`), which contains merged TRACK (#285, `3f99a35f`) and the FINDING CR (`docs/requests/CR-avc-finding-2026-12-08.md`, plus its "DOM answer" at the end of that file).

Out of this CR: part B (the monthly plan, $29/mo, decided by Dvir on 8 Dec 14:43). It gets its own CR later.

## Why

0 of 41 saved free checks left an email, so the free check feeds nothing. Showing a short result first and asking for an email to see the rest is the cheapest way to turn a free check into a contact. 0 of 41 is our own testing plus real visitors, so this is a bet, not a measured win.

## Decisions already made (do not change)

1. **AVC has no mailer.** The gate means: **give your email and see the full result on the page.** Nothing is emailed. Do not add a mailer or a mail transport.
2. **The free check stays on the free-check provider chain** (Gemini with Google Search first, OpenAI web search as fallback) with its **hard caps** (monthly $10 Gemini and $5 OpenAI, daily limits, 8 checks a day, 5 per IP per hour). This CR adds no provider call and raises no limit.
3. **One question, asked once.** The teaser says so. No "X of Y answers" wording while the check is one question.
4. **Google's grounding terms** (my reading, not legal advice): grounded results and Search Suggestions are shown only to the visitor who ran the check, and are not stored. The gate must not store names, grounded text, citations or suggestions, and must not show one visitor's result to another.
5. **Own flag `AVC_FREEMIUM_UI`, off by default.** Off: the site and API behave exactly as today.

## What exists today (build on it)

- Free check: `POST /api/check` (`site/server.py`). Three outcomes: `instant` (from the market cache, returns its `names` summary at once), `queued` (a free-run job in `free_job`, polled with `GET /api/check/<job id>`), `saved`.
- `GET /api/check/<job id>` returns the job and then **removes** `LIVE_KEYS = ("names", "suggestions", "citations")` from it ("shown once to the visitor who asked, never stored"). Finished jobs are dropped after `JOB_KEEP_SECONDS` (3600 s).
- The result is drawn by `site/assets/app.js` (`namesHtml`, `liveHtml`, `mountSuggestions`, `payHtml`). The Search Suggestions are Google's snippet in a sandboxed frame.
- Leads: each accepted check writes one `leads/...json` in the private orders store (business, city, niche, optional email, IP, `ref`, result). The email field is optional and hidden in a `<details>` element.
- TRACK (#285): `track.record(kind, ref)` with kinds including `check_done_email`; `/go/<key>` (302 to the Polar link, reads `ref` and `reference_id` from its own query); `track_page` rewrites `data-pay` hrefs to `/go/<key>` when `AVC_TRACK=1`.

## Build (flag `AVC_FREEMIUM_UI`)

Exactly `1` turns it on; anything else or unset is off, read at request time. Off: pages, scripts and API answers are byte-identical to main, and the new unlock route answers 404.

### 1. Result in two steps (teaser, then full result)

- On a finished free check (`done`, and `partial` as today), the page first shows the **teaser**:
  - a headline: "Named in the AI's answer" or "Not named in the AI's answer" (existing singular wording, `answers == 1`);
  - the **top 3 other businesses** the AI named;
  - the method line "one AI model, asked once, on <date>";
  - the Search Suggestions frame exactly as now (unmodified, sandboxed, never hidden), placed with the result as Google requires.
- The rest of the result (the other names beyond the top 3, and the sources the AI used) is **not in the page and not in the poll response** until the visitor unlocks it.
- `partial` keeps today's "not a reliable check" wording and shows no gate.

### 2. The email gate

- Under the teaser: "See the full list and the sources the AI used. Enter your email."
- One email field (`type=email`, max 160) and one **unchecked** consent checkbox, then a button. Consent text (proposal, public wording): "I agree that AI Visibility Check may contact me about this result and about its services. I can ask to be removed at any time."
- Submitting calls `POST /api/check/<job id>/unlock` with JSON `{email, consent, website}`. `website` is a hidden honeypot field.
- Server checks, in order: flag on (else 404); body within `MAX_BODY`; email valid (the same regex as `clean()`); `consent` is true; honeypot empty (filled: answer 200 with the same shape as a success but store nothing and return no gated content); at most 10 unlock attempts per client address per hour (in memory, the address is not stored).
- It returns the gated part (remaining names, sources, suggestions) **from the job held in memory**, only for that job id. If the job is gone (expired, or the server restarted): "This check expired. Run it again."
- Because `GET /api/check/<job id>` removes `LIVE_KEYS` after the first poll, keep the gated part in memory for the job until `JOB_KEEP_SECONDS`, separate from what the poll returns, and drop it with the job. **Never write it to disk or to the private store.**
- `instant` results (market cache): apply the same teaser and gate on the page. The gated part is the rest of the `names` summary. If `instant` has no job id, give it one in memory for this purpose (random, 1 hour). If that is not practical, leave `instant` as today and say so in the PR.

### 3. Storage

- On a successful unlock, update that check's lead record in the private store with: email (lower-case), `consent: true`, consent time (UTC), `ref`. If the lead file cannot be found, write a new lead record with the same fields. Never store names, grounded text, citations or suggestions.
- Count one `check_done_email` through `track.record("check_done_email", ref)` (TRACK is merged; `record` does nothing when `AVC_TRACK` is off). Count it once per job, even if the visitor unlocks twice.
- If the visitor already typed an email in the optional field of the check form, that address is already saved with the lead and `check_done_email` is already counted when the check finishes. Do not count it twice, and prefill the gate with it only in the browser (no extra storage).

### 4. Abuse

- Honeypot on the gate. At most 10 unlock attempts per client address per hour.
- At most one free check per business + city + category per client address per UTC day (in memory). Over it: answer with the existing result if it is still in memory, else the existing busy message. Do not store results across visitors (no cross-visitor cache: it would break Google's terms and would not stop abuse).
- The existing limits stay: 5 checks per IP per hour, 3 running per IP, 8 per day, the monthly caps.

### 5. Pricing block

No change in part A. Do not add a monthly-plan card. The $149 one-time report stays as it is.

### 6. Wording

- Consent text as in section 2 (proposal).
- `privacy.html`: add one item under "What we collect", proposal: "Email gate: if you enter your email to see the full free result, we store that email with your check request and the time you agreed to be contacted. We do not send anything automatically." This is public wording; it goes live only with the flag and after the owner's yes.
- When `AVC_FREEMIUM_UI=1`, the privacy item is served; with the flag off the privacy page is byte-identical to main.

### 7. Health and README

- `/health` gains one boolean `freemium_ui`.
- README: the flag, the teaser, the unlock route, what is stored, the abuse limits, and that nothing is emailed.

## TRACK follow-up (same PR, small and safe)

These are leftovers from merged TRACK #285. Fix them in this PR. Each is independent of the flag above and must not turn `AVC_TRACK` on.

1. **README tag alphabet.** `ai-visibility-check/README.md` says the email tag is `email-` + 10 chars of `a-z2-7`. The code (`site/track.py`, `_EMAIL = email-[a-z0-9]{10}`) accepts `a-z0-9`. Change the README to `a-z0-9`. Docs only.
2. **Carry `?ref=` to `/go/` links without JavaScript, server-side.** Today `track_page` rewrites `data-pay` hrefs to `/go/<key>` with no ref, and only `app.js` adds the ref. A visitor without JavaScript who arrived with `?ref=x` loses the tag at the buy button. Fix: when rendering a public HTML page, pass the request's own normalised ref (`refs.ref_from_target`) into the rewrite, and make each rewritten buy-button href `/go/<key>?ref=<ref>` when that ref is valid. Rules: only when `AVC_TRACK=1`; the ref is normalised with `refs.clean_ref` and URL-escaped; nothing else from the request is copied; `app.js` keeps working (it appends `reference_id` from `sessionStorage`, and `/go/` already reads both names, `ref` first). Pages that are cached (`cache=True`) must not serve one visitor's ref to another: either do not add the ref on cached responses, or send `Cache-Control: no-store` / `private` for a response that carries a ref. Say which in the PR.
3. **Count held agency bundles once as paid orders.** Today `_process_paid` counts an agency bundle only when `agency.handle_paid` returns `{"status": "bundle"}`. A held bundle payment returns `{"status": "held"}` before any create-only write, so it is not counted, while a held non-bundle payment is counted (the create-only `purchases/<polar order id>.json` write). Fix: count a held agency bundle once as `paid_order`, tied to a create-only marker keyed by the Polar order id (for example `purchases/<polar order id>.json`, the same create-only write the other products use, or another create-only key), so a replayed webhook or a second delivery counts nothing more. Do not create a bundle, do not change the held-payment alert or the manual-review behaviour, and do not change what `agency.handle_paid` returns.

## Acceptance

Part A:
1. Flag off: every public page, script and API answer is byte-identical to main; `POST /api/check/<job id>/unlock` is 404.
2. Flag on, finished check: the teaser shows the headline, exactly the top 3 other names, the method line and the suggestions frame. The remaining names and the sources are absent from the page and from the poll response (search the response body).
3. Unlock with a valid email and consent returns the gated part for that job id. Missing or invalid email, or consent not true: 400 with a plain message, no gated content. Honeypot filled: 200, nothing stored, no gated content.
4. The 11th unlock attempt from one address in an hour is refused. An expired or unknown job answers "This check expired. Run it again."
5. A stored lead after unlock has the email, consent and time, and no names, citations or suggestions (byte search). Nothing gated is written to disk (check the data folder and the private store).
6. `check_done_email` is counted once per job, and not again for a second unlock or when the check form already carried an email.
7. The same visitor can unlock; a different job id cannot read another job's gated part.
8. Free-check provider, caps and daily limits are unchanged; no extra provider call is made by the gate.

TRACK follow-up:
9. README says `a-z0-9` for the email tag.
10. With `AVC_TRACK=1`, `GET /?ref=x` serves buy-button hrefs `/go/<key>?ref=x`; `/go/<key>?ref=x` redirects to the Polar link with `reference_id=x`. An invalid ref is not copied. With `AVC_TRACK` off, pages are byte-identical to main. A cached page never carries another visitor's ref.
11. A held agency bundle payment counts one `paid_order`; a replay of the same webhook counts nothing more; a created bundle still counts once; no bundle is created for a held payment.

## Tests (no network, injected clock)

New: `ai-visibility-check/tests/test_freemium_gate.py`, `test_freemium_abuse.py`, `test_freemium_storage.py`, `test_track_followup.py`. Update and list in the PR any existing pin that changes. Both test folders green (`ai-visibility-check/tests`, `ai-visibility-check/engine/tests`), ruff clean.

## Keep

- Free check stays on the capped free providers, one question per check. No change to `AIVIS_ORDER_CAP_USD`, `AIVIS_HOLD_RATIO`, `AIVIS_AUTORUN`, `AIVIS_ALLOW_PAID`, `mode.env`, caps, or any price.
- `AVC_TRACK` stays off. No mailer. No new dependency.

## Out of scope

Part B (monthly plan), sending any email, a three-question free check, engine or provider changes, a customer login, the SIGTERM shutdown handler from #285 (not in this PR).

## Before going live (not part of this PR)

Dvir's yes on the consent text and the privacy-page wording, and on turning `AVC_FREEMIUM_UI` on. Deployment is Gavriel's.

## PR description must include

Local test counts for both test folders, ruff result, the list of changed pins, confirmation that with `AVC_FREEMIUM_UI` and `AVC_TRACK` unset the served pages are byte-identical to main, and how the cached-page ref case in follow-up 2 was handled.
