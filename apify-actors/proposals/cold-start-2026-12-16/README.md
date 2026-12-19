# Cold-start pack for the 8 Apify Store actors (staged, 16 Dec 2026)

Request: `docs/requests/CR-apify-cold-start-pack-2026-12-16.md` (queue item 9), Part B. Written by DOM.

**Nothing here is live.** These files sit outside every actor folder on purpose: a merge that changes `apify-actors/<live actor>/` makes `apify-push` rebuild that actor. Applying a pack is a separate change, one actor a week, after DOM's E2E sign-off, a READY `docs/qa/<date>.md` and Dvir's yes through Gavriel. No price, visibility or slug change is part of any pack.

## Per actor (`<actor>/`)

| File | What it is |
|---|---|
| `README.md` | The proposed Store README. First line = `# ` + the proposed title; first screen with Returns, Cost (Pricing tab, no amounts) and a JSON input; who it is for; how to use it; illustrative output; limits; API (cURL, Python) and MCP sections; ends with the Permissions section |
| `listing.json` | `title`, `description`, `seoTitle`, `seoDescription`, `categories` (proposed), `keywords` (each with its source and date, or `"estimate"`) |
| `examples.json` | 2-3 small inputs, each valid against the actor's current `.actor/input_schema.json`; reserved example domains, or the actor's own current prefill |
| `sample-output.json` | Example rows, labelled `illustrative` (no real dated run was made for this pack: no runs from our account) |

`domain-checkup-report/live_listing_snapshot.json` is the prepared update of `domain-checkup-report/tests/live_listing_snapshot.json` (its README is sha256-pinned). It is applied only together with that actor's push.

## Demo inputs and the free-plan caps (paid-AI actors)

A demo is the prefilled input a visitor runs on their own account; we never run demos from our account to create activity.

- `ai-brand-mention-check`: **free Apify plan: a 1-question sample** (1 question on 1 engine, not charged; `src/config.py` `FREE_SAMPLE_QUESTIONS = 1`). Beyond the sample no paid row runs on the free plan (`DEFAULT_FREE_PLAN_MAX_ROWS = 0`; the push baseline refuses a push while `FREE_PLAN_MAX_ROWS` is set on the live actor). Paid plan: at most 60 rows (question x engine) per run. The pack's demo inputs are 1 and 2 rows.
- `podcast-transcriber`: **free Apify plan: at most 15 audio minutes per run in total** (`src/config.py` `FREE_PLAN_MINUTES = 15`, minutes rounded up per episode); an episode that would pass it is skipped with `free_plan_cap`. A publisher transcript uses no speech-to-text minutes. Demo 1 is the current prefill (a 167-second public-domain recording, so 3 minutes) with add-ons off; demo 2 caps itself at 15 minutes.

## Keywords and categories

Two keywords have a dated source: "domain due diligence" (domain-checkup-report #30) and "dmarc" (#77), both from the 12 Dec 2026 Store rank check quoted in the request. All other keywords are marked `"estimate"`. The weekly attribution report (`apify-actors/tools/apify_attribution.py`) tracks up to 3 of them per actor as target queries. Category ids (checked 16 Dec 2026): `DEVELOPER_TOOLS`, `SEO_TOOLS` and `OTHER` are proven by the live domain-checkup-report listing (`domain-checkup-report/tests/live_listing_snapshot.json`). `AI`, `AUTOMATION`, `BUSINESS`, `LEAD_GENERATION` and `MARKETING` are on Apify's published category list but no listing of ours uses them yet, so confirm each in the Console category picker before applying a pack that names it. `podcast-transcriber` has no category live; three are proposed.

## Applying one actor (later, with the yes)

Copy into `apify-actors/<actor>/`: `README.md` over `README.md`; the four text fields of `listing.json` into `.actor/actor.json`; update `LIVE_DESCRIPTIONS` in `apify-actors/tests/test_listing.py`; for `domain-checkup-report` also copy `live_listing_snapshot.json` over `tests/live_listing_snapshot.json`. Store text then goes out through `tools/sync-store-meta.py` (or Console), and Gavriel adds a row to `docs/requests/apify-listing-changes.md` on the day it is live.

## Checks

`apify-actors/tests/test_cold_start_pack.py` (offline): listing limits, examples against the input schemas, README lint (banned claims, dollar amounts, "not charged" wording, vendor names beyond the current listing, link hosts, Permissions last, H1 = title), sample rows use real dataset fields, the domain-checkup snapshot matches, and no proposals path can select a live actor for a rebuild.
