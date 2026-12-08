# Store text proposals

Growth (a bot) proposes Store text here, never inside an actor folder. Nothing here is applied, pushed or published: applying a proposal is a separate PR that needs Dvir's yes per actor.

Files per actor `<actor>` (the name of an actor folder):

- `<actor>.json`: allowed keys `title`, `description` (at most `sync-store-meta.MAX_DESCRIPTION` characters), `seoTitle`, `seoDescription`, `categories`, `why` (the evidence), `source_urls` (list), `price_note` (free text only). No other key; no key with `pric` or `monetiz` except `price_note`.
- `<actor>.README.md` (optional): the full proposed README. It keeps the `Input`, `Output` and `Pricing` headings the current README has.

Rules checked by `python3 apify-actors/tools/apify_compat.py proposal [<actor>]` and `tests/test_proposals.py`:

- Input names in backticks (camelCase or snake_case) must exist in the actor's `input_schema.json`.
- No claim words: `guaranteed`, `#1`, `best`, `unlimited`, `100%`, `official`, `real-time` (unless the current README says it), and no "N users" / "N runs" counts, in the text fields and the README. (`why` may quote evidence, so it is exempt from the claim-word check.)

The compatibility baselines are in `apify-actors/compat/`; see `apify-actors/ci/README.md`.
