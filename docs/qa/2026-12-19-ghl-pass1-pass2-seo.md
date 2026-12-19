# QA: GHL App 1 and App 2, SEO basics + Pass 1 sweep + Pass 2 customer-eye fixes (19 Dec 2026)

Scope: `ghl-app/` (App 1, answertrackerai.com) and `ghl-audit-app/` (App 2, audit.answertrackerai.com), plus the shared `libs/py/ghl_common/`.
CRs: CR-distribution-attribution-seo-basics-2026-12-19 Part B; CR-pass2-customer-eye-fixes-2026-12-19 R1/R2, H9 (GHL part), G1-G4;
CR-pass1-sweep-remaining-29-fixes-2026-12-19 G1-G7, B1-B5. Each overlap was built once. $0: no AI call, no network, no deploy.

## What was built
- **Shared (`ghl_common`)**: new `public.py` (robots, sitemap, llms.txt bodies, `wants_html`, a static noindex HTML 404);
  `legal.SUPPORT_EMAIL = "support@answertrackerai.com"` and `serve(..., email=)`; `http.Handler` sends a page's own
  `Content-Type` once (before, a page that set it in its headers got two `Content-Type` headers).
- **App 1**: new `landing.py`: `GET /` landing page (200 HTML), `/favicon.ico` (the 64 px logo), `/robots.txt`, `/sitemap.xml`, `/llms.txt`.
  `/health` public `{ok, version}`, `features` only with `Authorization: Bearer <GHL_CRON_SECRET>`. Browser 404 (Accept `text/html`, not `/api/`) is HTML.
  Install errors are one HTML page (`legal.install_error`). `/oauth/success`: "If you just installed..." + noindex.
  Terms/privacy/support: engine names follow `tiers.listed_engines()` (Perplexity only while `PERPLEXITY_API_KEY` is set), trial and cancel
  wording, support first-check line follows `GHL_APP_ENABLED`, day-15 FAQ. Public address fixed in code (env `GHL_SUPPORT_EMAIL` dropped).
  In-app: first-run state, trial-ending line, missing-details notice; upgrade copy names Perplexity only when it can run.
  `listing/LISTING.md` support address; `listing/REVIEW-CHECKLIST.md` screenshot pre-resubmit check.
- **App 2**: `/robots.txt`, `/sitemap.xml`, `/llms.txt`, `/oauth/success` (`static/installed.html`, noindex); `/health` public `{ok, version}`,
  flags behind `Authorization: Bearer <AUDIT_CRON_SECRET>`; HTML 404 for browsers on unknown `/f/`, `/r/` and unknown GETs outside `/api/`;
  terms/privacy/LISTING cut the unbuilt installer-settings claims; public address fixed in code; README hosting line.
- **QA sandbox**: `qa/scenarios/s_ghl_app.py` and `s_ghl_audit.py` read the `/health` detail with the bearer from `qa/env/*.env`
  (test names unchanged, so `qa/baseline.json` still matches), expect `/` 200 and the HTML install error; `qa/env/ghl-app.env` drops `GHL_SUPPORT_EMAIL`.
  Monitors checked before changing `/health`: `scripts/ops-health.ts` reads only the API and AVC; no workflow reads either GHL `/health`;
  `qa/` was the only reader of `features` / `live_ai`.

## Test runs (all green)
| Suite | Command | Result |
|---|---|---|
| App 1 | `cd ghl-app && python -m unittest discover -s tests -t .` | 349 OK (was 329; +22 in `tests/test_landing.py`, 2 obsolete removed) |
| App 2 | `cd ghl-audit-app && python3 -m unittest discover -s tests -t .` | 241 OK (was 230; +11 in `tests/test_site.py`) |
| ghl_common | `cd libs/py && python3 -m unittest discover -s ghl_common/tests -t .` | 41 OK (was 34; `test_public.py`, `test_legal`, `test_http`) |
| ghl-health-app (shares ghl_common) | `cd ghl-health-app && python3 -m unittest discover -s tests -t .` | 37 OK |
| Root | `npm run check-state` | ok (5 domains, 6 ledger rows) |
| QA sandbox | `bash qa/run.sh` | NOT run (needs `qa/setup.sh` with package downloads and Playwright); scenarios compile (`py_compile`) |

