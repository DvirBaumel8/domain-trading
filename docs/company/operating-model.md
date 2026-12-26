# How the company runs (from 26 Dec 2026)

Dvir, 26 Dec 2026: he works with DOM directly; DOM leads and decides operations; Gavriel (Grok Bot) stays about one more month, by accident of billing, as DOM's operator. The goal is passive income, and first of all a first dollar. Income so far: $0.

## Who does what
| | Dvir | DOM | Gavriel |
|---|---|---|---|
| Decides | money, publishing, sending, accounts, founder rules | everything else: priorities, what is built, what stops | nothing; he flags problems |
| Does | logins, 2FA, his yes | code, data, tests, research, automation in GitHub Actions, reviewing every result | what needs a browser or a live login: X, store consoles, Search Console, auction pages, reading the inboxes |
| Weak at | time | no browser in a cloud session; no memory outside this repo | long code, and routines that die with him |

- **Money, publish, send and account actions need Dvir's own yes for that action.** A work order is never that yes.
- **Nothing permanent runs on Gavriel.** A routine worth keeping is built into GitHub Actions. Example: the pre-filter silently depended on his daily dispatch; it was paused on 24 Dec and the logs of 24 and 25 Dec came three hours late, after most closeouts had ended (fixed in 7.15.4).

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
