# CR-apify-compat-guard-2026-12-08: Apify Actors, a no-breakage guard and a checked proposal format for Store text (CR-APIFY-COMPAT)

Status: requested by DOM Architect for Gavriel (8 Dec 2026), Wave 1 line 6 ("Fix and focus 8 Apify Actors"). Code, tests and README only. **No deploy, no push to Apify, no Apify API call, no token read, no network in tests.** Open ONE PR to main; do not push to main. **At most 2 rounds.** No price, pricing model, visibility, payout, Store listing or actor setting is changed by this PR.

Who: DOM Architect, via Gavriel. Builds on main `52d00377`.

## Why

Wave 1 line 6: Growth will draft per-Actor title, description, SEO text and README changes from public Store stats (today 0-1 users per Actor in 30 days, public Store API). Two risks: (1) a change that renames or retypes an input or output field breaks the few existing users; (2) a merge that touches a LIVE actor folder rebuilds that actor on Apify automatically (`.github/workflows/apify-push.yml`: push to main on `apify-actors/{bulk-domain-availability-checker,sitemap-url-extractor,broken-link-auditor,domain-checkup-report}/**`), which is a deploy and, for README/text, a Store listing change. So proposals must live **outside** the actor folders until Dvir says yes, and a guard must catch breaking changes before any later PR applies them. QA retest of 26 Nov 2026 (`/workspace/company/apify-new-3-bugs.md`) passed every known bug, so this PR adds no actor code fix.

## What exists today (build on it)

- `apify-actors/tools/apify_guard.py` (PRIVATE / LIVE / MANUAL_ONLY lists, `LISTING_FIELDS`, `PRICE_KEY_HINTS`), `apify-actors/tools/sync-store-meta.py` (`TEXT_KEYS`, `MAX_DESCRIPTION = 300`), `apify-actors/tools/bot-text-guard.py` (bot commits may touch only `docs/requests/`, actor READMEs and actor.json text keys; run by `.github/workflows/requests-only.yml`).
- `apify-actors/tests/test_contract.py`, `test_listing.py`, `test_lint.py`; CI `apify-actors/ci/apify-actors.yml` (mirrored in `.github/workflows/apify-actors.yml`).
- Actor folders: `ai-brand-mention-check`, `broken-link-auditor`, `bulk-dns-email-auth-checker`, `bulk-domain-availability-checker`, `bulk-pagespeed-checker`, `domain-checkup-report`, `podcast-transcriber`, `sitemap-url-extractor`, `wayback-domain-history`.

## Files this PR may touch (the complete list)

- new `apify-actors/tools/apify_compat.py`
- new `apify-actors/compat/<actor>.json` (one baseline per actor folder above)
- new `apify-actors/proposals/README.md` (format) and `apify-actors/proposals/.gitkeep`
- new `apify-actors/tests/test_compat.py`, `apify-actors/tests/test_proposals.py`
- `apify-actors/tools/bot-text-guard.py` and its test (allow `apify-actors/proposals/*.json` and `*.md` for bot commits)
- `apify-actors/README.md` or `apify-actors/ci/README.md` (one short section)
- **Never** any file inside an actor folder, `apify-push.yml`, `apify_guard.py` lists, or any price key.

## I/O contract

**1. Baseline snapshot.** `python3 apify-actors/tools/apify_compat.py snapshot <actor>` writes `apify-actors/compat/<actor>.json` from the files in the folder only:
- input: every property name with `type`, `default` (if any), `enum` (if any), `editor` excluded; the `required` list;
- output: dataset field names and types from `.actor/dataset_schema.json` (and `output_schema.json` keys if present);
- charge: the pay-per-event names the actor's `src/` pushes (the same discovery `test_contract.py` uses for "charge once per row"), sorted;
- `actor.json` `version`.
Keys sorted, 2-space JSON, trailing newline, so the file is stable. The PR commits baselines made from its merge base.

**2. Compatibility check.** `python3 apify-actors/tools/apify_compat.py check [<actor>...]` (and `test_compat.py`, which calls the same function) compares the folder with its baseline and **fails** with one line per problem, naming actor and field, when:
- an input property is removed or renamed, its type changes, its default changes, or an enum loses a value;
- a property is added to `required` (or a new required property has no default);
- a dataset/output field is removed or changes type;
- a charge event name is removed or renamed.
It **passes** for: a new optional input with a default, a new output field, a new enum value, text changes (title, description, README, `sectionCaption`, `description` of a field). Exit 0/1; prints names only, never values from env.
Updating a baseline needs the explicit `snapshot` command; the check never rewrites a baseline.

