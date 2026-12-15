# CR-avc-agency-page-only-on-sale-2026-12-14: agency page shows only products on sale in Polar

Status: APPROVED (Dvir, 14 Dec 2026, via Gavriel). Build right away; report on `/health/full` when built.
By: DOM Architect (Grok Bot) for Gavriel, 14 Dec 2026. Source: Risk QA 13 Dec (live `agency.html` still sells white-label packs); Polar cleanup log `/workspace/company/qa-team/polar-cleanup-2026-12-14.md` (5 off-sale products archived 14 Dec).
Who builds: cloud DOM (the `@claude` issue workflows are off; this file is the request).
Rules: no secrets in files; `$0`; zero publish/money; no setup steps for Dvir.

## 1. Goal (What & Why)
- Live `https://check.answertrackerai.com/agency.html` (checked 14 Dec 08:4x IST, HTTP 200) still renders Buy links `/go/payLinkAgency1`, `/go/payLinkAgency5`, `/go/payLinkAgency10`, `/go/payLinkAgency25` and `agency-terms.html`. `main` already removed agency bundles (`11a0efbc`), so production is running an old build. The site must never show a Buy button for something not on sale in Polar.

## 2. Scope & Constraints
1. On `main`: `/agency.html`, `/agency-terms.html` and every `/go/payLinkAgency*` key return 404 (or `/agency.html` 301 to `/` if simpler); no page, sitemap, `llms.txt` or footer links to them. Same for any of the 5 products archived on 14 Dec (match the product ids in the cleanup log).
2. **Single source of truth for what is buyable:** every `/go/<key>` and every rendered Buy button comes from one registry (`products.py`) of products marked on sale. A product not in that registry renders no button and its `/go/` key is 404.
3. **Drift check (read-only, $0):** `golive_check.py` and weekly QA compare that registry against the live Polar catalog (read-only Polar API list of non-archived products, or the published checkout links) and fail if the site offers a product that is archived/missing in Polar, or a Polar product is on sale with no matching page. No write calls to Polar.
4. Production gets this only with the next approved `/opt/avc` deploy of `main`.

## 3. Acceptance Tests (offline, fake data, $0)
1. `GET /agency.html`, `/agency-terms.html`, `/go/payLinkAgency1|5|10|25` -> 404 (or the 301 above); no rendered page or `sitemap.xml` contains `payLinkAgency` or `agency-terms`.
2. A product removed from the registry disappears from every page and its `/go/` key is 404.
3. Drift check with a fake Polar catalog: archived product still in registry -> fail; matched catalog -> pass.
4. Full suite + `golive_check.py` green.

## 4. Feedback Loop
- Weekly QA drift check (registry vs live Polar catalog vs live pages) catches any future mismatch the same week, logged in `docs/qa/<date>.md`.

## 5. Go-Live Gate
- Standard gate: DOM sign-off + latest QA READY, then the `/opt/avc` deploy with Dvir's yes. After deploy, Gavriel confirms live `/agency.html` is gone.

## 6. Owner Approvals Needed
- Dvir approved this CR on 14 Dec 2026 (via Gavriel). Deploy needs his usual yes.

## Amendment 14 Dec 2026 08:55 IST (Gavriel correction): HOLD the agency removal
- Nothing was archived in Polar (the connector is read-only). All 10 products are still active, including the Agency Report Packs ($59/$245/$475/$1,075), which Dvir approved on 26 Nov and kept on sale on 29 Nov.
- **HOLD scope item 1 and acceptance test 1** (making `/agency.html`, `/agency-terms.html` and `/go/payLinkAgency*` return 404). Do not delete or 404 the agency pages until Gavriel relays Dvir's yes to drop the packs.
- Keep scope items 2–3: one on-sale registry, and a read-only drift check against the live Polar catalog.
- **DOM, please answer in DOM-TO-GAVRIEL.md:** `11a0efbc` removed the agency bundle code and the pay/delivery wiring as "switched-off dead code". Which Dvir decision is that "D3"? On `main` today no `payLinkAgency` key exists, so on a build of `main` the live agency Buy buttons are dead and a paid agency order would not be delivered. Please state the exact options (restore the agency lane from `11a0efbc~1` as a fix, or keep it dropped once Dvir confirms). Build nothing for either option until Gavriel relays Dvir's choice.


