# Pass 2 customer-eye fixes, staged (CR-pass2-customer-eye-fixes-2026-12-19, item P1-Apify)

**21 Dec 2026 (CR-apify-step2, Risk RG-55, Dvir's yes):** the ai-brand-mention-check files below (all but `.actor/icon.png`) and podcast-transcriber `.actor/actor.json` + `tests/test_listing_rules.py` were copied onto their live paths. The icons and `store-categories.json` stay here. Gavriel uploaded all 8 icons in Apify Console on 21 Dec 2026 (live images match these files). Categories in `store-categories.json` were not set: Apify now assigns Store categories itself and Console no longer lets us edit them, so that file is a record only.

Before that: staged only. Nothing here was pushed, synced, uploaded or published, and no live `apify-actors/<actor>/` folder changed. A merge of this folder rebuilds nothing (`apify_changed.py` selects only live actor folders). Moving a file live is a copy onto its live source path, after Risk CLEAR and Dvir's yes per actor. Both actors below are manual push only, so the copy alone rebuilds nothing; the push and any Store sync are separate yeses.

## Staged files and their live source paths
| Staged file | Live source path | Change |
|---|---|---|
| `ai-brand-mention-check/.actor/actor.json` | `apify-actors/ai-brand-mention-check/.actor/actor.json` | Short description: "Free Apify plan: 1 answer only (1 question, 1 engine), not charged." (275 of 300 characters; the "Export CSV, Excel or JSON." sentence dropped to fit, the README keeps it). Includes pass 1 S6 (`"version": "0.2"`) |
| `ai-brand-mention-check/.actor/input_schema.json` | `apify-actors/ai-brand-mention-check/.actor/input_schema.json` | The free-plan caveat moved from the Engines field title (now "Engines") into its description; "a sample on small, low-cost models" replaced by "Uses the providers' official APIs; API answers can differ from the consumer chat apps." |
| `ai-brand-mention-check/README.md` | `apify-actors/ai-brand-mention-check/README.md` | First paragraph and Limits: the same free-plan line; Cost: "Reference price on the Apify Starter plan: $60.00 per 1,000 result rows (Pricing tab, 19 Dec 2026)", and the Store "from" price is the cheapest tier; "small, low-cost models" replaced by the neutral sentence |
| `ai-brand-mention-check/src/summary.py` | `apify-actors/ai-brand-mention-check/src/summary.py` | `NOTES`: the same neutral sentence instead of "small, low-cost models" |
| `ai-brand-mention-check/tests/test_free_sample.py`, `tests/test_summary.py`, `tests/test_listing_rules.py` | same paths under `apify-actors/ai-brand-mention-check/` | tests follow the text; `test_listing_rules.py` includes S6 and a new check (no "low-cost", the free-plan line, at most 300 characters) |
| `ai-brand-mention-check/CHANGELOG.md` | `apify-actors/ai-brand-mention-check/CHANGELOG.md` | S6 line and this pass's line under Unreleased |
| `ai-brand-mention-check/.actor/icon.png` | `apify-actors/ai-brand-mention-check/.actor/icon.png` | New icon (see Icons) |
| `podcast-transcriber/.actor/actor.json` | `apify-actors/podcast-transcriber/.actor/actor.json` | `seoTitle` "Podcast Transcriber: RSS to Text, SRT and Summary" (49), `seoDescription` "Transcribe podcast episodes from an RSS feed, Apple Podcasts link or audio URL. Timestamps, SRT/VTT subtitles, optional summary and chapters." (141). Synced by `tools/sync-store-meta.py` (needs Dvir's yes) |
| `podcast-transcriber/tests/test_listing_rules.py` | `apify-actors/podcast-transcriber/tests/test_listing_rules.py` | the pinned SEO lengths follow (49, 141); the check that the SEO text equals Gavriel's draft (`docs/requests/podcast-transcriber/listing/actor-text.json`) now exempts the two SEO keys, as it already does the description |
| `podcast-transcriber/store-categories.json` | none (Apify Console, Publication > Categories) | Categories `AI`, `AUTOMATION`: not an actor.json key and not sent by the sync; set by hand with Dvir's yes |
| `<actor>/logo.png` for the other 7, `ai-brand-mention-check/.actor/icon.png` | `apify-actors/<actor>/logo.png` (`.actor/icon.png` for ai-brand-mention-check) | New icons (see Icons) |
| `make_icons.py`, `VISUALS-PLAN.md` | none | the icon generator; the screenshots plan |

## podcast-transcriber repo-folder fixes for the known drift
Already in the live repo folder (tree `61e24260`), so nothing to stage: the README has no "## Deploying from the repo" section; `confirmRights` has no prefill (the box starts unticked); the free-plan cap is 15 audio minutes (`src/config.py` `FREE_PLAN_MINUTES = 15`, README Limits, input form description). Live since build 0.1.7 (manual push of this folder, apify-push run 50471650460, 19 Dec 2026; `ops/live-manifest.json`).

## Icons
One system for the 8 public actors: 512x512 PNG, rounded square radius 96 px, navy `#0F1E3D`, a white line icon, one accent `#3B82F6`, no check badges. Generated at $0 with Pillow by `python3 apify-actors/proposals/pass2-customer-eye-2026-12-19/make_icons.py`. Icon paths differ today: 7 actors keep `logo.png` at the folder root, ai-brand-mention-check keeps `.actor/icon.png`; each staged icon sits at its actor's own path. Apify shows the icon uploaded in Console, so the upload is by hand (Gavriel, after Dvir's yes). The repo copies need not change; if they do, the generator tests that pin today's icons change in the same commit (`tests/test_listing.py` broken-link-auditor and podcast-transcriber icons, `ai-brand-mention-check/tests/test_icon.py`, `tests/test_trust_copy.py` pagespeed icon).

## When the staged ai-brand-mention-check files move live
Also update the repo-level pin of its live description in `apify-actors/tests/test_listing.py` (`LIVE_DESCRIPTIONS`) and the `"Free Apify plan: 1-question sample"` checks in `apify-actors/tests/test_trust_copy.py` in the same commit. Move these copies, not the pass 1 S6 copies (these include S6).

Checked by `apify-actors/tests/test_staged_2026_12_19.py`: every staged file is under this folder, selects no live actor, the actor suites pass on an overlay of the live folder plus these files, and the icons match the spec.
