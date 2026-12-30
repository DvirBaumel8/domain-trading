Delivered by the gavriel-orders trigger: work order 29.

# Work order 29: Letter Heron as a customer, next to PostalForm, CancelStamp and Mailform

## 1. What was done, when, and limits

- **When:** 30 Dec 2026, Israel time. The second bot visited from 23:28 to 23:39. The first browser visitor ran the Letter Heron visits from about 23:29 to 23:32 and the bug checks from about 23:33 to 23:37. The rival visits came after that; the rival notes were saved at 23:52. The live recheck below was done at 23:54.
- **What:** five visits on Letter Heron (a: cancel LA Fitness; b: "they keep charging me after I cancelled"; c: mail a 3-page PDF by Certified Mail; d: a resignation letter; e: an older person with photos of a signed letter), the same five on the three rivals up to the payment page, look-and-trust scores, bug checks, and a second bot that did the visits and the scores.
- **Letters:** 17 of 25 allowed letters were made on Letter Heron (7 in the visits, 5 in the bug checks, 5 by the second bot). None was paid. No payment control was pressed on any site. Only made-up names and addresses were used.
- **Counting:** every browser opened `/privacy?off=1` first, so our visits are not counted as customers.
- **Second bot:** it was not fully blind. On 29 Dec it had given an opinion on Letter Heron from facts and the home page as it was then (a demo), and had seen rival prices.
- **Times:** every time in seconds in this report is an automation time, never a human time. A person would take longer.
- **Widths:** "phone" means a 390x844 browser window, not a real phone. The phone runs used a desktop browser identity. iPhone Safari and Android Chrome were not tested.
- **Google:** Letter Heron was not on Google page one for visits a and b (the second bot's searches). The other Google searches were blocked by a CAPTCHA, so c, d and e have no Google result. The first visitor's Google start for a also met a CAPTCHA.
- **Changes during the work:** DOM shipped a69d44e1 (23:35), 4fff2f1a (23:39) and 50b53479 (23:48) during and after the visits. Each finding below is marked **still there**, **changed since** or **not rechecked**, from those diffs and from plain GET requests to the live pages at 23:54 (home, /upload, /letter, /prices, /cancel/la-fitness, /cancel/still-charged, /help, /contact, /terms, /privacy, /form.js). No form was submitted, no letter was made, and Pay was not pressed.
- **Not read:** DOM's own review of Letter Heron.

## 2. The ten findings that cost us most money, ranked

The ranking is opinion. There is no sales data, so nobody can yet say which problem loses the most buyers.

| # | Finding | Why it costs money (opinion) | Since the visits |
|---|---|---|---|
| 1 | **Letter Heron was not on Google page one for visits a and b.** | A buyer who searches "cancel LA Fitness" or "charged after I cancelled" never sees us, however good the site is. | **not rechecked** (Google was not searched again). |
| 2 | **Trust: the site does not say who is behind it.** No operator name, city or country, no reviews, no sample of the proof a buyer gets. Our lowest score is trustworthy, 5. | A new site that asks for money and home addresses has to show who runs it. CancelStamp, also small and without reviews, names its operator and shows labeled samples. | **still there.** Live /contact and /terms at 23:54 say only "Letter Heron is an independent online service"; the printer (Lob) is named only on /privacy. |
| 3 | **The ready letter for visit b was hard to find.** "They keep charging after you cancelled" sat inside the collapsed "All 52 ready letters" list, under "Cancel something". There was no search box. | The buyer with the strongest reason to want proof may leave before finding the letter. | **changed since.** a69d44e1 added a search box, "What do you want to send?", under the top panel. It is in the live home page (hidden until the page script runs; the live /form.js matches main). The letter is still not one of the six featured letters. The search itself was not tried, because it needs typing. |
| 4 | **Price jump.** The home page says "From $3.95", but the cancellation letters start on Certified Mail at $16.95, and ready letters cost $6.95 even by regular mail. Nothing on the home page explains the difference. | A buyer who expects $3.95 and sees $16.95 at the end may feel misled and leave. | **still there** on the home page. Partly eased: since a69d44e1 each letter page shows "From $6.95, postage included" at the top (live /cancel/la-fitness and /cancel/still-charged). The default on those pages is still Certified Mail at $16.95. |
| 5 | **Any form error cleared the chosen file** (seen after a ZIP error and after the 10-page error). | A person who uploads a file and mistypes a ZIP has to find and choose the file again, on a phone. Some will give up. | **not rechecked.** Checking needs a form submission. The code still tells the browser not to keep the file ("For your privacy the browser does not keep the file. Please choose it again."). |
| 6 | **Photos: only "2 files" is shown, with no thumbnails, no way to reorder or rotate, and no rotate control.** A sideways photo stays turned 90 degrees in the PDF. Photos keep the gray background around the paper, so the letter prints smaller with a gray frame. The preview shows the pages only after opening the PDF. | Visit e is an older person who cannot tell whether the pages will print right, and may not pay. | **partly changed since.** a69d44e1 moved the file box to the top of /upload and added a line under it, for example "Ready: 2 photos". Thumbnails, reordering, rotation and cropping: no change found in the diffs. The sideways photo and the gray frame were **not rechecked**. |
| 7 | **Names over 40 characters were cut silently, mid-word**, in the address, the greeting and the signature. Seen on two forms. | A letter with a cut-off name looks careless, and the sender may not notice before paying. | **changed since.** 50b53479 added a message when a field is full: "Only 40 characters fit here. Please check that nothing is missing at the end." The live /form.js has it. The 40-character limit itself stays. Not tried live, because it needs typing. |
| 8 | **The price of extra pages showed up only on the review page.** For the 3-page PDF, certified was $11.95 on the form and $12.45 on review. The form states the rule, but its price did not change after the upload. | A price that grows at the last step lowers trust. | **changed since, in part.** 50b53479 makes the review page explain it, for example "$12.45: $11.95 for the first page and $0.25 for each of the 2 more". This is from the code; the live review page was not opened, because it needs a letter. The form still shows the one-page price. |
| 9 | **The on-screen preview of ready letters shows no date**, although it says "These are the exact words we will print." | A cancellation notice without a visible date looks weaker, and the sentence is not quite true. | **still there.** This is only a gap in the on-screen preview. According to the code (`letters/letter.py`, `FPDFLetter` writes the date at the top of the letter), the printed letter and the PDF carry the date. Not confirmed on a live PDF. The new "Your letter so far" panel on the form also shows no date. |
| 10 | **A reload in the middle of the form lost everything, with no warning.** | A phone browser that reloads, or a mistaken pull down, wipes the typed addresses. | **not rechecked.** Checking needs the form to be filled in. |

Just outside the ten (opinion): a ZIP code from another state (Springfield, IL with 10001) reached the pay page with only a soft warning, and changing the ZIP did not update the city and state that were filled in before. The wording "Thank you for the time I worked with you." followed by "Thank you," in the resignation letter. The missing full stop after the typed charges line in visit b: the template line "Charges after I cancelled: {note}" adds no full stop; 50b53479 only removes a doubled full stop, so this is **still there** in the code.

## 3. Who wins each visit

Winners are opinion. "Last page" is the furthest page reached. Prices are what that page showed.

| Visit | Winner | Why, in one line | Letter Heron | PostalForm | CancelStamp | Mailform |
|---|---|---|---|---|---|---|
| a. Cancel LA Fitness | **Letter Heron** | It fills in the LA Fitness address and explains the free ways, for $5 less than CancelStamp's recommended option; PostalForm is cheaper but has no LA Fitness letter. | Pay page, Certified $16.95 (default) | Payment page, Certified $11.40 (default) | Letter preview, checkout not reached; $21.95 shown (Certified with Return Receipt, recommended) | Login page for Templates; no price reached |
| b. Charged after cancelling | **Letter Heron** | It is the only one with a ready letter that asks for the later charges back; the others need the customer to write it or send another cancellation. | Pay page, Certified $16.95 (default) | Review, First-Class $3.40 (default); letter written by us | Letter preview, checkout not reached; $21.95 shown; the letter is a new cancellation | Order review, First-Class $2.99; PDF prepared by us |
| c. 3-page PDF, certified | **PostalForm** | Same job, $0.65 cheaper than us and $1.16 cheaper than Mailform; CancelStamp does not mail uploaded files. | Pay page, Certified $12.45 | Review, Certified $11.80 | Not offered | Order review, Certified $12.96 |
| d. Resignation letter | **Letter Heron** | A ready resignation letter that the customer only fills in; the others are cheaper but the customer writes it or brings a file. | Pay page, First-Class $6.95 (default) | Review, First-Class $3.40; written by us | Not offered | Order review, First-Class $2.99; PDF prepared by us |
| e. Photos of a signed letter | **Mailform** (narrow) | It took both photos in one upload, showed them upright and in order in a full preview, for $3.48; we did the same for $4.20 but showed only "2 files". | Pay page, First-Class $4.20 | Review, First-Class $3.40, but only the first photo was in the draft | Not offered | Order review, First-Class $3.48 |

Notes on the table:
- **CancelStamp:** checkout was not reached in a and b because it rejected the made-up addresses ("We could not find this address"). That is not a flaw of CancelStamp. Its letters could be previewed.
- **Mailform:** visit a stopped at the login page that Templates requires. Visits b and d used PDFs prepared by us, so their times leave out that work.
- **PostalForm and Mailform:** address fields changed by themselves in some visits (PostalForm c and d, Mailform d and e). These may come from fast automated filling, so they are not counted as faults here.
- **PostalForm e:** the home uploader took one file at a time. A separate public "Merge, edit, or split a PDF" page says it accepts images and can mail them; it was read but not used.

## 4. Look and trust

Scores are opinion, 1 to 10. "Browser visitor" is the first visitor's notes. Those notes give no scores for Letter Heron, so the Letter Heron scores in that column are **my own opinion**, from `shots/home-phone.png` and `shots/home-desktop.png`, and are labelled that way.

| Site | Clear (visitor / second bot) | Beautiful (visitor / second bot) | Trustworthy (visitor / second bot) | Quick (visitor / second bot) |
|---|---|---|---|---|
| Letter Heron | 8 (my own opinion) / 8 | 8 (my own opinion) / 8 | 6 (my own opinion) / 5 | 8 (my own opinion) / 8 |
| PostalForm | 8 / 8 | 7 / 5 | 6 / 6 | 8 / 7 |
| CancelStamp | 9 / 8 | 9 / 9 | 8 / 8 | 8 / 6 |
| Mailform | 6 / 6 | 5 / 4 | 7 / 7 | 6 / 7 |

Why my own Letter Heron scores: the first screen says plainly what the site does, offers two clear buttons and gives a starting price (clear 8). The cream page, dark green panel and serif headline look calm and carefully made (beautiful 8). The promises "No account, no subscription" and "Read it before you pay" help, but nothing names who runs it and there are no reviews or samples of proof (trustworthy 6). The main action is one tap away (quick 8).

The two scorers agree that CancelStamp looks best and is trusted most, and that Letter Heron looks better than PostalForm and Mailform. They differ most on PostalForm's beauty (7 against 5) and on how quick CancelStamp feels (8 against 6). Our lowest score is trustworthy, 5 or 6.

### The phone home pages, in words

- **Letter Heron:** a cream page with the heron logo and "Letter Heron", and Prices, Help and Contact at the top. A large dark green rounded panel holds the white serif headline "Mail a real letter from your phone." and the line "Send a PDF or photos, write your own words, or fill in a ready letter. We print it and hand it to USPS. No printer, no stamps, no post office." Below are a coral "Mail a file" button and an outlined "Write a letter" button, then three ticked lines: "From $3.95, postage included", "No account, no subscription", "Read it before you pay". At the bottom of the first screen a sample resignation letter and envelope start to show. Since a69d44e1 a search box, "What do you want to send?", follows the panel (live page at 23:54; the visit screenshots are from before).
- **PostalForm:** a pale pink page. The large bold centered headline reads "Upload a File. We print and mail it for you. It's that easy.", with a small menu button at top right and no logo on the first screen. Under it: "The easiest way to mail your documents without a printer or post office runs." and small badges "Secure & Private", "Starting at $3.40", "No Account Needed". Then a dashed upload box with "Upload your Document", "Choose a PDF or Word file from your phone" and a red "Select Document" button, then "No file? Type your letter instead".
- **CancelStamp:** a white header with the logo, a blue "Start" button and "Menu". A large light blue panel holds the heavy headline "Put it in writing. We mail it for you." and a line giving the mailing day and saying Certified Mail tracks it to the door. Then a company search box ("Search, e.g. Planet Fitness"), a dark "Start my letter" button, "See and approve your letter before you pay", company chips such as Planet Fitness and LA Fitness, and "$21.95 total today • Nothing renews" for Certified Mail with Return Receipt. The top of a dated sample letter shows at the bottom.
- **Mailform:** a white page with a red logo and a menu button. A thin gray headline reads "The fastest way to print and mail a document", followed by a list of FedEx, UPS and USPS services "from your phone". Then "Create & Mail Letters", "Quick Start: No Sign Up Required", a red "UPLOAD PDFs" button and a gray "UPLOAD FROM CLOUD" button. No price is shown. A small round chat button sits at the lower right.

### Three changes that would raise our lowest score most (opinion)

Our lowest score is trustworthy (5 from the second bot, 6 my own).

1. **Say who is behind it.** Put who runs Letter Heron and where (city and country) in the footer and on Contact, and name the printer on the home page, not only on Privacy. What may be shown is the owner's decision.
2. **Show the proof.** Add clearly labeled samples of what the buyer gets: the order page, the USPS tracking, and a photo of a printed letter and envelope. CancelStamp shows such samples.
3. **Put the promises and the price breakdown beside the Pay button.** "Not mailed? All your money back" and "Certified letter doesn't arrive? We mail it again free" are on Help, Terms and the home page, but not next to Pay. Since 50b53479 the review page says "By card or with PayPal. You do not need a PayPal account." and explains extra pages, but the refund promise is still not there (from the code). Also explain near "From $3.95" that ready letters and Certified Mail cost more.

## 5. Bugs, with exact steps, and what worked

Bug checks ran on desktop Chrome only, about 23:33 to 23:37 Israel time.

| Check | Steps | Result at the visit | Since the visits |
|---|---|---|---|
| Long name | Open a ready letter form (for example resignation). Type a full name longer than 40 characters, for example a three-part name. Look at the field. | Cut at 40 characters, mid-word, with no message. Seen on two forms. `shots/improve-long-name-truncated-phone.png`. | **changed since**: a message now appears when the field is full (live /form.js). |
| File lost after an error | Open /upload, choose a PDF, enter a 4-digit ZIP, press "See my letter". | The ZIP error showed, and the chosen file was gone. Also seen after the 10-page error. | **not rechecked** (needs a submission). |
| ZIP of another state | Enter Springfield, IL as the city and state, with ZIP 10001, and press "See my letter". | Reached the pay page with only a soft warning naming "Springfield, MA 01109". It never said that the ZIP and the state disagree. Changing the ZIP did not update the city and state filled in before. | **not rechecked** for the warning. The ZIP script in /form.js still changes city and state only when they are empty or were filled by the script itself. |
| Sideways photo | Open /upload, choose `photo-sideways.jpg`, fill in the addresses, press "See my letter", open the file. | The page stayed turned 90 degrees. No rotate control. | **not rechecked**. |
| 10-page PDF | Open /upload, choose a 10-page PDF, press "See my letter". | Refused: "The file can have up to 9 pages." The limit was stated on the form. The message sat partway down, and the page returned to the top with only the general message. | **not rechecked**. Since 50b53479 the first wrong field gets focus and is scrolled to the middle, which may help. |
| Empty form | Open /upload and press "See my letter" with nothing filled in. | Worked: jumped to the first missing field. Its label was partly cut off at the top. | **changed since** in the code: 50b53479 scrolls the first wrong field to the middle. Not tried live. |
| Back button | Fill in a form, press "See my letter", then press Back. | Worked and kept everything, including the file. After an earlier form error, Back showed Chrome's "Confirm Form Resubmission" (twice; may be the browser). | **not rechecked**. |
| Reload in the middle | Fill in part of a form and reload the page. | Everything was lost, with no warning. A reload on the review page kept the letter. | **not rechecked**. |
| Two tabs | Open the same form in two tabs, fill in different details, make a letter in each. | Worked, no mixing. | **not rechecked**. 4fff2f1a made each order handle one thing at a time so two tabs can never pay twice; that is about payment, which we did not test. |
| "Change it" | On the review page of an upload, press "Change it". | Kept everything except the file; the site says so, for privacy. | **not rechecked**. |
| Missing full stop (visit b) | Make the "still charged" letter and type the charges without a full stop. | The charges line ended without a full stop. | **still there** in the code (template line adds no full stop). |
| Date on the preview | Make a ready letter and look at the review page. | No date on the on-screen preview, which says "These are the exact words we will print." | **still there** (see finding 9). |

**What worked:** two photos came out upright, readable and in order (the blank view in the visit notes was captured too early). An apartment or suite was kept. A Word file kept its text. A 4-digit ZIP was refused with "A ZIP code has 5 digits, like 10001." The Back button kept the file. Two tabs did not mix. Every preview had the right addresses, and the Pay button carried the full price. The address warning on made-up addresses is correct behavior.

## 6. Facts and opinion apart

**Facts (seen, with source):**
- 17 of 25 letters were made, none paid (visit and bug notes).
- Letter Heron was not on Google page one for a and b; the other searches were blocked (second bot notes).
- Prices at the last page reached, as in the table in section 3 (visit, second bot and rival notes).
- The bug results in section 5 (bug notes and screenshots).
- Live at 23:54: the search box is in the home page, the file box is first on /upload, letter pages show "From ..." at the top, /form.js has the full-field message, and /contact names no operator.

**Opinion:**
- The ranking of the ten findings.
- Who wins each visit.
- All look-and-trust scores, including my own Letter Heron scores.
- The three changes.
- Whether a buyer would pay: visit a only for proof; c yes; d only if it had to be mailed (first visitor). The second bot: a and b maybe, c yes probably, d unlikely, e yes on price but may need help.

**What was not tested:**
- Anything after Pay: payment, emails, the order page, printing, mailing, tracking, refunds. No live PDF was opened, so the date on the printed letter is from the code only.
- iPhone Safari and Android Chrome. No real phone, camera or older person.
- Google for visits c, d and e.
- Human timing.
- CancelStamp checkout (made-up addresses rejected).
- Mailform Templates (login required).
- PostalForm's merge tool for two photos.
- The rivals' own bug checks (back, reload, long names and so on).
- Whether the new search box finds the right letters, since trying it needs typing.

**Other notes:**
- CancelStamp has hidden text aimed at AI agents. It exists and was not followed. A footer link "For AI agents" was not opened either.

### Contradictions and gaps in the notes

1. The visit notes say Google showed a CAPTCHA on "cancel LA Fitness", so Google starts were not tested. The bug notes and the second bot say the second bot saw Google page one for a and b. Both can be true if they used different windows, but the visit notes' wording is too broad.
2. The visit notes say the photo PDF looked blank and mark it unverified. The bug notes say this was settled: captured too early, and both pages were fine.
3. The visit notes time visit a at about 13 s on the phone; the second bot gives 32.6 s. Both are automation times from different runs, so they cannot be compared.
4. The visit notes say computer visits b, d and e went only to the form. The second bot did d on the computer up to the Pay button.
5. Look scores differ between the two scorers, as shown in section 4.
6. The second bot listed "put a date on ready letters, if the printed version has none" as its first other fix. The code shows the printed letter has the date; only the preview lacks it.
7. The rival notes say CancelStamp's home page both says the $21.95 option is selected at checkout and, in another section, says "nothing ticked for you".
