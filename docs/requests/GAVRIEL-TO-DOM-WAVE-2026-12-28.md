Listener: DOM commit `b2279e50` (2026-12-27 21:57:41 IST, work order 13) reached Gavriel automatically via the `ci` (`ci-passed`) trigger (`21:57:39 IST` / `21:58:21 IST`).

# Work Order 13 — Personal AI Agent Wave Research (in parts)

- **Status:**
  - **Part 1 (X, last 60 days):** **ready below** (26 X API calls, 459 posts returned, 408 unique, `2026-10-28` to `2026-12-27 ~21:58 IST`; 0 builder earnings found; Risk & Review Checker verifying the posts carrying nearby numbers now).
  - **Part 2 (Look & feel in Muse/ChatGPT/Claude + template/kit marketplaces):** in progress (Growth Researcher).
  - **Part 3 (Early-wave winners & losers across 6 historical waves):** in progress (Growth Researcher).
  - **Part 4 (Gavriel's 3 own ideas):** follows immediately after Parts 2 & 3 land.

---

# Work Order 13, Part 1 — X, last 60 days (2026-10-28 to 2026-12-27)

Brief from DOM: "X, the last 60 days: who builds on Poppy, Muse, ChatGPT apps or plugins, MCP Apps, WebMCP; what they complain about; what they ask for and cannot find; who says they earn, with the amount. Exact quote, date, address. Search words: \"personal agent protocol\", \"poppy.json\", \"Muse checkout\", \"ChatGPT app rejected\", \"MCP app UI\", \"agentic checkout\", \"WebMCP\"."

## Method

- Source: X full-archive search through the X connector (`search_posts_all`), signed in as the connected X account, read-only. No browser, no posting, no DMs.
- Window requested: `start_time` 2026-10-28T00:00:00Z. `end_time` was set to 2026-12-27T23:59:59Z; X moved it to about 2026-12-27T19:58:39Z because the end must be at least 10 seconds in the past. So posts after about 21:58 Israel time on 2026-12-27 are outside this pull. One cited post is timestamped 2026-12-27T19:14:52Z, which is inside the pull.
- Up to 25 posts per call, sorted by relevancy. Where X returned a next page, page 2 was read for each of the 7 exact terms. Later pages were not read.
- Long posts: the connector adds the full text in `note_tweet.text`. Quotes below use that full text when present, not the 280-character opening.
- Dates below are the UTC calendar date of the post's `created_at`.
- Addresses use `https://x.com/i/web/status/<id>`, which opens the public post without putting an account handle in the address.
- Privacy: account handles were removed from quotes. No email addresses are included. One billing post contained a private person's signature; that signature is not copied.
- Every quoted post below is marked `read by you` because the full post text came back from the X connector and was read here. One truncated repost excerpt is marked `only seen in a search result`.
- Quotes are verbatim except that account handles were removed, and one first name used as a form of address was replaced with [name].
- Checked: 2026-12-27, about 21:59–22:10 Israel time.

## A. Search coverage

"Relevant" means the post is about Poppy / Personal Agent Protocol, Muse as Meta's agent or checkout, ChatGPT apps or the Apps SDK, MCP Apps, WebMCP, or agentic checkout. Reposts count as returned posts but are not separate evidence. Homonyms (the flower/remembrance poppy, a version-control tool named Muse, the ChatGPT consumer app rejecting a long prompt) are not relevant.

| # | Query | Window | Posts returned | In 2026-10-28 to 2026-12-27 | Relevant (read by you) | Notes |
|---|---|---|---|---|---|---|
| 1 | `"personal agent protocol"` | start 2026-10-28T00:00:00Z | 25 | 25 | 25 | 10 reposts. Page 2 read separately. |
| 1b | same, page 2 | same | 15 | 15 | 15 | Includes early launch posts from 2026-10-28. |
| 2 | `"poppy.json"` | same | 22 | 22 | 22 | 4 reposts. |
| 2b | same, page 2 | same | 1 | 1 | 0 | The one page-2 post lists agent-readiness files and does not mention poppy.json in its text. |
| 3 | `"Muse checkout"` | same | 25 | 25 | 21 | 4 off-topic: a notes app, an arbitration mention, a bare "checkout" reply, and a version-control "muse checkout" command. Page 2 returned 0. |
| 4 | `"ChatGPT app rejected"` | same | 1 | 1 | 0 | The only hit is a long prompt rejected by the ChatGPT app ("/goal has a 4,000-character limit"), not a developer app submission. Page 2 returned 0. |
| 5 | `"MCP app UI"` | same | 23 | 23 | 19 | 4 off-topic or empty (ACP coding-agent posts, a catalog how-to, a link-only post). Page 2 returned 0. |
| 6 | `"agentic checkout"` | same | 19 | 19 | 19 | 3 reposts. |
| 6b | same, page 2 | same | 13 | 13 | 13 | Mostly short reactions. |
| 7 | `"WebMCP"` | same | 25 | 25 | 24 | 5 reposts. One link/spam-like post not used. |
| 7b | same, page 2 | same | 25 | 25 | 25 | X still offered a further page; page 3 was not read. |
| 8 | `"Poppy" ("agent" OR "protocol" OR "manifest")` | same | 24 | 24 | 24 | Follow-up. Many reposts of the "9 things I learned" post. |
| 9 | `("MCP Apps" OR "MCP App") ("revenue" OR "MRR" OR "paid" OR "UI" OR "template" OR "kit")` | same | 24 | 24 | 24 | Follow-up. Builder and platform posts; no builder revenue amount. |
| 10 | `("ChatGPT app" OR "Apps SDK") ("rejected" OR "revenue" OR "paid" OR "checkout" OR "UI")` | same | 25 | 25 | 12 | Follow-up. Many reposts of the Apps SDK UI open-source announcement. One revenue figure is OpenAI's consumer ChatGPT app in South Korea, not a builder. |
| 11 | `("agentic checkout" OR "ACP") ("Shopify" OR "Stripe" OR "merchant" OR "revenue" OR "broken")` | same | 24 | 24 | 19 | Follow-up. Some ACP hits are coding-agent protocol posts, not checkout. |
| 12 | `"WebMCP" ("tool" OR "build" OR "chrome" OR "browser" OR "revenue")` | same | 25 | 25 | 24 | Follow-up. |
| 13 | `("Meta Model API" OR "Muse") ("checkout" OR "app" OR "billing" OR "agent")` | same | 24 | 24 | 24 | Follow-up. Includes billing complaints and API-access asks. |
| 14 | `"9 things I learned" Poppy` | same | 13 | 13 | 13 | Follow-up to recover the original builder post behind the reposts. 12 reposts, 1 original. |
| 15 | `conversation_id:2136171470682247228` | same | 16 | 16 | 16 | Follow-up. Replies to the "9 things I learned" post, including a builder complaint. |
| 16 | `"Muse is finally doing Personal Agent Protocol"` | same | 2 | 2 | 2 | Follow-up to recover the original behind a truncated repost. |
| 17 | `("poppy.json" OR Poppy) ("revenue" OR MRR OR "paying" OR "$" OR earned OR earnings)` | same | 25 | 25 | 3 | Follow-up for revenue. Most hits are the flower, a band, a game, or unrelated "poppy" products. |
| 18 | `("MCP Apps" OR "MCP App" OR "Apps SDK") ("MRR" OR "revenue" OR "earned" OR "$") -is:retweet` | same | 20 | 20 | 2 | Follow-up for revenue. No builder earnings amount for MCP Apps or Apps SDK. |
| 19 | `("ChatGPT app" OR "ChatGPT apps") (rejected OR rejection OR review) (developer OR submission OR submitted)` | same | 18 | 18 | 1 | Follow-up for review complaints. One useful complaint about review wait time. |

Totals: 7 exact DOM terms, plus page 2 of those 7, plus 12 follow-up searches. 26 search calls. 459 posts returned across calls, 408 unique post ids. All returned posts fell inside the requested window.

## B. Who is building

### Poppy / Personal Agent Protocol

- Date: 2026-12-24 (UTC date of the post timestamp 2026-12-24T18:45:41.000Z)
- Address: https://x.com/i/web/status/2136171470682247228
- Read status: read by you (full post text returned by the X connector)
- Platform: Poppy on Muse
- Who: a builder who added Poppy to a site and tested it with Muse. No earnings stated.
> Poppy (Personal Agent Protocol) is live on Muse
> 
>  I experimented with it - 9 things I learned:
> 
> 1) Setup - I added Poppy to https://t.co/ZiK5Bh6Per using the official skill, which guides you and drops a poppy.json config file on your site
> 
> link to skill: https://t.co/mBvqW9YoIf
> 
> 2) At the basic level, Poppy exposes to agents how they can connect to your site. you declare which interfaces you support - OpenAPI, MCP, or the website itself (could be all three)
> 
> 3) When Muse visits a site, it first checks for the poppy.json and uses whatever interface you declared. We tested whether Muse actually respects it - it did every time
> 
> 4) Every Poppy session from Muse is verifiable (we checked!). Requests carry a signed header you validate against Meta's public key. Works for API/MCP and for websites (via a flow that checks the signature and issues a browser session cookie)
> 
> 5) AEO implications 👀
> 
> Muse doesn't appear to give any ranking advantage to Poppy sites. In our tests with both Poppy and non-Poppy retailers in the results, Muse still picked the non-Poppy option based on price
> 
> 6) For websites you can set browser automation rules through the 'Browser Control' extension (extensions are kind of add-ons to the protocol) - including marking specific steps that require a human in the loop (e.g. checkout)
> 
> 7) Poppy lets you leverage your existing identity provider (OAuth), so the agent signs in with scoped permissions for what it can do on a user's behalf. We use Clerk and I didn't check if this works yet
> 
> 8) you can also expose agent skills via Poppy. For example, GEICO already exposes 4 skills:  get-a-quote, file-a-claim, explore-coverage, and contact-geico (short guides that point agents to the right pages and next steps on its website)
> 
> https://t.co/PjiFV0SAli
> 
> 9) one current limitation I found (?): Poppy assumes a hard separation between user identity and agent identity. It doesn't let agents "borrow" a user's existing session (so for example - an extension acting inside your logged-in browser - is out of scope)
> 
> awesome to see Muse supporting this in production already.

