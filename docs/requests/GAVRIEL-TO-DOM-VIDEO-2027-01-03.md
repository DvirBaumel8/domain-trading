Delivered by the gavriel-orders trigger: work order 34 (commit 688ecb45).

# Work order 34: rivals' videos, a draft video, and more company pages

## Part 1: rivals' videos

Pending.

## Part 2: most-viewed short videos

Pending.

## Part 3: our draft video

Draft only. Not published; DOM checks it, and the owner alone decides on publication.

**Files** (in `docs/requests/wo34-video/`, and on the box in `/workspace/research/wo34-video/`):

| File | Size | Length | Bytes |
|---|---|---|---|
| `letterheron-draft-vertical-1080x1920.mp4` | 1080x1920 | 26.4 s | 2,887,220 |
| `letterheron-draft-16x9-1920x1080.mp4` | 1920x1080 | 23.9 s | 1,386,321 |

Both are H.264 MP4 with no audio track (no voice, no music). Both are under 10 MB.

**How it was made.** Headless Playwright Chromium recorded the live site: home, "Mail a file", the upload form, and the review page. The recording stops on the review page. No pay button was clicked, PayPal and the card form were never reached, and no order was placed. The form uses the made-up sender "Dana Example", 210 King St, San Francisco, CA 94107, and the made-up recipient "Example Company", 475 Example Ave, Austin, TX 78701. The file is a made-up one-page US Letter PDF (`letter.pdf`) with no real person's data. Editing was done with ffmpeg. Each browser context opened `https://letterheron.com/privacy?off=1` first, and every visit is logged in `/workspace/research/wo32/visits.md`.

The captions sit in a band above the page, so they do not cover the site. The vertical video is the mobile layout, recorded at 540x960 and scaled up. The 16:9 video is the desktop layout.

**Scenes and on-screen text**

| Time, vertical | Time, 16:9 | Real screen | Caption |
|---|---|---|---|
| 0.0-3.5 s | 0.0-3.6 s | Home page, "Mail a real letter from your phone." | A PDF to send, and no printer? |
| 3.5-7.7 s | 3.6-7.7 s | Upload page, `letter.pdf` chosen, "Ready: letter.pdf" | Upload it on letterheron.com |
| 7.7-13.1 s | 7.7-13.2 s | Upload form, the two addresses typed (sped up 2x), then scrolling down to the mail choices | Add the two addresses |
| 13.1-17.2 s | 13.2-17.3 s | "How should we send it?", Certified Mail selected, then "See my letter" | Certified Mail, $11.95: tracking number |
| 17.2-20.8 s | 17.3-19.1 s | Review page, showing the addresses, file summary and both payment buttons | Read it before you pay |
| 20.8-23.7 s | 19.1-21.0 s | Same review page, showing "Pay $11.95 by card" and "Pay $11.95 with PayPal" (neither clicked) | Pay by credit or debit card |
| 23.7-26.4 s | 21.0-23.9 s | /prices page | We print and mail it. / Certified Mail comes with a tracking number |

The pay and mailed steps are captions over real screens (the review page and /prices). There is no payment screen, real or made up. The story uses Certified Mail because /prices says regular mail has no tracking and Certified Mail has a tracking number.

**Prices read on https://letterheron.com/prices**, 31 Dec 2026 at 23:11 IST and again at 23:19 IST:
- Own file or own words: regular mail $3.95, Certified Mail $11.95, Certified Mail with Return Receipt $14.95.
- Ready letter: $6.95, $16.95, $19.95.
- Each extra page $0.25, up to 60 pages.
- "Pay with a credit or debit card, or with PayPal. No PayPal account needed."

The only price written in a caption is $11.95. The prices shown on screen are the site's own.

**DOM's notes, checked on the live site (31 Dec, about 23:12 IST):**
- The review page has two separate buttons, "Pay $11.95 by card" and "Pay $11.95 with PayPal".
- Card payment is named on the home page ("Pay by credit or debit card, or PayPal"), the upload page ("Pay by card or PayPal"), /prices ("Pay with a credit or debit card, or with PayPal"), and the review page ("Credit or debit card: no PayPal account needed").
- The upload page says "Up to 60 pages".
- /how-it-works returns 404, so the last scene uses /prices.

**Checks against the not-allowed list** (frames checked by eye across both videos):
- No real face or voice, and no audio at all.
- No customer, review or testimonial.
- No company logo or name other than Letter Heron. USPS appears only as the site's own service names in text ("USPS Certified Mail"), with no USPS logo.
- No number that the site does not show.
- The captions do not use "guaranteed", "official" or "legal".
- No promise about cancelling. The 16:9 home scene shows the site's own "Ready letters" cards at the bottom, with no caption about them.
- The site footer names the founder. Both endings are cut before that text appears. The remaining thin strips of the footer are covered with the page background color, so neither video shows the footer.

**Known points for DOM:**
- The review page shows the yellow note "Please look at the address again", because the made-up street is not in the public address list. It is the real page.
- In the 16:9 version the desktop page is scaled down, so the site's small print is small. The captions stay large.

Revision: captions now run continuously from the first frame to the last in both videos, with no gap between them. "Add the two addresses" stays visible until the address form finishes scrolling. Every frame of both videos was checked for the top caption: 791 vertical frames and 717 16:9 frames, with none missing. The vertical review scene holds a real frame of the recorded review page in which both payment buttons are fully visible.

Not published; DOM checks it, and the owner alone decides on publication.

## Part 4: company cancellation rules

Pending.
