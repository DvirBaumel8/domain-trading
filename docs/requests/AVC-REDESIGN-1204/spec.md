# AVC home page redesign: build spec (4 Dec 2026)

Owner: DOM Architect. Build: Claude, on a branch, as ONE pull request. Source of truth for the build is this file plus `acceptance-check.mjs` in this folder.
Background (measurements, competitor notes) lives outside the repo; nothing in this spec depends on it.

## 0. Process rules (read first)

1. Work on a branch named `avc-redesign-1204`, based on current `main`. Open a PR against `main`.
2. **Do NOT push to `main`. Do NOT merge the PR.** This overrides "work on main, no branches" in CLAUDE.md for this task only. `main` is what gets deployed to the live site, so the redesign stays off `main` until the owner has reviewed it on a phone.
3. Scope: `ai-visibility-check/` only (site, tests, README note). Do not touch `docs/`, `.github/`, `render.yaml`, or any other app in the repo.
4. Keep everything customer-facing free of security detail (the repo is public).
5. Do not change: product ids, prices, or Polar checkout URLs (`site/products.py`); the webhook, intake, delivery, or autorun code; the PV page-view line or the `?ref=` capture and `reference_id` handoff; `AIVIS_REDIRECT_TO` / `AIVIS_PUBLIC_BASE_URL` handling; the sample report files; `refunds.html` (not even a typo); the text of `terms.html` and `privacy.html`.
6. Report the test counts and the acceptance-check output in the PR description.

## 1. Business needs