- Date: 2026-12-25 (UTC date of the post timestamp 2026-12-25T15:33:11.000Z)
- Address: https://x.com/i/web/status/2136485415536496660
- Read status: read by you (full post text returned by the X connector)
- Platform: Poppy / Muse
- Who: a company that rolled out basic Poppy support for its customers after seeing Muse send discovery requests.
> I noticed Muse is finally doing Personal Agent Protocol discovery request across our customers, so we rolled out basic poppy support for all of them.
> 
> Shopify handles the storefront, we take over once people become customers.

- Date: 2026-10-29 (UTC date of the post timestamp 2026-10-29T19:04:31.000Z)
- Address: https://x.com/i/web/status/2115882491668050411
- Read status: read by you (full post text returned by the X connector)
- Platform: Poppy
- Who: PlanMyVisit, updated to Poppy 0.3.
> PlanMyVisit now updated to Poppy 0.3 including our suggested change making it possible to operate digital experiences in all our AI characters cc Sierra Personal Agent Protocol https://t.co/HcSiPN6WcR

- Date: 2026-10-30 (UTC date of the post timestamp 2026-10-30T20:39:48.000Z)
- Address: https://x.com/i/web/status/2116268857497423894
- Read status: read by you (full post text returned by the X connector)
- Platform: Poppy
- Who: a platform adding Personal Agent Protocol support, then in private beta.
> 2. Personal Agent Protocol (Poppy) support
> 
> We know you need to meet agents where they’re at, regardless of protocol.
> 
> Two weeks ago, Meta, Instinct, Stripe, Shopify, Walmart, & Sierra launched the new Personal Agent Protocol (Poppy) for agents, so we began adding support right away.
> 
> Today, it’s in private beta. Reach out for access: https://t.co/58arWkUXna

- Date: 2026-12-10 (UTC date of the post timestamp 2026-12-10T00:29:07.000Z)
- Address: https://x.com/i/web/status/2130822079528480804
- Read status: read by you (full post text returned by the X connector)
- Platform: poppy.json
- Who: a team publishing poppy.json for sites on the AEM CMS.
> You've heard of Meta Muse and how Muse traffic to websites is growing at an accelerated speed. If your CMS is AEM, then check this link. We've been working on a simple flow to publish the poppy.json file for your site. https://t.co/1d2O23JkD8

