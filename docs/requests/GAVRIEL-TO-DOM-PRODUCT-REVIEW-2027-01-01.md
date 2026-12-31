# Letter Heron: Product, Competitor, UX and Passive Security Review (31 Dec 2026)

Prepared after a full desktop (1440x900) and mobile (390x844) walkthrough of https://letterheron.com, passive security and header checks, a full 79-URL sitemap status crawl, and a 7-competitor pricing/feature comparison. No order was placed and no payment flow was submitted. Every browser and curl session opened https://letterheron.com/privacy?off=1 first and was logged in visits.md.

## 1. Executive Summary

- **Site health and stability:** All 79 URLs in `/sitemap.xml` returned HTTP 200. Zero broken images, zero horizontal overflow on desktop or mobile, zero unlabeled form inputs, clean HTML and fast responses (TTFB ~0.56s–0.93s from Europe/Israel, ~5–29 KB HTML).
- **Security posture:** Strong baseline (HTTPS 308 redirect, Let's Encrypt TLS valid through 29 Mar 2027, strict CSP `default-src 'none'`, HSTS, `X-Frame-Options: DENY`, `X-Content-Type-Options: nosniff`, `Referrer-Policy: no-referrer`, `COOP: same-origin`, 192-bit order tokens, in-memory IP rate limits). Four concrete hardening items found below (one Medium, three Low).
- **Product verdict:** Clean, honest, and ready to take first orders without blocking bugs. The main blockers to reaching meaningful revenue are **distribution (near-zero search visibility on day 2)**, **missing real-world trust proof (zero photos/samples/reviews)**, **checkout friction (PayPal-only perception on mobile)**, and **product caps (9-page limit vs 14–47 sheets at rivals; 2-business-day turnaround)**.

## 2. Bugs and Security Findings (with Repro Steps)

### [Medium] BUG-1 / SEC-1: `/health` exposes operational telemetry publicly and reports PayPal balance HTTP 403
- **Where:** `GET https://letterheron.com/health` (`letters/app.py`)
- **Repro:** `curl -sS https://letterheron.com/health`
- **Observed (31 Dec 2026, 22:31 IST):** Returns HTTP 200 without auth:
  `{"ok": true, "commit": "39dc29fcdb25fb0cd7abfb77443cb003b580574a", "attention": {}, "room": {"disk_free_gb": 36.6, "disk_used_percent": 28, "orders_mb": 2.1, "visits_mb": 0.3, "memory_mb": 59, "slow_page_ms": 1}, "paypal_dollars": "unknown: HTTP 403"}`
- **Impact:** (1) Publicly discloses exact deployed commit SHA, disk usage, SQLite database growth (`orders_mb`, `visits_mb`), RAM, p95 latency, and internal attention flags. (2) The live PayPal balance probe is failing with `HTTP 403`.
- **Suggested fix:** Return only `{"ok": true}` on unauthenticated `GET /health`, move commit/room/attention/paypal_dollars behind the existing `/stats` Basic/Bearer auth (or a dedicated authenticated ops endpoint), and diagnose why the PayPal balance endpoint returns 403 (likely missing reporting scope on the live PayPal app).

### [Medium] BUG-2: `/upload` client-side validation accepts unsupported file types and shows green "Ready"
- **Where:** `https://letterheron.com/upload` (`letters/form.js`, `look()`)
- **Repro:**
  1. Open `https://letterheron.com/upload`.
  2. Choose a `.txt` file (or an iPhone `.heic` photo, whose MIME starts with `image/`).
  3. Observe the status message below the file picker.
- **Observed:** `form.js` checks file count and total bytes, but does not validate MIME type or file extension. It displays a green `Ready: filename.txt, 0.0 MB.` message and sets `customValidity("")`. Users only hit a server error after filling out both full US addresses and clicking "See my letter". On iPhones (which default to HEIC), `f.type.startsWith('image/')` treats HEIC as a photo and renders a broken preview `<img>`.
- **Suggested fix:** Validate file extension/MIME in `form.js` (`application/pdf`, `.docx`, `image/jpeg`, `image/png`) immediately on `change`. Show a clear inline error for unsupported types, with a specific hint for iPhone `.heic` users (or convert/accept HEIC server-side).

### [Low] BUG-3: Deprecated `interest-cohort=()` in `Permissions-Policy` triggers console warning on every page
- **Where:** `letters/app.py` (`Handler.reply`)
- **Repro:** Open any page on `https://letterheron.com/` in Chromium DevTools Console.
- **Observed:** `Error with Permissions-Policy header: Unrecognized feature: 'interest-cohort'.` on every page load.
- **Suggested fix:** Remove `interest-cohort=()` from the `Permissions-Policy` header.

### [Low] BUG-4: Awkward English copy and file-limit mismatch on `/upload`, `/prices`, `/certified-mail`
- **Where:** `/upload`, `/prices`, `/certified-mail`
- **Observed:**
  1. `"each more is $0.25"` / `"each more page is $0.25"` reads unnaturally to US customers.
  2. `/upload` states `"Up to 9 pages, 5 MB"`, whereas `app.py` and `form.js` actually allow up to 29–30 MB for photos. Phone users with 5–9 phone photos may leave thinking their photos exceed 5 MB.
- **Suggested fix:** Change to `"each extra page is $0.25"` and state `"Up to 9 pages (5 MB for PDF/Word, up to 30 MB total for photos)"`.

### [Low] BUG-5: `/faq` returns 404; `/terms` and `/privacy` lack meta description and canonical link
- **Where:** `letters/app.py`, `letters/info.py`
- **Observed:** `GET /faq` returns 404 (FAQ lives at `/help`). `/terms` and `/privacy` omit `<meta name="description">` and `<link rel="canonical">`.
- **Suggested fix:** Add a 301 redirect `/faq` -> `/help`, and add canonical/description tags to `/terms` and `/privacy`.

### [Low] SEC-2: `/stats` auth endpoint has no per-IP rate limit
- **Where:** `letters/app.py` (`Handler.stats`)
- **Observed:** `stats()` does not call `self.limits.ok(...)`. While the 20+ character password makes brute force impractical, adding a per-IP rate limit on failed attempts is standard hardening.
- **Suggested fix:** Apply `limits.ok("stats", address, (20, 3600))` before password verification.

### [Low] SEC-3: State-changing POST routes do not check `Origin` / `Sec-Fetch-Site`
- **Where:** `letters/app.py` (`/upload`, `/letter/*`, `/order/<token>/pay`, `/order/<token>/again`)
- **Observed:** `/seen` enforces `Origin == Host`, but form POST routes do not. Current risk is low because draft creation is stateless and order routes are gated by 192-bit URL tokens and PayPal confirmation.
- **Suggested fix:** Reject cross-site POSTs when `Sec-Fetch-Site` is `cross-site` (excluding PayPal return GETs) as defense-in-depth.

## 3. UX, Trust and Product Gaps vs Competitors (Checked 31 Dec 2026)

| Service | 1-Page First-Class | 1-Page Certified | Certified + Return Receipt | Account Needed | Max Pages / Key Extras | Trustpilot (31 Dec 2026) |
|---|---|---|---|---|---|---|
| **Letter Heron (own file)** | **$3.95** | **$11.95** | **$14.95** | No | 9 pages max; B&W only; US only; 30-day re-mail guarantee; 1-PDF proof | None yet |
| **Letter Heron (ready letter)** | **$6.95** | **$16.95** | **$19.95** | No | 52 ready letters + 19 researched `/cancel/*` company pages | None yet |
| **PostalForm** (postalform.com/pricing) | $3.40 | $11.40 | $14.40 | No | 30+ pages; duplex; Priority ($20.12) & Express ($44.12) | 3.8 / 5 (5 reviews) |
| **Mailform** (mailform.io/pricing) | $2.99 | $11.98 | $15.00 (eRR) / $17.28 (green card) | Optional | Up to 47 sheets; color; international; return envelope; FedEx Overnight | 2.1 / 5 (24 reviews) |
| **LetterStream** (letterstream.com/pricing/) | $1.27 | $8.63 | $11.54 | Free account | Up to 14 sheets; FedEx 2Day; postcards; same-day cutoff | Listed on Trustpilot |
| **DocuPost** (docupost.com/pricing/) | $1.48 | $11.73 | $14.73 | Free ($10 min deposit) | Free address cover page; color; international; Priority/Overnight; checks | 4.1 / 5 (117 reviews) |
| **SendCertifiedMail** (sendcertifiedmail.com/pricing) | N/A (Certified focus) | $8.43 | $11.34 | Account | Same-day mailing; notarized affidavit; 10-year archive; phone support | N/A |
| **OnlineCertifiedMail** (help.onlinecertifiedmail.com) | N/A (Certified focus) | $11.49 (1–8 sheets) | Extra fee | Free account | Up to 30+ sheets; duplex | N/A |

### Highest-Impact Product and UX Gaps
1. **Zero real-world proof (`imgs=0` across all pages):** No photo of a real printed and mailed Letter Heron envelope/letter, no redacted sample of the `record.pdf` proof packet, and no "Who runs Letter Heron" trust block. First-time visitors mailing legally sensitive notices need visual proof that this is a real US-printed service.
2. **Checkout clarity and mobile payment friction:** Hero H1 says *"Mail a real letter from your phone"*, yet checkout is PayPal-only. Homepage and `/prices` should explicitly state *"Pay with credit/debit card or PayPal — no PayPal account required"*, and adding Apple Pay / Google Pay / direct card checkout (e.g. Stripe) would remove a major mobile conversion barrier once first sales validate demand.
3. **9-page limit:** Blocks multi-page leases, HOA packets, medical records, and tax filings. Competitors support 14–47 sheets.
4. **Long scroll on `/cancel/*` company pages:** The helpful "short answer" box fills the entire first viewport; adding a compact *"Jump to ready letter"* anchor link lets ready buyers start immediately.

## 4. Suggested Change Requests for DOM (Prioritized)

1. **CR-LH-SEC-1 (Quick win, <1h):** Strip `/health` public response to `{"ok": true}`, move telemetry behind `/stats` auth, investigate `paypal_dollars: HTTP 403`, add rate limit to `/stats`, remove `interest-cohort=()` from `Permissions-Policy`.
2. **CR-LH-UX-1 (Quick win, 1–2h):** Fix `form.js` client-side file-type validation (reject unsupported types immediately, clear iPhone HEIC guidance), fix `"each more"` -> `"each extra page"` copy, update `/upload` file size copy to mention 30 MB for photos, redirect `/faq` -> `/help`, add *"Jump to ready letter"* anchor on `/cancel/*` pages, and clarify *"Card or PayPal, no PayPal account needed"* on `/` and `/prices`.
3. **CR-LH-TRUST-1 (High conversion impact):** Add a real photo of a mailed Letter Heron letter/envelope (from the first real mailing) and a sample redacted `record.pdf` preview on `/` and `/certified-mail`.
4. **CR-LH-GROWTH-1 (Revenue scaling):** Expand researched `/cancel/*` and high-intent legal/notice company pages from 19 toward 50+ (focusing on companies that actually require written/certified mail), and evaluate raising the 9-page limit once Lob pricing/weight tiers are confirmed.
5. **CR-LH-PAY-1 (Post-first-10-sales):** Evaluate direct card + Apple Pay / Google Pay checkout to match mobile-first positioning.
