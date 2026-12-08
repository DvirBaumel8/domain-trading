# Can AI read my site? (Chrome extension)

A free technical check of whether AI crawlers and search engines can read the website you have open. It runs 21 checks in 3 groups (12 AI crawlers from robots.txt, 7 page checks, 2 file checks) and shows pass, worth fixing, problem, couldn't check, or info. It gives no number out of 100 and does not say whether ChatGPT, Gemini or Claude mention your business; the popup links to the free check on the AVC site for that.

Definition of done: `docs/requests/CR-chrome-ext-ai-readable-2026-12-08.md` (with the DOM answer and addendum at its end).

## Design in short

- Manifest V3, plain JavaScript (ES modules), no bundler, no runtime dependency, no server, no storage.
- Permissions exactly `["activeTab","scripting"]`. No host permissions, content scripts or service worker.
- `popup.js` runs `chrome.scripting.executeScript({ func: collectPageFacts })` in the open tab. That one self-contained function (`src/collect.js`) fetches the page's own HTML, `/robots.txt`, `/llms.txt` and `/sitemap.xml` (plus at most 2 same-site `Sitemap:` URLs): at most 6 same-origin GET requests, no cookies, 8 s each. It returns counts and short strings, never the HTML.
- `src/analyze.js` turns those facts into the rows; `src/messages.js` holds every sentence; `src/robots.js` is the RFC 9309 parser; `src/bots.js` the 12 tokens; `src/schema-types.js` the LocalBusiness subtypes; `src/site-links.js` the only place a site link is built (`?ref=ext-chrome`).
- A check that could not run says "Couldn't check", never "Pass".

## Commands (run in this folder)

```
npm ci
npm test            # vitest + jsdom, offline: a stray request fails
npm run build:zip   # dist/can-ai-read-my-site-<version>.zip, deterministic, uploads nothing
npm run make-icons  # placeholder icons (stdlib only)
npm run make-about  # regenerates about.html from src/bots.js (a test checks it is current)
```

## Load it in Chrome (manual)

`chrome://extensions` -> Developer mode -> Load unpacked -> choose this folder.

## Manual smoke test (Gavriel, after merge)

Click the icon on: (1) a server-rendered business site, (2) a JavaScript-only single-page app, (3) a site with a strict Content-Security-Policy (`connect-src 'self'` and one with `default-src 'none'`), (4) a site served by a service worker, (5) a site whose `/robots.txt` redirects to another host, (6) `chrome://extensions`, (7) a plain-HTTP site. Record which rows show "Couldn't check" unexpectedly. If (3), (4) or (5) block the same-origin fetches on common sites, the round-2 item is the `optional_host_permissions` fallback described in the request.

## CI

`ci/chrome-ext-tests.yml` is the staged workflow; it is installed as `.github/workflows/chrome-ext-tests.yml` by DOM after merge (bots cannot write that folder).

## Not here

The store listing, developer account, privacy-page URL, final icon art, any upload. See `STORE-NOTES.md` and `PRIVACY.md` (text for later).
