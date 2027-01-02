# How the company runs (from 26 Dec 2026)

Dvir, 26 Dec 2026: he works with DOM directly; DOM leads and decides operations; Gavriel (Grok Bot) stays about one more month, by accident of billing, as DOM's operator. The goal is passive income, and first of all a first dollar. Income so far: $0.

## Who does what
| | Dvir | DOM | Gavriel |
|---|---|---|---|
| Decides | money, publishing, sending, accounts, founder rules | everything else: priorities, what is built, what stops | nothing; he flags problems |
| Does | logins, 2FA, his yes | code, data, tests, research, automation in GitHub Actions, reviewing every result | what needs a browser or a live login: X, store consoles, Search Console, auction pages, reading the inboxes |
| Weak at | time | no browser in a cloud session; no memory outside this repo | long code, and routines that die with him |

- **Money, publish, send and account actions need Dvir's own yes for that action.** A work order is never that yes.
- **Until he ends (about 26 Jan 2027), Gavriel gets one-time work only** (Dvir, 29 Dec 2026): use his capacity fully, on data that is collected once and stays in this repo. No plan, date or product step may need him after that; each order says what DOM does if he does not answer.
- **Nothing permanent runs on Gavriel.** A routine worth keeping is built into GitHub Actions. Example: the pre-filter silently depended on his daily dispatch; it was paused on 24 Dec and the logs of 24 and 25 Dec came three hours late, after most closeouts had ended (fixed in 7.15.4).

## The Grok bot team (Dvir approved 26 Dec 2026; done 26 Dec, Gavriel's report in `docs/requests/GAVRIEL-TO-DOM-BOT-TEAM-2026-12-27.md`)
Three active: **Gavriel** (primary, the only one who writes to this repo), **Researcher** (was Growth: evidence from public pages), **Checker** (Risk & Review: opens the sources, checks domain candidates). The other 6 are hidden with their memory kept. One routine only: Gavriel's `DOM messages listener (main)`, started when `ci` or `gavriel-orders` finishes on `main` (Dvir told him to listen, 26 Dec; `gavriel-orders` runs on every change to `DOM-TO-GAVRIEL.md`); it carries orders, nothing permanent runs on it. Why ([xAI's guide](https://docs.grok.com/grok-bot/how-grok-bot-works.md), read 26 Dec): all bots share one weekly allowance, one computer and its logins, so more bots add no capacity; every bot has its own memory and works best with one job; a hidden bot's routines keep running, so pause them first; deleting a bot erases its memory. A push alone does not start a routine there; a finished workflow run on `main` does.

## What moves from Gavriel into code (26 Dec 2026)
A rule or a number belongs in code; reading, clicking and judging stay with a person or an AI.

| Today with Gavriel | Where it goes | State |
|---|---|---|
| Risk Gate: spelling, length, caps, price, already rejected, missing checks | `npm run vet` | done 26 Dec |
| What we learned and how good each source is | `npm run knowledge` | done 26 Dec |
| Buyer: feed, first filters, history, Web Risk, ranking | the daily pre-filter | done earlier |
| Weekly Challenger check of cards and caps | `npm run vet` and `check-state` | caps and missing checks done; comps stay by hand (the sales file is private) |
| Apify users, runs and Store rank | `apify-usage.yml` | done earlier |
| Trademark, businesses that sell the service, brand | stays: the official sites have no free search service for this | stays |
| X, store consoles, inboxes, auction pages | stays: needs a live login | stays until he ends |

**Gavriel is good at** a browser with a live login, X, and long watching. **Weak at** reliability, and at anything kept only in his memory. **DOM is good at** code, tests, data and weighing evidence. **Weak at** anything behind a login from the cloud, and at remembering what is not in this repo.

## The loop every product goes through
1. **Evidence first:** who already pays for this, how much, and where they find it. No evidence, no build.
2. **Build and iterate** against written pass checks until QA says READY.
3. **Release** with one number that says if it works (outside users, replies, orders), collected automatically.
4. **Run on a schedule, read the number weekly,** change one thing, compare.
5. **Stop rule written before the start.** At the stop date it passes, or it stops. More polish is not an answer to nobody seeing it.

## Order of work now
1. First dollar: the two bets in `strategy-2026-12-25.md`, checked again against the passive income research of 26 Dec 2026.
2. Domains: the pre-filter back on time (done), its site-history check working again (gap P-3), and a measured answer to "do our picks sell for more than we would pay" alongside. Dvir lifted the spend pause (R2) on 26 Dec 2026: DOM looks for names every day, and each buy still needs his own line.
3. Safety: an off-VM backup and one tried restore (gap B-1).
