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

### Version 2 (after owner feedback)

Not published. DOM checks it, and the owner alone decides on publication. The version 1 files are unchanged.

**Owner feedback (paraphrased).** After watching the vertical draft, the owner said it is a bit banal and boring, that it is strange without sound, and that it is worth improving.

**What changed.** Version 2 is built to stop the scroll, not to walk through a tutorial.
- The first frame is a hook in big kinetic text over the darkened real home page: "Need to mail a letter..." and "No printer?"
- Shots are shorter than version 1. Most are 2.2 to 3.0 seconds. Three are a little longer because the spoken line needs the time: Certified Mail 3.6 s, the prices page 3.4 s, and the end card 3.4 s.
- The real screens have a slow push-in. Key buttons get a highlight box, and "Mail a file" also gets a tap ring: "Mail a file", "Choose Files", "USPS Certified Mail", and "Pay $11.95 by card". No pay button was clicked.
- Captions pop in, and key words are yellow. Captions sit in a band above the page, so they do not cover the site. During the slide transitions the caption stays fixed in that band.
- Scene changes are short horizontal slides.
- The end card shows the Letter Heron logo, letterheron.com, and "Upload. We print and mail it." It also says "Pay by credit or debit card". There is no price on the end card.
- Sound was added: an upbeat CC0 music track, a synthetic voice, and short whooshes and clicks. Version 1 had no audio.
- Version 2 reuses the version 1 recordings of the real site. Nothing was recorded again, no pay button was clicked, and no order was placed. The form still uses only Dana Example and the made-up addresses.

**Files** (in `docs/requests/wo34-video/`, and on the box in `/workspace/research/wo34-video/`):

| File | Size | Length | Bytes |
|---|---|---|---|
| `letterheron-draft-vertical-1080x1920-v2.mp4` | 1080x1920 | 26.0 s | 5,365,611 |
| `letterheron-draft-16x9-1920x1080-v2.mp4` | 1920x1080 | 26.0 s | 4,705,967 |

Both are H.264 with AAC stereo audio, 48 kHz. Both are under 10 MB. The vertical video uses the mobile recording. The 16:9 video uses the desktop recording. The review scenes use a real review frame in which both payment buttons are visible and the footer, which names the founder, is not.

**Music and voice**
- Music: "Funshine" by Kevin MacLeod, from the FreePD collection. File: https://archive.org/download/freepd/upbeat/Funshine.mp3 . Collection page: https://archive.org/details/freepd . The file metadata says "Available from freepd.com. CC0 license." CC0, so no attribution is required.
- Voice: Piper, local and open source (piper-tts 1.9.3), voice `en_US-mike-medium`. The model card says the dataset is CC0 (https://github.com/OHF-Voice/voice-datasets) and that it was fine-tuned from the rdh base model, which is also CC0. It is a synthetic voice, not a recording or a clone of a real person. Voices based on the lessac dataset were not used, because that dataset limits commercial use.
- Sound effects: short whooshes at the cuts and clicks on the taps, made on the box with ffmpeg. They are original, so no outside license applies.
- The music is lowered under the voice. The finished mix is about -14 LUFS.

**Scenes and script** (same timeline in both versions)

| Time | Real screen | On-screen text | Voice |
|---|---|---|---|
| 0.0-2.2 s | Home page, darkened | Need to mail a letter... / No printer? | Need to mail a letter, and no printer? |
| 2.2-4.8 s | Home page, "Mail a file" highlighted, with a tap | Upload it on letterheron.com | Upload it on letterheron.com. |
| 4.8-7.3 s | Upload page, "Choose Files" highlighted | Upload your PDF | Upload your PDF. |
| 7.3-10.0 s | Upload form, both addresses filled in | Add the two addresses | Add the two addresses. |
| 10.0-13.6 s | "How should we send it?", USPS Certified Mail highlighted | Certified Mail, $11.95 tracking number | Certified Mail, eleven ninety-five, with a tracking number. |
| 13.6-16.2 s | Review page | Read it before you pay | Read it before you pay. |
| 16.2-19.2 s | Review page, "Pay $11.95 by card" highlighted, not clicked | Pay by credit or debit card | Pay by credit or debit card. |
| 19.2-22.6 s | /prices | We print and mail it with a tracking number | We print and mail it, with a tracking number. |
| 22.6-26.0 s | End card | Letter Heron / letterheron.com / Upload. We print and mail it. / Pay by credit or debit card | Letter Heron. Upload. We print and mail it. |

**Prices.** https://letterheron.com/prices was read again on 1 Jan 2027 at 00:12 IST, after opening /privacy?off=1. The prices are unchanged: own file or own words, regular mail $3.95, Certified Mail $11.95, Certified Mail with Return Receipt $14.95; ready letter $6.95, $16.95, $19.95; extra page $0.25, up to 60 pages. The only price written on screen is $11.95, for Certified Mail. The other prices visible in the video are the site's own.

**QA**
- Frames were taken every 0.5 s from both finished videos: 52 vertical and 52 in 16:9. None is black or empty.
- The hook is complete on the first frame. The captions are large and inside the frame. During slides the caption stays in the top band. A caption can look lighter for a fraction of a second while it pops in, and it is solid right after.
- The vertical layout keeps the full width of the phone screen, so the sides of the site are not cut off. The 16:9 layout keeps the full desktop screen under the caption band.
- The review scenes show both payment buttons. The founder line in the footer is not shown.
- Loudness, both files: integrated -14.4 LUFS, true peak -1.4 dBFS. volumedetect: mean -16.6 dB, max -1.4 dB.
- Voice and captions: the spoken lines were compared with the on-screen text. They match, including "Upload your PDF." The spoken "$11.95" is "eleven ninety-five", and the caption shows "$11.95". The end card also shows "Pay by credit or debit card", which is spoken earlier, on the review page. No speech recognition was installed, so this check compares the written script with the captions and the placed voice clips, not a transcript.
- The same content rules as version 1 still hold: no real face or real voice, no made-up customer or review, no company logo or name other than Letter Heron, no USPS logo, no unsupported number, and none of the words "guaranteed", "official" or "legal". There is no cancellation promise. The desktop home scene still shows the site's own "Ready letters" cards, with no caption about them.

Not published. DOM checks it, and the owner alone decides on publication.

## Part 4: company cancellation rules

Pending.
