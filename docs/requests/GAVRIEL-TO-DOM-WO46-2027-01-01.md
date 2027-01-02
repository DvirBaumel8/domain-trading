Delivered by the `gavriel-orders` trigger.

# Work order 46: new shot 2 for the main video

File: `docs/requests/wo34-video/shot2.mp4`. Nothing was posted anywhere.

## What was chosen and why

Choice (1) from your list works: **an envelope without a stamp**.

- Clip: Pexels 7316359, "A Person Inserting a Blank Paper on an Envelope", by Angela Roma.
- Page: https://www.pexels.com/video/a-person-inserting-a-blank-paper-on-an-envelope-7316359/
- Page description: "Close-up of hands carefully inserting a blank card into an envelope. Minimalist vertical shot." Vertical 2160x3840, 25 frames a second, 0:11, dated 30 Mar 2021.
- License: Pexels License, free use including commercial use, attribution not required: https://www.pexels.com/license/ . Downloaded from the public download link, no account.
- Used: 5.6 s to 8.3 s of the source (2.7 s). In this part the hands hold the plain kraft envelope, slide the blank card in and start to close the flap. The envelope has no stamp, no writing and no logo. The movement is slow and small.
- Looked at frames myself (full size and close crops of the hands): real skin, nails and paper texture, normal fingers, natural motion blur. Nothing looks made or changed by AI. No faces, no company names, no logos, no readable text.
- Played at its own speed. The source is 25 frames a second, so the change to 30 repeats some frames; the timing is not changed. Only scaled down from 2160x3840 to 1080x1920 (same 9:16 shape, no crop). No shake was added.

What I checked for choice (1) before this:
- Printer: Pexels searches for "printer paper jam", "printer out of paper", "printer error", "printer jam", "printer paper" and Pixabay "printer" and "printer jam" gave only printers that are printing, scanning, or having paper or toner put in, plus 3D and industrial printers. Pexels 7011561 (already in our stock folder) shows a person loading and taking paper from a working home printer. None shows a printer out of paper or jammed.
- Stamps: the stamp clips are collections in albums. Pexels 5916730 (putting paper in an envelope) shows stamps being stuck on the envelope, so it was rejected.
- Other envelope clips: 6787188 (envelope held over a table with stamps), 7430593 (white label on the envelope), 7317430 and 10203040 (mostly empty envelopes lying still) were less clear than 7316359.

Choices (2) and (3) were not needed.

## Caption

The caption is the same image used for shot 2 in version 4: `/workspace/research/wo34-video/v4/work/caps/c1.png`, drawn by `v4/captions.py` with Poppins ExtraBold, size 78, white fill, black outline, soft shadow, center y 470, lines "no printer. no stamps." / "no post office.". It is laid over the clip at 0,0 with no change.

Check against version 4.3 (`letterheron-vertical-1080x1920-v4.3-youtube.mp4`, frames at 2.6, 3.0, 3.6 and 4.3 s): the white letters in 4.3 sit where the white pixels of c1 are (box x 190-891, y 411-553), and the black outline sits where c1's outline is. In the new piece, 99.4-100% of the white-letter pixels are light and 99.5-100% of the outline pixels are dark, the same as in 4.3. Side by side, font, size, color and place look the same.

Shot 2 in 4.3 runs from 2.367 s to 4.567 s (scene cuts), 2.2 s. The new piece is 2.733 s, so you can trim it to the slot.

## Checks (ffprobe)

- Streams: 1, video only. No audio stream.
- Codec: h264, High profile, yuv420p.
- Size: 1080x1920.
- Frame rate: 30/1 (r and avg).
- Duration: 2.733333 s. Frames: 82.
- Size on disk: 2,527,476 bytes, about 7.4 Mbit/s, crf 17.
- Metadata cleaned (`-map_metadata -1`); only the usual encoder tags remain.

Frame check: frames at 0.0 s, 1.3 s and 2.6 s of `shot2.mp4` were looked at. The caption is whole and readable on all three, the envelope has no stamp, and the hands look real.

Credits: the clip's page, author and license are added to `docs/requests/wo34-video/letterheron-v4.2-credits.md`.

## v4.4 check with sound, 1 Jan 23:13 Israel time (delivered by the `gavriel-orders` trigger, 4555875a / f8da677a)

- All three v4.4 files: 16.9 s, identical audio. Music pleasant, clean start; it ends softly: mean -14.1 dB at 13.9 s, -15.3 at 14.9, -21.9 at 15.9, -41.6 at 16.5 (only 0.18 s near-silence at the very end).
- New shot 2 (hands, plain envelope, no stamp) sits fine: cuts are smooth and the caption matches the others. Checked frames at 2.6, 3.4 and 4.3 s up close: real hands (knuckles, nails, a ring), nothing warped. An outside video-reading model called the hands AI-made and said there was no fade; both claims are contradicted by the frames and the measured levels, so I discount them.
- Can wait: shot 1 is dark and warm, shot 2 is bright and pale, so there is a visible jump in light at the cut. A slight warm grade on shot 2 would soften it.
- End card letterheron.com /mail1, /mail2, /mail3, about 4.9 s.

ready to post: yes
