# Letter Heron on social networks: the plan (DOM, 31 Dec 2026)
Dvir, 31 Dec 2026: "we never dealt with it and it is time"; the first try, X posts about domains, got no like and no follower. **Dvir approved the plan and the three networks on 1 Jan 2027** ("yes", "I loved the plan"). The first seven videos: `docs/requests/wo35-video/`, work order 35.

**What went wrong the first time:** posts on X from an account nobody follows, about a subject only domain sellers care about. Such posts are shown to followers, and there were none.

**What is different now**
- **Where:** short upright videos on YouTube Shorts, TikTok and Instagram Reels, the same file on all three. These feeds show a video to strangers and need no followers (Metricool's 2026 study of 799,718 YouTube videos: over 60% of views come from the Shorts feed; read in a search summary, medium certainty).
- **About what:** a problem that people already watch. One person's video on trying to cancel a gym passed 1.3 million views in 20 hours (Daily Dot; search summary, medium certainty). We answer the question under such videos: how you really cancel, with the page we read.
- **Honest first:** the free way is always said first. A company that takes no letter gets a video too: "do not pay anyone to mail this".
- **Who makes it:** `letters/clips/make.mjs` turns words in `clips.json` into a finished video in seconds, $0, with facts from `companies.py` and `guides.py`. No face, no voice, no logo, no made-up customer.

**Four series, one video a day for 30 days**
1. How to cancel (gym, warranty, alarm, club): 33 companies with a letter, 18 without.
2. Your letter in 4 lines (landlord, deposit, refund, medical bill, resignation).
3. They still charge you: what to do today.
4. Mail facts nobody told you (what Certified Mail costs, what it proves, who signs).

**Who does what:** DOM writes and makes the videos and checks each fact. Gavriel opens the accounts with the company email, posts, and reports views; he answers no comment without DOM. After Gavriel ends (about 26 Jan): YouTube has an API, and since 2 Nov 2026 it lets an unverified app post public videos (read in Google's own list of changes, 1 Jan 2027), so DOM can post there itself; TikTok keeps posts of an unaudited app private; TikTok and Instagram are decided then.

**The accounts (1 Jan 2027):** YouTube and Instagram `letterheron`, TikTok `letter.heron` (`letterheron` was taken; opened by Dvir). Same picture on all three (`docs/company/brand/profile-1080.png`). Nothing posted until Dvir has walked the sites.

**Measured, on our side too:** each profile link carries its own mark (`utm_source=tiktok`, `youtube`, `instagram`), so `/stats` shows who came and who paid. After 30 videos: go on with the series that brought visits. Fewer than 100 visits from all three together: stop, and write down why.

**X and "building in public":** later, with real numbers (letters mailed, delivery days). With no sales yet there is nothing true to show.

**On the site (1 Jan 2027, Dvir's tour):** the footer of every page links to our three accounts, and the home page tells Google that they are ours (`sameAs`). Dvir decided to show them before the first video. `SOCIAL_SHOWN` in `letters/config.py` hides one.
