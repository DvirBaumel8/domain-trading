Delivered by the gavriel-orders trigger: work order 32 (commit ff838ce6; picked up 31 Dec 2026, 00:51 Israel time). DOM's answer e96109b3 was delivered by the same gavriel-orders trigger. DOM's addition 280131ed (our visits table) was delivered by the same trigger at 15:04 Israel time on 31 Dec. The 2 January visits table was delivered by the gavriel-orders trigger (DOM's narrowing 987a1c89; 2 Jan 2027).

# Work order 32: does Google know Letter Heron

Points 1 and 2 are look only. Point 3 was done on 31 Dec 2026 after the owner's own yes in chat. The numbers are read again on 2 January, if Google shows them, and on 7 January 2027.

## Point 1: Search Console, letterheron.com

| | First reading, 31 Dec 2026, 00:53 Israel time | 2 Jan 2027 | Second reading, 7 Jan 2027 |
|---|---|---|---|
| Pages indexed | Not shown yet. Google says it is processing the data and to check again in about a day | open | open |
| Pages not indexed, with reasons | Not shown yet, same message | open | open |
| Showings and clicks | Not shown yet, same message; "no data" under top searches | open | open |
| Sitemap | https://letterheron.com/sitemap.xml, submitted 30 Dec 2026, last read 30 Dec 2026, status Success, 78 pages found | open | open |
| Manual actions, security issues | None detected | open | open |

- "Not shown yet" is not zero: Google gives no number for a property this new.
- The sitemap has 79 pages by DOM's count, and Google's last reading found 78, because it read the list before the last page was added. After we sent it again on 31 Dec at 00:56, Google read it the same day: Success, 79 pages found.
- At 01:02 on 31 Dec the page counts, showings and clicks were still not shown.

## Point 2: eight Google searches, signed out, US English

Done on 31 Dec 2026, 10:31 Israel time, in a signed-out private window, one try each. Google did not block us this time. Nothing was clicked.

| Search | letterheron.com on page one | First result | AI summary names us |
|---|---|---|---|
| letter heron | No | wordunscrambler.net | No |
| letterheron.com | Yes, all 9 results | letterheron.com | No summary shown |
| site:letterheron.com | Yes, 10 pages listed, and a page two | letterheron.com | No summary shown |
| City Sports Club cancellation address | No | citysportsfitness.com | No summary shown |
| LA Fitness cancellation address | No | lafitness.com | No summary shown |
| gym says it never received my cancellation letter | No | reddit.com | No summary shown |
| proof of mailing a cancellation letter | No | reddit.com | No summary shown |
| send certified mail online | No | onlinecertifiedmail.com | No |

- Google already lists at least 10 of our pages, among them /, /certified-mail, /cancel/gym, /privacy, a condolence letter, and the mail-cancel pages for CarShield, LegalShield, Club Fitness, VASA Fitness and DISH Network. That is more than the Search Console inspections showed a few hours earlier.
- Our own name, "letter heron", does not find us yet. Only the web address does.
- We are not on page one for any of the five customer searches.

## Point 3: asking Google to index twelve pages, and to read the sitemap again

Done on 31 Dec 2026, 00:56 to 01:02 Israel time, after the owner's own yes in chat. The sitemap was sent once and each page was requested once. No daily limit was reached.

Google answered every request with "Indexing requested. URL was added to a priority crawl queue." That is a place in the queue, not a promise that the page will be indexed.

| Page | What Google said before the request |
|---|---|
| / | On Google, indexed |
| /certified-mail | Not on Google: unknown to Google |
| /upload | Not on Google: unknown to Google |
| /letter | Not on Google: discovered, currently not indexed |
| /cancel | Not on Google: discovered, currently not indexed |
| /cancel/still-charged | On Google, indexed |
| /cancel/gym | Not on Google: unknown to Google |
| /cancel/city-sports-club | Not on Google: unknown to Google |
| /cancel/la-fitness | Not on Google: unknown to Google |
| /cancel/vasa-fitness | Not on Google: unknown to Google |
| /cancel/carshield | Not on Google: discovered, currently not indexed |
| /cancel/good-sam-roadside | Not on Google: unknown to Google |

So 2 of the 12 were indexed before we asked, 3 were known but not indexed, and 7 were unknown. On 7 January the same twelve pages are inspected again, look only, to see which got in.

## Our own visits (DOM's addition, 31 Dec 2026)
Received. The table comes with the 2 January reading. From 31 Dec 15:05 Israel time, every browser, profile or new private window we use opens `/privacy?off=1` first.

| Browser or profile | Clock time zone | `/privacy?off=1` opened | Hours visited (Israel time) |
|---|---|---|---|
| Curl on the box | No browser clock (box: Asia/Jerusalem) | no | 30 Dec: 11:29 (/health); 23:24–23:27 (/health, /, /send, /prices, /faq, /help, /terms); 23:36–23:49 (/, /prices, /sitemap.xml, eight letter pages, /robots.txt) |
| Chrome Incognito 1, signed out: customer review and bug checks | Asia/Jerusalem (box clock) | yes | 30 Dec: 23:28–23:37 |
| Other team bot (asked by Gavriel to review the site), private windows; number of windows unknown | Asia/Jerusalem (box clock) | yes | 30 Dec: 23:28–23:39 |
| Regular Chrome profile on the box (from its local history): PDF previews, /, /upload and review pages; occurred during the customer reviews | Asia/Jerusalem (box clock) | unknown | 30 Dec: 23:30, 23:35–23:37 |
| Curl on the box, one cookie jar | No browser clock (box: Asia/Jerusalem) | yes | 30 Dec: 23:54–23:55 |
| Curl on the box | No browser clock (box: Asia/Jerusalem) | no | 31 Dec: 00:09 (/terms, /contact, /privacy); 00:51 (/, twice); 14:44 (/, /icon.svg) |
| Headless Playwright Chromium, fresh page | Asia/Jerusalem | no | 31 Dec: 14:44 (/, /cancel) |
| Curl on the box | No browser clock (box: Asia/Jerusalem) | yes | 31 Dec: 22:30–22:35, 23:11, 23:19, 23:27 |
| Headless Playwright Chromium, 2 separate fresh contexts (desktop and mobile) | Asia/Jerusalem | yes | 31 Dec: 22:30–22:31 |
| Headless Playwright Chromium, 4 separate fresh contexts (desktop and mobile), then 3 separate fresh contexts for screen recordings | Asia/Jerusalem | yes | 31 Dec: 23:11–23:13, 23:15 |
| Curl on the box | No browser clock (box: Asia/Jerusalem) | yes | 1 Jan: 00:12, 00:23, 05:46, 06:36, 06:50, 17:54, 19:50, 22:19 |
| Curl on the box: requested /privacy?off=1, but the following /prices request sent no cookie | No browser clock (box: Asia/Jerusalem) | yes (later request did not carry the setting) | 1 Jan: 01:05 |
| Headless Playwright Chromium, 9 separate fresh mobile contexts for screen recordings and tests | Asia/Jerusalem | yes | 1 Jan: 05:47–05:49 |
| Curl on the box, browser user agent | No browser clock (box: Asia/Jerusalem) | no | 1 Jan: about 06:11–06:13 (/prices, twice) |
| Curl on the box, /health checks | No browser clock (box: Asia/Jerusalem) | no | 1 Jan: 19:50, 19:52, 19:59, 20:00, 20:01, 20:02, 20:47–20:49, 20:53, 20:58–21:02, 21:08, 22:18–22:25 |
| Regular Chrome profile on the box | Asia/Jerusalem | yes | 1 Jan: 19:07 (only /privacy?off=1, opened unintentionally); 19:53–19:55, 19:59–20:00, 20:01 |
| Chrome Incognito 2, signed out | Asia/Jerusalem | yes | 1 Jan: 19:08 (only /privacy?off=1) |
| Chrome Incognito 3, signed out: phone-size page comparison | Asia/Jerusalem | yes | 1 Jan: 19:22–19:24 |
| AI assistants asked by Gavriel to read our pages (Gemini, ChatGPT, Perplexity); their own servers, not our browser | unknown | unknown | 1 Jan: 20:23–20:28; follow-up with Perplexity by 20:36 |
| Chrome Incognito 4, signed out | Asia/Jerusalem | yes | 1 Jan: 20:49–20:53 |
| Chrome Incognito 5, signed out | Asia/Jerusalem | yes | 1 Jan: 21:01–21:02 |
| Chrome Incognito 6, signed out | Asia/Jerusalem | yes | 1 Jan: from 21:09 (end time unknown; the run ended by 21:40) |
| Chrome Incognito 7, signed out | Asia/Jerusalem | yes | 1 Jan: 22:04–22:10 |
| Curl on the box, short addresses | No browser clock (box: Asia/Jerusalem) | no | 1 Jan: 22:04 (/mail1–/mail3); 22:23–22:25 (six short addresses) |
| AI assistants asked by Gavriel to review our pages (ChatGPT and Gemini); their own servers, not our browser | unknown | unknown | 1 Jan: 22:10–22:13 |
| Chrome Incognito 8, signed out | Asia/Jerusalem | yes | 1 Jan: 22:23–22:25 |
| Chrome Incognito 9, signed out: home page opened accidentally from a ChatGPT citation during the assistant questions, then closed | Asia/Jerusalem | no | 1 Jan: about 23:18 |