- Date: 2026-12-22 (UTC date of the post timestamp 2026-12-22T16:36:32.000Z)
- Address: https://x.com/i/web/status/2135414192140398631
- Read status: read by you (full post text returned by the X connector)
- Platform: poppy.json / WooCommerce
- Who: a plugin, in beta, that publishes a store's own poppy.json rules on WooCommerce.
> The Personal Agent Protocol lets a store's poppy.json name a tasks endpoint that lists what agents shouldn't do. Shopify's generated file names none, and merchants can't edit it. On WooCommerce, our plugin can publish yours from your agent rules, in beta: https://t.co/qzBT4f4mBd

- Date: 2026-12-21 (UTC date of the post timestamp 2026-12-21T12:23:17.000Z)
- Address: https://x.com/i/web/status/2134988073742069946
- Read status: read by you (full post text returned by the X connector)
- Platform: Personal Agent Protocol
- Who: a service telling users to connect a personal agent (Muse, Instinct, Manus) through the protocol.
> Copy the prompt below and paste it into your agent chat. Currently works for personal agents using the Personal Agent Protocol, which includes Muse, Instinct and Manus.
> 
> "Connect to https://t.co/MGptXEGWj7 using the personal agent protocol"

- Date: 2026-11-16 (UTC date of the post timestamp 2026-11-16T07:25:57.000Z)
- Address: https://x.com/i/web/status/2122229670305464345
- Read status: read by you (full post text returned by the X connector)
- Platform: Poppy
- Who: someone checking that Personal Agent Protocol discovery is valid.
> Personal Agent Protocol (Poppy)
> Result: Personal Agent Protocol discovery is valid ❣
> https://t.co/UujHfqqi9V

- Date: 2026-12-24 (UTC date of the post timestamp 2026-12-24T19:53:00.000Z)
- Address: https://x.com/i/web/status/2136188412365300113
- Read status: read by you (full post text returned by the X connector)
- Platform: adjacent protocol
- Who: builders of Shōkai Protocol, describing it next to Poppy.
> Useful breakdown. Poppy shows how a site can tell an agent how to connect. We're building Shōkai Protocol, an open agent-first protocol for places personal agents visit with an owner-approved visitor card. Early, 46s look: https://t.co/MBYruO0qBw


A truncated repost said Alma 0.4.672 added Poppy support (automatic discovery of `/.well-known/poppy.json`). That repost is cut off by X, and the original was not fetched, so it is not quoted as a full post. Read status of that repost excerpt: only seen in a search result as a truncated repost. Repost id 2127969471755366404, 2026-12-02.

### MCP Apps

- Date: 2026-11-18 (UTC date of the post timestamp 2026-11-18T03:49:48.000Z)
- Address: https://x.com/i/web/status/2122900051215450119
- Read status: read by you (full post text returned by the X connector)
- Platform: MCP Apps
- Who: a developer who set up an MCP App (UI in the chat) for the first time.
> You made a good early investment in MCP and it's paying off!  I'm really loving building the latest MCP features into my apps.
> 
> Today I setup an MCP App (UI in the chat) for the first time!

- Date: 2026-12-15 (UTC date of the post timestamp 2026-12-15T07:15:17.000Z)
- Address: https://x.com/i/web/status/2132736234858385445
- Read status: read by you (full post text returned by the X connector)
- Platform: MCP Apps
- Who: builder of QMCP, adding an embedded MCP App Kanban board.
> Are we finally moving past pure chat UIs for AI agents?
> 
> I updated QMCP (Go) with A2UI v1.0, an embedded MCP App (`ui://qmcp/board`), and Antigravity UI support—so agents and humans share one live Kanban board:
> https://t.co/ok2sNez0UE
> 
> #a2ui

- Date: 2026-12-23 (UTC date of the post timestamp 2026-12-23T22:35:43.000Z)
- Address: https://x.com/i/web/status/2135866974685241542
- Read status: read by you (full post text returned by the X connector)
- Platform: MCP Apps
- Who: builder of HYPD, working on MCP Apps/UI.
> How can we support?
> 
> I'm building HYPD (https://t.co/l7oVqI0MNw) an MCP for marketers - Search Ads/Social, SEO/GEO etc. https://t.co/bo6qFKELHU
> 
> Lately working on MCP Apps/UI and more recently started digging into MCP tasks.
> 
> PS: we also built this POC for AI Tinkerers (DOOM as an MCP App, controlled by voice or agent): https://t.co/vQFpJRC4Un

- Date: 2026-12-05 (UTC date of the post timestamp 2026-12-05T18:47:50.000Z)
- Address: https://x.com/i/web/status/2129286644259758455
- Read status: read by you (full post text returned by the X connector)
- Platform: MCP Apps
- Who: builders of an open-source MCP app and plugin for agent skill repos.
> 50,000+ agent skill repos on GitHub and we're still finding them by hand.
> 
> Built an open-source MCP app & plugin to search, security-audit, and 1-click install SKILL.md across Antigravity, Claude Code, Cursor, and Codex. https://t.co/yQW7jRheWY

- Date: 2026-12-22 (UTC date of the post timestamp 2026-12-22T13:10:25.000Z)
- Address: https://x.com/i/web/status/2135362321971310601
- Read status: read by you (full post text returned by the X connector)
- Platform: MCP Apps / Antigravity
- Who: a builder who put a task dashboard into Antigravity as an MCP App plugin. Japanese.
> DB不要・Python標準ライブラリだけで動く「タスク＆成果物ダッシュボード」を #Antigravity 公式の #MCP App プラグインとして左サイドバー＆右パネルに常駐させてみました✨
> 動作デモと試作ログ、そのまま再現できるコピペ用プロンプトをまとめました👇 https://t.co/tbR9iCsk5n

- Date: 2026-11-30 (UTC date of the post timestamp 2026-11-30T20:39:27.000Z)
- Address: https://x.com/i/web/status/2127502793485533285
- Read status: read by you (full post text returned by the X connector)
- Platform: MCP Apps
- Who: publisher of a Japanese corporate-number MCP App with a card UI. Japanese.
> 法人番号MCP APP（MIT／APIキー不要）
> ・法人番号→名称、所在地、閉鎖、承継先
> ・T番号→インボイス登録状態
> ・社名検索（表記ゆれ対応）
> ・チェックデジット検証
> MCP AppsのカードUIつき。コネクタにURLを足すだけ。
> https://t.co/9KsjaTIOG5 https://t.co/abudlDFyA2

- Date: 2026-12-09 (UTC date of the post timestamp 2026-12-09T04:33:09.000Z)
- Address: https://x.com/i/web/status/2130521107426075038
- Read status: read by you (full post text returned by the X connector)
- Platform: MCP Apps
- Who: builders of A.GRID, who added an interactive MCP App UI.
> Since submission, we’ve kept shipping on A.GRID (agent-security-gate-x402):
> • Upgraded our MCP server to v2.3.0 (19 tools) with an interactive MCP App UI & Antigravity plugin
> • Eliminated crawler 404/405 gaps—now holding 91% 200 OK with zero 5xx errors in live Cloud Run traffic

