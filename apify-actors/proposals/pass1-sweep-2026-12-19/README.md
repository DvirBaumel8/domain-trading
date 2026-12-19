# Pass 1 sweep, staged actor change (CR-pass1-sweep-remaining-29-fixes-2026-12-19, item S6)

Staged only. Nothing here is pushed, synced or published, and no live `apify-actors/<actor>/` folder changed. Moving a file live is a copy onto its live path, after Risk CLEAR and Dvir's yes for that actor (`ai-brand-mention-check` is manual push only, so the copy alone rebuilds nothing; the push is a separate yes).

| Staged file | Live source path | Change |
|---|---|---|
| `ai-brand-mention-check/.actor/actor.json` | `apify-actors/ai-brand-mention-check/.actor/actor.json` | `"version": "0.3"` -> `"0.2"`: Apify has no 0.3; the 18 Dec push built 0.2.9 into version 0.2 (`apify_push_source.py` falls back to the latest existing version). Nothing else changes |
| `ai-brand-mention-check/tests/test_listing_rules.py` | `apify-actors/ai-brand-mention-check/tests/test_listing_rules.py` | the pinned version follows (`0.2`) |
| `ai-brand-mention-check/CHANGELOG.md` | `apify-actors/ai-brand-mention-check/CHANGELOG.md` | one line under Unreleased |

`proposals/pass2-customer-eye-2026-12-19/ai-brand-mention-check/` holds later copies of the same three files that already include this change; when both are approved, move only the pass 2 copies.

Checked by `apify-actors/tests/test_staged_2026_12_19.py` (the actor's suite runs on an overlay of the live folder and these files).
