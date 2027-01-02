# Tests: which kinds we have, how many, and when each runs (Dvir's question, 1 Jan 2027)
**In short:** about 5,100 tests, and 90% to 95% of the code of each live product is walked through by one. More small tests are not what was missing. Missing were whole journeys in a real browser that stop a bad version, Safari's engine, and proof that the tests notice a break. Added for Letter Heron on 1 Jan 2027.

## How many
| Product | Tests | Code they walk through |
|---|---|---|
| Domain API | 612 | 94% of lines |
| Letters by mail | 141, one storm of 250 orders, 9 browser journeys | 90% |
| GHL app | 350 | 95% |
| GHL audit app | 241 | 94% |
| AI Visibility Check | 2,340 | not measured |
| Apify actors | 1,153 | not measured |
| Chrome extension, shared parts, MCP server, GHL health app | 311 | not measured |

## The kinds, for Letter Heron (the only product that takes money)
| Kind | What it guards | How many we want | When it runs |
|---|---|---|---|
| Unit | one rule: a price, an address, a word | many, each under 0.1 s | every push |
| Integration | orders with a pretended PayPal and printer that say no, are late, or answer half | each way an answer can go wrong | every push |
| Storm (chaos) | 250 orders while everything fails at random: no money and no letter is lost | one, with a new random seed when it changes | every push |
| The real image | the server as it runs on the VM takes a demo order | one or two | every push |
| Browser journeys (Playwright) | a customer from the first page to "paid", with a PDF, photos, a broken connection, without scripts | **few: 8 to 15.** One for each way to pay us or to get stuck | every push, in the engines of Chrome, Safari and Firefox; red stops the deploy |
| Screens | 19 pages on 13 phones, tablets and computers (in Firefox only the 3 computers) | one line for each new kind of page | every push |
| Load | 40 visitors at once: nothing fails, 95 of 100 answers within a second | one | before a push of ours, and weekly |
| Live look | every page of the live site, links, speed, the doors for assistants | grows with `letters/quality/README.md` | after every deploy, and weekly |
| Broken on purpose (mutation) | do the tests notice when the money code is broken? | the files `service.py` and `vendors.py` | monthly, and after a change of how money moves |
| Attack | wrong files, long texts, many tries | after a change of the upload or the limits | by hand |
| Restore | the backup comes back on another machine | one | **not done yet: `gaps.md`, B-1** |

**Playwright, not Cypress:** one tool is enough, it is already here, and it plays Safari's engine. Cypress would add a second way to do the same.

## Rules
1. A fault that a customer met gets a test of the lowest kind that can see it: unit first, a browser journey only when a unit test cannot.
2. A test may be slow or fast, never "sometimes red". One that is gets fixed the same day.
3. Under 88% walked through, the letters build is red. The number is a floor and not a goal: on 1 Jan 2027 the code was at 90%, and 11 of 44 breaks in the payment and printer code passed unseen (closed the same night; in `service.py` 96 of 115 are now noticed, and the 19 others are a second more or less, or words).
4. Tests spend nothing and reach nothing outside.

## Next
1. The same browser journeys for the GHL app and the AI Visibility Check, when they have paying customers. Today they are looked at in the weekly QA.
2. Mutation on the money code of the GHL app.
3. One restore of the backup.