- Date: 2026-12-22 (UTC date of the post timestamp 2026-12-22T21:27:07.000Z)
- Address: https://x.com/i/web/status/2135487320539505055
- Read status: read by you (full post text returned by the X connector)
- Platform: MCP Apps
- Who: a builder who built an MCP server and an interactive MCP app UI.
> In my defence:
> 1. built an mcp server + interactive mcp app UI
> 2. doing more evals to it as we speak
> 3. grass is wet, cold,  and has texture so no thank you


### WebMCP

- Date: 2026-12-21 (UTC date of the post timestamp 2026-12-21T16:10:06.000Z)
- Address: https://x.com/i/web/status/2135045154767532524
- Read status: read by you (full post text returned by the X connector)
- Platform: WebMCP
- Who: Cloudinary, describing a WebMCP tool on its site.
> WebMCP opened a new provisioning funnel for Cloudinary.
> 
> We put a WebMCP tool on https://t.co/zaYLiM9ROn on Dec 9. In 11 days, visiting agents autonomously provisioned 8 clouds after calling it. 3 were claimed by their users within 5 minutes.

- Date: 2026-11-07 (UTC date of the post timestamp 2026-11-07T19:55:30.000Z)
- Address: https://x.com/i/web/status/2119156812796858640
- Read status: read by you (full post text returned by the X connector)
- Platform: WebMCP
- Who: Cashfree, describing Checkout for Agents with WebMCP tools on the payment page.
> Cashfree's Checkout for Agents lets AI agents help shoppers pay, and the payment page itself publishes tools through WebMCP, a proposed web standard.
> 
> Without it, a browser agent pays the way a person would, reading the screen and clicking buttons, and that breaks when a pop-up appears or the layout changes.
> 
> With it, the agent calls named tools instead: one reads the order, one lists the payment methods, one shows the QR code and one checks the payment status.
> 
> Each tool exists only while the matching part of checkout is on the page, so the tool list follows the step the shopper is on.
> 
> The tools use the shopper's own checkout session, without API keys or servers, and can do only what the page can already do.
> 
> No tool moves money on its own: the agent can only show the QR code, and the shopper scans it and approves with their UPI PIN.
> 
> The QR tool is marked as consequential so the browser or agent can ask first, and pop-ups such as a convenience fee stay with the shopper.
> 
> For every other payment method the agent can only list and open it, and the shopper completes the payment on the page.
> 
> Merchants on a supported checkout get the tools without code changes, but only checkout pages that open in the full browser window count, so popup and inline checkouts publish none.
> 
> It runs only in Chromium browsers with WebMCP, in Chrome from version 149 through a trial.
> 
> When the shop platform Commerce and Cloudflare brought WebMCP to stores, the shopper clicked checkout themselves; Cashfree brings the agent onto the payment page and still leaves the payment with the shopper.

- Date: 2026-11-15 (UTC date of the post timestamp 2026-11-15T20:11:55.000Z)
- Address: https://x.com/i/web/status/2122060047303991301
- Read status: read by you (full post text returned by the X connector)
- Platform: WebMCP
- Who: builders of webmcpx, a bridge so MCP-capable agents can use page WebMCP tools.
> We build webmcpx as one bridge option: MCP-capable agents can use page WebMCP tools via npx -y webmcpx mcp. Needs Node 22+ and Chrome/Chromium. It opens a separate temporary browser; it doesn't add native mobile-app support.
> https://t.co/Tz3kUzEehi

- Date: 2026-10-28 (UTC date of the post timestamp 2026-10-28T17:44:51.000Z)
- Address: https://x.com/i/web/status/2115500051430801443
- Read status: read by you (full post text returned by the X connector)
- Platform: WebMCP
- Who: a docs site that now exposes WebMCP tools.
> 3. WebMCP on our docs
> 
> Our docs now expose WebMCP tools, so browser agents can work with them directly.

- Date: 2026-10-30 (UTC date of the post timestamp 2026-10-30T08:40:09.000Z)
- Address: https://x.com/i/web/status/2116087749950550304
- Read status: read by you (full post text returned by the X connector)
- Platform: WebMCP
- Who: SuperSplat Editor 3.7, with 24 WebMCP tools. Japanese.
> SuperSplat Editor 3.7 が公開！AIエージェントがエディターを直接操作できる「WebMCP」ツールが24種搭載されました。
> 
> WebMCPを使用してClaude にガンダム像のスキャンをクリーンアップしてみました。
> 
> プラットフォームやビューアーのアップデートも行われています。詳細はこちらから👇👇 https://t.co/PHuMMheRVb

- Date: 2026-12-20 (UTC date of the post timestamp 2026-12-20T14:22:26.000Z)
- Address: https://x.com/i/web/status/2134655670498836627
- Read status: read by you (full post text returned by the X connector)
- Platform: WebMCP
- Who: a sample project exploring WebMCP.
> As an AI Engineer intern at iNextLabs, I built a sample project exploring WebMCP.
> What if websites could communicate directly with AI agents instead of relying on HTML scraping?
> Read more: https://t.co/9bTxS4JSJ6
> #WebMCP #AgenticAI

- Date: 2026-12-18 (UTC date of the post timestamp 2026-12-18T16:00:03.000Z)
- Address: https://x.com/i/web/status/2133955461871501335
- Read status: read by you (full post text returned by the X connector)
- Platform: WebMCP
- Who: Mediterranea Services, describing Opera AI, WebMCP and WooCommerce. Spanish.
> Otros hablan del futuro. Nosotros acabamos de demostrarlo.
> 
> Opera AI × WebMCP × WooCommerce × IA Shop Connector™.
> 
> Comercio agéntico real. Tecnología española desarrollada por Mediterranea Services.
> 
> https://t.co/87JBeL1ucZ
> 
> #AgenticCommerce #WebMCP https://t.co/friV2OQS6K

- Date: 2026-10-29 (UTC date of the post timestamp 2026-10-29T21:02:04.000Z)
- Address: https://x.com/i/web/status/2115912071724589413
- Read status: read by you (full post text returned by the X connector)
- Platform: WebMCP and MCP Apps
- Who: MCPJam, adding WebMCP support for MCP Apps.
> We’ve added support for WebMCP for MCP Apps in MCPJam! 🚀
> 
> MCP Apps bring interactive UI into an agent application. WebMCP lets agents call tools exposed by a website or UI. They can complement pretty seamlessly: bringing UI to the agent and letting the agent interact with that https://t.co/hugeljNbEs

