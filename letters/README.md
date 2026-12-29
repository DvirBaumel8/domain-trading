# Letters by mail (built 28 Dec 2026, demo only, not on sale)
A person mails a letter from the phone: their own PDF (`/upload`), any letter in their own words (`/letter`), one of 90 ready letters in 10 groups (`library.py`), or the notice that cancels a new timeshare purchase, by state (`/cancel/timeshare/<state>`: Florida, Arizona, California, Hawaii, Virginia, Maryland, West Virginia, Louisiana; Virginia and Louisiana by certified mail with return receipt only, as their laws name it; the laws are in `timeshare.py`). They read it, pay once, and we print and post it, regular or certified, by USPS. US addresses only.

- **Run:** `cd letters && pip install -r requirements.txt && python3 app.py`, then http://127.0.0.1:8095. Demo is the default: nothing is charged, nothing is posted, and every page says so.
- **Test:** `python3 -m unittest discover -s tests -t .` (offline).
- **Layers:** `app.py` routes, `service.py` the order flow, `store.py` SQLite, `letter.py` the words and the PDF, `vendors.py` PayPal and Lob with demo twins, `pages.py` HTML, `config.py` settings and working prices.
- **Order:** draft, paying, paid, sending, mailed; or `review`, when a person must look (an `alert` log line says so). `python3 app.py --tick` every 5 minutes finishes what stopped halfway and erases old details.

## Rules
- A letter is posted only after PayPal itself confirms the full amount for that order, and only once: the order id is the printer's idempotency key.
- `LETTERS_DAILY_CAP` (5) limits how many letters a day can cost us money. Start low: PayPal may hold a new seller's money up to 30 days while Lob is paid at once.
- A certified letter without a tracking number asks Lob again on each `--tick` for 4 days (Lob: "as late as 3 days after sending").
- A posted letter cannot be stopped: Lob's cancel window is 5 minutes by its API docs (4 hours by its help pages) and we do not use it. A refund after posting is by hand.
- Names, addresses and words are erased: unpaid after a day, mailed after 30 days. Never log them or the order link.
- No AI calls, no legal claims in the letter, no legal advice on the pages.
- Never claim a link to a gym or company, and never show a company's logo.

- **A letter with a last day by law** (`timeshare.py`): no order when fewer than 3 workdays are left, checked again at payment and before printing; a paid one that waited too long goes to `review` for a refund and is not posted. A state appears only after its law was read (`read` date). Never add a state with fewer than 7 days.

- **A customer's PDF** (`upload.py`): opened only in a separate process with a time and memory limit, never changed, printed as it is with Lob's address page in front. Up to 9 pages (6 sheets with the address and certified pages, where Lob's envelope and price change), US Letter, 5 MB; from 5 pages on both sides; $0.25 for each page after the first (working price). All stored files together stay under `LETTERS_FILES_MB` (500), and a file is erased with its order.

- **Adding a ready letter** is one entry in `library.py`. The test fills every one, checks that nothing is asked in vain, that an empty optional answer leaves no hole, and that the longest answers fit on one page. Plain request in the customer's own name: no threat, no advice, a law only by its name. **A law a letter names** sits in `library.LAWS` with its official page; until someone has read that page and written the day in `read`, the letter shows in the demo only and a live site does not offer it.

## Before live (`LETTERS_LIVE=1`)
1. **Lob's API was checked against its own documentation by Gavriel on 28 Dec 2026** (spec 1.22.0, `docs/requests/GAVRIEL-TO-DOM-CANCEL-2026-12-30.md`): field names, `top_first_page`, `extra_service`, 24-hour idempotency key, late tracking number. Still: post one test-key letter and look at the PDF proof.
2. PayPal: Israel is listed for guest card payments (archived developer page, 14 Sep 2026), not for the card-fields product. Run one sandbox order and see a card option without a PayPal account. Money reaches an Israeli bank only in shekels (2.5% conversion).
3. Lob and PayPal accounts, both opened by Dvir. Lob charges us per letter, so this is money and needs his own yes. Lob's terms allow a platform that sends for its own customers if our customers accept terms "substantively the same" as Lob's: our terms page must say so.
4. Prices, name and domain (with a trademark check), terms, privacy page and refund rule approved. Working prices are in `config.py`; rivals: CancelStamp $9.95 / $19.95 / $21.95, ByeGym $29, Postbye $23.99 plus a subscription.
5. The customer has only the order page: decide how we send the tracking number. Refunds are by hand in PayPal.
6. Uploaded files (built 29 Dec 2026): send a filled-in form and a file with unusual fonts through a Lob test key and look at the proof; how `insert_blank_page` combines with the certified sheet is not in Lob's pages.
7. The 19 laws in `library.LAWS` are written from DOM's knowledge and not read yet (29 Dec 2026: the official sites are closed to this session). Reading them is one-time work; work order 19 asks for it. A lawyer reads the ready letters together with the timeshare ones.
8. A Dockerfile, a host, and an entry in `ops/live-manifest.json`.
