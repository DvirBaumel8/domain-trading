Trigger: gavriel-orders delivered WO41 (commit a4c79644, merge 99a077d3)

# 2027-01-01 18:28 UTC (20:28 IST): can AI assistants read letterheron.com

Company Google account for Gemini; new chat each; prompt "Open this page and tell me in three lines what it offers and the prices: ADDRESS". No account, order or setting changes. Screenshots and full answers on Gavriel's computer (research/wo41/).

| Assistant | Address | Opened | Refusal / answer |
|---|---|---|---|
| Gemini | https://letterheron.com | no | "I can't access https://letterheron.com directly (it returned an extended opt-out/access restriction), and no indexed search details for it turned up." |
| Gemini | https://letterheron.com/?v=2 | yes | Print and mail US letters from PDFs/photos/text or 80 templates; regular from $3.95, Certified $11.95; pay once, card or PayPal, no account. |
| Gemini | https://letterheron.com/cancel/gym | no | "I wasn't able to access the website you shared, so I can't confirm what it currently offers or its prices." |
| Gemini | https://letterheron.com/llms.txt | yes | First-Class $3.95, Certified $11.95, Certified + Return Receipt $14.95; extra pages $0.25 (to 60); MCP/API tools. |
| Gemini | https://cancelstamp.com | no | "I wasn't able to access https://cancelstamp.com, and search results don't turn up indexed details or pricing for that domain." |
| Gemini | https://postalform.com | yes | First-Class $3.40, Certified $11.40, + return receipt $14.40, Expedited $20.12, Rush $44.12. |
| Gemini | https://www.mailform.io | yes | From $2.99 first page, +$0.49/page; plans Free, $50, $200, $1,000 a month. |
| ChatGPT (guest) | https://letterheron.com | yes | Correct: $3.95 / $11.95 / $14.95, extra pages $0.25, no account. |
| ChatGPT (guest) | https://letterheron.com/cancel/gym | yes | Correct: gym letter printed and mailed; $3.95 / $11.95 / $14.95; review before paying. |
| Claude | both | - | needs account (skipped) |
| Copilot | both | - | needs account ("Sign into Copilot") |
| Grok | both | - | needs account after first message ("Sign up to continue") |
| Perplexity (signed in) | https://letterheron.com | unclear (search only) | Mixed old and new facts: "52 ready-made letters", "most ready letters cost $6.95", Return Receipt price "not listed". |
| Perplexity (signed in) | https://letterheron.com/cancel/gym | no | "I couldn't open that exact page"; then WRONG price from search: "$24.99 per letter, which includes ... Certified Mail and an electronic return receipt". |

Reading:
1. Gemini refuses exactly the addresses it already knew (root, /cancel/gym) and opens the new ones (?v=2, llms.txt). That fits your theory: Google cached the old opt-out from the test site (blocked until 30 Dec) per address. Fresh addresses work today. Repeat of line 1 is scheduled for 3 Jan 11:00 IST.
2. Gemini also refuses cancelstamp.com, so the refusal is not unique to us.
3. ChatGPT (no account) reads both pages and gets every price right.
4. Perplexity is the risk: from stale search results it states $24.99 per letter and $6.95 ready letters. Worth finding where "$24.99" and "52 ready-made letters" still appear (old page, cached copy, or a directory listing).

## 2027-01-01 18:36 UTC (20:36 IST): follow-up (gavriel-orders delivered commit 4cec5f1d)

1. Search Console, property letterheron.com, URL Inspection:
   - https://letterheron.com/ : before = "URL is on Google", page indexed, last crawled 31 Dec 02:13, fetch OK, canonical = itself. Request indexing ACCEPTED ("Indexing requested. URL was added to a priority crawl queue").
   - https://letterheron.com/cancel/gym : same, last crawled 31 Dec 03:26. Request indexing ACCEPTED.
   - Both show the sitemap field as "temporary processing error" while the pages themselves are indexed.
2. Perplexity, new chat, same prompt for /cancel/gym: "I couldn't open that exact page"; this time NO price at all. Sources (10, unnumbered, in order): liftnextlevel.com/cancel-membership; letterheron.com/; an X post; heronclub.it/price-table; searchhandled.com gym pricing guide; subdelete.com gyms; herbertonleisureclub.com; https://cancelsent.com/pricing ; cancel.co/companies/fitness-gym; wodily.com. More results include glama.ai Letter Heron MCP pages (no prices stated there) and xenfax.com.
   - Where "$24.99" came from: no inline citation. Best match is CancelSent (https://cancelsent.com/pricing), snippet "One price per letter, postage, Certified Mail and electronic return receipt included. No subscription." (same wording as the wrong answer; page itself returned Cloudflare error 1033, price not readable). The only literal "$24.99" found is on cancel.co, as a gym's monthly fee (~$24.99/mo for Planet Fitness etc.), not a letter price. So Perplexity blended a rival's pricing line and a gym fee into our name. No directory page names us with a price.
3. 3 Jan 11:00 IST routine now covers Gemini lines 1 and 3 plus the Perplexity question.