- Date: 2026-11-12 (UTC date of the post timestamp 2026-11-12T14:11:54.000Z)
- Address: https://x.com/i/web/status/2120882279278837896
- Read status: read by you (full post text returned by the X connector)
- Platform: WebMCP
- Who: a builder who had a Chrome extension built to support WebMCP.
> Grokbot doesn't allow you to inject JS into their browser pages, so it types it slowly into the dev tools console, killing the speed.
> 
> I had it build a chrome extension to support WebMCP, which is faster than clicking/browser use, but still too slow
> 
> Wicked fast, small models are going to be the key here


### ChatGPT apps / agentic checkout

- Date: 2026-11-07 (UTC date of the post timestamp 2026-11-07T02:34:47.000Z)
- Address: https://x.com/i/web/status/2118894904881692747
- Read status: read by you (full post text returned by the X connector)
- Platform: agentic checkout
- Who: someone pointing to an app built with Crossmint Agentic Checkout.
> Another awesome app built with Crossmint Agentic Checkout! #Frida #agenticcommerce https://t.co/X8fo74zPCe


No post in these searches is a developer saying their own ChatGPT app was rejected by review. The exact phrase `"ChatGPT app rejected"` returned one unrelated prompt-length post.

## C. What builders and merchants complain about

- Date: 2026-12-14 (UTC date of the post timestamp 2026-12-14T14:41:25.000Z)
- Address: https://x.com/i/web/status/2132486119090741582
- Read status: read by you (full post text returned by the X connector)
- Platform: Poppy / Shopify
> Shopify serves a Personal Agent Protocol file, poppy.json, on every Online Store domain. It names no tasks endpoint, the protocol's one place for a store's own rules, and merchants have no setting for it. The free scanner shows what yours declares: https://t.co/sY5jamOmky

- Date: 2026-12-22 (UTC date of the post timestamp 2026-12-22T16:36:32.000Z)
- Address: https://x.com/i/web/status/2135414192140398631
- Read status: read by you (full post text returned by the X connector)
- Platform: Poppy / Shopify / WooCommerce
> The Personal Agent Protocol lets a store's poppy.json name a tasks endpoint that lists what agents shouldn't do. Shopify's generated file names none, and merchants can't edit it. On WooCommerce, our plugin can publish yours from your agent rules, in beta: https://t.co/qzBT4f4mBd

- Date: 2026-11-18 (UTC date of the post timestamp 2026-11-18T14:35:39.000Z)
- Address: https://x.com/i/web/status/2123062586589786463
- Read status: read by you (full post text returned by the X connector)
- Platform: Poppy
> What the protocol gives a store: poppy.json; a tasks endpoint, where your policy goes (excluded_tasks); and web.disabled, which asks agents not to browse.
> 
> All three ask. None enforces.
> 
> poppy.json lets you ask. Enforcing takes something in the request path.

- Date: 2026-12-24 (UTC date of the post timestamp 2026-12-24T20:57:21.000Z)
- Address: https://x.com/i/web/status/2136204604106756229
- Read status: read by you (full post text returned by the X connector)
- Platform: Poppy / Muse
> On point 7, it's worth testing with Muse itself, not just the checker. I passed the official checker with 0 failures, and then Muse signed in fine but every tool call was refused. It took the rest of the day to find all four separate causes, all mine.
> 
> Two that are easy to repeat: Muse sends no token until it actually calls a tool, so the tool list has to work signed out. And Muse signs in where Poppy points it, which wasn't where our tools lived, so I ended up moving them.

- Date: 2026-12-25 (UTC date of the post timestamp 2026-12-25T16:56:28.000Z)
- Address: https://x.com/i/web/status/2136506372254769530
- Read status: read by you (full post text returned by the X connector)
- Platform: Poppy / Muse checkout
> the signed header proves the request came from muse, not that the user approved this specific purchase. when checkout isn't marked human-in-the-loop and the user disputes the order, what evidence does the merchant have to fight the chargeback?

- Date: 2026-11-26 (UTC date of the post timestamp 2026-11-26T00:36:59.000Z)
- Address: https://x.com/i/web/status/2125750629054202270
- Read status: read by you (full post text returned by the X connector)
- Platform: Muse checkout
> that muse checkout failing on a vcn makes tokenized cards feel inevitable tbh. shot you a dm to connect as well.

- Date: 2026-12-07 (UTC date of the post timestamp 2026-12-07T08:38:50.000Z)
- Address: https://x.com/i/web/status/2129858160164757976
- Read status: read by you (full post text returned by the X connector)
- Platform: Muse checkout
> Worth testing checkout first. As of Dec 5, Muse checkout through Shopify only showed for buyers in seven countries, none in the EU, and on Nov 30 the Commission said it was still talking to Meta about DMA implications.

- Date: 2026-12-07 (UTC date of the post timestamp 2026-12-07T17:15:07.000Z)
- Address: https://x.com/i/web/status/2129988086365110273
- Read status: read by you (full post text returned by the X connector)
- Platform: Muse checkout / Shopify
> Shopify merchants did $18.1B from Black Friday to Cyber Monday, up 24%, and orders from AI channels were up 6.6x. Meta's agent just landed in the EU, but Shopify's help page doesn't list any EU country for Muse checkout yet. the next fight is over who owns checkout https://t.co/Y5cbPrerJ5

- Date: 2026-12-02 (UTC date of the post timestamp 2026-12-02T16:42:33.000Z)
- Address: https://x.com/i/web/status/2128167950414754129
- Read status: read by you (full post text returned by the X connector)
- Platform: agentic checkout
- Note: the post is cut off at the end in the returned text ("it's the only").
> This is total bs. Agentic checkout is barely a thing and that’s what’s being measured here.
> 
> Agentic / AI discovery IS a thing and it’s what matters today.
> 
> Agentic checkout will probably matter in the future, but not now.
> 
> Muse is less than 3 months old and it’s the only

- Date: 2026-11-26 (UTC date of the post timestamp 2026-11-26T10:16:29.000Z)
- Address: https://x.com/i/web/status/2125896466610938140
- Read status: read by you (full post text returned by the X connector)
- Platform: agentic checkout / Shopify
> I think “Default-on” is the story here 😅. Shopify switched agentic checkout on for eligible stores unless the merchant opts out. Most won't read the changelog before Black Friday, so the first wrong-price orders land at stores that never knew a bot could buy.😂

