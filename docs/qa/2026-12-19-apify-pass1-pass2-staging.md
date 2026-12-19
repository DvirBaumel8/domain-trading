# QA: Apify items of Pass 1 sweep and Pass 2 staging (19 Dec 2026)

Covers `CR-pass1-sweep-remaining-29-fixes-2026-12-19.md` items S1-S6, C1, M1, D1, D2, P1-apify, and `CR-pass2-customer-eye-fixes-2026-12-19.md` item "P1-Apify. Staged fixes only". The other Pass 1 items (A2-A10, G4-G7, B1-B5, A1, G1-G3, A7) are built and checked by the other build agents; the lead merges their rows into the 33-row closure checklist. $0: offline tests only, no sync, no push, no Console change, no live `apify-actors/<actor>/` folder touched.

## Closure rows (Pass 1, this agent's items)
| ID | Status | Evidence |
|---|---|---|
| P1-apify | Owner decided 19 Dec 2026 09:48 IST: stays public for now; old build 0.1.6 tracked as known drift in the Priority 3 manifest | `ops/live-manifest.json` entry `apify:podcast-transcriber` (`expected_public: true`, `known_drift` build 0.1.6); `docs/qa/2026-12-19-live-manifest.md` |
| S1 | Closed (code part) | `apify-actors/tools/sync-store-meta.py` `ACTOR_IDS` has `bulk-pagespeed-checker: N3kP7mY8JfUQ1LsDo`. No sync run (needs Dvir's yes) |
| S2 | Closed (code part) | `ACTOR_IDS` has `ai-brand-mention-check: mRBZmcvl4GYbW1zqn`; the stale `TODO(CR-134) ... Not pushed yet` line is gone. No sync run |
| S3 | Closed (code part) | `ACTOR_IDS` holds all 8 public actors (+ `broken-link-auditor: LMy1jvSaxBuRsQzYd`, `podcast-transcriber: UmFPTSBE8dWmESgmP`), ids equal to the usage file and the manifest. Test `apify-actors/tests/test_listing.py::test_sync_store_meta_lists_all_8_public_store_actors_with_manifest_ids` (also: no TODO, each listed description within 300 characters so the sync would not stop). No sync run |
| S4 | Closed | `CLAUDE.md:10` "8 public priced actors, the rest private (`ops/live-manifest.json`)"; `apify-actors/tools/apify_guard.py:29` comment "the 8 public, priced Store actors (state of record: ops/live-manifest.json; ...)" (comment only, no logic change) |
| S5 | Closed | `apify-actors/proposals/cold-start-2026-12-16/README.md:22` and `ai-brand-mention-check/examples.json` `freePlanCap` now say "a 1-question sample (1 question on 1 engine, not charged; `FREE_SAMPLE_QUESTIONS = 1`)"; `tests/test_cold_start_pack.py::test_free_plan_caps_stated_for_paid_ai_actors_match_the_code` reads `FREE_SAMPLE_QUESTIONS` from the code and refuses "plan: 0 rows" |
| S6 | Staged | `apify-actors/proposals/pass1-sweep-2026-12-19/ai-brand-mention-check/` (`.actor/actor.json` version `0.3` -> `0.2`, the pinned test, a CHANGELOG line; README lists live paths). Apify has no 0.3; the 18 Dec push built 0.2.9 into 0.2. Moving it needs Risk CLEAR + Dvir's yes |
| C1 | Closed (2 of 3 lines) | `chrome-ext/STORE-NOTES.md`: the privacy line names the hosted page `https://check.answertrackerai.com/chrome-ext-privacy.html` (exists: `ai-visibility-check/site/chrome-ext-privacy.html`, served by `server.py:87`); the review line says a fix is a request file in `docs/requests/` (the `@claude` path is off). Test `chrome-ext/tests/docs.test.js`. The third stale line (`make-icons.mjs`) is in the code map, line 42: left to the lead (see final report) |
| M1 | Deferred to submit | `mcp-server/registry/server.json` `repository.url` is set at MCP release time (`docs/mcp-release-checklist.md:29`); MCP publish needs Dvir's yes |
| D1 | Already fixed (346e9ea9, 7.13.0) - verified | `docs/contract/README.md:18` names `https://domain-trading-api.92.4.213.108.sslip.io` and says the Render host no longer serves; no `onrender.com` base in `docs/contract`, `deploy`, `scripts`, `src` |
| D2 | Already fixed (346e9ea9 / eb7d1408) - verified | `render.yaml` gone; `scripts/ops-health.ts:9` `API_BASE` is the sslip.io host; `deploy/domain-api/README.md:3` "Render is not a rollback" |

## Pass 2 P1-Apify, staged
Folder `apify-actors/proposals/pass2-customer-eye-2026-12-19/`; its `README.md` lists every staged file with its live source path.
| Item | Result |
|---|---|
| podcast-transcriber categories + SEO | Staged `.actor/actor.json` (`seoTitle` "Podcast Transcriber: RSS to Text, SRT and Summary", 49; `seoDescription` as the CR, 141) and its pinned test; categories `AI`, `AUTOMATION` in `store-categories.json` (Console field, not an actor.json key, not sent by the sync) |
| podcast-transcriber repo-folder fixes for the known drift | Already in the live repo folder (tree `61e24260`): no "Deploying from the repo" section, `confirmRights` has no prefill, free-plan cap 15 audio minutes. Nothing to stage; they reach customers with the manual push only |
| Visuals plan | `VISUALS-PLAN.md`: one 1280x720 preview per actor, rendered at $0 by a Pillow script from the stored `cold-start-2026-12-16/<actor>/sample-output.json`, byte-stable test, no outside links |
| 8 icons | Generated at $0 with Pillow 13 by `make_icons.py`: 512x512 RGBA, rounded square radius 96, navy `#0F1E3D`, white line icon, one accent `#3B82F6`, no badges; at each actor's own path (`logo.png`; `.actor/icon.png` for ai-brand-mention-check). For Console upload by hand |
| ai-brand-mention-check free-plan + Starter wording | Short description and README first paragraph: "Free Apify plan: 1 answer only (1 question, 1 engine), not charged." (description 275/300; "Export CSV, Excel or JSON." dropped to fit). README Cost: "Reference price on the Apify Starter plan: $60.00 per 1,000 result rows (Pricing tab, 19 Dec 2026)" and the "from" price is the cheapest tier. Checked against `usage/2026-12-19.json` (result: BRONZE/Starter $0.06, GOLD+ $0.05). The caveat moved from the Engines title into its description |
| "small, low-cost models" removed | README:20, `.actor/input_schema.json:99`, `src/summary.py:4` -> "Uses the providers' official APIs; API answers can differ from the consumer chat apps." (no provider names, so the listing-copy rule still passes) |

## Acceptance evidence
- `apify-actors/tests/test_staged_2026_12_19.py`: **18 passed**. Every staged path is under its stage folder and `apify_changed.select(...) == []`; each README names every staged file and live path; the actor suites pass on a temp overlay of the live folder + staged files (pass 1 ai-brand-mention-check full suite, pass 2 ai-brand-mention-check full suite, pass 2 podcast-transcriber customer-file tests); S6 changes only the version; pass 2 text rules; 8 icons 512x512 RGBA, regenerated byte for byte, transparent corners, navy field, accent and white present.
- `apify-actors/tests`: **691 passed**. Each actor suite green (ai-brand-mention-check 121, broken-link-auditor 46, bulk-dns-email-auth-checker 11, bulk-domain-availability-checker 18, bulk-pagespeed-checker 36, domain-checkup-report 25, podcast-transcriber 106 + 14 skipped, rapidapi 24/40/35, sitemap-url-extractor 49, wayback-domain-history 14). `ruff check ai-visibility-check apify-actors`: clean.
- `chrome-ext`: `npm test` **184 passed**.
- Root: `npm test` 534 passed, `tsc --noEmit` clean, `npm run build` ok, `npm run check-state` ok.
- **No live actor folder changed:** `git diff --cached --name-only` lists no path under `apify-actors/<actor>/` other than `proposals/`, `tools/` and `tests/`; `apify_changed.select` on the whole change = `[]`. No `apify-push` was run by DOM. The merge triggers one no-op `apify-push` run, because `.github/workflows/apify-push.yml` (comments only, live manifest CR) is in its trigger paths; it selects no actor and pushes nothing.

## Open findings
- When the pass 2 ai-brand-mention-check copies move live, the same commit must update the repo-level pins of its live description (`apify-actors/tests/test_listing.py` `LIVE_DESCRIPTIONS`, `tests/test_trust_copy.py` "1-question sample" checks). Written in the stage README.
- If the new icons should also replace the repo copies, the generator pins change in the same commit (`tests/test_listing.py` icon tests, `ai-brand-mention-check/tests/test_icon.py`, `tests/test_trust_copy.py` pagespeed icon). Written in the stage README.
- The Starter reference price in the README is a dated figure; it goes stale if the price changes. It is labelled with its date and the Pricing tab is named as current.
- The README's free-plan line kept its place after the opening question, not as the literal first sentence: the first paragraph carries it, as the existing tests and the CR's intent (clarity at the top) require. Say if Revenue wants it as the very first sentence.

## Not done, and why
- No Store sync (S1-S3), no Console category or icon upload, no push, no move of S6 or pass 2 files: each needs Risk CLEAR and Dvir's yes per actor.
- The `make-icons.mjs` mention in the code map (C1 third line): the code map is the lead's file.

Sign-off: READY