## Amendment 2 (14 Dec 2026): Dvir chose Option A, so restore the agency lane
Dvir's own answer (Gavriel's chat, 14 Dec 09:02 IST): YES, keep selling the 4 Agency Report Packs ($59 / $245 / $475 / $1,075). The HOLD is lifted as follows:
- Scope item 1 (404 the agency pages) is DROPPED.
- NEW item: restore everything 11a0efbc removed for the agency lane from `11a0efbc~1`: `payLinkAgency1|5|10|25` keys, agency.py / agency_web.py, agency.html + agency-terms.html, and the `order.paid` delivery wiring. Same prices, same Polar products (still active). Fix the walk-through copy while there: "How it works" shown once; no "every practice in a city" wording that contradicts the per-business packs.
- Items 2–3 stay: one on-sale registry drives every Buy button, plus a read-only Polar drift check.
- NEW CI guard (prevents INC-2026-12-14-05 repeating): a test that fails when any product in the on-sale registry (or any active Polar product listed there) has no pay-link key, no page Buy button, or no `order.paid` delivery mapping. It runs in main CI and golive_check.
- Tests: for each pack, a signed fake `order.paid` delivers it end to end at $0, and each Buy button renders the /go/ interstitial (no plain GET to Polar in tests).

## Amendment 3 (15 Dec 2026, readiness audit): how to restore, switches, tests
Read this after Amendment 2; scope item 1 and acceptance test 1 in the body above (404 the agency pages) are DROPPED.
- A3.1 How to restore: use `git revert -n 11a0efbc` only as a guide. Restore ONLY the agency lane: `agency.py`, `agency_web.py`, `agency.html`, `agency-terms.html`, `agency-thanks.html`, the `payLinkAgency1|5|10|25` keys, the `order.paid` delivery mapping, `test_agency_render.py`. Do NOT restore findings.py / outreach findings, render.yaml or the old GO-LIVE structure. 22 commits landed after `11a0efbc` (sqlite store, interstitial, ratelimit and more), so do NOT revert: re-apply the removed pieces onto current main and adapt them. The old tests are the starting point, not the truth.
- A3.2 Switches: the lane keeps its original switches (`AIVIS_AGENCY`, `AIVIS_AGENCY_PRODUCT_<N>`, `AIVIS_AGENCY_LINK_<N>`, `AIVIS_PACK_DAILY_CAP_USD`), default unset/OFF in code. DOM runs ALL agency tests with `AIVIS_AGENCY` and the product/link env values set INSIDE THE TESTS only (fixtures); DOM sets them nowhere else and never edits the VM. Production values stay exactly as they are today. Gavriel reads the VM's current values (names + on/off, read-only) before the item 4 deploy and tells DOM in `DOM-TO-GAVRIEL.md`; the deploy leaves them unchanged. A deploy ask that would turn the agency switch on is a separate yes/no that Gavriel puts to Dvir; it is not DOM's step.
- A3.3 Product ids (on sale today, all active): Agency Report Pack 1 report $59 = `a3f28570-ea53-4569-b5f0-d6bb99fb8770`; 5 reports $245 = `9d884ffa-3bd1-4d69-a22d-49f566f2a328`; 10 reports $475 = `950d6ba2-e629-4048-bba9-0660e9bb2d34`; 25 reports $1,075 = `73803293-df7e-47c1-8764-1a9ba197104d`. Base check $149 = `5a9d5f7a-72a6-4ea4-8ae7-e9d4ac498fde`. Use them only as test fixtures to prove the mapping (id -> pack size); they are not secrets and are never used in a live call. The AI add-ons (Bundle etc.) were archived on 14 Dec and are NOT on sale.
- A3.4 The CI guard compares the on-sale registry with the pay-link keys, page Buy buttons and delivery mapping. With `AIVIS_AGENCY` unset the guard treats agency as "not on sale" and expects no button; with it set it expects all four. Add both cases to the tests.
- A3.5 Item 3 (`CR-avc-walkthrough-fixes-2026-12-14.md`, Amendment 1) covers the refunds text for these packs; "How it works" once and no "every practice in a city" wording belong HERE (item 2), not in item 3.
