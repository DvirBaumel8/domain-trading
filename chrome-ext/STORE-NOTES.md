# Chrome Web Store notes (text for later; nothing is submitted)

Gavriel uses these when Dvir has said yes to the one-time steps (developer account and its fee, the listing text, publishing). Nothing here is filed, uploaded or paid for by the code.

## Single purpose (dashboard text)

Checks whether AI crawlers and search engines can read the website you have open: robots.txt rules for known AI crawlers, indexing tags, page text, title, description, canonical, business markup, HTTPS, sitemap and llms.txt.

Every feature serves that one purpose. The call-to-action link is a link, not a feature. (https://developer.chrome.com/docs/webstore/program-policies/quality-guidelines-faq)

## Permission justifications

- `activeTab`: Used only when the user opens the popup, to read the URL of the open tab and run the checks on it. Access ends when the tab goes to another site.
- `scripting`: Runs one bundled function in the open tab that reads the page's HTML and fetches robots.txt, llms.txt and sitemap.xml from the same website.
- Host permissions: none requested.

(https://developer.chrome.com/docs/webstore/cws-dashboard-privacy)

## Remote code

"No, I am not using remote code." All logic is in the package. A test bans `eval`, `new Function`, script tags with a remote `src` and string timers. (https://developer.chrome.com/docs/webstore/program-policies/mv3-requirements)

## Data use

The extension transmits no user data. Page content is read in the browser and shown in the popup. Gavriel confirms in the dashboard which boxes apply and certifies Limited Use (https://developer.chrome.com/docs/webstore/program-policies/limited-use). The privacy-policy URL for the dashboard is the hosted page https://check.answertrackerai.com/chrome-ext-privacy.html (`ai-visibility-check/site/chrome-ext-privacy.html`); `PRIVACY.md` is the same statement in the package.

## Listing rules to respect

- The name has no third-party trademark. The listing may name ChatGPT, Gemini and Claude only to say what the free check covers, and must say "Not affiliated with OpenAI, Google or Anthropic".
- No keyword stuffing. No claim that a site "will rank" or "will appear in ChatGPT". It is free, so there is no payment disclosure.
- Program policies index: https://developer.chrome.com/docs/webstore/program-policies

## Review and support

Store reviews, review rejections and user questions go to Gavriel. A code fix is a request file in `docs/requests/`; DOM builds it (the `@claude` issue path is off).

## Before the first upload

- `PRIVACY.md` sends readers to the hosted privacy page for contact (the repo holds no address) and is dated 16 December 2026, the date on that page. Change both together.
- The icons in `icons/` are the final art (CR-chrome-ext-store-assets-2026-12-10).
- Run the manual smoke test in `README.md`.