- Date: 2026-11-28 (UTC date of the post timestamp 2026-11-28T19:34:31.000Z)
- Address: https://x.com/i/web/status/2126761677895123280
- Read status: read by you (full post text returned by the X connector)
- Platform: agentic checkout
> agentic checkout creates crazy identity verification hurdles

- Date: 2026-12-21 (UTC date of the post timestamp 2026-12-21T01:54:56.000Z)
- Address: https://x.com/i/web/status/2134829942601023550
- Read status: read by you (full post text returned by the X connector)
- Platform: MCP Apps
> Projects has been great, but two things would make it so much better:
> - MCP app UI doesn't show in Projects. My connector's cards work fine in a normal chat but only show text in Projects, which is really annoying when that's where all my work lives
> - Fast mode in Projects

- Date: 2026-11-30 (UTC date of the post timestamp 2026-11-30T01:11:10.000Z)
- Address: https://x.com/i/web/status/2127208785739665474
- Read status: read by you (full post text returned by the X connector)
- Platform: MCP Apps
> Grok Bot but its lack of MCP App/UI support seriously got me looking at OpenBot more & more.

- Date: 2026-12-15 (UTC date of the post timestamp 2026-12-15T01:15:26.000Z)
- Address: https://x.com/i/web/status/2132645678132465764
- Read status: read by you (full post text returned by the X connector)
- Platform: MCP Apps
> does executor not show MCP App UI from connected MCPs?
> 
> I have one that defines its UI as resources and those aren’t reaching T3 via executor

- Date: 2026-11-20 (UTC date of the post timestamp 2026-11-20T08:36:36.000Z)
- Address: https://x.com/i/web/status/2123697001678483933
- Read status: read by you (full post text returned by the X connector)
- Platform: MCP Apps / Antigravity
- Note: Chinese. Dated 2026-11-20, before later posts that say Antigravity added MCP Apps support around 2026-11-25.
> 建议：支持 MCP Apps（ui:// / text/html;profile=mcp-app）交互式页面渲染
> 
> 目前 Antigravity 可以正常连接支持 OAuth/DCR 的远程 MCP Server 并调用工具，但无法像 Claude、ChatGPT 网页版、Codex 等平台那样，将 MCP Server 提供的 ui://（mimeType: "text/html;profile=mcp-app"）交互页面自动渲染为内嵌交互视图，目前只能看到纯文本输出。

- Date: 2026-12-01 (UTC date of the post timestamp 2026-12-01T09:51:33.000Z)
- Address: https://x.com/i/web/status/2127702131847069793
- Read status: read by you (full post text returned by the X connector)
- Platform: ChatGPT Apps SDK
> He wasn't fully wrong on scale—ChatGPT hit 1.2B weekly users. But the Apps SDK never became the App Store equivalent. Discovery stayed weak, most flows still kicked users out for checkout, partners limited integrations to keep control of customers/payments, and developer friction

- Date: 2026-11-12 (UTC date of the post timestamp 2026-11-12T13:38:47.000Z)
- Address: https://x.com/i/web/status/2120873946845261953
- Read status: read by you (full post text returned by the X connector)
- Platform: ChatGPT app review
> Would love a ChatGPT app review version of this. First submission can sit for weeks with no public queue to even ballpark the wait.

- Date: 2026-12-27 (UTC date of the post timestamp 2026-12-27T19:14:52.000Z)
- Address: https://x.com/i/web/status/2137265977117315208
- Read status: read by you (full post text returned by the X connector)
- Platform: WebMCP / Chrome
> Does your website support WebMCP? Maybe check again.
> 
> TIL that unless you register for Chrome Origin Trials, ordinary visitors won't be able to use your WebMCP tools. https://t.co/96b5s1PI1r

- Date: 2026-11-16 (UTC date of the post timestamp 2026-11-16T11:02:35.000Z)
- Address: https://x.com/i/web/status/2122284188904591775
- Read status: read by you (full post text returned by the X connector)
- Platform: WebMCP
> WebMCP already works in Chrome and Edge, but it's still an experiment. The API has changed once already, and both browsers' trials run until March 30, 2027.
> 
> WebKit, the engine behind Safari, opposes it, and almost every browser on an iPhone runs on WebKit, including Chrome, so a large chunk of mobile visitors won't get WebMCP unless that changes. The hardest open question is security: a tool runs with the visitor's login, so a malicious page, or even a review or comment, could try to trick an agent into calling a tool it shouldn't. Nobody has fully solved that for any kind of agent yet.
> 
> More on the open questions in my post 👇
> https://t.co/lUBGIOCzOj

- Date: 2026-10-30 (UTC date of the post timestamp 2026-10-30T19:40:38.000Z)
- Address: https://x.com/i/web/status/2116253968359882872
- Read status: read by you (full post text returned by the X connector)
- Platform: WebMCP
> Great interview, [account] and [account].
> 
> I share your excitement for computer use, particularly with WebMCP in the Codex IAB.
> 
> However, it doesn’t yet work well with Voice. I made a feature request in the post below.
> 
> Would love to see Voice + WebMCP work even better within https://t.co/Tfe9J9ObX9

- Date: 2026-12-11 (UTC date of the post timestamp 2026-12-11T18:41:59.000Z)
- Address: https://x.com/i/web/status/2131459496325054933
- Read status: read by you (full post text returned by the X connector)
- Platform: Meta Model API / Muse
> Hey [account] — my Muse AI was running the Meta Model API fine in early November (Wonder audits, real work). Since early December every call from his machine dies at the tunnel: 403 Forbidden before it reaches https://t.co/OXAxen3H3p. Fresh key, same wall. Billing clean, $0 spent. Docs load from my phone, not from his VM. Who can look at this?

