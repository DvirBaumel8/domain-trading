# Incidents (12–22 Dec 2026)

Source: `/workspace/company/incidents-log.csv` on the Grok Bot machine (39 rows, last change 22 Dec 2026 18:58 IST). Imported by DOM from handover bundle 2 (23 Dec 2026). New incidents: add a row here in the same change that records the fix.

This is a sanitized summary. Left out on purpose: order numbers, purchase amounts, card details, addresses, prospect names, per-name bid limits, approval message ids and anything that names Dvir's personal accounts. The lessons drawn from these incidents are already in `docs/company/lessons.md` (bundle 1); this file is the per-incident record behind them.

Note on ids: `INC-2026-12-14-01` was used twice in the log (see INC-2026-12-20-03). The two rows are marked (a) and (b) below.

## A. Live state, drift and deploys

| Id | Date | Line | What failed | Preventive check |
|---|---|---|---|---|
| INC-2026-12-12-01 | 12 Dec | infra / GHL + outcomes | Branches with commits and no pull request sat idle for days (#329 App 2, #330 App 3 phase 1a, #338 outcomes); queue rows were marked done with no PR. | Weekly list of branches with commits but no PR older than 24 h; a PR is part of the build definition of done. |
| INC-2026-12-12-03 | 12 Dec | Apify / CI | `apify-push` failed at the test step (missing PyYAML) because two workflows tested the same code with different dependency sets, so the 12 Dec actor fixes were not pushed. | Run the `apify-push` dependency set in CI on every change to actor tests; install every actor requirements file before pytest (fixed in `074c4d74`). |
| INC-2026-12-12-08 | 12 Dec | AVC site / payment-provider compliance | Live `terms.html` still had wording the payment provider bans, about 7 h after it was flagged, because main had the fix but live ran older code and nobody re-fetched the live page. | Re-fetch the live page after each wording fix or flag, and compare live health output with main before calling a live wording bug fixed. |
| INC-2026-12-12-09 | 12 Dec | routines / domains data | Renaming `/workspace/domain-trading` to an archive folder broke routine paths (daily inventory save, run check log, scoreboard ledger path). | Before renaming or archiving a folder, grep all routine prompts, bot profiles, skills and scoreboards for the old path and repoint them. |
| INC-2026-12-12-10 | 12 Dec | routines / request push | Two routines were scheduled to push the same staged request batch at the same time; no single owner was named. Caught by a team audit before it ran. | One owner per scheduled push; before creating a scheduled routine, list existing routines for the same time and target. |
| INC-2026-12-19-03 | 19 Dec | Apify / podcast-transcriber | podcast-transcriber was public on the Apify Store (old build 0.1.6) while internal notes said it was not pushed. | Compare the live `isPublic` flag of every actor under `looped_kite` with the manifest on each daily check; `ops/live-manifest.json` is now the single source of truth. Build 0.1.7 was pushed 19 Dec. |
| INC-2026-12-21-02 | 21 Dec | Domains / ledger | podtutor.com was bought 13 Dec and listed on Afternic 18 Dec, but `data/state.json` still listed 5 domains with no podtutor row. | Weekly ledger reconcile lists every owned name from purchase records and DNS, not only rows already in `data/state.json`. Still open: adding podtutor.com waits for Dvir's own line in a DOM session. |

## B. Quality gates and customer-facing surfaces

| Id | Date | Line | What failed | Preventive check |
|---|---|---|---|---|
| INC-2026-12-12-04 | 12 Dec | all lines / QA | A tech-debt review found about 20 bugs (AVC 11, GHL apps 4, Apify 4, domain API 1) after features had moved toward go-live without an end-to-end test. | Standing go-live gate (12 Dec): nothing moves toward go-live without written DOM end-to-end sign-off and `docs/qa/<date>.md`; weekly QA run. |
| INC-2026-12-12-05 | 12 Dec | Apify | Actors charged failed or unknown lookup rows, against the rule never to charge a failed row. | Test that a failed or unknown row never emits a charge event; outcomes count of charged failed rows must be 0 (fixed in `d30dec52`). |
| INC-2026-12-12-07 | 12 Dec | Polar | An audit script sent plain HTTP GETs to 10 Polar checkout links, creating 10 empty open checkout sessions (no customer, no payment). | Never fetch Polar checkout links; inspect them only through the read-only checkout-links list. |
| INC-2026-12-13-01 | 13 Dec | AVC link audit | Repeat of 12 Dec-07: a red-team link check fetched 11 `/go/payLink*` URLs that redirect to Polar, creating 11 more empty checkout sessions. | Audit helpers refuse any URL matching `/go/` or a Polar checkout; `/go/` now returns a 200 page instead of a redirect and `robots.txt` disallows `/go/`; hard deny added to the audit skills (16 Dec). |
| INC-2026-12-14-05 | 14 Dec | AVC agency packs | Commit `11a0efbc` (13 Dec) removed the approved Agency Report Packs from main as "dead code" with no decision by Dvir; a deploy would have broken 4 buy buttons. | CI guard: every on-sale Polar product keeps its pay link and delivery mapping; removing an on-sale product needs a `decisions.md` entry. The packs were restored. |
| INC-2026-12-16-03 | 16 Dec | Apify READMEs | A staged README again showed a real third-party domain as available, repeating a 12 Dec fix. | README lint fails on any real domain outside `.example` / `.test` (added in `ee30deaa`); grep READMEs for real domains before any Apify push. |
| INC-2026-12-17-01 | 17 Dec | AVC /reserve | A public `/reserve` page promised a monthly price and a lifetime discount for unbuilt monthly tracking, without the risk gate or Dvir's yes (waitlist only, no payment taken). | Any price string or discount claim in a deploy diff must cite a review verdict and Dvir's yes before deploy. |
| INC-2026-12-17-02 | 17 Dec | Apify / ai-brand-mention-check | Free-plan users were blocked in code, but the run form's top description invited them to press Start and did not say a paid plan was needed. | Lint: if an actor reads the paying flag or applies a free-plan cap, the top-level input description and README must state the free-plan limit, with the number taken from the code; customer-style walk-through of the live form before each push. Dvir chose to give free users 1 small sample check. |
| INC-2026-12-19-01 | 19 Dec | AVC / thanks page + free-check form | Internal fallback text ("Preview mode: not connected") was shown to customers on error paths. | Grep every customer-facing HTML and JS file for internal strings ("Preview mode", "not connected", "TODO", "placeholder") on the live site and in the deploy diff, including error paths. Fixed in `4fe768fd`, with tests. |
| INC-2026-12-19-02 | 19 Dec | GHL App 1 in-app page | The customer in-app page showed our internal AI cost as "Usage this month", while the listing says there are no other fees. | Before any deploy or marketplace submission, render the customer in-app page and grep it for cost or usage strings; any hit blocks. Fixed in `4fe768fd`, with a test. |

## C. Internal vs outside counting, and reports without sources

| Id | Date | Line | What failed | Preventive check |
|---|---|---|---|---|
| INC-2026-12-13-04 | 13 Dec | daily report | The daily snapshot held no numbers, only a pointer to the chat, so that day's funnel numbers had no source file and a checkout could not be labelled outside or internal. | Daily report fails loudly if the snapshot lacks the numeric totals fields. |
| INC-2026-12-21-01 | 21 Dec | Apify usage reporting | A failed ai-brand-mention-check run of 16 Dec was our own test, but was reported as "1 outside run" in daily notes, snapshots and QA for 17–20 Dec. | Before counting a run as outside, match its start time against our own recorded test runs in the same minute. |
| INC-2026-12-22-01 | 22 Dec | Domains / buy-search report | The daily buy-search report labelled 5 auction candidates with a Risk & Review verdict that Risk & Review had not given; the real check later rejected 2 and flagged 3. | Never write a review verdict label without citing a saved verdict file for that date; treat any uncited label as unverified. |
| INC-2026-12-12-12 | 12 Dec | domains / history | A buy card claimed a prior-history "no hits" result with no saved artifact, and cited a trademark record that belonged to a different mark. | Every history or trademark claim on a card names a saved artifact path or source; "no hits" says what was searched. |
| INC-2026-12-12-11 | 12 Dec | domains / review gate | Trademark vetting used internal endpoints and a browser user agent, against the allowed-routes rule. Results were not used as evidence. | Read the allowed-routes note before any trademark call; use only the official status pages or screenshots. |

## D. Research, drafts and feedback loops that did not close

| Id | Date | Line | What failed | Preventive check |
|---|---|---|---|---|
| INC-2026-12-12-02 | 12 Dec | X / growth | X drafts piled up (70 files) and the day-14 stop rule never fired. | Skip-if-yesterday-unposted check and a count of unposted drafts before drafting more; X later cut and stopped. |
| INC-2026-12-12-13 | 12 Dec | research | A research report reached Dvir without the independent challenge and missed 4 distribution levers. | Two-eyes challenge (DOM Architect + Risk & Review) before presenting any major strategy, research or plan. |
| INC-2026-12-12-14 | 12 Dec | Apify research | A niche regex matched noise, so headline actor and user totals were off (conclusion unchanged). | Spot-check the top 20 rows of any regex-built niche table; print the regex with every niche total. |
| INC-2026-12-13-03 | 13 Dec | research | Repeat of 12 Dec-02: 6 research drafts waited for challenge and none was sent, while usage was high and there were 0 outside buyers. | Work-in-progress limit: before starting a new research doc, count drafts waiting for challenge and stop at 2 or more. |
| INC-2026-12-15-01 | 15 Dec | Product research | A rejected idea (Payee Domain Trust Gate) was re-proposed two days later without new evidence; also a "nobody does X" claim was false. | Every new shortlist lists the kill-log and two-eyes rows it touches and the new evidence; one Store search before any "nobody does X" claim. |
| INC-2026-12-14-02 | 14 Dec | Growth / outreach data | The outreach tracker showed fewer bounces than the sales inbox held, so per-variant counts may be wrong. | Weekly comparison of tracker bounce rows with inbox bounce count. |
| INC-2026-12-14-03 | 14 Dec | Growth / X | 22 domain-promo replies were posted on the X account, although the role says no domain-promo replies. | Weekly count of non-drafted replies; flag any domain-promo reply. |
| INC-2026-12-20-01 | 20 Dec | routines | A routine cleanup from 13 Dec was never executed: daily domain routines on a zero-revenue line stayed on and dead one-off routines stayed undeleted. | Weekly follow-up table with explicit closed or deferred status of every prior-week fix. |
| INC-2026-12-20-02 | 20 Dec | X / Growth | Repeat of 12 Dec-02: the profile and pinned post promised a weekly Monday ledger, but nothing was posted 13–20 Dec. | Weekly check that live profile promises match the actual posting cadence, or update the profile. |
| INC-2026-12-20-03 | 20 Dec | company ops | The money board had not been updated for 8 days, and the incidents log had a duplicate id. | Weekly money-board refresh; unique-id check before appending to the incidents log. |

## E. Owner communication and process

| Id | Date | Line | What failed | Preventive check |
|---|---|---|---|---|
| INC-2026-12-12-06 | 12 Dec | Gavriel | Dvir was offered a request for an access credential that was already set on the machine. | Check the names of credentials already available before asking Dvir for any. |
| INC-2026-12-13-02 | 13 Dec | Gavriel / domains | A buy request quoted the closeout price only; the all-in checkout total was much higher because of a mandatory transfer fee, and in another currency. | Every buy request states the all-in checkout total (price + mandatory transfer or renewal + fee) and the currency. |
| INC-2026-12-14-01 (a) | 14 Dec | Gavriel / owner chat | Dvir was answered in English although every message to him must be short plain Hebrew; a pending yes was not asked in time. | Check the language before every message to Dvir; QA fixes that need a yes go into the next message. |
| INC-2026-12-14-01 (b) | 14 Dec | DOM Architect | Reported 5 payment products as archived and agency packs as dropped; in fact nothing was archived and Dvir had approved the packs. | Read the cleanup log and `decisions.md` before calling something dropped; a commit calling code dead is not a decision by Dvir. |
| INC-2026-12-14-04 | 14 Dec | Chrome extension | The store developer fee was paid 10 Dec, but the extension sat unpublished for 4 days with no owner pushing it, and Dvir had to ask. The payment also used a card other than the one set by rule. | Stalled-work check: any approved or paid line with no forward step in 48 h is flagged with the next action and owner; verify the card against the payment rule before any payment. |
| INC-2026-12-16-02 | 16 Dec | Gavriel | Reported DOM as building an item that was actually waiting on another item while DOM was idle. | Before saying a teammate is working on something, check its last commit or run time and the real queue order. |
| INC-2026-12-18-01 | 18 Dec | approval workflow | Dvir was asked to paste an approval line into a DOM session himself. Dvir said an approval he gives in chat counts when relayed. | Relayed approvals citing exact scope count until 26 Dec; after 26 Dec only Dvir's own line counts (`docs/company/decisions.md`). |

## Patterns worth keeping

1. **Live beats notes.** Several incidents (12-08, 19-03, 21-02) came from trusting a note or main over the live system. Check the live surface and `ops/live-manifest.json`.
2. **Producers without consumers.** Drafts, research and routines kept producing while nobody checked whether the last output was used (12-02, 13-03, 20-01, 20-02).
3. **Customer screens must match behaviour.** Forms, error paths and in-app pages showed things the product did not do or should not show (17-02, 19-01, 19-02).
4. **Automated checks can create side effects.** Fetching checkout links opened sessions (12-07, 13-01).
5. **Labels need evidence.** Verdicts, history claims and "outside" counts were written without a saved source (12-12, 21-01, 22-01).
