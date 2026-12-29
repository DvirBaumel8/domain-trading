# Letters by mail (built 28 Dec 2026, demo only; the first opening is being prepared)
A person mails a letter from the phone: their own PDF (`/upload`), any letter in their own words (`/letter`), one of 90 ready letters in 10 groups (`library.py`; 51 of them in the first opening, the rest only with `LETTERS_OFFER=all`), or, also only with `all`, the notice that cancels a new timeshare purchase, by state (`/cancel/timeshare/<state>`: Florida, Arizona, California, Hawaii, Virginia, Maryland, West Virginia, Louisiana; Virginia and Louisiana by certified mail with return receipt only, as their laws name it; the laws are in `timeshare.py`). They read it, pay once, and we print and post it, regular or certified, by USPS. US addresses only.

**Official forms (29 Dec 2026, demo only, `forms.py`, `/form/<slug>`):** the customer fills in the free official form, uploads it, and we mail it to the one address the form gives (IRS SS-8, 911, 8857; VA 21-4138; from work order 21). The address is fixed on the page and in the order. Certified Mail is offered first. Shown only with `LETTERS_OFFER=all`; before live each address is read again on the official PDF that day. A file (form or upload) is erased a day after it is mailed or refunded, because forms carry a Social Security number.

- **Run:** `cd letters && pip install -r requirements.txt && python3 app.py`, then http://127.0.0.1:8095. Demo is the default: nothing is charged, nothing is posted, and every page says so.
- **Test:** `python3 -m unittest discover -s tests -t .` (offline).
- **Layers:** `app.py` routes, `service.py` the order flow, `store.py` SQLite, `letter.py` the words and the PDF, `vendors.py` PayPal and Lob with demo twins, `look.py` the design (no scripts, one own font), `pages.py` home, forms and order pages, `info.py` prices, help, contact, terms, privacy, `guides.py` longer pages for the most searched letters, `config.py` settings and working prices, `proof.py` free printer proofs.
- **Order:** draft, paying, paid, sending, mailed; `refunding`, `refunded`; or `review`, when a person must look (an `alert` log line says so). `python3 app.py --tick` finishes what stopped halfway and erases old details; the server image does it every 5 minutes (`--tick-every 300`).

## Rules
- A letter is posted only after PayPal itself confirms the full amount for that order, and only once: the order id is the printer's idempotency key.
- `LETTERS_DAILY_CAP` (5 live, 50 in the demo, where a letter costs nothing) limits how many letters a day can cost us money. Start low: PayPal may hold a new seller's money up to 30 days while Lob is paid at once.
- A certified letter without a tracking number asks Lob again on each `--tick` for 4 days (Lob: "as late as 3 days after sending").
- A posted letter cannot be stopped: Lob's cancel window is 5 minutes by its API docs (4 hours by its help pages) and we do not use it. A refund after posting is by hand in PayPal.
- Names, addresses and words are erased: unpaid after a day, mailed after 30 days. Never log them or the order link.
- No AI calls, no legal claims in the letter, no legal advice on the pages.
- Never claim a link to a gym or company, and never show a company's logo.

- **A letter with a last day by law** (`timeshare.py`): no order when fewer than 3 workdays are left, checked again at payment and before printing; a paid one that waited too long goes to `review` for a refund and is not posted. A state appears only after its law was read (`read` date). Never add a state with fewer than 7 days.

