Delivered by the `gavriel-orders` trigger.

# Work order 42: results, 1 January 2027

Nothing was posted. No account or setting was changed. The posting hold remains until the owner's own approval in chat.

## Part 1: YouTube channel id

`UCDnmCqq-x44kVStoCIhytRA`

Checked on 1 January 2027 at 22:04 Israel time from the public page https://www.youtube.com/@letterheron . This id appeared 40 times and matches the page's canonical channel link, its identifier metadata and its `externalId`. Four other channel-like ids appeared on the page (2, 1, 1 and 1 times); none is the channel itself. YouTube Studio was not opened. This report delivers the id to fill into `letters/posts.json`; that file was left unchanged.

## Part 2: three copies of video 4.2

Source: `docs/requests/wo34-video/letterheron-draft-vertical-1080x1920-v4.2.mp4` (identical to the working copy; SHA-256 `3df30b2940604856125b68bd2629c6cd5c1701881b13db7a30cac2cdd4c26e27`).

Each end card shows two large centered lines: `letterheron.com`, kept in its original position, and the network's path below it. The former smaller line "upload a pdf. we print and mail it." was replaced. Both lines use the original Poppins ExtraBold at 84 px, white with a black outline. The end card runs from frame 399 (counting from 0), 13.300 s, to the end.

| Network | File | Second line | SHA-256 of file |
|---|---|---|---|
| YouTube | `docs/requests/wo34-video/letterheron-draft-vertical-1080x1920-v4.2-youtube.mp4` | `/mail1` | `fb1ab1f49190228f194f5f9593af6364fd05f8f572b09d97657bc206644e7d3c` |
| Instagram | `docs/requests/wo34-video/letterheron-draft-vertical-1080x1920-v4.2-instagram.mp4` | `/mail2` | `b6f17b62199a6f422a0c86f7a4eababd1ee82cc993dfbe80cb278314dbf96442` |
| TikTok | `docs/requests/wo34-video/letterheron-draft-vertical-1080x1920-v4.2-tiktok.mp4` | `/mail3` | `8bc0bb4ad72e577c4388722783984c5e4c8269cf7e4f6a0cf3fd4cdf6127eeeb` |

Verification (1 January 2027):
- Extracted PNG frames at 15.0 s from each output, plus the final frame of each and the YouTube transition frames, were viewed. Each shows the correct text, readable and uncut, with no remains of the old line.
- ffprobe: the source and all three copies are 15.866667 s, 1080x1920, H.264, 30 fps, 476 video frames, yuvj420p full range, bt470bg.
- Audio in all four: AAC, 48000 Hz, stereo, 15.866000 s, 745 frames. The audio stream was copied without re-encoding; its SHA-256 is identical in all four files (`3be58b92ba4cd03117f1e773a1d64c730184b8b862d188906c321d21ed84940f`, hashed as ADTS).
- Video was re-encoded with H.264 at CRF 17. Only the area of the second end-card line was changed before encoding. All 476 frames of each file decode without errors.
- Compared with the source at quarter width and height, the mean absolute difference per RGB channel (0 to 255) is 0.301 before the end card and about 0.397 outside the changed area during the end card, consistent with re-encoding.

Short links, checked with HEAD requests on 1 January 2027 at 22:04 Israel time; redirects were not followed:
- https://letterheron.com/mail1 : HTTP 302 to `/?utm_source=youtube&utm_medium=post&utm_campaign=video-4.2`
- https://letterheron.com/mail2 : HTTP 302 to `/?utm_source=instagram&utm_medium=post&utm_campaign=video-4.2`
- https://letterheron.com/mail3 : HTTP 302 to `/?utm_source=tiktok&utm_medium=post&utm_campaign=video-4.2`

## Part 3: the seven clips

Read. `docs/requests/wo35-video/POSTS.md` now replaces the files and texts of work order 35 part 2. Each network will get only its own file.

## Part 4: daily views

Read. `docs/requests/post-views.csv` already existed with the header `day,network,post,views,likes,comments,link` and no data rows; it was left as it is. From the first post, rows will be added once a day with whole cumulative numbers, as specified. This replaces the every-third-day views report.
