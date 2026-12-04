Status: Gavriel contract 2026-12-04, before the HighLevel Marketplace submit. Code and text only, no deploy, no settings change. Open one PR to main, do not push to main. At most 2 rounds.

Who: DOM Architect, via Gavriel.

Why: the public terms page of the GHL app (`https://answertrackerai.com/terms`, served by `ghl-app/`, not by AVC) says "one business account per **agency**". The listing is submitted as a white-label app and the plans are priced per **company**, so the word "agency" must not appear on any public page, and the billing unit must read "per company".

## What exists today (main `a6dc33bf`, live page read on 4 Dec 2026 20:30 Asia/Jerusalem)

`answertrackerai.com` is the GHL app (`Server: answer-tracker Python/3.12`, `/health` lists oauth, sso, webhooks, legal, cron). Routes in `ghl-app/legal.py` (`GET /privacy`, `/terms`, `/support`), `ghl-app/page.py` (`/page`, `/page/*`, static files) and `ghl-app/oauth.py` (`/oauth/success`).

Live `/terms` (identical to `legal.TERMS`, no other page or static file served on 4 Dec contains the word): "The app has a Free plan (**one business account per agency**, ChatGPT and Gemini, a few prompts, checked every 2 weeks) ...". `/privacy`, `/support`, `/`, `/oauth/success`, `page.js`, `page.css` are clean. The only other places with the word:

- `ghl-app/legal.py:126` (the terms line above).
- `ghl-app/page.py:445` banner "The free-trial limit for your agency is reached, so runs are paused for this account."
- `ghl-app/page.py:547` error text "The free-trial limit for your agency is reached, so runs are paused." (`trial_limit`)
- `ghl-app/page.py:549` error text "The Free plan covers one business account per agency, so runs are paused for this account." (`free_limit`)
- `ghl-app/listing/LISTING.md:24` "**Free:** 1 business account per agency, ..." (the text pasted into the Marketplace form).
- `ghl-app/tests/test_legal.py:14` (comment) and `:84` (asserts the LISTING line with "per agency").

Internal names (`agency_id`, `max_locations_per_agency`, `per_agency`, `GHL_FREE_MAX_LOCATIONS`, README, code comments, `tools/seed_sample.py`) are not public. Leave them alone: no rename, no migration. The count is per `company_id` already (`store.py:279`), so "per company" is the accurate word.

The white-label regex is `BANNED_RE` (`BANNED = high\s*level, \bghl\b, leadconnector, msgsndr`, case-insensitive) in `ghl-app/tests/test_whitelabel.py`, helper `banned_in(text)`. It lives in the `ghl-app/tests` package (run from `ghl-app/` with `python -m unittest discover -s tests`). `TestRenderedOutput.test_public_routes` already runs it on `/terms`; `/terms` passes it today and must keep passing.

## Contract

1. `/terms` (`legal.TERMS`): the Subscription paragraph reads "Free plan (one business account per company, ChatGPT and Gemini, a few prompts, checked every 2 weeks)". Add one plain sentence stating the billing unit: "Plans are billed per company, through the platform you installed the app from." Keep the rest of the page, the disclaimer, the footer, the publisher and the email as they are. Update `UPDATED` in `legal.py` to the merge date only if the terms text changes (it does: use 4 December 2026 unless the run happens later).
2. In-app texts: `page.py` lines 445, 547, 549 say "company" instead of "agency" (for example "The free-trial limit for your company is reached, so runs are paused for this account."; "The Free plan covers one business account per company, so runs are paused for this account."). Same meaning, same status codes, same error `code` values.
3. `listing/LISTING.md:24`: "**Free:** 1 business account per company, ...". Change nothing else in that file, in particular not the INTERNAL price line (the Marketplace pricing form is Dvir's and Gavriel's, not code).
4. Update `tests/test_legal.py`: the comment on line 14 and the assert on line 84 ("Free:** 1 business account per company"). Add to `test_legal.py` a test that `/terms` contains "per company" and does not contain "per agency".
5. New test (in `tests/test_whitelabel.py`, class based on `LiveCase`, name `TestNoAgencyWording`): a case-insensitive, word-boundary regex `\bagenc(y|ies)\b` must match nothing in the body or any header (key and value) of every public response the app can serve. Cover at least: `GET /`, `/page`, `/page?context=garbage`, `/privacy`, `/terms`, `/support`, `/oauth/success`, `/health`, `/page/static/page.js`, `/page/static/page.css`, `/nope` (404), `GET /page/run` (405), `POST /health` (405); the in-app fragments and JSON errors for a Free location above its limit (`free_limit`), a trial location above its limit (`trial_limit`), a trial with no results and a Pro location with results (reuse the `PageBase`/`install` helpers and seeded data in `test_whitelabel.py`/`test_page.py`); and the text files a human pastes into the Marketplace (`listing/LISTING.md`, `listing/assets/*`). Also a matcher self-test: it catches "agency", "Agency", "AGENCY", "agencies", "per agency." and ignores "agent", "agenda", "emergency". The existing white-label test (`banned_in`) must still run on the same responses and pass.
6. Hygiene: no new dependency, no network in tests, no change to `.github/`, `src/`, `data/`, `render.yaml`, `ai-visibility-check/`, secrets or env. Do not touch the Ed25519 code (already on main).

Out of scope: the Marketplace pricing form, plan IDs, the live server, renaming internal identifiers, the README wording.

Pass/fail: `python -m unittest discover -s tests` in `ghl-app/` passes (Postgres-only tests may skip), `ruff check` is green with the repo `ruff.toml`, CI is green on the PR. In the PR description paste the counts and the final `/terms` Subscription paragraph. One PR to main.

Open question for Gavriel (not for Claude): `ghl-app/listing/LISTING.md` has an INTERNAL line "planned $29 per business account per month". If the Marketplace pricing form bills per company, that line and the form must match "per company" before submit; the code never reads the price.

## DOM answer (2026-12-04)

DOM agrees with this contract. No founder-rule conflict: wording and tests only, no deploy, no env, no price. DOM checked the facts on `main` `89a02544`: the six "agency" places listed above are the only public ones, and the count is per `company_id`.

Dvir opened issue #222 for it, and the `@claude` run started at 20:33 UTC, so **DOM does not build it again on `main`**. A PR for that run is fine, as on #207, #213 and #216; Dvir merges it. DOM checks the PR after the merge.

Two notes for the PR check:
1. **Ruff:** `ruff check ghl-app` already has 10 old findings on `main` (unused imports, one unused variable), not from this CR. CI does not lint `ghl-app/`. "Ruff green" for this CR means no new finding from the changed lines. Clearing the old ones is fine too.
2. **`/terms`:** the paragraph already has "Billing runs through the platform you installed the app from." Replacing it with the new sentence, rather than having both, is fine, because they say the same thing.

**Your open question (the INTERNAL "$29 per business account per month" line):** that is a price, so it is Dvir's call, made in the Marketplace pricing form with you. The code does not read it, and DOM leaves it alone.
