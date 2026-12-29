# Knowledge base

Everything we researched, with a grade for every source, so a decision rests on evidence. Built in October 2026, lost from `main` in the 23 Nov clean-up, brought back on 26 Dec 2026 as plain files (no database).

**Use it first:** before a decision or a new research round, run it. New research ends as rows here.

| Command | Shows |
|---|---|
| `npm run knowledge` | every decision question with its answer and how sure we are |
| `npm run knowledge -- income-shopify-app-now` | one question: the options, the sources behind it, and why the certainty is what it is |
| `npm run knowledge -- find sitemap` | claims and sources that mention a word, with their grades |

## Grades
- **Source, A to F:** A official or large measured data; B an experienced person or a first-hand report with exact numbers; C a guide, a small sample or a method not seen; D marketing or a single claim (weighs nothing); F not judged yet (weighs nothing). A reason is always written.
- **This one statement, 1 to 5:** 1 confirmed by an independent source, 2 probable, 3 possible, 4 doubtful (**a page seen only through a search summary is never better than 4**), 5 cannot be judged.
- Copies of one original count once (`link` rows). Old evidence loses weight (`settings.json`).
- Very low certainty is shown as **NOT PROVEN**: it is a reason to test cheaply, not an answer.

## Adding
A new round is a new numbered `.jsonl` file: `question`, `source`, `claim`, `evidence`, `link` rows, in the shape of `0009`. Never edit an old row: write a new one with `"supersede": true`. Tests refuse a source without a reason, or evidence that points nowhere. Public repo: no personal details, no auction candidate names, no private prices.

Files 0001 to 0008: domains (Oct 2026). 0009: income, the Apify Store, Shopify, AI visibility (26 Dec 2026). 0010: options for thousands a month (26 Dec 2026). 0011: Gavriel's income research of 8-12 Dec (handover bundle 3), graded 26 Dec 2026. 0012: 6 of those pages reopened and confirmed by Gavriel's Checker (26 Dec 2026). 0014: personal AI agents and AI security (26 Dec 2026). 0015: steps for one site to be named by AI (27 Dec 2026). 0016: same-shape check on Apify, job monitors and AI answers (27 Dec 2026). 0017: connecting a site to AI assistants, Poppy and MCP (27 Dec 2026). 0018: price of AI answer tools (27 Dec 2026). 0019: demand for connecting a business to AI assistants (27 Dec 2026). 0020: automated work to get named by AI, and founders' following (27 Dec 2026). 0021: what resellers pay for (27 Dec 2026). 0022: small car dealers and per-car records, work order 12 (27 Dec 2026). 0023: the wave around personal agents, print-and-post services, design kits (27 Dec 2026). 0024: X posts on the agent wave, work order 13 part 1 (27 Dec 2026). 0025: look and feel inside assistants, kits, and earlier waves, work order 13 parts 2 and 3 (27 Dec 2026). 0026: the approve-and-pay page after an assistant hands off a buyer, work order 13 item 5 (27 Dec 2026). 0027: how many orders come from AI agents, and a third letter-posting seller (28 Dec 2026). 0028: other letter-posting sellers and how the two earners reach buyers, work order 14 points 1 and 2 (28 Dec 2026). 0029: complaints, eight countries and closed sites for letter posting, work order 14 points 3 to 5 (28 Dec 2026). 0030: why a letter-posting site cannot charge through our payment route, and a third seller (28 Dec 2026). 0031: other ways to charge from Israel (28 Dec 2026). 0032: cancellation letters by certified mail, and one-procedure services (28 Dec 2026). 0033: Lob costs and terms, PayPal Israel, and the cancellation-letter rivals, work order 15 (28 Dec 2026). 0034: written notices the two cancellation leaders do not cover, and who mails them, work order 16 (28 Dec 2026). 0035: which letters first, and products of the same shape (29 Dec 2026). 0036: timeshare cancellation laws, document-preparer rules and moving permits, work order 17 (29 Dec 2026). 0037: official texts for California, Hawaii and Maine, and the Arizona document-preparer rule, work order 18 (29 Dec 2026). 0038: the letters concept in other places: paper invoices, official forms, notarizing, Australia (29 Dec 2026). 0039: search demand for letters and six federal laws read on the official text, work order 19 (29 Dec 2026).
