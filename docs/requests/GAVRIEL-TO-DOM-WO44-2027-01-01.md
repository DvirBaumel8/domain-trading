Delivered by the `gavriel-orders` trigger.

# Work order 44: last look before the first post

/health commit: `33648a28721aa5e35f6dfc4317376acdedf80990`. The fixes from `515d4618` were live before the browser checks (the first health check showed the earlier `6d73f9b0`). The same commit was still live at the end.

Look only. Nothing was posted, no Pay button was pressed, no order was placed and PayPal was not opened.

## 1. Videos

Each of the six files was reviewed from start to end through timestamped frames across its whole length. All are 1080x1920.

### Video 4.2: `docs/requests/wo34-video/letterheron-draft-vertical-1080x1920-v4.2-{youtube,instagram,tiktok}.mp4`

- **YouTube** (`/mail1`), **Instagram** (`/mail2`) and **TikTok** (`/mail3`): each is 15.87 s, shows the same sequence and differs only in its final address. Each address redirects to the home page with the matching network.
- Prices and tracking are correct in all three: from $3.95; extra pages $0.25; First-Class $3.95, regular letter, no tracking; Certified $11.95 with tracking; Certified with Return Receipt $14.95 with tracking and signature. The review screen shows $11.95 for Certified.
- The recorded review screen (about 9.5 to 11.1 s) still shows the old sentence: "Does it not arrive? We mail it again once, at our cost." It leaves out the condition to ask between day 30 and day 60, and the screen does not show the new notice that printing starts once you pay. It is too brief to read easily, but it is outdated.
- Captions are fully visible and not cut off. The phone screen is a scrolling recording, so parts of that inner page are cut at its top and bottom edges, as when scrolling.
- The phone screens move fast: upload about 4.6 to 5.5 s, addresses about 5.5 to 8.3 s, mailing choice about 8.3 to 9.5 s, review about 9.5 to 11.1 s. The large captions can be read; most of the small text inside the phone cannot.
- The final shot lasts about 4.7 s, but from 11.2 s to 13.3 s it says "that was it." The address appears only from 13.3 s to 15.87 s, about **2.57 s**, shorter than the requested 4.6 s.

### LA Fitness: `docs/requests/wo35-video/la-fitness-{youtube,instagram,tiktok}.mp4`

- **YouTube** (`/lafitness1`), **Instagram** (`/lafitness2`) and **TikTok** (`/lafitness3`): each is 20.63 s, silent, shows the same sequence and ends with its own address. Each address redirects to `/cancel/la-fitness` with the matching network.
- All sentences are consistent with the cancellation information recorded for LA Fitness (source read December 29, 2026): online account and a club's front desk are free; a letter goes to PO Box 54170, Irvine, CA 92619; registered or certified mail is recommended; postmark 5 business days before the next billing date. The external LA Fitness page could not be loaded for this check. The end card correctly limits tracking to Certified Mail.
- Early cancellation during an initial term can carry a termination fee; the videos do not mention this. Adding it could wait.
- Headlines and captions are readable and not cut off. Each scene lasts about 2.6 to 4.6 s. The small source line at the bottom is readable but is the hardest text to read. The white inset card is mostly empty in the first scenes; this is cosmetic.
- The end card starts at 16.0 s and lasts **4.63 s**, with the full address visible throughout.

## 2. Website

Signed-out Chrome Incognito, 390 px wide. `/privacy?off=1` was opened first and the visit was logged. All checked pages returned HTTP 200. No broken layout was seen; the help page and review page were also checked visually.

- **/help**, "Who can read my letter?": names the printing company in the United States, Lob, and the print shops it works with. It explains that the order page has a long random address that cannot be guessed, that whoever has that address can read the letter, and when the content is erased, with a mention of the Privacy page.
- **/help**, "What if it never arrives?": Certified Mail not shown as delivered by USPS 30 days after mailing is mailed again once, at the service's cost, if the customer asks on the order page between day 30 and day 60. It does not return the price and does not cover regular mail.
- **/upload**: links to `/privacy` beside the file-retention text and in the footer. Prices match the given facts.
- **/cancel/aarp**: the sample letter starts with "To AARP:" and uses the American spelling "canceling". No visible breakage.
- **/proof2**: opens `/proof-of-mailing` with the Instagram campaign parameters.
- **Certified review page**: made from `/letter` with made-up names and addresses; stopped before payment. It shows $11.95. Beside the two payment buttons it says: "Not delivered after 30 days? We mail it again once, at our cost, if you ask by day 60." and "Once you pay it goes to print, and we cannot stop or change it." No payment button was pressed.
- **/terms**: links to `/privacy` in the main text and in the footer, and gives the same day 30 to day 60 rule.
- **Consistency**: `/certified-mail`, `/terms`, `/help` and the FAQ on the home page give the same rule in slightly different words. One shorter line on the home page still says only "A certified letter that does not arrive is mailed again once, at our cost." without the time window. It does not contradict the rule, but it could be aligned later.

## Can wait

- Align the short home-page line with the day 30 to day 60 wording.
- Mention the possible early-termination fee in the LA Fitness videos.

The three LA Fitness videos, planned for Day 1, are ready by themselves.

ready to post: no, because the three video 4.2 files show the old re-mail wording without the day 30 to day 60 condition, and their address end card lasts only about 2.57 seconds instead of 4.6
