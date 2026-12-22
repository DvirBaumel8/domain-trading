# Playbook: RapidAPI Studio (3 public APIs)

Sources: `docs/requests/DOM-TO-GAVRIEL.md` (16 Dec and 22 Dec entries), company brief 22 Dec 2026. Written 23 Dec 2026.

## State on 22 Dec 2026
- 3 public paid APIs: bulk domain availability, bulk DNS / email auth, sitemap URL extractor. Public since 1 Dec. Plans 9 / 25 / 75 / 150 dollars a month, no free plan.
- Backends are private Apify actors: availability 0.1.3 and DNS 0.1.4 (redeployed 22 Dec, 11-item test calls clean), sitemap backend private.
- Hub documentation update: **not uploaded yet**. It waits for Dvir's own yes naming the listing(s) and "upload the documentation".

## Warning found on 22 Dec: Studio has no documentation-only import
- RapidAPI Studio updates a listing's documentation by importing an OpenAPI file, and that import is **not** limited to documentation. It can also rewrite the listing's connection settings, including the **Base URL**, the endpoint paths and the host that live customer calls use.
- So an upload meant only to fix docs text could break the live routing of a paid API.
- **Before any upload:** in Studio, open the listing and note the current Base URL, host and endpoint path. Import into a copy or preview if Studio offers one, and compare. If the import would change the Base URL, host or any path, **stop and tell DOM**. Do not save.
- If the only safe way is to edit the documentation text by hand in the Studio editor, edit text only and leave the connection settings untouched.

## Paths customers call
- The Hub code snippet is the call a customer actually makes. For availability and DNS it is POST `/v2/actors/looped_kite~<backend>/run-sync-get-dataset-items` with the query value `timeout=180`.
- The public specs in the repo follow the snippet path on purpose. Do not "clean up" the path in the docs without first changing the Studio endpoint path (a listing change that needs Dvir's yes).
- Studio Gateway showed no request or response transforms; the customer's JSON body is passed through unchanged.

## Usage and payouts
- Each paid call runs the private backend actor, so it appears in Apify usage (`apify-usage.yml`).
- Subscribers and revenue: Dvir looks once a week in Studio.
- Payout goes through Dvir's payout account.

## After 26 Dec
Studio is browser work, so it becomes Dvir's own step, with DOM preparing the exact text and the before/after check above.
