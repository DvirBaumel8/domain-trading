# Playbook: Chrome Web Store (extension "Can AI read my site?", 0.1.0)

Sources: repo `chrome-ext/STORE-NOTES.md`, `chrome-ext/README.md`, `ops/live-manifest.json` (chrome-ext entry), company brief 21 Dec 2026, incidents log. Written 23 Dec 2026.

## State on 22 Dec 2026
- Package 0.1.0 is built in the repo. Nothing uploaded; no store item number recorded; not public.
- Developer account fee of 5 dollars paid 10 Dec 2026.
- Trader verification is blocked: Google support wrote on 21 Dec 2026 (18:58 IST) that the attempt limit was reached, passed the case to an internal team to reset attempts within a few days, and suggested a mobile number from another carrier or a virtual number that receives SMS.
- Open: publisher name shown in the store must match the privacy page (asked 14 Dec).

## Where things are
- Listing text, single purpose, permission reasons, remote-code answer and data-use answers: `chrome-ext/STORE-NOTES.md`.
- Privacy: `chrome-ext/PRIVACY.md` points to the hosted page check.answertrackerai.com/chrome-ext-privacy.html. Change both together.
- Icons and store assets: `chrome-ext/icons/` and `/workspace/company/chrome-ext-store/` (assets stay off git unless DOM asks).
- Tests: `chrome-ext-tests.yml`.

## Steps to publish (browser, Dvir's own step after 26 Dec)
1. Finish trader verification in the developer dashboard before about 16 Jan 2027 (28 days from the failure mail of 19 Dec; after that Google suspends the account). Google wrote on 21 Dec that attempts are reset "after a few days" and advised a mobile number of a different carrier. No mail says the reset is done; the dashboard shows it. One careful try, not several.
2. Upload the built package from the signed-off commit.
3. Fill the listing from `STORE-NOTES.md`: single purpose, permission reasons, "no remote code", data use and Limited Use certification, privacy page address.
4. Check listing rules: no third-party trademark in the name; ChatGPT, Gemini and Claude named only to say what the free check covers, with "Not affiliated with OpenAI, Google or Anthropic"; no ranking promises.
5. Submit for review only with Dvir's yes.
6. When published, record the store item number in `ops/live-manifest.json` and set it public.

## Rules
- Publishing, paying or submitting anything needs Dvir's yes.
- Review rejections and user questions go to the support owner; code fixes go to DOM as a request file in `docs/requests/`.
