# Quality list: Letter Heron
The one list of what we check on the site, so that nobody has to remember it (Dvir, 1 Jan 2027). **Rule: every fault anybody finds adds a line here** in the same commit as its fix, in part A or B when a program can see it, else in part C.

## When
| What | When |
|---|---|
| `python3 letters/quality/run.py` (A and B, under a minute, $0) | before and after every change of the site, and in the weekly QA |
| Part C | the lines that the change touches; all of it once a week (Wednesday) and before a page is called ready |
| Part D | on the dates in it |

Last full pass: see the log at the end.

## A. Our files (`run.py code`)
| | Check | Why it is here |
|---|---|---|
| A1 | Unit tests: every letter filled in and printed, orders, money back, uploads. No two pages with one title | 1 Jan 2027: two pairs of pages had the same title |
| A2 | Unit tests: assistants, visitors, many buyers at once, limits | |
| A3 | Code style | |
| A4 | 13 screens (iPhone, Galaxy, fold, Pixel, iPad, laptop, large screen), 18 pages, one order up to the pay buttons (`devices.mjs`) | 1 Jan 2027: company links too small for a finger; the header broke into two lines on a narrow Galaxy |
| A6 | Eleven whole journeys of a customer, on a phone and a computer: pay, PDF, photos, a broken connection, a link from an assistant, no scripts (`journeys.mjs`). On GitHub also in the engines of Safari and Firefox, and red stops the deploy | 1 Jan 2027: until then nothing in a browser stopped a bad version |
| A7 | 40 visitors at once for ten seconds (`load.py`) | 1 Jan 2027: 150 at once, 9,829 answers, none failed |
| A5 | No price, address or rule that was not read again for half a year; the prices of other services (`compare.py`) every two months | a wrong address loses a customer's letter |

## B. The live site, looking only (`run.py live`)
| | Check |
|---|---|
| B1-B3 | The site map answers, every page opens, no broken link inside the site |
| B4-B5 | Google basics: title and description of the right length and used once, one main heading, own address, not hidden |
| B6 | No word that must not be there (a country we do not name, empty places, unfinished text) |
| B7 | Speed |
| B8 | Safety headers; `http` and `www` lead to the one address |
| B9 | The server is well and no order waits for a person |
| B10 | An AI assistant finds every door and all the tools |
| B11 | Every page that we show Google says enough of its own (200 words). 1 Jan 2027: about 40 letter pages had 120 words; Google is asked to skip them until they are written |

## C. Needs eyes
| | Check | How |
|---|---|---|
| C1 | **Read the finished letters aloud.** Would you send this one to that person? | the sample on each letter page. 1 Jan 2027: a condolence letter began "To The Example Family:" and ended "Thank you" |
| C2 | Our advice and our form agree | the page says that regular mail is enough, and the form does not start on the dearer one. Closed 1 Jan 2027 with Dvir's yes: AARP, EoS Fitness, SimpliSafe and Workout World start on regular mail (`regular` in `companies.py`) |
| C3 | The words fit where they are read | 1 Jan 2027: "type it on your phone" on a computer |
| C4 | Next to the three best rivals, on a phone and on a computer | look, prices in sight, help, contact, terms, proof, the way to pay (CLAUDE.md, "Customer pages") |
| C5 | Our prices next to theirs, and what is left for us | the table in `letters/README.md`, "Price" |
| C6 | Watch five visits from start to end | `/stats`: where did they stop, what did they press that does nothing |
| C7 | What assistants asked for and did not get | `/stats`, the assistants' part |
| C8 | Look at the pictures of A4 | `node letters/quality/devices.mjs <folder>` |
| C9 | Plain English: short sentences, no legal advice, no promise we cannot keep, a law only if it was read | read three pages picked at random |
| C10 | Every company page against the company's own page | ten a month, the oldest first |
| C12 | **Each post and video against the page it leads to**, before it goes out: the short address opens the page that answers it, every number and date is true on the day of posting, the last picture is readable, and it has sound that somebody listened to | open all its short addresses on a phone; 1 Jan 2027: two led to a list in place of the letter |
| C13 | **Ask two outside AI assistants: "would you pay here?"**, with the addresses of six pages and the question of work order 43 | before something big goes out, and monthly. 1 Jan 2027: ChatGPT and Gemini both said no. Fixed: one rule said in three ways, privacy hard to find, nothing beside the pay button about print starting at once. Open: company details, which only Dvir can add |
| C14 | **Do assistants offer us when nobody says our name?** Twelve fixed questions in ChatGPT, Gemini and Muse (Dvir, 1 Jan 2027) | every Wednesday, `docs/requests/ai-answers.csv`, the questions in work order 49. First count, 1 Jan 2027: offered in 0 of 33 answers; asked about by name, known in 3 of 3, one of them only from a directory |
| C11 | What a screen reader gets | axe on three pages: 1 Jan 2027, clean |

## D. On a date
| | Check | When |
|---|---|---|
| D1 | On a real iPhone (Safari) and a real Android, up to the pay page | Safari's engine is played on GitHub for every push since 1 Jan 2027; a real phone in a hand is not done yet. Once, then after a new design |
| D2 | A real letter in the mail, photographed | not done yet: Dvir decides how |
| D3 | A backup is restored on another machine | not done yet (`docs/internal/gaps.md`, B-1) |
| D4 | Attack the upload and the forms on our own copy | after a change of `upload.py`, `app.py` or `limits.py` |
| D6 | Break the money code on purpose and see that a test notices (`python3 letters/quality/mutants.py`) | monthly, and after a change of `service.py` or `vendors.py` |
| D5 | USPS prices | `npm run weekly-check` says when they change |
| D7 | **A row of our customers, like Mailform's** ("Thousands of happy customers use Mailform, including": four logos). Dvir asked for it on 1 Jan 2027 for the day we have customers | when the first businesses have ordered: ask each one in writing, show only those that said yes, with a true number. Until then, true facts that can be checked. Later also a count of letters mailed for outside customers. Looked at after 20 paid orders, and then monthly |

## Log
| Day | Who | What failed |
|---|---|---|
| 1 Jan 2027, evening, before the first post | DOM | C12 (two videos led to a list, one had a date still to come, one a wrong number of companies: fixed), D6 (the check itself left out the tests of several addresses; four tests added) |
| 1 Jan 2027 | DOM | B5 (two pairs of titles, fixed), A4 (links and header, fixed), C1 (condolence, fixed), C3 (fixed), C2 (fixed the same evening) |