- **A customer's PDF** (`upload.py`): opened only in a separate process with a time and memory limit, never changed, printed as it is with Lob's address page in front. Up to 9 pages (6 sheets with the address and certified pages, where Lob's envelope and price change), US Letter, 5 MB; from 5 pages on both sides; $0.25 for each page after the first (working price). All stored files together stay under `LETTERS_FILES_MB` (500), and a file is erased a day after its order is mailed or refunded (an order a person must look at keeps it), or with an unpaid order.

- **Photos and Word files** (`upload.py`, `convert.py`): photos become US Letter pages in the same separate process as a PDF check. A Word file (.docx) is opened by LibreOffice in its own container, `convert`: no secrets, no orders, no internet (`Dockerfile.convert`; change the image number in `deploy/compose.yml` when it or `convert.py` changes). Without `LETTERS_CONVERT_URL` Word is not offered.
- **Address check** (`addresses.py`): ZIP to city and state from `zips.txt.gz` (GeoNames, CC BY 4.0, credited on `/privacy`; refresh once a year from download.geonames.org/export/zip/US.zip), and the recipient's street, without the name, in the free US Census address list (`LETTERS_ADDRESS_CHECK=1`). It asks the customer to look again and never blocks: the list has no PO boxes.
- **Emails** (`service._tell`, `vendors.Resend`): only to a customer who typed an email, only about that letter, no name, address or letter words in them. Each goes once; a failed one is logged and the order page stays the record.

- **Company pages** (`companies.py`, `/cancel` and `/cancel/<company>`; Dvir, 29 Dec 2026): 16 so far (LA Fitness, City Sports Club, VASA, Equinox, Life Time, Planet Fitness, EoS Fitness, CarShield, DISH, Viasat, TruGreen, LegalShield, two AAA clubs, Thousand Trails, Good Sam). Left out after reading, with the reason: the docstring of `companies.py`. Only from the company's own page or contract, read by DOM or Gavriel, with the link and the day on the page; the free ways to cancel are said first; the address is filled in and can be changed. Read each one again every six months (next: June 2027).
- **The record** (`/order/<link>/record.pdf`, `service.record`): one page of facts about a mailed letter with the letter behind it, for the customer to keep. It says only what we know: the day the printer got it, not the day it arrived.
- **How people find us, what makes us different, ads:** `docs/company/letters-growth-2026-12-29.md`. The table on `/cancel` shows the free ways and the day a letter counts from, and never more than the company's own page says (a test checks it).
- **Adding a ready letter** is one entry in `library.py`. The test fills every one, checks that nothing is asked in vain, that an empty optional answer leaves no hole, and that the longest answers fit on one page. Plain request in the customer's own name: no threat, no advice, a law only by its name. **A law a letter names** sits in `library.LAWS` with its official page; until someone has read that page and written the day in `read`, the letter shows in the demo only and a live site does not offer it.

- **Money back without a person:** when the printer clearly refuses a letter, its last day passed, or its file is missing, the whole payment is returned through PayPal at once and an `alert` line is logged. If an earlier try had no clear answer the letter may have been posted, so that order goes to `review` and a person decides.
- **A full day takes no new money:** when as many paid letters wait as `LETTERS_DAILY_CAP` (a whole day's worth), the pay button says to come back later; fewer waiting letters still fit into the next day.

## The first opening (Dvir, 29 Dec 2026: "prepare it")
The customer's own PDF (`/upload`), own words (`/letter`), and 51 everyday letters: cancel, work, records, family, companies, small business, personal. This is `LETTERS_OFFER=plain`, the default in live mode; `own` leaves only the first two; `all` adds the rest.
**No lawyer is hired or booked, and the opening does not wait for one.** The letters that lean on a legal right (rent, debts, credit reports, insurance claims) and the timeshare letters stay in the demo until a legal read; DOM asks Dvir about paying for one only after sales show demand.

| Step | Who | State |
|---|---|---|
| Site, terms, privacy, refunds, server image, deploy path | DOM | built 29 Dec 2026; terms and privacy say "Draft. Not in force" until the opening. The sitemap code is built, but the demo lists no pages and tells search engines to stay out (robots `Disallow: /`, `noindex`) until the opening |
| Name and .com (trademark search first), with a help address on it | DOM | done 29 Dec 2026: **Letter Heron**, letterheron.com, `help@letterheron.com`, DNS on the VM |
| PayPal: he has an account (29 Dec). Is it a business one? App keys straight into the server's env file | Dvir | open |
| Lob account (free; a card only for live letters, a separate yes) | Gavriel with Dvir at the login, work order 22 | approved 29 Dec 2026 |
| Prices in `config.py` | Dvir's yes | open |
| Proofs with a Lob **test** key (free): `proof.py` renders 5 made-up letters (own words, files with text at the edges and fonts not inside the file, certified, 9 pages) | Gavriel runs it, DOM reads them | work order 22 |
| One PayPal sandbox order (`PAYPAL_SANDBOX_CLIENT_ID` and `PAYPAL_SANDBOX_SECRET` in the demo's env file; play money, the printer stays the demo one): is a card offered without a PayPal account, does the receipt show the order page | DOM on Dvir's Mac, 30 Dec | needs the PayPal login |
| Lob's terms text against our `/terms` ("substantively the same"; DOM could not open the page) | DOM, Dvir reads the page | open |
| Server install (below), with `LETTERS_LIVE=0` first | Gavriel over SSH, work order 22 | done 29 Dec 2026, 22:17 Israel: demo at https://letterheron.com; design redeployed 22:28 (b839452f); address check, photos, Word files and email field 22:43 (e6ea9e6f); company pages 22:53 (0dce32a4); the record and the companies table 23:08, commit 7f4bbfc4, in `ops/live-manifest.json` (Planet Fitness and EoS Fitness are on `main`, not live yet); Search Console and Bing open (DOM with Dvir) |
| One real letter to Dvir's own choice of US address, paid by him, then `LETTERS_LIVE=1` for all | Dvir's yes for that amount | open |

Later, for the letters we write: the laws in `library.LAWS` read on their official pages (all 19 read on 29 Dec, work order 19, on govinfo.gov yearly editions; the medical records rule changes on 19 Jan 2027 (91 FR 74965): answer in 15 days, not 30; our letter names no deadline), and a legal read (also California 6400, Arizona 7-208, Tennessee 23-3-101).

## Next to the rivals (29 Dec 2026, eight sites read: PostalForm, CancelStamp, Postbye, Mailform, LetterStream, OnlineCertifiedMail, PieterPost, Send Certified Mail; Gavriel's neutral opinion: `docs/requests/GAVRIEL-TO-DOM-NEUTRAL-LETTERS-2026-12-30.md`)
Closed that night: a brand and a logo, a menu, prices in sight, Help, Contact, a picture of the letter, the steps of an order, a sample letter and questions on the six most searched letters, the browser fills in the sender's address.
Closed next, on Dvir's word ("first close these gaps", the business name is the site's name): Letter Heron named in Terms and Contact; the ZIP code fills in city and state, and the address is checked before paying (`addresses.py`); an email when the letter leaves (`RESEND_API_KEY`; without it a live site does not ask for an email); photos and Word files; a "How did it go?" line on the order page.
Closed after work order 25: a ready letter starts on Certified Mail ($19.95), not on the dearest choice with return receipt.
Still open, by value (Gavriel and a second bot both say "change, do not open as it is"):
1. **Trust:** no reviews (only from real customers, with their yes, never invented), no phone or street address, terms and privacy still a draft. Rivals show reviews, years in business or a named operator.
2. **Price:** above the closest no-account rivals. One page, regular and certified: ours $4.95 and $14.95 (own file), $7.95 and $19.95 (ready letter); PostalForm $3.40 and $11.40; Mailform $2.99 and $11.98; CancelStamp $9.95 and $19.95; Postbye $23.99 then a subscription; with an account, LetterStream $1.27 and $8.63, Send Certified Mail $8.43 certified. Lob costs us about $1.10 a regular letter and $8.26 certified, before PayPal's fee. Prices are Dvir's decision (`config.py`).
3. **Found:** company pages, 16 on `main`. CancelStamp's public sitemaps list 147 company pages and 79 guides (Gavriel, 29 Dec 2026). Faster mail: PostalForm, from $20.12.

## Server install (once, on the Oracle VM; the site runs only there)
1. Point the domain's A record at the VM. `ss -ltn | grep -c ':8096 '` prints 0 (letters' loopback port on the VM; 8095 is the Trader API's).
2. `/opt/letters/letters.env` (root, 600), never printed; secrets go straight from the provider's page into it: `LETTERS_LIVE`, `LETTERS_OFFER`, `LETTERS_BRAND`, `LETTERS_CONTACT`, `LETTERS_BASE_URL`, `PAYPAL_CLIENT_ID`, `PAYPAL_SECRET`, `LOB_API_KEY`, `LETTERS_DAILY_CAP`.
3. Install the new `deploy/vm/dom-deploy.sh` as `/usr/local/sbin/dom-deploy` (the old copy does not know `letters`), then `sudo dom-deploy letters <sha on main>`. After that every green `letters-tests` on `main` deploys by itself.
4. Caddy: one new block, `<domain> { encode gzip; reverse_proxy letters:8080 }`, validated and reloaded as in `deploy/domain-api/README.md` step 6.
5. Check `/health` (commit), `/`, one demo order; add the entry to `ops/live-manifest.json`; add the site to Google Search Console and Bing.
- **Back up:** the orders sit in the volume `letters-data` only. A lost disk loses open orders (PayPal still holds who paid). Accepted for the first 20 letters.
