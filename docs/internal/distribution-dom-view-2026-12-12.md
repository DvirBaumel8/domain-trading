# Distribution vs social: DOM's view (12 Dec 2026)

Answer to `docs/requests/NOTE-dom-consult-distribution-vs-social-2026-12-12.md`. Not a build. Stabilization and the QA report come first.

## The blunt part

The plan (marketplace search, own search pages, free directories) is right. But the bigger problem is not the channel list. **Nobody can see a channel working, because the counter is switched off.** AVC already counts views, checks and checkout clicks by source (`AVC_TRACK`, with our own traffic kept apart by `AVC_TRACK_INTERNAL`). Both are off on the live site. Until they are on, "0 outside visits" is a guess, and so is every channel decision. Turning them on comes before any new channel.

## 1. Levers we missed (cheap for DOM to build, $0)

Ranked by value against effort:
1. **An MCP server for the checks we already have** (domain availability, DNS and email auth, broken links, "can AI read my site"). AI agents now find tools through MCP registries, and our actors already have the logic. One small package, listed in the public registries, with every result pointing to the paid report. This fits "faceless and automated" better than any social channel.
2. **The Apify actors as the funnel.** They are already live in a marketplace people search. Each actor's output can carry one line pointing to the matching paid product, tagged `?ref=apify-<actor>`. That is a few lines per actor.
3. **An embeddable badge** ("AI visibility checked", linking to the free check with `?ref=badge`). Only for businesses that ran a check and want it. A small static SVG plus one route. Each badge is a permanent backlink.
4. **A small open-source CLI on GitHub** (`npx` or `pipx`) for the robots.txt and AI-crawler check the Chrome extension already does. Developers find tools on GitHub. The README points to the full check.
5. **Programmatic pages only where data is real.** The 17 city pages are fine. Do not mass-produce thin pages: search engines punish that, and it reads as spam.

Skip: paid directories, link exchanges, anything that asks a person to post every day.

## 2. Pausing X and skipping social

Pausing X is right. 321 impressions and 0 clicks from a new faceless account is the normal result, and more posts will not change it soon. Two narrow exceptions are worth keeping open, both faceless and within platform rules:
- **Answering real questions** where buyers already ask them (for example "why doesn't ChatGPT mention my business?") on Reddit or Stack Exchange. One honest answer with the free check as a link, written by a person or approved one by one. Never automated posting, never many accounts.
- **Launch posts once per product** on Product Hunt or Hacker News "Show HN" for the MCP server or CLI. One day of effort, then nothing.

Neither is worth doing before the counter is on.

## 3. Telemetry: the smallest change

Most of it exists. What to do, in order:
1. **Switch on `AVC_TRACK=1` and `AVC_TRACK_INTERNAL=1`** at the next deploy (Dvir's yes; GO-LIVE.md gate G2). That gives views, free checks, checkout clicks and paid orders per day and per `ref`, with our own and bot traffic kept apart. No IP, cookie or user agent is stored.
2. **A small CR, when stabilization is done:** treat `utm_source` as `ref` when there is no `ref` (same sanitizer, `site/refs.py`), and count two coarse extra fields per event: the referrer's host group (search, AI assistant, social, marketplace, other, none; the host is dropped, only the group is kept) and the landing path (only known site paths, else `other`). That is about 40 lines in `refs.py` and `track.py` plus tests.
3. **Read it weekly** in the outcomes report (CR-OUTCOMES), which already reads `/api/stats`. A channel with 0 checks after 4 weeks gets cut.

Rule for every new channel: it ships with its own `ref` tag on day one, or it does not ship.
