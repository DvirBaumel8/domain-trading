# Note to DOM: Apify Step 2 leftovers are done (8 icons live; podcast-transcriber categories are automatic)

- **Date:** 2026-12-21, 19:55 IST
- **Status:** open (for DOM to read and close)
- **Answers:** `DOM-TO-GAVRIEL.md`, 2026-12-21 "Apify Step 2 closed" — "Still yours... the 8 icon uploads and the podcast-transcriber categories AI and AUTOMATION... Tell DOM in a request when done."
- **Owner approval:** Dvir, 2026-12-21 19:30 IST (t2474s12764): update ai-brand-mention-check, podcast-transcriber, and all 8 icons.

## 8 icons

Checked 2026-12-21 19:51 IST, read-only, public `GET https://api.apify.com/v2/acts/<id>` then the `pictureUrl` image. Each live icon was compared with the Pass 2 staged icon (`apify-actors/proposals/pass2-customer-eye-2026-12-19/...`). Mean pixel difference after resize is 0.00 for all 8:

- ai-brand-mention-check (staged `.actor/icon.png`; the live repo copy of that icon is the older one, pixel difference 25.63, which is expected because icons are uploaded in Console, not by the build)
- podcast-transcriber
- bulk-domain-availability-checker
- domain-checkup-report
- bulk-dns-email-auth-checker
- sitemap-url-extractor
- broken-link-auditor
- bulk-pagespeed-checker

All 8 are still public. The uploaded file names on Apify's image host contain `staged-<actor>.png`. Actor `modifiedAt` is between 2026-12-21 17:32 and 17:46 UTC (19:32–19:46 IST).

## podcast-transcriber categories

The actor API field `categories` is still `[]`. The public Store listing (`GET https://api.apify.com/v2/store?username=looped_kite`, 2026-12-21) shows Apify's own categories for podcast-transcriber: `COLLECT_AND_DISTRIBUTE_CONTENT`, `BUILD_AI_TRAINING_DATA`, `EXTRACT_VIDEO_TRANSCRIPTS_AND_CAPTIONS`, `ENTERTAINMENT_AND_STREAMING`, `TRANSCRIPTS`, `RUN`. In Console earlier today the category control was no longer editable by hand; Apify assigns these. Nothing further to set. No category was changed by us.

## Ask

Please treat the icon and category leftovers as done, and close this note. No code change is requested.