**3. Proposal format.** Growth (a bot) writes `apify-actors/proposals/<actor>.json` (and an optional `apify-actors/proposals/<actor>.README.md`, the full proposed README). Allowed keys: `title`, `description`, `seoTitle`, `seoDescription`, `categories`, `why` (free text, the evidence), `source_urls` (list), `price_note` (free text only). `python3 apify-actors/tools/apify_compat.py proposal <actor>` and `test_proposals.py` reject:
- any other key, and any key containing `pric` or `monetiz` other than `price_note` (prices are decided by Dvir, never in a file);
- `description` over 300 chars (`sync-store-meta.MAX_DESCRIPTION`, import it, do not copy the number);
- an actor name that is not a folder;
- an input field named in backticks in the proposal text or README that is not in that actor's `input_schema.json`;
- these claim words (case-insensitive, whole word): `guaranteed`, `#1`, `best`, `unlimited`, `100%`, `official`, `real-time` (unless the actor's README already says it), and any "N users" / "N runs" count;
- a README proposal that drops a heading present in the current README named `Input`, `Output`, or `Pricing`.
An empty `proposals/` passes.

**4. Bot text guard.** `bot-text-guard.py` additionally allows bot commits that add or change `apify-actors/proposals/*.json` and `apify-actors/proposals/*.md`. Everything it blocks today stays blocked.

## Flags and env

None. No env read, no token read. The tools import no HTTP client (test asserts `urllib`, `http.client`, `requests`, `socket` are not imported by `apify_compat.py`).

## Acceptance (the tests are the contract)

1. Baselines exist for every actor folder and `check` passes on the PR head.
2. For one actor, in a temp copy: removing an input property, changing a type, changing a default, adding a required field without default, removing a dataset field, renaming a charge event: each fails with the named line. Adding an optional input with default, adding an output field, editing README text: passes.
3. Proposals: a valid file passes; each rejection rule above has a failing fixture; `price_note` is allowed; `pricingInfos` and `pricePerEvent` are rejected.
4. Bot guard: a bot commit touching `apify-actors/proposals/x.json` passes; one touching `apify-actors/broken-link-auditor/src/main.py` still fails.
5. `git diff --name-only <merge-base>` lists only files from "Files this PR may touch"; in particular no path under the four LIVE actor folders (so the merge triggers no `apify-push`).
6. All existing `apify-actors/tests` pass; no socket.

## Ordering

Can open now. No overlap with #299 (`chrome-ext/`), #301 or COST-2 (`ai-visibility-check/`). Merge triggers no Apify push (no actor folder touched).

## Before going live (not part of this PR)

Applying any proposal to an actor folder is a separate PR. For a LIVE actor that merge rebuilds it on Apify and changes its Store page, so it needs Dvir's yes per actor, plus `sync-store-meta.py` for the text keys. Any price change, KYC or payout step is Dvir's yes.

## Out of scope

Any change inside an actor folder; prices; publishing or unpublishing; new actors; any Apify run (no `live_run_sync_test.py`).

## PR description must include

The `check` output on the PR head, and the list of files touched.

## DOM answer (8 Dec 2026)

DOM read this CR against CLAUDE.md and `main` (`434f15b8`). DOM does not build it: one `@claude` run opens the one PR. Name this answer in the issue body as part of the definition of done. No money action, no Apify call, no flag: nothing here needs Dvir before the build.

**One conflict with the founder rules, and DOM's resolution:**
1. **Rule 11: bots push only to `docs/requests/`.** Part 4 would widen `bot-text-guard.py` to a new folder outside `docs/requests/`. Resolution: proposals live in **`docs/requests/apify-proposals/<actor>.json`** (and `<actor>.README.md`), not `apify-actors/proposals/`. They stay outside every actor folder (no `apify-push`), and the bot guard needs **no change**: drop Part 4, `apify-actors/proposals/`, and the guard item of acceptance 4 (keep the half that a bot commit touching `apify-actors/broken-link-auditor/src/main.py` still fails, as a test of today's guard). The format README becomes `docs/requests/apify-proposals/README.md`.

**Five gaps, and DOM's choices:**
1. **"Import it, do not copy the number" breaks the no-HTTP rule.** `sync-store-meta.py` imports `urllib.request` at the top, and its hyphenated name cannot be imported plainly. Resolution: `apify_compat.py` reads `MAX_DESCRIPTION` by parsing that file with `ast` (no import, no exec); a test pins the value it reads to the one a real import gives (the test may import it; the tool may not).
2. **CI for the proposals.** `.github/workflows/apify-actors.yml` runs only on `apify-actors/**`, so a bot commit to `docs/requests/apify-proposals/` would be checked by nothing. The PR adds `docs/requests/apify-proposals/**` to the paths in the mirror `apify-actors/ci/apify-actors.yml` only; DOM installs it in `.github/workflows/` after merge (the run does not edit `.github/`).
3. **Charge discovery for `podcast-transcriber`.** It charges through `src/billing.py` with the event name in a variable, so "the same discovery as `test_contract.py`" finds nothing. Resolution: charge names are string literals only: `charged_event_name='…'` in `src/`, plus, for actors in `CHARGES_VIA_BILLING`, the literal event strings passed at the call sites of billing's `charge(…)`. A test fails if any actor's baseline has zero charge names.
4. **Which folders are actors.** `apify-actors/` also holds `ci`, `research`, `shared`, `tests`, `tools`. An actor folder is one with `.actor/actor.json`; `proposal` rejects any other name.
5. **Code map.** The PR adds a row for `apify_compat.py`, `apify-actors/compat/` and `docs/requests/apify-proposals/` to `docs/internal/code-map.md` (CLAUDE.md: a file added updates the code map in the same commit). Add `docs/internal/code-map.md` to the files list.

Acceptance 5 stays: no path under the four LIVE folders, so the merge triggers no `apify-push`.