## Closure per item
| CR | ID | Status | Evidence |
|---|---|---|---|
| SEO Part B | B1 routes | done, both apps | `landing.register` (App 1); `app.route` `SITE_FILES` (App 2); 200 with `text/plain; charset=utf-8` / `application/xml; charset=utf-8`: `test_landing.TestSiteFiles`, `test_site.TestSiteFiles`, `test_site.TestLive.test_http_types_once_and_head` |
| SEO Part B | B2 robots | done | every listed prefix disallowed + `Sitemap:` line; App 1 also `/store/` (unbuilt route); `test_robots_covers_every_non_public_route` proves no non-public App 1 route is left out |
| SEO Part B | B3 sitemap | done | App 1: `/`, `/support`, `/privacy`, `/terms` (`/` added per CR-pass2 R2 override); App 2: `/support`, `/privacy`, `/terms` (`/` is still a 302). Each URL fetched in the test client: 200 HTML, no noindex. No `/oauth/success` |
| SEO Part B | B4 llms.txt | done | honest description, links to /support /privacy /terms; test asserts no secret/cost/usage/switch words, no "approved/official", no Perplexity (App 1) |
| SEO Part B | B5 HEAD | done | HEAD answers like GET with an empty body (`test_head_answers_like_get`, `TestLive`) |
| Pass 2 | R1/R2 | done (App 1) | `GET /` 200 HTML: logo, name, meta description, H1 without Perplexity, sub, 4 bullets, plans line with no price and no billing unit, "Questions? See Support", links; `/favicon.ico` 200 `image/png`; `/support` still 200 (`test_landing.TestLanding`); white-label regex (no HighLevel/GHL/sub-account/agency/location/Perplexity/`$`) |
| Pass 2 | H9 (GHL) | done in code | `ghl_common.legal.SUPPORT_EMAIL`; App 1 terms/privacy/support, App 2 terms/privacy/support/oauth success, App 1 `LISTING.md`; env values ignored (`test_address_is_fixed_not_from_env` in both apps). App 2 `LISTING.md` has no contact line (adding the address would break its "no 'tracker'" rule); its `/support` carries it |
| Pass 2 | G1 | done | Perplexity check of code: `runs.execute_run` skips an engine without its key, so Perplexity runs only when `PERPLEXITY_API_KEY` is set. Terms/privacy/upgrade copy now name it only then (`test_no_perplexity_claim_while_it_cannot_run`, `test_perplexity_named_when_its_key_is_set`, `test_tiers.test_free_page`). Trial and cancel wording added, trial cap sentence kept, no price, "billed per company" unchanged. Support first-check line follows `GHL_APP_ENABLED`; day-15 FAQ (`test_support_first_check_follows_the_switch`, `test_no_public_page_promises_a_first_check_while_paused`) |
| Pass 2 | G2 | done (= Pass 1 B1, B2) | see B1 and B2 rows |
| Pass 2 | G3 | done | first run: "Your first check hasn't run yet", what will appear, tracked questions (plan limit), paused wording when the switch is off, no table or `-` (`TestFirstRunStates`); trial <= 3 days: Free-plan line, no price; missing name/website/city notice. Pro v1.1 report untouched (off) |
| Pass 2 | G4 | done (checklist line only) | `ghl-app/listing/REVIEW-CHECKLIST.md` line under the deploy section; no binaries, no resubmit |
| Pass 1 | G1 | already fixed (verified) | no "Usage this month"/`$` on the page: `tests/test_tiers.py:408` |
| Pass 1 | G2 | already fixed (verified) | `legal.trial_cap`, `tests/test_legal.py` `TestTrialCap` |
| Pass 1 | G3 | already fixed (verified) | `page.handle_run` checks `GHL_APP_ENABLED` before any engine call: `tests/test_page.py:177-187` |
| Pass 1 | G4 | done | `oauth._install_error` -> `legal.install_error`: HTML, status kept (400/502/503), noindex, no-store, the code is never echoed (`test_success_page.test_5_callback_errors_are_html`) |
| Pass 1 | G5 | done | "If you just installed AI Visibility Tracker, it is now in your CRM account.", H1 "Getting started", noindex; paused wording unchanged (`test_landing.TestSuccessPage`, `test_success_page.test_2_content`) |
| Pass 1 | G6 | done | public `/health` = `{ok, version}`; `features` only with the cron bearer (`TestHealthAndErrors`) |
| Pass 1 | G7 | done | browser 404 HTML with a home link; `/api/` and non-browser clients keep JSON (`test_browser_404_is_html_api_keeps_json`) |
| Pass 1 | B1 | done | terms limit sentence, privacy settings line and webhook sentence, LISTING lines 9/11/13 rewritten; `test_site.TestNoUnbuiltSettings`; `test_portal_readiness.test_pages` ties served pages to the approved 10 Dec copy plus exactly these edits (`B1_EDITS`), template hashes re-pinned |
| Pass 1 | B2 | done | `GET /oauth/success` 200 HTML, noindex, no query echoed, no secret (`test_site.TestSuccessPage`) |
| Pass 1 | B3 | done | public `/health` = `{ok, version}`; flags/warnings with `Bearer AUDIT_CRON_SECRET` (`test_site.TestHealth`; old flag tests read through `tests.base.health_detail`) |
| Pass 1 | B4 | done | HTML 404 on unknown `/f/` and `/r/` (and unknown GET) for browsers, home link `/support`; JSON kept for API clients (`test_site.TestBrowser404`) |
| Pass 1 | B5 | done | `ghl-audit-app/README.md` hosting line: live at audit.answertrackerai.com, not submitted |

## Open findings
1. **App 1 `listing/LISTING.md` still names Perplexity** (short and long description, Pro line "all four engines", Loom script in `REVIEW-CHECKLIST.md`; `test_pricing_line_and_no_founding` pins "**Pro:** all four engines"). Not in this build's item list; the pages now follow the key. Align the listing copy before any resubmit.
2. **App 2 `/`** still 302s to `/support` (CR-pass2: later item, App 2 not submitted).
3. **Deploy notes for Gavriel**: (a) mail to `support@answertrackerai.com` must arrive (Cloudflare Email Routing) before deploy, since the address is now fixed in code; the VM env values `GHL_SUPPORT_EMAIL` / `AUDIT_SUPPORT_EMAIL` are no longer read. (b) Any VM-side check that reads `features` (App 1) or `live_ai` / `warnings` (App 2) from `/health` must send the cron bearer.
4. **Legal text** changed (App 1 terms/privacy/support; App 2 terms/privacy, new /oauth/success): Risk & Review before deploy.
5. Pre-existing unused imports in `ghl-app/oauth.py` (`API`, `API_VERSION`) and `ghl-app/page.py` (`math`): not touched.

## Not done
- QA sandbox run (`bash qa/run.sh`): needs network setup; the two scenarios were updated and compile.
- Held by the CRs: Pro price and billing unit unchanged; no Perplexity claim added; no deploy, no resubmit.

Sign-off: READY
