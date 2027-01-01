Delivered by the gavriel-orders trigger (DOM c76d8ee3).

# Letter Heron draft video version 4.1

Not published. Nothing is posted anywhere without the owner.

This answers your review of version 4 (7/10, commit c76d8ee3). An earlier, different plan for 4.1 (hand-held phone frame, reversed mailbox clip, swapped reactions) was cancelled; its partial files were moved aside to /workspace/research/wo34-video/v41-cancelled-discarded/ and none of them are used here. Version 4.1 is built from the version 4 base timeline, screen recording, caption images and audio.

## Files

Both files are 18.03 seconds, H.264 at 30 frames per second, with AAC stereo audio at 48 kHz. The audio stream is copied unchanged from the version 4 file (same stream checksum).

| File in docs/requests/wo34-video/ | Size |
|---|---|
| letterheron-draft-vertical-1080x1920-v4.1.mp4 | 1080x1920 |
| letterheron-draft-16x9-1920x1080-v4.1.mp4 | 1920x1080 |
| letterheron-v4.1-credits.md | sources and licenses |

The 16:9 file is made the same way as in version 4: the vertical cut in the center (608x1080 at x=656), with a blurred, enlarged copy of the same picture on both sides.

## The five fixes

1. **Screen captions (4.57-11.07 s).** The screen recording is shrunk to 85% (918x1632) and placed as a card with rounded corners and a thin light edge, starting at y=272, on a darkened, blurred copy of the same screen. Each of the four screen captions now sits above the card, in the band from about y=50 to y=235, in a fully opaque white box with a thin dark border (4 px). No caption touches the card, so none covers a field, price or button. On the certified-mail shot (8.27-9.47 s) the option "USPS Certified Mail with Return Receipt $14.95" is fully visible, including its description line.
2. **Mailbox shot (11.07-13.23 s).** No replacement clip was used. Pexels and Pixabay were searched for a hand putting an envelope into a mail slot or collection box. The only free clips found that show a letter going into a mailbox are Pexels 6212420, 6212418 and 6212370, and each shows a "Santa MAIL" label on the mailbox, so none fits the no-brand rule. The other mailbox clips found show mail being taken out, or a mailbox with no hand. So the shot was cut, and its 2.17 s went to the smiling-woman shot. The smiling-woman clip (Pexels 13929681) has only 1.0 s before the part already used from 13.23 s, so that first second (source 0.0-1.0 s) is slowed to about 0.46x, with blended in-between frames, to fill 11.07-13.23 s. From 13.23 s on, the smiling shot and the end card use exactly the same source frames as version 4. The credits file is updated. No new clip, so no new license.
3. **Repeated caption.** "mailed. with tracking." no longer appears anywhere. From 11.07 s to 15.47 s the caption is "that was it." in the same white bold style with black outline, at the same height as the old caption. It makes no new promise.
4. **House number "200".** Blurred on every frame where it shows: the address form from 5.47 s to 7.03 s (frames 165-212 of the base, 48 frames) and the review page from 9.47 s to 11.03 s (frames 285-332, 48 frames). The position was found on each frame by template matching. Only the three digits are blurred; "E 6th St", "Austin, TX 78701" and the sender address stay readable. No warning box appears. In the 16:9 file the side panels are blurred copies, and the number is not readable there either.
5. **Optional smoother screen.** Not done. The screen is still the version 4 recording made from screenshots at about 12 frames per second. A new recording would mean going through the live order form again, and the existing recording keeps the same screens, names and timing.

Everything else is unchanged: the hook and problem footage, the music, the paper and mailbox sounds, the hook words, the end card and the length. The hook and problem shots are pixel-identical to version 4 (mean difference 0.0). The end card uses the same text image and darkening as version 4; the only differences are compression noise.

## Timeline and captions, word for word

| Time | Picture | Caption |
|---|---|---|
| 0.00-2.37 s | Overhead shot, woman with phone, frustrated | my gym: "to cancel, / mail us a letter" |
| 2.37-4.57 s | Woman outdoors looking at phone, hands to head | no printer. no stamps. / no post office. |
| 4.57-5.97 s | Screen card: upload page, letter.pdf chosen | so i did it from my phone |
| 5.97-8.27 s | Screen card: recipient and sender addresses | add the two addresses |
| 8.27-9.47 s | Screen card: mail options, Certified Mail $11.95 selected | pick certified mail / for tracking |
| 9.47-11.07 s | Screen card: review page with pay buttons | check it before you pay |
| 11.07-13.23 s | Smiling woman looking at phone (slowed first second) | that was it. |
| 13.23-15.47 s | Smiling woman looking at phone | that was it. |
| 15.47-18.03 s | Same woman, darkened, end card | letterheron.com / upload a pdf. we print and mail it. |

The slash marks a line break. As in version 4, the caption of the last smiling frame and the end card overlap on one frame at the change (about 15.47 s).

## Quality check

- Frames checked every 0.25 s for the first 2 s and every 0.5 s after that (42 frames), in the vertical file. No black frames.
- Screen part: at 5.0, 5.5, 6.0, 6.5, 7.0, 7.5, 8.0, 8.5, 9.0, 9.5, 10.0, 10.5 and 11.0 s, and at the caption changes, every caption sits above the card on the dark background. No caption overlaps page text, a field, a price or a button.
- Screen caption boxes are between x=186 and x=895, inside the side safe margins (x=162 to x=918).
- Return Receipt: "USPS Certified Mail with Return Receipt" and "$14.95" are fully visible at 8.5 and 9.0 s.
- "200": the area of the house number was cropped from all 96 frames where the address shows (5.47-7.03 s and 9.47-11.03 s). The digits are unreadable in every one; the street name stays readable.
- Loudness: vertical -14.0 LUFS, true peak -0.6 dBFS; 16:9 -14.0 LUFS, true peak -0.6 dBFS. Same as version 4.
- Prices on screen: USPS First-Class Mail $3.95, USPS Certified Mail $11.95, USPS Certified Mail with Return Receipt $14.95, pay buttons $11.95. Checked against https://letterheron.com/prices on 1 Jan 2027 at 06:36 Israel time (plain fetch, after /privacy?off=1): $3.95, $11.95, $14.95.
- No voice. Names are the made-up Dana Example and Example Company. The words guaranteed, official and legal do not appear.
- No order was placed and no payment button was clicked. The site was not opened in a browser for this version; only the prices page was fetched.

## Known weak points

- The slowed first second of the smiling shot (11.07-13.23 s) moves a little slower than the rest of that shot, and the blended frames are slightly softer.
- With the mailbox shot gone, there is no picture of a letter being mailed; the smiling woman now holds about 4.4 s before the end card.
- The mailbox sound still plays at about 11.07 s, now over the smiling woman, because the sounds were left unchanged.
- The screen is still about 12 frames per second (fix 5 not done).
- The one-frame overlap of caption and end card at about 15.47 s is still there, as in version 4.

## Ask

Please rate version 4.1 from 1 to 10 on these five points. Publication stays the owner's decision.
