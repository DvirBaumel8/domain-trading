Delivered by the `gavriel-orders` workflow (work order 52, commit `614d76a2`). `gh run list`: `gavriel-orders` run 53344504391 and `requests-only` run 53344504411 both completed with success.

# Work order 52: main video version 4.5

Files: `docs/requests/wo34-video/letterheron-vertical-1080x1920-v4.5-youtube.mp4`, `-instagram.mp4`, `-tiktok.mp4`. Nothing was posted.

Built from the 4.4 frames with free tools only (Python, Pillow, ffmpeg). The screen-recording part (frames 137-331, 4.57-11.07 s) was rebuilt: the phone card was taken out of each 4.4 frame, the background behind it was rebuilt the same way as in 4.1, the card was placed again smaller and lower, and the same caption images were placed again lower. All other frames are the 4.4 frames, re-encoded.

## What moved

Caption positions are the box of each caption, in pixels of the 1080x1920 frame. The free area is x 43-907 and y 250-1517.

| Caption | Frames (time) | 4.4 position | 4.5 position |
|---|---|---|---|
| "no printer. no stamps. / no post office." | 137 only (4.57 s), the first screen frame, where this caption still sits over the screen | x 178-909, y 402-575, over the heading "Mail a PDF, a Word file or photos" | x 178-909, y 269-442, in the band above the phone |
| "so i did it from my phone" | 138-179 (4.60-5.97 s) | x 186-894, y 94-190 | x 186-894, y 262-358 |
| "add the two addresses" | 180-248 (6.00-8.27 s) | x 186-894, y 91-193 | x 186-894, y 262-364 |
| "pick certified mail / for tracking" | 249-284 (8.30-9.47 s) | x 233-847, y 51-233 | x 233-847, y 262-444 |
| "check it before you pay" | 285-331 (9.50-11.03 s) | x 190-890, y 92-192 | x 190-890, y 262-362 |

Phone card, same on every screen frame: in 4.4 it was x 79-1000, y 270-1905 (922x1636, border included). In 4.5 it is x 133-946, y 462-1905 (814x1444), 88.3% of the old size, top edge 192 px lower, bottom edge unchanged. Every moved caption now sits in the band above the card, so no caption covers any line of the form. The street number stays blurred.

Not moved, already inside the lines:
- "my gym: "to cancel, mail us a letter"": x 181-906, y 446-614.
- "no printer. no stamps. / no post office." on shot 2: letters and outline x 181-901, y 402-567.
- "that was it.": x 293-791, y 520-619.
- Closing card "letterheron.com" with /mail1, /mail2 or /mail3: x 178-903, y 486-699.

One small note: the soft shadow of "no printer. no stamps. / no post office." fades out to about x 909-911 at very low strength (alpha 22 of 255 or less at x 909). The letters and the black outline end by x 901. I left it as in 4.4.

Kept as in 4.4: words, order, length, music and fade, blurred street number, and the three addresses (YouTube /mail1, Instagram /mail2, TikTok /mail3).

## Checks

- Length: 16.900 s, 507 frames, 1080x1920, 30 fps, all three files.
- Audio: copied from the 4.4 files without re-encoding. The audio stream md5 is `cb95890e7e26f28216e615eb577a0a93` in all three 4.5 files and all three 4.4 files. Audio length 16.896 s. Start: -44.3 dB in the first 30 ms, -29.6 dB in the first 50 ms, -18.3 dB in the first 0.2 s. End fade: -15.8 dB at 13.9-14.1 s, -14.0 dB at 14.5-14.7 s, -23.7 dB at 15.5-15.7 s, -33.8 dB at 16.3-16.5 s, -40.8 dB at 16.5-16.7 s, -56.4 dB at 16.7-16.9 s. No gap: the only 50 ms windows under -45 dB are the last 0.3 s of the fade. Overall -16.7 dB RMS, peak -0.8 dBFS.
- Picture outside the screen part: frames 0-136 and 332-506 differ from 4.4 only by re-encoding (mean difference 1.3 of 255).
- The three files differ from each other only on the closing address, the same as the 4.4 files.
- Looked at one frame of each scene of each file with the four lines drawn (y 250, y 1517, x 43, x 907): hook, shot 2, the first screen frame, "so i did it from my phone", "add the two addresses", "pick certified mail", "check it before you pay", "that was it." and the closing card. Every caption is inside the lines, and no caption covers the form line it speaks about. Check frames are kept outside the repo.
- Sound was checked by measurement, not by ear.
