# Machine access: which of our systems work by key, and which still need a browser

Checked by DOM on 26 Dec 2026 against each vendor's own documentation (links below). Rechecked on the 1st of every month by a scheduled task in DOM's session. Names only: never a key, address or account number here.

## The rule (Dvir, 26 Dec 2026)
1. **Machine to machine first:** API key, then the vendor's own CLI or MCP server, then a connector, and a browser only when nothing else exists. A bot clicking a site is the last resort, and each such step is a row here.
2. **Between two systems for the same purpose, prefer the one with a key**, other things (price, terms, buyers) being close.
3. **A key gets the least it needs:** read only where the vendor offers it, with an expiry. It lives only as a server or GitHub secret. A key that can spend money or cannot be limited needs Dvir's decision first, and our code around it only reads.
4. Undocumented website endpoints do not count as an API and stay forbidden.

## Map
| System | Key today | Officially possible | Limited to read only? | Decision |
|---|---|---|---|---|
| Afternic (our 6 listings) | no: browser | **Yes, new 22 Oct 2026, any seller:** listings, prices, leads, lander views, sales and transfer messages ([docs](https://api.afternic.com/docs/portfolio-api/)) | not documented: the key can also change prices | **1st to connect.** Needs Dvir to create the key; our code only reads |
| HighLevel developer portal | no: browser | **Yes, official CLI:** version status, readiness checks, listing, publishing ([docs](https://marketplace.gohighlevel.com/docs/sdk/marketplace-cli)). One browser login first; how a login reaches a server is not documented there | not documented | **2nd.** Replaces the browser look at the review status. No push while 1.0.0 is in review |
| GoDaddy domains | not confirmed | Yes, from one domain in the account ([docs](https://developer.godaddy.com/en/docs/api-users/auth)) | **yes** (`domains.domain:read`, with expiry) | 3rd: small gain, public RDAP already shows expiry |
| GoDaddy Auctions | public daily files; the tool is ready, the key is not saved yet | Yes: bids and closeout purchases ([docs](https://developer.godaddy.com/docs/api-users/auctions)) | **no: only the classic key, which has no scopes** | **Connecting** (Dvir, 26 Dec 2026: "just ask me before"). `scripts/godaddy.ts`: prices freely; a bid or closeout purchase needs his yes each time, inside the caps. The service itself still cannot spend. The docs list no route for our open or won auctions, so those stay a browser look |
| Porkbun | on the Grok box | Yes, plus one search over names for sale on several marketplaces ([docs](https://porkbun.com/llms.txt)) | **yes** (`read` scope) | 3rd: a new read-only key, then the box key is revoked |
| Chrome Web Store | no: browser | Yes, with a service account: upload, publish, status. The first upload and the listing text stay by hand ([docs](https://developer.chrome.com/docs/webstore/using-api)) | not checked | After the first upload |
| RapidAPI | no: browser | **No:** the management API is "for Enterprise Hub customers only" ([docs](https://docs.rapidapi.com/docs/graphql-platform-api-overview)) | n/a | Stays a browser. Lowest priority; new APIs go to Apify first |
| Apify | **yes** (GitHub secret) | Builds, runs, usage. No earnings or payout route in the [official spec](https://docs.apify.com/api/openapi.json) | not checked | In use. Earnings: the console |
| Polar | **yes** (server) | Yes, scoped ([docs](https://polar.sh/docs/integrate/oat)) | **yes**, read and write are separate | In use |
| Meta Model API (Muse) | no: a card and business details come first, Dvir decides (27 Dec 2026) | Yes, a plain key ([docs](https://dev.meta.ai/docs/quickstart)) | not checked | Only `META_MODEL_API_KEY` on the VM, for the AI report; off until one measured run |
| Google Search Console | connector on Grok only | Yes, by OAuth, not a plain key ([docs](https://developers.google.com/webmaster-tools/v1/how-tos/authorizing)) | not checked | Needs our own access before Grok ends (about 26 Jan) |
| PayPal (Letter Heron) | **yes** (server): takes payments, returns money | Balances and payments received need one more permission on our app, "Transaction search"; without it the balance route answers 403 (31 Dec 2026). There is also an official connector for Claude, not installed: it can also make invoices and accept disputes | the connector: not checked | The permission first, once, by Dvir at developer.paypal.com; then `/health` says by itself if the account holds dollars |
| GitHub, Oracle VM | **yes** | in use | n/a | In use |

## Still a browser after all this
The list of our open and won auctions, RapidAPI, Apify earnings, first upload and listing text in the Chrome Web Store, payouts and identity checks.
