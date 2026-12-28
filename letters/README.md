# Letters by mail (built 28 Dec 2026, demo only, not on sale)
A person mails a letter from the phone: any letter in their own words (`/letter`), or a cancellation we write (`/cancel/gym`, `/cancel/service`). They read it, pay once, and we print and post it, regular or certified, by USPS. US addresses only.

- **Run:** `cd letters && pip install -r requirements.txt && python3 app.py`, then http://127.0.0.1:8095. Demo is the default: nothing is charged, nothing is posted, and every page says so.
- **Test:** `python3 -m unittest discover -s tests -t .` (offline).
- **Layers:** `app.py` routes, `service.py` the order flow, `store.py` SQLite, `letter.py` the words and the PDF, `vendors.py` PayPal and Lob with demo twins, `pages.py` HTML, `config.py` settings and working prices.
- **Order:** draft, paying, paid, sending, mailed; or `review`, when a person must look (an `alert` log line says so). `python3 app.py --tick` every 5 minutes finishes what stopped halfway and erases old details.

## Rules
- A letter is posted only after PayPal itself confirms the full amount for that order, and only once: the order id is the printer's idempotency key.
- `LETTERS_DAILY_CAP` (25) limits how many letters a day can cost us money.
- Names, addresses and words are erased: unpaid after a day, mailed after 30 days. Never log them or the order link.
- No AI calls, no legal claims in the letter, no legal advice on the pages.
- Never claim a link to a gym or company, and never show a company's logo.

## Before live (`LETTERS_LIVE=1`)
1. **Lob's API is written from memory: its documentation is blocked in the build environment.** Check field names, `top_first_page`, `certified`, how long an idempotency key lives, and what tracking comes back; then post one test-key letter and look at the PDF.
2. PayPal: check that a US buyer can pay an Israeli business by card without an account; run one sandbox order.
3. Lob and PayPal accounts, both opened by Dvir. Lob charges us per letter, so this is money and needs his own yes.
4. Prices, name and domain (with a trademark check), terms, privacy page and refund rule approved.
5. The customer has only the order page: decide how we send the tracking number. Refunds are by hand in PayPal.
6. **Uploading a ready PDF is missing.** PostalForm says 99% of its orders in the first half of 2026 were uploads (its own page), so regular mail needs it. It waits for Lob's price per extra page and its rule for the address on a file we did not lay out.
7. A Dockerfile, a host, and an entry in `ops/live-manifest.json`.