- B1. A phone visitor understands the offer, the price and how to buy within the first screen (390x844), without scrolling.
- B2. The home page sells ONE product (the $149 AI Visibility Check) and offers one free alternative (the quick check).
- B3. Nothing on the page claims more than we can prove (section 4).
- B4. No A/B testing is possible (tiny traffic). Decisions come from best practice and the existing counters only.
- B5. Everything keeps working with the existing checkout (Polar links), `/api/check`, `ref.js` attribution (#165) and the PV line (#183).

## 2. Target home page (phone, top to bottom)

Budget: at most 5 screens (4,220 px at 390x844) and at most 550 visible words (collapsed `<details>` content excluded). These are budgets, not a ship-blocker if a few percent over; the **hard tests are the 844 px first-screen tests**.

| # | Block | Contract | Words |
|---|---|---|---|
| 0 | Preview strip | Only when env `AIVIS_PREVIEW=1` (section 6). Absent otherwise. | 15 |
| 1 | Slim nav (sticky) | Logo left (one line at 320 px: shorter wordmark is fine). One button right: "Get the report — $149" (same link as the hero button). Other links behind a menu control that works WITHOUT JavaScript (`<details>/<summary>`). Height at most 64 px. | 10 |
| 2 | Hero | One-line context. H1 at most 3 lines at 390 px. One sentence under it, at most 25 words. **Price card:** "$149 one-time", "Delivered within 2 business days after payment and completed intake", "Refund policy" link, "Secure checkout by Polar", and the button "Get the full report — $149". Next to it a secondary button "Try the free quick check". One micro-line: "No ranking guarantees. Measured answers and a fix list." Both buttons fully visible in the first 844 px. | 90 |
| 3 | Free quick check | At most 3 fields visible: business name, city and state, type of business. Email stays an OPTIONAL field inside a collapsed `<details>` ("Add your email (optional)"), so lead capture is not lost; no "email me this result" feature. One short note, at most 25 words: "One AI model with web search is asked once, so this is a preview, not the paid report." The result area ends with the same $149 button (section 5). | 70 |
| 4 | Sample report | Existing sample image, one caption: "Real run: Austin dentists, 20 questions, names checked against 479 practices in the US NPI registry. Names hidden." Link to the existing sample page. Do NOT edit the sample files and do NOT put any sample score or mention count in the hero. | 45 |
| 5 | What you get | Exactly 3 one-line items: (1) we ask the questions your customers ask, (2) we check who gets named, against official registers where one exists, (3) you get the why and a ranked fix list. | 50 |
| 6 | Trust strip | 3 to 4 short facts, all true today (section 4). | 35 |
| 7 | Why now | One sentence: "45% of US adults used AI for local business recommendations in the past year (BrightLocal survey of 1,002 US adults, 10 March 2026)" linking to https://www.brightlocal.com/research/lcrs-ai-trust/ . | 30 |
| 8 | Repeat buy block | Same price card (same copy, same link) as the hero. | 40 |
| 9 | FAQ (collapsed) | 6 questions, answers collapsed: guarantee; "is this what I'd see in ChatGPT"; which assistants; what do I get and when; what happens to my data; refund. | 60 |
| 10 | Footer | Existing legal links, operator name and address (existing token), contact email, "Not affiliated with OpenAI, Google or Anthropic". Links to the other-services page, the full FAQ page, the agency page, and the `/for/<trade>` pages. | 40 |

## 3. What moves or goes

| Current item | Action |
|---|---|
| 6-row product table, 6 buy buttons | New page `/more.html` ("Other services"), linked once from the footer. Home shows one product. |
| Monthly plans (prices + waitlist mailto) | Gone from the home page. On `/more.html` keep ONE plain line: "Monthly plans: coming soon" with an email link to the support address (no prices, no buttons). |
| Add-on price line, agency paragraph | Footer link "For agencies" only. |
| 4 "rules" list | Replaced by the hero micro-line and the trust strip. Full wording stays on terms and refunds pages. |
| Chat-bubble illustration | Hidden on phones (max-width 860px). May stay on wide screens if it does not push the hero buttons below the first screen. |
| "How it works" cards | Compressed to block 5. |
| Free-check long disclaimers | One short note; the long wording moves into a collapsed "How the free check works" `<details>`. |
| FAQ (12 questions) | Home keeps 6 (block 9). The full list lives on new `/faq.html`. The monthly-plans question moves to `/more.html` or goes. |
| Eyebrow line | Keep only if it fits on one line at 390 px. |

New pages `/more.html` and `/faq.html`: add to the public page list, include `assets/ref.js` and `assets/app.js`, follow `ADDONS_CHECKOUT` (when it is exactly `off`, no add-on checkout URL appears on `/more.html`; extend `tests/test_addons_flag.py` PAGES), same nav/footer pattern, appear in the sitemap and `llms.txt` like the other public pages. They must emit the PV line like other public HTML.

## 4. Honesty and wording rules

- No testimonials, reviews, ratings, customer counts, logos, "trusted by", "as seen in", "award-winning" (we have no customers).
- Keep a visible "No ranking guarantees" line near the price card, and the "Not affiliated with OpenAI, Google or Anthropic" line.
- The free check stays labeled a preview from one AI model asked once.
- **Delivery wording (one number, everywhere):** the $149 check is "delivered within 2 business days after payment and completed intake". Use it on the hero, price card, repeat block, FAQ "what do I get and when", `thanks.html`, trade and city pages (`site/discovery.py`), and `llms.txt` if it states a time. **5 business days appears only as the refund rule**, worded as the refund page words it, and **`refunds.html` stays byte-for-byte unchanged**. Add-ons: "within 3 business days of payment and your details" (unchanged number).
- **Remove "done by hand" / "hand-done" everywhere** (`index`, `thanks.html`, `/more.html`, tests, README, comments that print to customers). Do not write "we fix it for you", "we claim and fix" or "done-for-you". Replace with the deliverable: "Delivered as a ready-to-paste pack within 3 business days of payment and your details." (for audit-only products: "Delivered as a report within 3 business days ..."). Do NOT otherwise change product descriptions, because schema and tests compare them to the table. The bundle row says the other three parts are delivered as packs and reports within 3 business days.
- Trust strip items (all true today): (1) "Real sample report: Austin dentists, 20 questions, 479 registered practices checked" (links to the sample); (2) "Names checked against official registers where one exists (dentists, orthodontists, chiropractors)"; (3) "Pay via Polar. Refund if we don't deliver within 5 business days" (links to refunds page); (4) "Operated by Dvir Baumel, Tel Aviv" plus the support email.
- Reading level about grade 6 to 8; body text 16 px minimum; buttons 44 px or taller, full width on phones; H1 28 to 32 px.
- Accessibility: fix colour contrast (grey text), add a `<main>` landmark, links distinguishable by more than colour. Keep Lighthouse performance at 100: no third-party scripts, no blocking web fonts.

## 5. Behaviour changes

### 5.1 Buy buttons (checkout safety)
- Every $149 control on the page (nav, hero, repeat block, free-check result) has `data-pay="payLinkCheck"` AND a static `href` equal to the current `PAY_LINKS["payLinkCheck"]` value, written server-side into the HTML, so the button works with JavaScript off. `wirePay` in `app.js` still appends `reference_id` from `sessionStorage` (`aivis_ref`) when a ref exists.
- $149 is the **filled primary** button; the free check is the **secondary** (outlined or lighter) button.
- The home page has exactly one distinct checkout link.

### 5.2 Free-check form and result
- **Fix the city parser in `clean()` (`site/server.py`) and remove the HTML `pattern`.** Accept "Austin, TX", "Austin TX", "Austin Texas", lower case, extra spaces, multi-word cities ("Salt Lake City Utah", "Kansas City Missouri"), full state names, and "Washington DC" / "Washington, DC". Normalise to the same `City, ST` form as today before anything else sees it (intake uses the same function). Still US-only, still `is_us_place`. Errors in plain English: "Please enter a city and state, like Austin, TX."
- Unit tests for `clean()` with those inputs and with non-US / garbage inputs (no network).
- After a result (`instant`, `done`, `partial`) the result area ends with the $149 button (call `wirePay` on it) and keeps the preview label. No $149 button on `failed`, `unavailable`, `unknown`.
- Do NOT call live `/api/check` in tests or scripts.

### 5.3 Structured data and FAQ
- Home page JSON-LD: Organization, ONE Product (the $149 check, with its offer), and FAQPage built from the SAME 6 questions that are visible. The visible FAQ and FAQPage stay generated from one constant (keep `test_one_faq_block_matching_json_ld` true).
- `/faq.html` shows the full question list with its own FAQPage.
- Update `tests/test_combined.py`, `test_prices.py`, `test_addons.py` (the "within 3 business days" count moves with the table to `/more.html`), and the sitemap/llms tests so they read the new page structure. Do not weaken them; change only what the move requires.
- Trade (`/for/...`) and city pages keep their current behaviour and add-on offers (still behind `ADDONS_CHECKOUT`), with only the wording fixes in section 4.

## 6. Preview mode (new env `AIVIS_PREVIEW`)

So the owner can review on a phone without confusion. Only the exact value `1` turns it on; default off; the live site never sets it.
- When on, every public HTML page gets a thin strip (at most 32 px, not sticky) at the top: "PREVIEW — not the live site. Checkout buttons are real: do not pay." Done in the same server-side token step that fills the business address.
- When on, add `<meta name="robots" content="noindex, nofollow">` and make `robots.txt` disallow all.
- Test it on and off (strip present only when on).
- The page must still pass the acceptance check **with the strip present**.

## 7. Acceptance (the test contract)

`docs/requests/AVC-REDESIGN-1204/acceptance-check.mjs` (needs `npm i puppeteer-core` and Chrome; `node acceptance-check.mjs <url>`). Run it against a local server on the branch and paste the output into the PR.

- The 34 original checks keep their ids. The old live baseline is **14/34**. Target: **34/34**, except the one `[advisory]` check (664 px safe fold, an estimate, never fails the run) and the `[budget]` checks (words and screens), which may be up to 10% over without failing the run.
- Plus 9 EXTRA checks (X1 to X9) that must all pass: filled primary $149 button, free check not filled, `<main>` present, logo on one line at 390, nav carries the $149 button, link to `/more`, no "done by hand" wording, exactly one Product in home JSON-LD, delivery sentences say 2, 3 or 5 business days only.
- Nav (4 widths x 5 checks): bar at most 64 px; every nav element inside the bar; no overlap; every tappable element at least 44x44 px (including the logo link and the menu control); no horizontal scroll.
- Lighthouse mobile (`npx lighthouse <url> --form-factor=mobile`): Performance at least 95, Accessibility at least 95, SEO 100, Best practices at least 95, LCP at most 2.5 s, CLS at most 0.1. Paste the four scores.
- Local-only tests (Python, no network): city parser; checkout href and `reference_id`; footer still has Privacy, Terms, Refunds, operator address and the disclaimer; `refunds.html` unchanged.
- The shared stylesheet is used by every page: also check `/for/dentists`, `/agency.html`, `/privacy.html`, `/terms.html`, `/refunds.html`, `/thanks.html`, `/sample-report.html` at 320, 360, 390 and 430 px for the nav and horizontal scroll. Fix legal-page navs with CSS only (do not edit `refunds.html`; for `terms.html` and `privacy.html` change nav markup only if CSS cannot do it, never the legal text).

## 8. Explicitly out of scope

Click or event logging, "email me this result", changing refund terms, changing prices or products, the redirect/cutover work, any deploy, any Render or Polar setting, new tracking or cookies, new third-party scripts.

## 9. Definition of done

PR open (not merged) from `avc-redesign-1204`; `avc-tests` CI green (ruff, site tests, engine tests); the local counts and acceptance output in the PR description; a short list of anything that deviates from this spec.