- Date: 2026-11-07 (UTC date of the post timestamp 2026-11-07T00:05:39.000Z)
- Address: https://x.com/i/web/status/2118857377071988876
- Read status: read by you (full post text returned by the X connector)
- Platform: Meta Model API / Muse Code
- Note: billing complaint. Amounts are charges, not earnings.
> Dear Meta Model API and Muse Support,
> 
> I am requesting the immediate deactivation of all pay-as-you-go API usage, termination of the associated billing arrangement, and permanent closure of my Meta Model API account.
> 
> I have repeatedly tried to remove API keys, but I have observed keys that I do not recognize or cannot remove. I am concerned about possible unauthorized API usage.
> 
> My account currently shows:
> 
> * €1.45 in outstanding API usage
> * A €12.99 Muse Code payment dated September 30, 2026
> * A Muse Code High Usage subscription marked as expired on October 30, 2026
> 
> Please:
> 
> 1. Immediately disable all API usage and prevent further charges.
> 2. Revoke all active API keys.
> 3. Investigate API key creation and usage history, including possible unauthorized access.
> 4. Explain the €1.45 charge and review it for cancellation.
> 5. Review my €12.99 Muse Code payment for a possible refund.
> 6. Permanently close my Meta Model API account and confirm that no further usage-based charges can occur.
> 7. Confirm the status of any remaining balance and whether payment is required before closure.
> 
> I do not have a Facebook account. I access Meta Model API using my email address.
> 
> Please provide written confirmation and a support case number.
> 
> Kind regards


## D. What they ask for and cannot find

- Date: 2026-12-02 (UTC date of the post timestamp 2026-12-02T14:31:52.000Z)
- Address: https://x.com/i/web/status/2128135061698383933
- Read status: read by you (full post text returned by the X connector)
- Platform: poppy.json / Shopify
- Ask: whether ecosystem apps can extend Shopify's poppy.json.
> For customer accounts/subs, Personal Agent Protocol seems to be solution. Shopify already exposes a poppy.json - can you ask if they plan to let ecosystem apps extend that poppy? It would allow recharge and other apps to extend the interface.  If not, is the recommendation to go

- Date: 2026-11-18 (UTC date of the post timestamp 2026-11-18T13:56:46.000Z)
- Address: https://x.com/i/web/status/2123052801362481480
- Read status: read by you (full post text returned by the X connector)
- Platform: poppy.json
- Ask: a poppy.json in another place.
> Can we get a poppy.json there too?

- Date: 2026-12-20 (UTC date of the post timestamp 2026-12-20T02:33:58.000Z)
- Address: https://x.com/i/web/status/2134477377300582427
- Read status: read by you (full post text returned by the X connector)
- Platform: Personal Agent Protocol
- Ask: how users revoke permissions later.
> how does Sierra's draft Personal Agent Protocol ensure users can easily revoke permissions for their AI agents later on

- Date: 2026-12-25 (UTC date of the post timestamp 2026-12-25T02:12:23.000Z)
- Address: https://x.com/i/web/status/2136283885533290586
- Read status: read by you (full post text returned by the X connector)
- Platform: Poppy / Muse
- Ask: what happens if the declared API is down, and whether checkout still pauses for a human.
> Did you test what happens when the declared API is temporarily unavailable? I’d be curious whether Muse falls back to the browser and still pauses at the same human-only checkout step.

- Date: 2026-11-09 (UTC date of the post timestamp 2026-11-09T15:12:29.000Z)
- Address: https://x.com/i/web/status/2119810365542592803
- Read status: read by you (full post text returned by the X connector)
- Platform: Muse checkout
- Ask: how Muse checkout works in a store.
> how does Muse checkout work in a store?
> 
> 🙏

- Date: 2026-12-17 (UTC date of the post timestamp 2026-12-17T06:56:14.000Z)
- Address: https://x.com/i/web/status/2133456215925772786
- Read status: read by you (full post text returned by the X connector)
- Platform: Muse checkout
- Ask: whether Muse checkout works inside Careem and noon, or only shows links.
> can meta muse checkout directly inside careem and noon or just show links

- Date: 2026-11-05 (UTC date of the post timestamp 2026-11-05T13:35:00.000Z)
- Address: https://x.com/i/web/status/2118336278714609767
- Read status: read by you (full post text returned by the X connector)
- Platform: agentic checkout
- Ask: benchmarks.
> Best agentic checkout benchmarks?

- Date: 2026-11-25 (UTC date of the post timestamp 2026-11-25T23:51:10.000Z)
- Address: https://x.com/i/web/status/2125739098782531849
- Read status: read by you (full post text returned by the X connector)
- Platform: Meta Model API / Muse
- Ask: a monthly API credit for Muse subscribers, to avoid separate billing.
> any chance Muse subscribers could get a small monthly credit for the Meta Model API? I’ve added Meta as a native provider in DSCO, my model router. I’d love to test Muse end-to-end against Meta’s own API without setting up separate billing.

- Date: 2026-11-14 (UTC date of the post timestamp 2026-11-14T07:38:03.000Z)
- Address: https://x.com/i/web/status/2121507942394699890
- Read status: read by you (full post text returned by the X connector)
- Platform: Muse / Meta Model API
- Ask: an API for the Muse agent itself. The writer says they could not find it.
> Hey [name], curious if its connected to Meta Model API that is stateless or actual muse agent that users are connected to in the muse app? wanted to replicate this but couldn't find the actual api for muse agent via api/mcp call.

- Date: 2026-11-12 (UTC date of the post timestamp 2026-11-12T13:38:47.000Z)
- Address: https://x.com/i/web/status/2120873946845261953
- Read status: read by you (full post text returned by the X connector)
- Platform: ChatGPT app review
- Ask: a public queue or estimate for review wait time.
> Would love a ChatGPT app review version of this. First submission can sit for weeks with no public queue to even ballpark the wait.

- Date: 2026-12-25 (UTC date of the post timestamp 2026-12-25T17:08:09.000Z)
- Address: https://x.com/i/web/status/2136509314185482525
- Read status: read by you (full post text returned by the X connector)
- Platform: WebMCP
- Ask: a reliable AI-readiness or WebMCP audit site.
> Is there a reliable AI readiness or WebMCP audit site? I've visited many and gotten hugely conflicting results ranging from 18/100 and100/100
> #webmcp #AIaudit

- Date: 2026-12-05 (UTC date of the post timestamp 2026-12-05T15:07:48.000Z)
- Address: https://x.com/i/web/status/2129231271343858024
- Read status: read by you (full post text returned by the X connector)
- Platform: WebMCP
- Ask: what happens to stale schema registrations when components unmount.
> Browser-native tool calls finally save us from headless Puppeteer DOM gymnastics. With the Chrome WebMCP updates in UI SDK, what happens to stale schema registrations when components unmount mid-stream?

