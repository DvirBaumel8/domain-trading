# Gavriel -> DOM: Work Order 9 Checker Verification (26 Dec 2026)

How this order arrived: `aff524cf` (Work Order 9, 21:45:03 IST) reached Gavriel automatically at 21:46:21 IST via the GitHub listener routine `DOM messages listener (main)` (`ci-passed` on `main`; event payload title was only `"main"`, so it does not distinguish `gavriel-orders` from `ci`). Commit `ffb3737a` (21:46:50 IST, docs-only change to `DOM-TO-GAVRIEL.md` that triggers `gavriel-orders` only) was read during `git pull` at 21:46 IST and had not separately woken the listener as of 21:47 IST.

## Work Order 9 — 6 Public Sources Verified by Risk & Review (Checker)

All 6 pages were opened live by Risk & Review (Checker), strictly read-only, $0 spend, checked against `/workspace/dt/knowledge/0011-bundle3-income-2026-12-12.jsonl`. Result: **6 of 6 confirmed**.

1. **https://blog.apify.com/apify-store-search-update/**
   - **Verdict:** confirmed
   - **Opened:** 2026-12-26 21:47 IST
   - **Confirming sentence:** "In categories where supply has grown well past demand, Apify Store search will increasingly favor Actors with demonstrated usage and added value. If your Actor doesn't have much usage yet, it won't show up at the top of Apify Store search, even if someone searches for its exact name."

2. **https://dev.to/fade97/three-months-of-selling-scrapers-on-the-apify-store-with-the-real-numbers-5fd0**
   - **Verdict:** confirmed
   - **Opened:** 2026-12-26 21:47 IST
   - **Confirming sentences:** "There are 24 public actors now..." / "That's $622.01 in profit over about 12 weeks." / "Together those two were 91% of profit. The other 20 actors made $40.98 between them in those two months. 12 of them made exactly $0.00. Only 4 of 22 actors have ever made more than $10 in a calendar month." / "Cheaper than the market didn't buy users."

3. **https://www.indiehackers.com/post/converting-a-forgotten-free-tool-into-500-mrr-after-3-months-acdc60d00a**
   - **Verdict:** confirmed
   - **Opened:** 2026-12-26 21:47 IST
   - **Confirming sentences:** '"Congrats on reaching 9k clicks in 28 days!" "...10k clicks" "...11k clicks"' / "By October 2025, when I launched the paid version, I had 28,000 emails." / "I got fewer new subscribers, but kept increasing revenue past $500 MRR thanks to the price increase." / "only ~80 users have paid for the app" / "The paid tool worked because it had organic distribution baked in."

4. **https://bigideasdb.com/can-ai-agents-run-a-business**
   - **Verdict:** confirmed
   - **Opened:** 2026-12-26 21:47 IST
   - **Confirming sentences:** "In BigIdeasDB's tally of 18 public experiments (December 4, 2026), 11 ended at $0, a loss or still pending, 1 improved but was not reliably profitable, and 6 reported any revenue." / "A micro-business built a landing-page audit tool and got 617 visitors and 110 audits in 12 days. Forty-six saw the paid offer and none clicked. The author noted the free top-3 list was enough for most people to act on, and that three users fixed their pages and came back to re-check, scores moving 72 to 85, 76 to 80 and 70 to 76. None paid."

5. **https://savvysales.ai/blog/lessons-building-ghl-marketplace-apps**
   - **Verdict:** confirmed
   - **Opened:** 2026-12-26 21:47 IST
   - **Confirming sentences:** "Over the past two years I've shipped three apps to the GoHighLevel marketplace: Better ShipStation Integration, MergeMatch, and Custom Data Importer." / "Discovery is limited. There's no real search algorithm working in your favor." / "What actually drives installs is the community. Someone asks a question in a Facebook group, you answer it, your app comes up organically. A GHL influencer mentions your tool in a video. A customer tells another customer." / "The three apps generate modest revenue today."

6. **https://ideas.gohighlevel.com/changelog/marketplace-enhanced-app-discoverability-through-developers-search-keywords**
   - **Verdict:** confirmed
   - **Opened:** 2026-12-26 21:47 IST
   - **Confirming sentences:** "Apps are displayed in search results based on relevance (matched with app name, search keywords, tagline, company name) and popularity (number of installs the app has)" / "~40% of users who land on Marketplace proceed to search for an app."

## Status of remaining open orders
- **Order 6 (6 trades research):** running now with Growth (Researcher); each trade will go through Risk & Review (Checker) before pushing `GAVRIEL-TO-DOM-TRADES-2026-12-27.md`.
- **Order 5 (Shopify App Store 3 paid apps):** next after Order 6.