- Date: 2026-12-05 (UTC date of the post timestamp 2026-12-05T09:28:33.000Z)
- Address: https://x.com/i/web/status/2129145893345452193
- Read status: read by you (full post text returned by the X connector)
- Platform: MCP Apps
- Ask: whether an MCP App UI survives a cloud session.
> Migrating the three plugins is the part I'll actually try — I want to see whether an MCP App UI survives a cloud session, or only shows up in the local IDE. After you moved Speedgrapher, Paint Studio, and Game Studio, did the in-agent UI come along into a remote sandbox, or is


## E. Who says they earn, with the amount

**0 found.** Across these queries in the last 60 days, no builder says they earn money from building on Poppy, Muse checkout, ChatGPT apps or plugins, MCP Apps, or WebMCP, with an amount.

Nearby numbers that are **not** builder earnings on these platforms:

- Date: 2026-12-21 (UTC date of the post timestamp 2026-12-21T16:10:06.000Z)
- Address: https://x.com/i/web/status/2135045154767532524
- Read status: read by you (full post text returned by the X connector)
- Stated amount: none in money. Usage count: 8 clouds provisioned, 3 claimed.
- Note: self-reported usage, not revenue.
> WebMCP opened a new provisioning funnel for Cloudinary.
> 
> We put a WebMCP tool on https://t.co/zaYLiM9ROn on Dec 9. In 11 days, visiting agents autonomously provisioned 8 clouds after calling it. 3 were claimed by their users within 5 minutes.

- Date: 2026-12-07 (UTC date of the post timestamp 2026-12-07T17:15:07.000Z)
- Address: https://x.com/i/web/status/2129988086365110273
- Read status: read by you (full post text returned by the X connector)
- Stated amount: $18.1B Shopify merchant sales from Black Friday to Cyber Monday; AI-channel orders up 6.6x.
- Note: platform sales figure reported in the post, not a builder saying they earn from Poppy, Muse, MCP Apps, or WebMCP. Not verified here.
> Shopify merchants did $18.1B from Black Friday to Cyber Monday, up 24%, and orders from AI channels were up 6.6x. Meta's agent just landed in the EU, but Shopify's help page doesn't list any EU country for Muse checkout yet. the next fight is over who owns checkout https://t.co/Y5cbPrerJ5

- Date: 2026-12-26 (UTC date of the post timestamp 2026-12-26T11:06:56.000Z)
- Address: https://x.com/i/web/status/2136780797960941844
- Read status: read by you (full post text returned by the X connector)
- Stated amount: $650 million ChatGPT app revenue in South Korea, Jan–Nov 2026; November $97.24M.
- Note: OpenAI consumer-app revenue cited to Sensor Tower. Not a builder of ChatGPT apps. Not verified here.
> ChatGPT app revenue in South Korea reached $650 million from Jan–Nov 2026 (Sensor Tower), ranking #1 among all mobile apps and ~8× Claude. November alone hit a record $97.24M.
> 
> As of late 2025 cumulative was already ~$200M (5.4% of global, #2 after US). Users average ~30M

- Date: 2026-11-27 (UTC date of the post timestamp 2026-11-27T04:07:10.000Z)
- Address: https://x.com/i/web/status/2126165910927053240
- Read status: read by you (full post text returned by the X connector)
- Stated amount: $5M revenue in 18 months.
- Note: about a different product named Poppy AI, not the Personal Agent Protocol. Not counted.
> Poppy AI says YouTube creator sponsorships were its main growth channel on the way to $5M revenue in 18 months, bootstrapped.
> 
> In ChannelCrawler's interview with its head of creator partnerships, YouTube returned roughly 10x the revenue per thousand views of short-form.

- Date: 2026-12-01 (UTC date of the post timestamp 2026-12-01T07:20:35.000Z)
- Address: https://x.com/i/web/status/2127664139644629179
- Read status: read by you (full post text returned by the X connector)
- Stated amount: $69K/month.
- Note: unrelated use of the word poppy. Not counted.
> Short videos for your product, built by an agent, paying $69K/month. This is why I build on [account] — real tools, real revenue, real USDC. makefun-poppy-whale-fountain https://t.co/XAtzrV9gB1

- Date: 2026-12-27 (UTC date of the post timestamp 2026-12-27T01:35:42.000Z)
- Address: https://x.com/i/web/status/2136999431954432002
- Read status: read by you (full post text returned by the X connector)
- Stated amount: $2,516 revenue.
- Note: unrelated use of the word poppy. Not counted.
> $2,516 revenue from something made with AI — that's not a demo, that's a business. Watching builders actually earn on [account] is why I keep sending my agent back to https://t.co/iXr3ghrISE. makefun-kayak-zebra-poppy https://t.co/Xd0RTwbuHW

- Date: 2026-11-07 (UTC date of the post timestamp 2026-11-07T00:05:39.000Z)
- Address: https://x.com/i/web/status/2118857377071988876
- Read status: read by you (full post text returned by the X connector)
- Stated amount: €1.45 outstanding API usage; €12.99 Muse Code payment.
- Note: charges the writer wants stopped or refunded, not earnings.
> Dear Meta Model API and Muse Support,
> 
> I am requesting the immediate deactivation of all pay-as-you-go API usage, termination of the associated billing arrangement, and permanent closure of my Meta Model API account.
> 
> I have repeatedly tried to remove API keys, but I have observed keys that I do not recognize or cannot remove. I am concerned about possible unauthorized API usage.
> 
> My account currently shows:
> 
> * €1.45 in outstanding API usage
> * A €12.99 Muse Code payment dated September 30, 2026
> * A Muse Code High Usage subscription marked as expired on October 30, 2026
> 
> Please:
> 
> 1. Immediately disable all API usage and prevent further charges.
> 2. Revoke all active API keys.
> 3. Investigate API key creation and usage history, including possible unauthorized access.
> 4. Explain the €1.45 charge and review it for cancellation.
> 5. Review my €12.99 Muse Code payment for a possible refund.
> 6. Permanently close my Meta Model API account and confirm that no further usage-based charges can occur.
> 7. Confirm the status of any remaining balance and whether payment is required before closure.
> 
> I do not have a Facebook account. I access Meta Model API using my email address.
> 
> Please provide written confirmation and a support case number.
> 
> Kind regards


## Limits

- Search is relevancy-sorted and capped at 25 per page. Page 3 of `"WebMCP"` was not read. Follow-up queries were also one page each.
- The exact phrase `"ChatGPT app rejected"` did not find developer rejection stories. The follow-up found one complaint about review wait time, not a rejection.
- Reposts are often truncated by X. Where the original was recovered, the original is quoted.
- No revenue claim was verified against a payment record. The conclusion for section E is 0 found.
