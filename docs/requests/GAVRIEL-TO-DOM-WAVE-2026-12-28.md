Listener: DOM commits `35acd6e1` (22:05:44 IST, Item 5 replaced), `313cf943` (22:06:16 IST), and `257cd803` (22:09:40 IST, Parts 2–4 accepted + Item 5 named places) all reached Gavriel automatically via the `ci` (`ci-passed`) trigger (`22:06 IST` and `22:10:43 IST`).

# Work Order 13 — Personal AI Agent Wave Research (in parts)

- **Status:**
  - **Item 5 (old — printed family letter):** **canceled and stopped** (per DOM commit `35acd6e1`; subagent torn down, not appended).
  - **Item 5 (new — Approve-and-pay seller page + who sells a designed one):** **done below** (**10/10 numbered URLs confirmed by Checker at 22:16–22:17 IST**). Work Order 13 is now complete.
  - **Part 1 (X, last 60 days):** **done below** (408 unique posts, 0 builder earnings; **27/27 posts carrying numbers confirmed by Checker at 22:03 IST**).
  - **Part 2 (Look & feel in Muse/ChatGPT/Claude + template/kit marketplaces):** **done below** (**3/3 Figma Community numbered URLs confirmed by Checker at 22:05 IST**).
  - **Part 3 (Early-wave winners & losers across 6 historical waves):** **done below** (**12/12 numbered source URLs confirmed by Checker at 22:05 IST**).
  - **Part 4 (Gavriel's 3 own ideas):** **done below**.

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

---

## Part 1 Checker Verification (Risk & Review, 2026-12-27 22:03 IST)
- **27 of 27** X posts carrying any number in Part 1 **`"confirmed"`** via read-only `x` MCP `get_posts_by_ids` (0 errors, 0 missing numbers, 27/27 exact UTC dates matched, $0, zero `@` handles or private names).
- Confirmed key figures: Cloudinary WebMCP `8 clouds provisioned` / `3 claimed` (`2135045154767532524`), Shopify `$18.1B` / `6.6x` (`2129988086365110273`), ChatGPT `$650M` South Korea (`2136780797960941844`), Poppy AI `$5M` in `18 months` (`2126165910927053240`), Meta billing `€1.45` / `€12.99` (`2118857377071988876`), Poppy checker `0 failures` (`2136204604106756229`), Muse Shopify checkout `seven countries` (`2129858160164757976`), WebMCP trials until `March 30, 2027` (`2122284188904591775`).

---

## Part 2: Look & Feel Customization (Muse, ChatGPT, Claude) + Template/Kit Marketplaces (3/3 Figma URLs confirmed by Checker, 22:05 IST)

Order: DOM commit `b2279e50` (2026-12-27 21:57 IST). Checked: 2026-12-27, 21:59–22:02 IST (UTC+2).
Method: strictly read-only, signed-out public pages. No login, no sign-up, no install. One fetcher only: plain `curl -sSL` (browser User-Agent string, follows redirects), one page at a time per site with `sleep 2` before each request. No HTTP 429 on any site. No other fetcher (no WebFetch) was used on any site. WebSearch was used only to find URLs.
Tags: **[read by you]** = the page was opened with curl and its content read. **[only seen in a search result]** = seen only in a WebSearch snippet.
No names of private people or usernames are included (seller names and handles left out; publisher companies/studios named only where the listing is published by a company). Raw scratch: `/workspace/wo13-scratch-p2/` (outside any repo).

### Access log (all curl requests this run)

| # | URL requested | Result | Checked (IST) | Outcome |
|---|---|---|---|---|
| 1 | https://dev.meta.ai/llms.txt | HTTP 200 | 2026-12-27 21:59:29 | opened [read by you] |
| 2 | https://www.meta.com/help/superintelligence/1687253048996149/ | HTTP 400, page title "Error \| Meta" | 2026-12-27 21:59:44 | **closed** (Meta refused the plain visit; not retried, no other fetcher) |
| 3 | https://about.fb.com/news/2026/12/muse-is-now-in-india-and-connects-people-with-the-brands-they-love-and-use-daily/ | HTTP 200 | 2026-12-27 21:59:52 | opened [read by you] |
| 4 | https://developers.openai.com/apps-sdk/plan/components | HTTP 200, redirected to https://developers.openai.com/plugins/build/chatgpt-ui | 2026-12-27 22:00:03 | opened [read by you] |
| 5 | https://claude.com/docs/connectors/building/mcp-apps/getting-started | HTTP 200 | 2026-12-27 22:00:05 | opened [read by you] |
| 6 | https://claude.com/docs/connectors/building/mcp-apps/design-guidelines | HTTP 200 | 2026-12-27 22:00:18 | opened [read by you] |
| 7 | https://claude.com/docs/connectors/building/mcp-apps/transparent-theming | HTTP 200 | 2026-12-27 22:00:21 | opened [read by you] |
| 8 | https://claude.com/docs/connectors/building/submission | HTTP 200 | 2026-12-27 22:00:23 | opened [read by you] |
| 9 | https://claude.com/docs/connectors/building/mcp-apps/embedded-sites | HTTP 200 | 2026-12-27 22:00:25 | opened [read by you] |
| 10 | https://developers.openai.com/plugins/concepts/ui-guidelines | HTTP 200 | 2026-12-27 22:00:28 | opened [read by you] |
| 11 | https://developers.openai.com/plugins/build/monetization | HTTP 200 (page title now "Checkout API reference – Plugins") | 2026-12-27 22:00:30 | opened [read by you] |
| 12 | https://developers.openai.com/plugins/guides/product-checkout-conversion-spec | HTTP 200 | 2026-12-27 22:00:33 | opened [read by you] |
| 13 | https://developers.openai.com/plugins/deploy/submission | HTTP 200 | 2026-12-27 22:00:35 | opened [read by you] |
| 14 | https://gumroad.com/discover?query=chatgpt%20apps%20ui%20kit | HTTP 200 | 2026-12-27 22:00:58 | opened [read by you] |
| 15 | https://creativemarket.com/search?q=chatgpt%20apps%20ui%20kit | HTTP 403, Cloudflare "Just a moment..." | 2026-12-27 22:01:01 | **closed** |
| 16 | https://www.figma.com/community/file/1563250138613643820/chatgpt-apps-ui-kit | HTTP 202, empty body (0 bytes), no challenge text | 2026-12-27 22:01:03 | empty; same curl repeated once (row 21) |
| 17 | https://codecanyon.net/search/chatgpt%20apps | HTTP 403, Cloudflare "Just a moment..." | 2026-12-27 22:01:05 | **closed** |
| 18 | https://www.producthunt.com/posts/1032409 | HTTP 403, Cloudflare "Just a moment..." | 2026-12-27 22:01:07 | **closed** |
| 19 | https://platform.muse.ai/docs | HTTP 200 | 2026-12-27 22:01:13 | opened [read by you] |
| 20 | https://dev.meta.ai/products/connectors | HTTP 200 | 2026-12-27 22:01:15 | opened [read by you] |
| 21 | https://www.figma.com/community/file/1563250138613643820/chatgpt-apps-ui-kit | HTTP 200 | 2026-12-27 22:01:44 | opened [read by you] |
| 22 | https://gumroad.com/discover?query=mcp%20ui%20kit | HTTP 200 | 2026-12-27 22:01:33 | opened [read by you] |
| 23 | https://gumroad.com/discover?query=chatgpt%20apps%20sdk | HTTP 200 | 2026-12-27 22:01:35 | opened [read by you] |
| 24 | https://gumroad.com/discover?query=agentic%20checkout%20template | HTTP 200 | 2026-12-27 22:01:37 | opened [read by you] |
| 25 | https://www.figma.com/community/file/1597641111449594397/mcp-apps-for-claude | HTTP 200 | 2026-12-27 22:02:01 | opened [read by you] |
| 26 | https://www.figma.com/community/file/1699573412622374346/ai-agent-ui-kit-chat-tool-calls-approvals-mcp-ready-agentic-pm-kit | HTTP 200 | 2026-12-27 22:02:04 | opened [read by you] |
| 27 | https://platform.muse.ai/ | HTTP 200 | 2026-12-27 22:02:07 | opened [read by you] |

Note on row 16/21: the first Figma request returned HTTP 202 with an empty body and no challenge page, so it was not treated as a bot check; the same plain curl was sent once more and got HTTP 200. Closed sites (Creative Market, CodeCanyon, Product Hunt, www.meta.com) were not retried and no other fetcher was tried. ThemeForest and Envato Elements were not opened.

---

### Section 1: What a business can customize today

#### Summary matrix (evidence only)

| Platform | Logo / icon | Colors / theming | Cards / widgets | Own screens / custom UI | Checkout / payment UI |
|---|---|---|---|---|---|
| Muse (Meta) | Submission asks for "authorized brand assets"; no page read says how a logo is shown | Not stated on pages read | Not stated on pages read | Not stated on pages read (no custom UI / iframe described) | Connector must complete checkout where needed; Meta "partnered with Stripe" for payments with Link; no checkout UI customization described |
| ChatGPT (OpenAI plugins, formerly Apps SDK) | Own logo/icon files in the plugin manifest; ChatGPT appends the logo and app name itself | Optional brandColor / brandColorDark; brand accents on buttons, accents, badges; no custom fonts | Inline card, inline carousel, fullscreen, picture-in-picture | Yes: custom UI in an iframe (optional), using the MCP Apps standard | External checkout (recommended), checkout with saved payment methods, ChatGPT payment sheet (private beta, select marketplaces) |
| Claude (Anthropic MCP Apps) | Own connector icon in listing; MCP App can declare its own app icon | Host style tokens; own brand colors only for accents and identity; light and dark | Inline card, carousel, side panel, full screen | Yes: sandboxed iframe UI; can embed your own website | Not stated on the Claude pages read |

#### 1A. Muse (Meta)

- [read by you] https://platform.muse.ai/docs ("Muse — Connector Guidelines — Meta"), curl HTTP 200, 2026-12-27 22:01:13 IST, stated date: date not shown. Page says: "How to build, submit, and get your connector approved and discovered in Muse."
- [read by you] Checkout: "If your service supports booking, purchasing, or scheduling, your Connector should complete those tasks. Include search, availability, pricing and terms, authorization, checkout where needed, and confirmation." (https://platform.muse.ai/docs)
- [read by you] Checkout hand-off: "Sending the user to finish the entire checkout does not meet the completion requirement." (https://platform.muse.ai/docs)
- [read by you] Logo / brand: submission item 5.2 says "Include authorized brand assets, privacy and product terms, support and security contacts, and a developer responsible for maintenance." (https://platform.muse.ai/docs). The page does not say where or how brand assets are shown.
- [read by you] Naming: "Connector name: Use your own product's name. Don't use Meta's brands (Meta, Facebook, Instagram, WhatsApp, Oculus or Muse) in your connector's name." (https://platform.muse.ai/docs)
- [read by you] Discovery: "Approved Connectors are discoverable by the Muse agent and in Settings > Connectors." (https://platform.muse.ai/docs)
- [read by you] Colors, cards, own screens: the words logo, color, theme, card, widget, iframe and UI design do not appear in the guidelines text; not stated.
- [read by you] https://platform.muse.ai/ (Muse Connector Platform home), curl HTTP 200, 2026-12-27 22:02:07 IST, stated date: date not shown ("© 2026 Meta"). "A connector brings what you've built into the everyday tasks people ask Muse to help with. And we've partnered with Stripe to make accepting payments easy with Link."
- [read by you] Same page, steps: "Describe your product", "Submit for review", "Appear in the directory" — "Once approved, users will be able to find your connector in Muse. Editors will review connectors for featured placement." (https://platform.muse.ai/)
- [read by you] https://dev.meta.ai/products/connectors ("Meta AI Connectors"), curl HTTP 200, 2026-12-27 22:01:15 IST, stated date: date not shown. "Developer preview is early access for a limited group of developers to build and test connectors before general availability." and "Publishing and discovery are coming in a later phase, and we'll share more in the coming months." No UI customization described.
- [read by you] https://about.fb.com/news/2026/12/muse-is-now-in-india-and-connects-people-with-the-brands-they-love-and-use-daily/, curl HTTP 200, 2026-12-27 21:59:52 IST, stated date on page: "December 15, 2026". "You choose which brands to connect to Muse and can disconnect them whenever you want." and "The agent never sees your passwords or payment information and always asks for your approval before completing a purchase or booking."
- [read by you] Same article, a Razorpay quote: "'Shop by Razorpay' connects Indian brands to Muse, so shoppers can discover products and pay for them in the same chat." No description of brand-controlled look.
- **closed**: https://www.meta.com/help/superintelligence/1687253048996149/ ("How Muse works with Connectors") returned HTTP 400 "Error | Meta" to curl at 2026-12-27 21:59:44 IST; not read.
- Bottom line for Muse [read by you, from the pages above]: the official Muse connector pages read describe submission, review, discovery and completing checkout, and ask for "authorized brand assets", but none describes a business customizing logo placement, colors, cards, its own screens, or the checkout UI inside Muse.

#### 1B. ChatGPT (OpenAI plugins / Apps SDK)

Note: OpenAI's old Apps SDK URLs now redirect to `/plugins/...` pages. [read by you]

- [read by you] https://developers.openai.com/plugins/build/chatgpt-ui (redirected from https://developers.openai.com/apps-sdk/plan/components), curl HTTP 200, 2026-12-27 22:00:03 IST, stated date: date not shown.
- [read by you] Own screens: "Custom UI is optional." and "Components run inside an iframe in ChatGPT, communicate with the host through the MCP Apps bridge (JSON-RPC over postMessage), and render alongside the conversation." (https://developers.openai.com/plugins/build/chatgpt-ui)
- [read by you] Cards: "The @openai/apps-sdk-ui component library provides ready-made buttons, cards, input controls, and layout primitives that match ChatGPT's container." Presentations listed: "Inline card", "Inline carousel", "fullscreen", "Picture-in-picture". (https://developers.openai.com/plugins/build/chatgpt-ui)
- [read by you] Checkout in UI: the page lists "Instant Checkout with window.openai.requestCheckout". (https://developers.openai.com/plugins/build/chatgpt-ui)
- [read by you] https://developers.openai.com/plugins/concepts/ui-guidelines, curl HTTP 200, 2026-12-27 22:00:28 IST, stated date: date not shown.
- [read by you] Logo: "Icon & tool call: A label with the app name and icon." and "Do not include your logo as part of the response. ChatGPT will always append your logo and app name before the widget is rendered." (https://developers.openai.com/plugins/concepts/ui-guidelines)
- [read by you] Colors: "Partners can add branding through accents, icons, or inline imagery, but should not redefine system colors." / "Use brand accent colors on primary buttons inside app display modes." / "Use brand colors on accents and badges. Don't change text colors or other core component styles." (https://developers.openai.com/plugins/concepts/ui-guidelines)
- [read by you] Fonts: "Don't use custom fonts, even in full screen modes. Use system font variables wherever possible." (https://developers.openai.com/plugins/concepts/ui-guidelines)
- [read by you] Cards: "Limit to two actions, placed at bottom of card." and "No deep navigation or multiple views within a card." Fullscreen: "Existing editors and admin interfaces can be embedded when they meet the iframe requirements". (https://developers.openai.com/plugins/concepts/ui-guidelines)
- [read by you] https://developers.openai.com/plugins/deploy/submission, curl HTTP 200, 2026-12-27 22:00:35 IST, stated date: date not shown. Manifest fields: "brandColor Optional String Light-theme color in #RRGGBB format, with at least 2:1 contrast against white." / "brandColorDark Optional String Dark-theme color in #RRGGBB format..." / "composerIcon Required for Codex String Relative path to the icon used in the composer." / "logo Required for Codex; primary icon required for submission String Relative path to the primary listing icon." / "logoDark Optional String Optional relative path to its dark-theme variant."
- [read by you] https://developers.openai.com/plugins/build/monetization (page title "Checkout API reference – Plugins"), curl HTTP 200, 2026-12-27 22:00:30 IST, stated date: date not shown. Heading: "Implement checkout from optional plugin UI." Options listed: "External Checkout (recommended)", "Checkout with saved payment methods", "Checkout with the ChatGPT payment sheet (private beta)".
- [read by you] External: "merchant-hosted checkout flow on your own website or application" and "When the user decides to purchase, your plugin UI links or redirects them out of ChatGPT and to your external checkout flow." (https://developers.openai.com/plugins/build/monetization)
- [read by you] Saved methods: "This flow can only display saved payment methods and cannot collect new payment method credentials from customers." (https://developers.openai.com/plugins/build/monetization)
- [read by you] Payment sheet: "Checkout with the ChatGPT payment sheet is limited to select marketplaces" and "ChatGPT opens the payment sheet, displays the amount to charge, and displays various payment methods." (https://developers.openai.com/plugins/build/monetization)
- [read by you] https://developers.openai.com/plugins/guides/product-checkout-conversion-spec, curl HTTP 200, 2026-12-27 22:00:33 IST, stated date: date not shown. "Product checkout conversion plugins in ChatGPT are currently in beta" and the page mentions checkout "inline for checkout instead of punching out to an external website." Checkout UI resource example: "ui://widget/checkout-session.html".

#### 1C. Claude (Anthropic MCP Apps / connectors)

- [read by you] https://claude.com/docs/connectors/building/mcp-apps/getting-started, curl HTTP 200, 2026-12-27 22:00:05 IST, stated date: page metadata dateModified 2026-11-24T16:50:06Z (= 2026-11-24 18:50 IST). "An MCP App is interactive UI that your MCP server renders inside a Claude conversation, such as an interactive chart or map." Also: "the side panel, entry points, app tools, and embedded websites in custom connectors aren't available in every organization."
- [read by you] https://claude.com/docs/connectors/building/mcp-apps/design-guidelines, curl HTTP 200, 2026-12-27 22:00:18 IST, stated date: dateModified 2026-12-17T16:13:28Z (= 2026-12-17 18:13 IST).
- [read by you] Cards / screens: "An MCP App appears inline in the conversation as a card or a carousel, in a side panel beside the conversation, or full screen." Inline cards: "At most 2 actions, placed at the bottom of the card". (design-guidelines)
- [read by you] Colors: "All views must support both light and dark themes. Use the host's style tokens, which adapt automatically, and never hardcode colors." and "You can still express your brand through accent colors, custom controls, and content." and "You can use your own brand colors for accents and identity, but the core UI should use the provided palette." (design-guidelines)
- [read by you] Icon: "Claude can show an icon of your own for an MCP App, in place of your connector's icon or your listing's logo." and "Declared icons aren't available in every organization or conversation." Icons generally: "Use monochromatic, outlined icons that match the host's icon color tokens." (design-guidelines)
- [read by you] https://claude.com/docs/connectors/building/mcp-apps/transparent-theming, curl HTTP 200, 2026-12-27 22:00:21 IST, stated date: dateModified 2026-11-12T17:46:25Z (= 2026-11-12 19:46 IST). "Claude renders MCP Apps inside a sandboxed iframe". Host variables listed: "--color-background-*", "--color-text-*", "--color-border-*", "--color-ring-*", "--font-*".
- [read by you] https://claude.com/docs/connectors/building/mcp-apps/embedded-sites, curl HTTP 200, 2026-12-27 22:00:25 IST, stated date: dateModified 2026-12-17T16:13:28Z (= 2026-12-17 18:13 IST). "Embed your own website in an MCP App. Declare its origin in frameDomains, check whether it loads for your connector, and set your site's frame-ancestors header."
- [read by you] https://claude.com/docs/connectors/building/submission, curl HTTP 200, 2026-12-27 22:00:23 IST, stated date: dateModified 2026-12-19T03:48:05Z (= 2026-12-19 05:48 IST). Listing includes "documentation URL, privacy policy URL, support contact, an icon" and "Your connector's icon". Also: "The disclaimer text shown on connector cards is general and not customizable per partner."
- [read by you] Checkout / payment UI: the words checkout, payment and purchase do not appear on the five Claude pages read; not stated.

---

### Section 2: Templates, themes, UI kits for agent apps / MCP UI / ChatGPT Apps / agentic checkout

#### 2.1 Gumroad — opened [read by you]; no listing found that is for ChatGPT Apps / MCP Apps UI or agentic checkout

- [read by you] https://gumroad.com/discover?query=chatgpt%20apps%20ui%20kit, curl HTTP 200, 22:00:58 IST. 11 products shown; all are generic AI chat / chatbot UI kits or ChatGPT-clone/starter kits, none says it is for apps inside ChatGPT, MCP Apps or agent checkout. Examples (prices from the page data):
  - [read by you] "BrainGPT - AI UI Kit", $20.00 USD, 0 ratings — https://featureui99.gumroad.com/l/brain-gpt-ai-ui-kit
  - [read by you] "ChatGPT - UI Clone - iOS", $69.00 USD, 0 ratings — https://uiclones.gumroad.com/l/chatgpt
  - [read by you] "NEW! ChatGPT / GPT-4 React Starter Kit with Function Calling", $59.00 USD, 1 rating — https://mares0909.gumroad.com/l/lphwl
  - [read by you] "Chatify - AI Chatbot App UI Kit", $32.00 USD, 0 ratings — https://munirsr.gumroad.com/l/chatify
- [read by you] https://gumroad.com/discover?query=mcp%20ui%20kit, curl HTTP 200, 22:01:33 IST. Page reports total 13; none is an MCP Apps / agent-app UI kit. Nearest: "Production AI Agent Starter Kit for .NET 10: Agent Framework, MCP Tools, Durable Approvals, Eval Gates & Cost Tracking (Full C# Source)", $49.00 USD, 0 ratings — https://elitesolutions1.gumroad.com/l/zkxdx (a code starter kit, not a UI kit).
- [read by you] https://gumroad.com/discover?query=chatgpt%20apps%20sdk, curl HTTP 200, 22:01:35 IST. Page reports total 8; none is a ChatGPT Apps SDK UI kit. Nearest: "Starter Template for a Full-Stack ChatGPT Web App", $10.00 USD, 9 ratings — https://aryanb.gumroad.com/l/chatgpt (a web app template, not an in-ChatGPT app UI).
- [read by you] https://gumroad.com/discover?query=agentic%20checkout%20template, curl HTTP 200, 22:01:37 IST. Page reports total 3; none relevant.
- **Gumroad result: 0 found** for templates/themes/UI kits for agent apps, MCP UI, ChatGPT Apps or agentic checkout, across the 4 searches above. Gumroad shows ratings counts, not sales counts, on these results.

#### 2.2 Creative Market — "closed"

- **closed**: https://creativemarket.com/search?q=chatgpt%20apps%20ui%20kit returned HTTP 403 with a Cloudflare "Just a moment..." page to curl at 22:01:01 IST. Not retried; no other fetcher used.
- [only seen in a search result] Search for "site:creativemarket.com AI agent UI kit" showed listings such as "Paper — AI-ready Design System" (https://creativemarket.com/itsaidar/292499196-Paper-%E2%80%94-AI-ready-Design-System) and "Smart AI Agent Mobile App" (https://creativemarket.com/Annorastd/292517664-Smart-AI-Agent-Mobile-App). These are design systems / mobile app kits, not shown as ChatGPT Apps or MCP Apps kits. No price seen.

#### 2.3 Figma Community — opened [read by you]; 3 relevant kits found

- [read by you] "ChatGPT Apps UI Kit" — https://www.figma.com/community/file/1563250138613643820/chatgpt-apps-ui-kit, curl HTTP 200, 22:01:44 IST, stated date: date not shown. Description: "A comprehensive ChatGPT App UI Kit built by Nimble, designed for fast prototyping and polished AI-native experiences." Published by the studio Nimble. Page data: 17 likes, 1,166 uses. Price: not shown on the page.
- [read by you] "MCP Apps for Claude" — https://www.figma.com/community/file/1597641111449594397/mcp-apps-for-claude, curl HTTP 200, 22:02:01 IST, stated date: date not shown. Description: "UI kit for designing MCP Apps in Claude. Includes components, patterns, and guidelines for building integrations that render inline — covering layout, typography, color tokens, and interaction states. Built by Anthropic's design team." Page data: 1,093 likes, 22,184 uses. Price: not shown on the page.
- [read by you] "AI Agent UI Kit — Chat, Tool Calls & Approvals · MCP-ready | Agentic PM Kit" — https://www.figma.com/community/file/1699573412622374346/ai-agent-ui-kit-chat-tool-calls-approvals-mcp-ready-agentic-pm-kit, curl HTTP 200, 22:02:04 IST, stated date: date not shown. Description: "Free AI agent UI kit to design chat-based agents people can trust: tool calls, approval requests, sources, permissions and 37 desktop and mobile screens." Page data: 0 likes, 127 uses. Price: described as "Free".
- Note: Figma Community files are design files; the pages read show likes and uses, not sales.

#### 2.4 Envato (CodeCanyon / ThemeForest / Elements) — "closed"

- **closed**: https://codecanyon.net/search/chatgpt%20apps returned HTTP 403 with a Cloudflare "Just a moment..." page to curl at 22:01:05 IST. Not retried; no other fetcher used. ThemeForest and Envato Elements were not opened.
- [only seen in a search result] "Mylar - AI Chatbot HTML UI Kit & Template" (https://codecanyon.net/item/mylar-ai-chatbot-html-ui-kit-template/60856762) and "OkyAi - AI Admin Dashboard, Chatbot & Agent Workflow React 19 Template" (https://themeforest.net/item/okyai-advanced-ai-dashboard-chatbot-react-template/62305779): AI chatbot / dashboard templates, not shown as ChatGPT Apps or MCP Apps kits. "GenAI Chat v1.0 ... Template" snippet showed "$15" and "13 sales" (https://codecanyon.net/item/genai-chat-v10-expo-v50-latest-ultimate-generative-ai-chat-application-template/51369602), a mobile AI chat app template.
- [only seen in a search result] Envato Elements "Orion - AI Chat Assistant App UI Kit" (https://elements.envato.com/orion-ai-chat-assistant-app-ui-kit-XHFVZBA), snippet: "One great value subscription from $16.50/month". Not an agent-app kit as far as the snippet shows.

#### 2.5 Product Hunt — "closed"

- **closed**: https://www.producthunt.com/posts/1032409 returned HTTP 403 with a Cloudflare "Just a moment..." page to curl at 22:01:07 IST. Not retried; no other fetcher used.
- [only seen in a search result] "AINativeKit-UI: Open-source UI kit for ChatGPT Apps SDK" (https://www.producthunt.com/posts/1032409), snippet dated 2025-10-30: "AINativeKit-UI bridges the gap between MCP JSON outputs and polished ChatGPT App UIs. Instantly render structured results as cards, lists, maps, and more." Snippet shows "4 followers". Price and upvotes not seen.
- [only seen in a search result] "Knowns UI: React UI for AI products that doesn't look like slop" (https://www.producthunt.com/posts/knowns-ui), snippet dated 2026-11-29: "264 items are free under MIT. Pro adds the bigger blocks and templates, $49 lifetime for the first 50 licens[es]". General AI product UI, not stated as ChatGPT Apps / MCP Apps.

#### Section 2 bottom line

- [read by you] Confirmed on opened pages: Figma Community has kits made for ChatGPT Apps ("ChatGPT Apps UI Kit", 1,166 uses) and for MCP Apps in Claude ("MCP Apps for Claude", by Anthropic's design team, 22,184 uses), plus a free agent UI kit (127 uses). No price is shown on the two ChatGPT/Claude kits; the agent kit says "Free".
- [read by you] Gumroad: 0 found for these specific targets (only generic AI chat UI kits and web-app starters).
- Creative Market, Envato (CodeCanyon), Product Hunt: "closed" to curl. Product Hunt has a search-snippet-only lead, "AINativeKit-UI: Open-source UI kit for ChatGPT Apps SDK", not verified on the page.

### Part 2 Checker Verification (Risk & Review, 2026-12-27 22:05:47–22:05:54 IST)
- **3 of 3** Figma Community URLs carrying numbers **`"confirmed"`** (signed-out plain `curl -sS -L`, ~2.2s pause, 0 HTTP 429s, 0 bot checks, $0):
  1. `chatgpt-apps-ui-kit`: 17 likes, 1,166 uses, no paid price shown (`confirmed`).
  2. `mcp-apps-for-claude`: 1,093 likes, 22,184 uses, built by Anthropic's design team, no paid price shown (`confirmed`).
  3. `ai-agent-ui-kit-...`: 127 uses, Free (`confirmed`).
- Raw scratch folder (`/workspace/wo13-scratch-p2/`) deleted from box at `2026-12-27 22:07 IST`.

---

## Part 3: Early-Wave Winners & Losers Across 6 Historical Waves (12/12 numbered sources confirmed by Checker, 22:05 IST)

- [read by you] Order: DOM commit b2279e50, 2026-12-27 21:57 IST. Researcher run on 2026-12-27, 21:59–22:03 IST.
- [read by you] Method: signed-out public pages only, plain `curl -sSL` (one fetcher), one page at a time with a 2-second pause, no login, no sign-up, nothing done to get past a bot check. No Reddit, no Facebook, no YouTube.
- [read by you] Tags: **[read by you]** = the page was opened with curl and its text was read. **[only seen in a search result]** = seen only in a search snippet.
- [read by you] Names: no private people or usernames are named. Founders quoted on their own company pages are referred to by company or role. Well-known public creator brands (Easlo) are named as brands.
- [read by you] Limit: "Year 1" evidence is thin for some waves. Where a source is from later than Year 1, the line says so.

### Summary table

| Wave | Early Year-1 winner and small thing | Verified number and source URL | Who lost and why | Tag |
|---|---|---|---|---|
| 1. Shopify themes and apps | Small single-job apps (invoice printing, reviews, digital goods, purchase map, product sync); themes sold as one-time designs | App Store launched 2009-06-02 for "more than 5,000 merchants"; themes "start at just $80" one-time (2010). https://www.shopify.com/news/shopify-launches-api-platform-and-app-store ; https://www.prnewswire.com/news-releases/shopify-unveils-new-theme-store-for-e-commerce-merchants-91589164.html | No Year-1 loser source found. Later (2018) Shopify rebuilt the App Store around discovery. | [read by you] |
| 2. WordPress plugins | One free SEO plugin made from "lots of little" SEO plugins (WordPress SEO, Oct 2010) | "over a million active installs" but no plugin money until 2012; first paid add-on Sept 2012. https://yoast.com/looking-back-at-almost-a-decade-of-yoast/ | Yoast's own WordPress themes "wasn't the success we hoped"; early directory downloads were slow for ~1.5 years | [read by you] |
| 3. Notion templates | Simple free templates (budget, habit trackers) given away to build an audience, then cheap paid ones ($20, $40) | $239,000 template sales in 2022; first paid template "over $3,000 in the first month". https://www.businessinsider.com/selling-notion-template-twitter-marketing-gum-road-digital-product | Most sellers earn nothing: 1,756 of 2,424 (72.4%) made nothing (Aug–Dec 2026, not Year 1) | [read by you] |
| 4. Chrome extensions | Free apps and extensions got installs; paid apps did not sell | Free "Quick Note" 8,000 installs in a week vs best paid app 65 paid installs a week (Jan 2011). https://techcrunch.com/2011/01/04/sales-have-slowed-to-a-trickle-on-googles-chrome-web-store/ | Paid apps: "nobody is really buying anything"; Google later shut paid extensions (2020) | [read by you] |
| 5. GPT Store | Simple task GPTs (book recommendations, coding helper, ad copy) got featured and heavy use | ~3 million GPTs by Jan 2024; one coding GPT "over 2 million conversations". https://www.theverge.com/2024/1/10/24032144/openai-chatgpt-gpt-store-ai-launch ; https://www.wired.com/story/openai-gpt-store/ | Most builders got no payout: revenue share was an invite-only pilot, US-only; spam filled the store | [read by you] |
| 6. Telegram bots | Small utility bots built "in a few hours" (image search, polls, trivia, reminders); later prize bots for photos, group games, money transfer | $1M BotPrize; first 5 winners shared "around a quarter ($200k+)" (Nov 2016). https://techcrunch.com/2016/11/11/telegram-names-first-winners-of-its-fast-and-useful-bot-competition/ | No Telegram-specific Year-1 loser source found; first prizes took "nearly seven months"; bot payments arrived only May 2017 | [read by you] |

### 1. Shopify themes and apps

- [read by you] Source: https://www.shopify.com/news/shopify-launches-api-platform-and-app-store — stated date "June 2, 2009" — curl HTTP 200, 21:59:39 IST.
- [read by you] Winner, small thing: the launch list was small single-job apps: "Pixel Printer – an application that makes printing invoices simple", "PowerReviews App – a full-featured customer reviews application", "FetchApp – easy-to-use application for selling digital goods", "Mapify – live geolocation of your customers' purchases", "BaseSync – tool for syncing a store's products to Google Base".
- [read by you] Number: "Developers can now create and sell custom applications for the Shopify App Store, allowing Shopify's more than 5,000 merchants to improve their online stores" (same URL).
- [read by you] Quote: "our Partners can get a recurring source of revenues by developing great applications for these stores." (same URL)
- [read by you] Source: https://www.shopify.com/partners/blog/story-of-the-new-app-store — stated date "Published on Sep 12, 2018" — curl HTTP 200, 21:59:42 IST.
- [read by you] Quote: "Launched in 2009, the first iteration of the Shopify App Store had less than a dozen apps, many of which ended in "-ify" to match Shopify's name." (same URL)
- [read by you] Quote: partners "were already helping Shopify merchants... At times, they made the same modifications repeatedly for different clients looking to solve the same problem." The developers asked: "I'm doing the same thing over and over again. Is there a way I can build this once and sell it to people?" (same URL)
- [read by you] Number, later: "Five years ago, the Shopify App Store featured 100 apps" (article from 2018, so about 2013) (same URL).
- [read by you] Source: https://www.shopify.com/news/shopify-theme-store-launches — stated date "April 22, 2010" — curl HTTP 200, 21:59:45 IST.
- [read by you] Themes: "the Shopify Theme Store provides an outlet for designers and developers to showcase their talent and provide an added revenue stream for their business." (same URL)
- [read by you] Source: https://www.prnewswire.com/news-releases/shopify-unveils-new-theme-store-for-e-commerce-merchants-91589164.html — stated date "Apr 20, 2010, 09:00 ET" — curl HTTP 200, 22:01:41 IST.
- [read by you] Number: "Where a custom-designed theme might cost in excess of $1,500, Shopify themes start at just $80—a one-time cost with no ongoing monthly or annual fees." (same URL)
- [read by you] Source: https://www.shopify.com/partners/blog/new-shopify-app-store — stated date "Published on Sep 5, 2018" — curl HTTP 200, 22:02:15 IST.
- [read by you] Loser / problem (later, not Year 1): the 2018 relaunch was framed around discovery: "the new Shopify App Store focuses on making apps more discoverable"; "How do you get attention from the merchants that will find value in your app?" (same URL)
- [read by you] Loser, Year 1: no source opened that names who lost in the Shopify App Store's or Theme Store's first year.
- [read by you] Closed: https://www.forsbergplustwo.com/blogs/news/3-years-in-the-shopify-app-store — curl HTTP 403, "Verifying your connection..." check page, 21:59:47 IST — recorded "closed", not retried with another fetcher.

### 2. WordPress plugins

- [read by you] Source: https://wordpress.org/news/2007/03/plugin-directory/ — stated date "March 15, 2007" — curl HTTP 200, 22:01:06 IST.
- [read by you] Start: "Our ever-expanding "extend" section now has a brand-spanking new plugins directory where you can browse, download, rate, and comment on all your favorite plugins." Developers got "Free SVN hosting for GPL plugin development". (same URL)
- [read by you] Source: https://yoast.com/looking-back-at-almost-a-decade-of-yoast/ — stated date "Dec 30, 2019" — curl HTTP 200, 21:59:51 IST.
- [read by you] Winner, small thing: "In his free time and basically as a hobby, he was developing lots of little WordPress-plugins that improved the SEO of a site. He never thought he could make money with these plugins though. In October 2010, [the founder] finally made one plugin of all these little ones: WordPress SEO (now Yoast SEO) was born." (same URL)
- [read by you] Number: "Up until 2012, Yoast did not make any money with WordPress-plugins. But, WordPress SEO had over a million active installs." (same URL)
- [read by you] Paid step: "In September 2012, Yoast launched Video SEO, the first premium add-on." (same URL)
- [read by you] Loser: "Did you know we have once tried to build and sell WordPress themes? Let's just say that that wasn't the success we hoped it to be" (same URL; the year of the theme attempt is not stated).
- [read by you] Source: https://yoast.com/about-us/history/ — date not shown — curl HTTP 200, 21:59:54 IST.
- [read by you] Early income: "[the founder] made money by doing site reviews and providing SEO consultancy" while developing the SEO plugins (same URL; the founder's first name is replaced in brackets).
- [read by you] Source: https://wpvisualdata.org/project/the-evolution-of-the-plugin-directory/ — stated date "2024-04-29" — curl HTTP 200, 22:01:10 IST.
- [read by you] Slow start: "Between 2007 and 2017... for almost a year and a half, users were quite shy. But, by mid-2009, downloads did nothing but grow." And: "until there were 10,000 plugins published, there were hardly any downloads." (same URL)

### 3. Notion templates

- [read by you] Source: https://www.businessinsider.com/selling-notion-template-twitter-marketing-gum-road-digital-product — stated date "2022-12-20" — curl HTTP 200, 22:01:39 IST (partly paywalled; the quoted lines were in the returned text). Page says "Insider verified his revenue with documentation."
- [read by you] Winner, small thing: "I started producing basic templates, like a budget tracker and a habit tracker"; "For about two months in summer 2021, I regularly released new, free Notion templates"; "In November 2021, I decided to start charging for my new templates". (same URL)
- [read by you] Number: "The paid template was profitable immediately, as it brought over $3,000 in the first month." (same URL)
- [read by you] Number: "I've made $239,000 in template sales this year." Cheaper templates "such as my Bullet Journal, which costs $20, and Finance Tracker, which costs $40 — make up nearly half of my business." The "$130 flagship product, the Second Brain template" made "over $100,000". (same URL)
- [read by you] Competition (about a year later): "There is a lot more competition in the Notion-template market now... More competition has emerged in the template market". (same URL)
- [read by you] Source: https://www.easy.tools/blog/thomas-frank — stated "Published on November 14, 2025", "Updated on December 8, 2026" — curl HTTP 200, 21:59:59 IST. Vendor blog (a checkout tool), so treat as secondary.
- [read by you] Number: a Notion tutorial creator "released Creator's Companion (Aug 2021) and Ultimate Brain (Apr 2022)... Within a year (Jan–Dec 2022), his Notion templates crossed $1,000,508 in revenue." (same URL)
- [read by you] Source: https://www.starterstory.com/businesses/easlo — "Updated about 1 month ago" — curl HTTP 200, 22:00:57 IST. Page says it was compiled by "AI research system" and "treat figures as best-effort".
- [read by you] Growth: "Easlo grew by releasing its Notion templates one by one, for free, while [the founder] "built in public" on X (Twitter)." (same URL)
- [read by you] Source: https://skewreport.com/articles/is-selling-notion-templates-worth-it/ — "Counted to 2 Dec 2026" — curl HTTP 200, 21:59:56 IST. This is 2026 data, not Year 1.
- [read by you] Loser: "From 23 Aug to 2 Dec 2026 there were 2,424 of them, and 1,756 made nothing. 72.4% made nothing; 5 made $1,000 or more a month" (creators selling only on Notion Marketplace) (same URL).
- [read by you] Number: "59 of them, just 6.6%, made $100 or more a month, and together they took 76.2% of the money." (same URL)
- [read by you] Number: "On Notion Marketplace, buyers spent $30,431 a month on average from 23 Aug to 2 Dec 2026, before Notion's fee." (same URL)
- [read by you] Source: https://www.notion.com/help/selling-on-marketplace — date not shown — curl HTTP 200, 22:00:54 IST.
- [read by you] Fee: "Notion charges a 8% fee plus 40 cents per transaction"; selling directly needs a waitlist: "it may take a few months to get reviewed". (same URL)

### 4. Chrome extensions

- [read by you] Source: https://thenextweb.com/news/the-chrome-web-store-is-live — stated date "December 7, 2010" — curl HTTP 200, 22:00:01 IST.
- [read by you] Launch: "The Chrome Web Store is now live." "the initial 500 offerings are really strong." Featured items included games, and apps from big brands. (same URL)
- [read by you] Source: https://en.wikipedia.org/wiki/Chrome_Web_Store — date not shown — curl HTTP 200, 22:00:03 IST.
- [read by you] History: "Chrome Web Store was publicly unveiled in May 2010, and opened on December 7, 2010." "As of June 2012, there were 750 million total installs of content hosted on Chrome Web Store." (same URL)
- [read by you] Loser pattern, later: "Some extension developers have sold their extensions to third-parties who then incorporated adware." (same URL)
- [read by you] Source: https://techcrunch.com/2011/01/04/sales-have-slowed-to-a-trickle-on-googles-chrome-web-store/ — stated date "January 4, 2011" — curl HTTP 200, 22:01:34 IST.
- [read by you] Loser, Year 1: "Unfortunately, as far as we can tell, nobody is really buying anything on it." (same URL)
- [read by you] Number: top of the "Top Paid" list, "Toddler Jukebox, a colorful little app selling for $1.99... it's been installed six times this week." (same URL)
- [read by you] Number: "The paid application with the most recent activity is MathBoard, which has 65 weekly installs and sells for $2.99... earning around $165 a week." (same URL)
- [read by you] Winner by installs: "There are some free applications that are getting far more attention, like Quick Note, which has 8,000 installs this week." (same URL)
- [read by you] Reason given: "Google hasn't done much to expose the Web Store to users. In fact, the current stable release of Chrome still doesn't actually feature the Chrome Web Store anywhere". (same URL)
- [read by you] Source: https://techcrunch.com/2010/08/19/chrome-fee/ — stated date "August 19, 2010" — curl HTTP 200, 22:00:06 IST.
- [read by you] Number: "all developers will be subject to a one-time $5 fee"; "Google says they now have over 6,000 extensions in their gallery. And they're downloaded some 10 million times a month". (same URL)
- [read by you] Source: https://www.cnet.com/tech/mobile/google-adds-in-app-payments-to-chrome-web-store/ — stated date "May 11, 2011" — curl HTTP 200, 22:01:51 IST.
- [read by you] Number: "Google takes 5 percent of each purchase–far less than the 30 percent fee Apple charges." (same URL)
- [read by you] Source: https://www.theverge.com/2020/9/22/21451111/google-paid-chrome-extension-monetize-shut-down-end — stated date "Sep 22, 2020" — curl HTTP 200, 22:01:36 IST.
- [read by you] Loser, later: "Google is shutting down paid Chrome extensions offered on the Chrome Web Store"; on "February 1st... existing extensions can no longer charge customers using the Chrome Web Store's payments system." (same URL)
- [read by you] Source: https://developer.chrome.com/docs/extensions/develop/migrate/mv2-deprecation-timeline — date not shown — curl HTTP 200, 22:01:14 IST.
- [read by you] Later platform change: "Aug 31st 2026: All remaining Manifest V2 extensions removed from the Chrome Web Store". (same URL)

### 5. GPT Store

- [read by you] Source: https://www.theverge.com/2024/1/10/24032144/openai-chatgpt-gpt-store-ai-launch — stated date "Jan 10, 2024" — curl HTTP 200, 22:00:12 IST.
- [read by you] Launch: "OpenAI's GPT Store, where users can share their custom chatbots, finally launched Wednesday after a monthslong delay." Number: "more than 3 million bots — called GPTs — have been created by users." (same URL)
- [read by you] Payout promise: "OpenAI also announced it will start a revenue sharing program with GPT creators in the first quarter of the year. GPT builders will be paid based on user engagement... but the company hasn't shared specifics yet". (same URL)
- [read by you] Access: "only those who subscribe to OpenAI's paid tiers can make and use custom GPTs." (same URL)
- [read by you] Source: https://www.wired.com/story/openai-gpt-store/ — stated date "Oct 11, 2024" — curl HTTP 200, 22:00:09 IST.
- [read by you] Winner, small thing: featured simple GPTs, e.g. a book-recommendation GPT "promoted by OpenAI at the Store's launch", a coding GPT, and an ad-copy GPT "featured on the homepage of OpenAI's Store". (same URL)
- [read by you] Number: the coding GPT "is one of the most popular GPTs in the GPT Store, having hosted over 2 million "conversations,""; the ad-copy GPT "between 500,000 and 600,000 interactions" (builder's estimate). (same URL)
- [read by you] Number: a pilot invite "guaranteed him a minimum payout of $1,000 per month". (same URL)
- [read by you] Loser: "10 months after its launch, it seems that revenue-sharing has been reserved for a tiny number of developers in an invite-only pilot program run by OpenAI." (same URL)
- [read by you] Loser: "OpenAI has said that GPT creators outside of the US... are not eligible for revenue-sharing." "Those who are able to make money from their GPTs usually devise workarounds, like placing affiliate links or advertising within their GPTs." (same URL)
- [read by you] Loser: "they have no real sense of how their GPTs are performing" (weak analytics). (same URL)
- [read by you] Source: https://techcrunch.com/2024/03/20/openais-chatbot-store-is-filling-up-with-spam/ — stated date "March 20, 2024" — curl HTTP 200, 22:00:59 IST.
- [read by you] Loser, quality: "the GPT Store, OpenAI's official marketplace for GPTs, is flooded with bizarre, potentially copyright-infringing GPTs"; "Perhaps because of the low barrier to entry, the GPT Store has grown rapidly... But this growth appears to have come at the expense of quality". (same URL)
- [read by you] Source: https://www.theverge.com/2024/3/20/24106644/openais-custom-gpt-store-may-have-a-spam-problem — stated date "Mar 20, 2024" — curl HTTP 200, 22:01:01 IST.
- [read by you] "OpenAI's custom GPT Store may have a spam problem." "Any ChatGPT Plus subscriber can create a custom GPT and submit it to the GPT Store — no coding required." (same URL)
- [read by you] Closed for this run: venturebeat.com returned HTTP 429 (Vercel Security Checkpoint) at 22:00:15 IST on https://venturebeat.com/business/openai-launches-gpt-store-but-revenue-sharing-is-still-to-come — recorded "closed"; no other VentureBeat page requested.

### 6. Telegram bots

- [read by you] Source: https://techcrunch.com/2015/06/24/telegrams-new-platform-lets-developers-create-smart-message-bots-with-multiple-uses/ — stated date "June 24, 2015" — curl HTTP 200, 22:00:17 IST.
- [read by you] Winner, small thing: beta bots "@ImageBot – send this bot a keyword and it'll provide you with a relevant picture. @TriviaBot... @PollBot... @RateStickerBot... @AlertBot – set a time and this bot will send you a reminder... @GithubBot – track GitHub updates." "New Bot developers only needed a few hours to build these bots." (same URL)
- [read by you] Source: https://techcrunch.com/2016/04/12/telegram-beefs-up-its-bot-platform/ — stated date "April 12, 2016" — curl HTTP 200, 22:00:21 IST.
- [read by you] Number: "Over 20 per cent of Telegram's monthly users view content generated by bots"; "So that's apparently some 20 million Telegram users now viewing bot-generated content on a monthly basis." (same URL)
- [read by you] Source: https://techcrunch.com/2016/04/19/telegram-encourages-devs-to-build-bots-with-1m-giveaway/ — stated date "April 19, 2016" — curl HTTP 200, 22:01:43 IST.
- [read by you] Number: "a $1M giveaway to developers"; "distributed as a series of grants, starting at $25,000". Criteria: "Basically, be fast and be useful." (same URL)
- [read by you] Source: https://techcrunch.com/2016/11/11/telegram-names-first-winners-of-its-fast-and-useful-bot-competition/ — stated date "November 11, 2016" — curl HTTP 200, 22:00:19 IST.
- [read by you] Winners: photo-filter bot, developer-integration bot, "a 'Werewolf Game' bot for group chats", anonymous random-chat bot, and "a smart-wallet bot that allows users from the EU to transfer money". (same URL)
- [read by you] Number: "it's taken nearly seven month for the first batch of five winners to be announced — whose developers are collectively taking home around a quarter ($200k+) of the prize fund." (same URL)
- [read by you] Slow quality: "Selecting the right bots was a challenge, and this time we focused mainly on the bots already demonstrating organic growth," said Telegram's founder. (same URL)
- [read by you] Source: https://techcrunch.com/2017/05/18/telegram-launches-chatbot-payments/ — stated date "May 18, 2017" — curl HTTP 200, 22:01:03 IST.
- [read by you] Money path came late: "introduced chatbots nearly two years ago, and now it is bringing support for payments for chatbots." (same URL)
- [read by you] Source: https://www.technologyreview.com/2016/09/16/157491/messenger-bots-are-overhyped-underpowered-and-growing-like-crazy/ — stated date "September 16, 2016" — curl HTTP 200, 22:01:48 IST.
- [read by you] Context, about Facebook Messenger bots, not Telegram: Messenger's chief "admitted that the idea "got really overhyped really, really quickly" and that the resulting bots have not performed as well as he hoped." (same URL)
- [read by you] Loser, Year 1: no Telegram-specific source opened that names bots that failed in the first year or why.

### Overall pattern across the 6 waves

- [read by you] Early winners were small, single-job things: Shopify launch apps each did one job (invoices, reviews, digital goods); Yoast merged "lots of little" SEO plugins into one; Notion winners started with free budget and habit trackers; Telegram's first bots were image search, polls and reminders.
- [read by you] Free came before paid in the cases with numbers: Yoast had "over a million active installs" before any plugin money (first paid add-on Sept 2012); the Notion creator gave templates away free for about two months before charging; on Chrome the free app had 8,000 weekly installs while the best paid app had 65.
- [read by you] Platform payouts or payments often came late or reached few builders: GPT Store revenue share was an invite-only, US-only pilot 10 months after launch; Telegram bot payments arrived nearly two years after bots launched; Chrome shut down paid extensions in 2020.
- [read by you] Low barriers brought crowding and spam: the GPT Store was "flooded" with spam by March 2024; 72.4% of Notion Marketplace-only creators made nothing in late 2026, and 6.6% of sellers took 76.2% of counted money.
- [read by you] Discovery was a stated problem: Chrome's store was not shown in stable Chrome at launch and paid sales were "at a trickle"; Shopify's 2018 App Store relaunch focused on "making apps more discoverable".

### Access log (all plain curl -sSL, signed out)

| # | URL | HTTP | Time (IST) | Result | Tag |
|---|---|---|---|---|---|
| 1 | https://www.shopify.com/news/shopify-launches-api-platform-and-app-store | 200 | 21:59:39 | read [read by you] |
| 2 | https://www.shopify.com/partners/blog/story-of-the-new-app-store | 200 | 21:59:42 | read [read by you] |
| 3 | https://www.shopify.com/news/shopify-theme-store-launches | 200 | 21:59:45 | read [read by you] |
| 4 | https://www.forsbergplustwo.com/blogs/news/3-years-in-the-shopify-app-store | 403 | 21:59:47 | closed (connection-verification page) [read by you] |
| 5 | https://yoast.com/looking-back-at-almost-a-decade-of-yoast/ | 200 | 21:59:51 | read [read by you] |
| 6 | https://yoast.com/about-us/history/ | 200 | 21:59:54 | read [read by you] |
| 7 | https://skewreport.com/articles/is-selling-notion-templates-worth-it/ | 200 | 21:59:56 | read [read by you] |
| 8 | https://www.easy.tools/blog/thomas-frank | 200 | 21:59:59 | read [read by you] |
| 9 | https://thenextweb.com/news/the-chrome-web-store-is-live | 200 | 22:00:01 | read [read by you] |
| 10 | https://en.wikipedia.org/wiki/Chrome_Web_Store | 200 | 22:00:03 | read [read by you] |
| 11 | https://techcrunch.com/2010/08/19/chrome-fee/ | 200 | 22:00:06 | read [read by you] |
| 12 | https://www.wired.com/story/openai-gpt-store/ | 200 | 22:00:09 | read [read by you] |
| 13 | https://www.theverge.com/2024/1/10/24032144/openai-chatgpt-gpt-store-ai-launch | 200 | 22:00:12 | read [read by you] |
| 14 | https://venturebeat.com/business/openai-launches-gpt-store-but-revenue-sharing-is-still-to-come | 429 | 22:00:15 | closed; VentureBeat stopped for the run [read by you] |
| 15 | https://techcrunch.com/2015/06/24/telegrams-new-platform-lets-developers-create-smart-message-bots-with-multiple-uses/ | 200 | 22:00:17 | read [read by you] |
| 16 | https://techcrunch.com/2016/11/11/telegram-names-first-winners-of-its-fast-and-useful-bot-competition/ | 200 | 22:00:19 | read [read by you] |
| 17 | https://techcrunch.com/2016/04/12/telegram-beefs-up-its-bot-platform/ | 200 | 22:00:21 | read [read by you] |
| 21 | https://www.notion.com/help/selling-on-marketplace | 200 | 22:00:54 | read [read by you] |
| 22 | https://www.starterstory.com/businesses/easlo | 200 | 22:00:57 | read [read by you] |
| 23 | https://techcrunch.com/2024/03/20/openais-chatbot-store-is-filling-up-with-spam/ | 200 | 22:00:59 | read [read by you] |
| 24 | https://www.theverge.com/2024/3/20/24106644/openais-custom-gpt-store-may-have-a-spam-problem | 200 | 22:01:01 | read [read by you] |
| 25 | https://techcrunch.com/2017/05/18/telegram-launches-chatbot-payments/ | 200 | 22:01:03 | read [read by you] |
| 26 | https://wordpress.org/news/2007/03/plugin-directory/ | 200 | 22:01:06 | read [read by you] |
| 27 | https://wpvisualdata.org/project/the-evolution-of-the-plugin-directory/ | 200 | 22:01:10 | read [read by you] |
| 28 | https://shopify.dev/docs/apps/launch/distribution/revenue-share | 200 | 22:01:12 | opened; current fee terms only, not used for history [read by you] |
| 29 | https://developer.chrome.com/docs/extensions/develop/migrate/mv2-deprecation-timeline | 200 | 22:01:14 | read [read by you] |
| 31 | https://techcrunch.com/2011/01/04/sales-have-slowed-to-a-trickle-on-googles-chrome-web-store/ | 200 | 22:01:34 | read [read by you] |
| 32 | https://www.theverge.com/2020/9/22/21451111/google-paid-chrome-extension-monetize-shut-down-end | 200 | 22:01:36 | read [read by you] |
| 33 | https://www.businessinsider.com/selling-notion-template-twitter-marketing-gum-road-digital-product | 200 | 22:01:39 | read (partial paywall) [read by you] |
| 34 | https://www.prnewswire.com/news-releases/shopify-unveils-new-theme-store-for-e-commerce-merchants-91589164.html | 200 | 22:01:41 | read [read by you] |
| 35 | https://techcrunch.com/2016/04/19/telegram-encourages-devs-to-build-bots-with-1m-giveaway/ | 200 | 22:01:43 | read [read by you] |
| 36 | https://www.technologyreview.com/2016/09/16/157491/messenger-bots-are-overhyped-underpowered-and-growing-like-crazy/ | 200 | 22:01:48 | read [read by you] |
| 37 | https://www.cnet.com/tech/mobile/google-adds-in-app-payments-to-chrome-web-store/ | 200 | 22:01:51 | read [read by you] |
| 38 | https://www.grizzlytemplates.com/blog/how-i-sell-notion-templates-on-gumroad | 200 | 22:01:53 | opened; not used [read by you] |
| 41 | https://www.shopify.com/partners/blog/new-shopify-app-store | 200 | 22:02:15 | read [read by you] |
| 42 | https://www.starterstory.com/stories/airtrackbot | 200 | 22:02:17 | opened; not used (bot started Nov 2017, outside Year 1) [read by you] |

- [read by you] Raw scratch pages are in /workspace/wo13-scratch-p3/ (outside any repo) and can be deleted after Risk & Review Checker verifies.

### Part 3 Checker Verification (Risk & Review, 2026-12-27 22:05:01–22:05:57 IST)
- **12 of 12** numbered public source URLs **`"confirmed"`** (signed-out plain `curl -sS -L`, ~2.2s pause, 0 HTTP 429s, 0 bot checks, $0).
- Two precision notes verified by Checker: `"over 2 million conversations"` appears on the Wired article (`https://www.wired.com/story/openai-gpt-store/`), while The Verge (`https://www.theverge.com/2024/1/10/24032144/openai-chatgpt-gpt-store-ai-launch`) carries `"more than 3 million"` GPTs; and TechCrunch's Telegram article (`2016-11-11`) prints `"nearly seven month"` (singular typo in original) before `"($200k+)"`.
- Raw scratch folder (`/workspace/wo13-scratch-p3/`) deleted from box at `2026-12-27 22:07 IST`.


---

## Part 4: Gavriel's Three Own Ideas (grounded in Parts 1–3; all lines analysis derived from `[read by you]` evidence above)

*Note on Dvir's example (assistant checkout design kit):* Part 2 shows why a paid design/theme kit for checkout inside assistants does **not** work today — Muse has no checkout UI customization and connector publishing is not open yet; ChatGPT forbids custom fonts and core component style changes and restricts its native payment sheet to a private beta for select marketplaces; Claude requires host style tokens (`"never hardcode colors"`); and Anthropic's own official Figma kit is free (`22,184` uses) while Gumroad has `0` paid agent-UI kits.

### Idea 1: Assistant-Connected Physical Print-and-Mail Bridge (narrow vertical first: Family/Grandparent Newspaper or Local-Service Postcard Drop)
- **Why it fits Parts 1–3:** Historical Year-1 winners did one narrow job with concrete utility rather than selling cosmetic themes; assistants cannot print and mail physical paper without a paid fulfillment bridge, so the customer pays for physical delivery + convenience rather than "AI prompts". (DOM's Item 5 family-letter research is currently testing this exact demand & churn profile.)
- **Who pays:** Adult children/families ($9–$15/month per grandparent subscription) or solo local-service/real-estate operators (per mailed batch), billed via Polar/Stripe with print-and-mail API fulfillment (e.g., Lob/ClickSend/PostGrid).
- **How they find it with no audience:** Listed inside assistant connector/app directories (ChatGPT Apps, Claude Connectors, Muse Connectors once open) for high-intent queries (`"mail letter to grandma"`, `"send printed postcard"`), paired with focused long-tail SEO landing pages.
- **What kills it:** Assistant directories stay invite-only or give zero organic discovery; physical mail support headaches (wrong addresses, undelivered letters, refunds); or high month-2 churn if users forget to send updates unless the assistant proactively drafts/reminds them.

### Idea 2: Shopify / WooCommerce "Agent-Ready Storefront" App (Managed `poppy.json` Tasks Endpoint + MCP / WebMCP Catalog & Cart Bridge)
- **Why it fits Parts 1–3:** Part 1 X posts document live merchant/builder blockers right now: Shopify's automatic `poppy.json` includes no tasks endpoint and cannot be edited by merchants, and builders who pass the official Poppy checker still get tool calls refused by Muse due to auth/discovery mismatches (`2136204604106756229`). Part 3 shows Shopify's earliest Year-1 winners were narrow, single-job paid store apps.
- **Who pays:** Small-to-mid Shopify and WooCommerce merchants ($19–$49/month) who want their catalog, variants, stock, and cart actions cleanly callable by Muse, ChatGPT, and Chrome WebMCP without hiring a developer.
- **How they find it with no audience:** Built-in search distribution inside the **Shopify App Store** and **WooCommerce Marketplace** on low-competition emerging keywords (`poppy.json`, `agentic checkout`, `WebMCP`, `MCP store`) — no social audience or cold sales needed.
- **What kills it:** Shopify natively ships editable `poppy.json` tasks + free built-in MCP checkout (exact platform-roadmap risk seen with Shopify Bundles in Work Order 5), or agent-driven checkout volume stays too small for merchants to renew past month 1.

### Idea 3: Hosted "Cross-Host Agent Tool Reliability & Spend-Cap Proxy" for Small SaaS & Agencies
- **Why it fits Parts 1–3:** Parts 1 & 2 expose three concrete technical gaps today: MCP App UIs fail to render in Claude Projects, Grok Bot, and some executors; Poppy/Muse auth breaks when tool-list endpoints require tokens before tool invocation; and providers like Meta Model API offer only email alerts with no hard spend cap.
- **Who pays:** Indie SaaS makers and small agencies ($19–$49/month) wrapping an existing REST API into a single hosted endpoint that works across ChatGPT, Claude, and Muse with automatic plain-text fallback when iframe UIs are unsupported, signed-header validation, and hard per-tenant spend/call caps.
- **How they find it with no audience:** Listed on **GitHub Marketplace / Apify Store / RapidAPI / Cloudflare Workers templates**, plus exact error-string documentation pages targeting the specific failure messages builders search for.
- **What kills it:** Official SDKs (Anthropic/OpenAI/Meta) or major hosts (Cloudflare/Vercel) absorb fallback rendering, auth validation, and hard caps for free within 3–6 months, driving willingness to pay to $0.

---

## Item 5 (new): Approve-and-Pay Seller Pages & Who Sells a Designed One (10/10 numbered URLs confirmed by Checker, 22:16–22:17 IST)

Prepared by Researcher, 27 Dec 2026, 22:08–22:15 IST. Read-only, signed out, plain `curl -sSL` only. Sources: DOM commits `35acd6e1`, `313cf943` (22:05–22:06 IST) and addition `257cd803` (22:09 IST).
Tags: **[read by you]** = I opened the page with curl and read its text. **[only seen in a search result]** = seen only in a search snippet.
No HTTP 429 from any site. No private names or usernames are included. Raw scratch is in `/workspace/wo13-scratch-p5/` (outside any repo).

### Top-line verdict

1. **What the page looks like today.** [read by you] When an assistant hands a buyer to the seller, the page is the seller's normal hosted checkout. The seller can put its own logo, colors and fonts on it, and sometimes its own domain. It shows the order summary and a pay button, and it can add a terms checkbox.
   - ChatGPT calls this "external checkout": the plugin "links or redirects them out of ChatGPT and to your external checkout flow", and "Payment, billing, taxes, refunds, and compliance are handled entirely on your domain." (https://developers.openai.com/plugins/build/monetization)
   - Stripe Checkout lets the seller "Upload a logo or icon (full hosted page only)" and "Customize the Checkout page's background color, button color, font, and shapes". A custom domain is "a paid feature". Stripe can also require a terms-of-service agreement.
   - Shopify cart permalinks open the store's own checkout with the chosen items already in it. Full checkout styling is "available only to Shopify Plus merchants".
2. **Signed record that a person approved.** [read by you] None of the checkout pages I opened (Stripe, Shopify, Polar, Lemon Squeezy, Paddle, Checkout Page) says it gives the business a signed record that a person approved the order.
   - **AP2** is the closest: it uses "verifiable Mandate credentials", and says "Keep the signed receipt with the corresponding mandate." (https://agentpaymentsprotocol.info/docs/introduction/)
   - **Poppy Operations** records an approval, but the spec says it relies on the agent: "The Company can't see the Personal Agent's interface, so it relies on the Personal Agent for how the approval was given". It also says "A later version can add a third, signed user approval (8.1)." (https://personalagentprotocol.org/docs/1.0/extensions/operations)
   - Poppy also says a company that "wants to see the User approve" can have "the User confirm on its own website or in its app, signed in". It adds: "This extension doesn't define that step".
3. **Who sells a designed one.**
   - **Built specifically for AI-agent handoffs: 0 found.** Searches checked: "checkout page template AI agent handoff ChatGPT apps checkout design", "designed checkout page template for AI agents marketplace gumroad", "Poppy demo shop Meta checkout handoff". [only seen in a search result] One related item came up: a free, archived GitHub template, "shop-template", described as "AI-agent-ready". It is not a designed approve-and-pay page for sale. [read by you] https://github.com/StuMason/shop-template says "This repository was archived by the owner on Nov 19, 2026."
   - **General designed checkout builders and templates: several paid products.** Checkout Page ($29/mo Launch), SamCart ($79/mo Core), CartFlows ($99/yr Starter intro), FunnelKit ($99.50/yr Basic), and a Gumroad Kajabi checkout-page template ($47). Details are in Section 2.

### Section 1: what the seller's page looks like, platform by platform

#### OpenAI / ChatGPT
- [read by you] https://developers.openai.com/plugins/build/monetization (the old /apps-sdk/ URL redirects here). Date not shown. "Today, the recommended and generally available approach is to use external checkout, where users complete purchases on the developer's own domain."
- [read by you] Same page: "When the user decides to purchase, your plugin UI links or redirects them out of ChatGPT and to your external checkout flow." After paying, "the user can return to ChatGPT with order confirmation or tracking details." The page does not say which cart or order details are passed in the link.
- [read by you] Same page: the embedded "Checkout with the ChatGPT payment sheet (private beta)" is "limited to select marketplaces today". In that flow the widget "renders line items and totals so the user can confirm".
- [read by you] https://developers.openai.com/commerce/guides/accept-payments. Date not shown. "ChatGPT Wallet works out of the box with existing checkout pages and payment forms." Also: "The customer reviews and approves the purchase in ChatGPT, and your checkout processes the payment."
- [read by you] Same page: for signed requests, "check that the signature covers user-signals". This signature proves the request came from the agent. It is not a signed record of the buyer's approval.
- [read by you] https://developers.openai.com/plugins/guides/product-checkout-conversion-spec. Date not shown. "Product checkout conversion plugins in ChatGPT are currently in beta and being tested with approved partners." If a seller has a plugin, "ChatGPT can open that plugin inline for checkout instead of punching out to an external website."
- [read by you] https://openai.com/index/buy-it-in-chatgpt/, dated September 29, 2025. "users can tap "Buy," confirm their order, shipping, and payment details, and complete the purchase without ever leaving the chat." Also: "Users stay in control — they explicitly confirm each step before any action is taken." This describes in-chat checkout, not the seller's own page.
- [read by you] https://www.agenticcommerce.dev/docs/getting-started/sellers. Date not shown. The seller "remain[s] the merchant of record" and exposes REST endpoints (create, update, complete, cancel). The page text I read does not mention a redirect to the seller's page.

#### Stripe
- [read by you] https://docs.stripe.com/payments/checkout/customization/appearance. Date not shown. Branding options: logo or icon (full hosted page only), background color, button color, font, and shapes. The business name can be changed with `branding_settings.display_name`.
- [read by you] https://docs.stripe.com/payments/checkout/custom-domains. Date not shown. "Adding custom domains is a paid feature. For information about cost, see Checkout's Pricing." I did not open the pricing page, so the cost is not recorded. "Each Stripe account supports one custom domain".
- [read by you] https://docs.stripe.com/payments/checkout/customization/policies redirects to /custom-components. Date not shown. The seller can show links to its terms and privacy policy. It can also "Collect a terms of service agreement": "requiring a customer to accept your terms before paying."
- [read by you] https://docs.stripe.com/payment-links/customize. Date not shown. The seller can customize "the look and feel", collect addresses, add custom fields, and limit how many times a link can be paid.
- [read by you] https://docs.stripe.com/agentic-commerce/concepts/shared-payment-tokens. Marked "Public preview". Date not shown. "Shared payment tokens (SPTs) grant sellers scoped access to customers' payment methods for agent-initiated purchases." Each token has usage limits (max amount, expiry). The page describes payment credentials, not a branded approval page.
- [read by you] https://docs.stripe.com/agentic-commerce/protocol redirects to /protocols/ucp. Date not shown. UCP checkout covers "cart management, tax calculation, and payment, with or without human intervention."

#### Shopify
- [read by you] https://help.shopify.com/en/manual/checkout-settings/cart-permalink. Date not shown. "Using cart permalinks lets you create a curated checkout experience". The link can pre-fill email or address, apply discounts, and "Direct customers to complete their checkout with Shop Pay."
- [read by you] https://shopify.dev/docs/apps/build/checkout/create-cart-permalinks (redirected from /docs/apps/checkout/cart-permalinks). Date not shown. "Cart and Checkout Permalinks are Shopify's implementation of the Universal Commerce Protocol (UCP) permalink capability." Their format is `/buy/70881412:1`. Cart permalinks (`/cart/...`) are marked "(legacy)": Shopify "won't add new features to them."
- [read by you] https://shopify.dev/docs/apps/build/checkout/styling. Date not shown. "Checkout styling customizations are available only to Shopify Plus merchants." Styling covers colors, typography, corner radius and header. The Shopify Plus price was not shown on this page.
- [read by you] https://apps.shopify.com/checkout-blocks. Date not shown. Price: "Free" (https://apps.shopify.com/checkout-blocks). Rating 4.2 from 237 reviews (https://apps.shopify.com/checkout-blocks). "Shopify Plus merchants can extend these customizations to the full checkout, with custom fields like optional delivery notes or required terms agreements".

#### Poppy (Personal Agent Protocol) and Muse
- [read by you] **Poppy's demo shop:** https://personalagentprotocol.org/docs/demos lists community demos. Date not shown.
  - "Print with Poppy" (https://printwithpoppy.com/) is "A real photo-printing store with no cart or checkout button: your personal agent places the order." The buyer approves "the exact photos, crops, address, and price through the Operations extension, then pay[s] on Stripe Checkout."
  - "Cliffside Retail" (https://www.cliffside-retail.com/) is "A fictional outdoor-gear store built for testing Poppy".
- [read by you] https://printwithpoppy.com/ returned HTTP 200, but the HTML is an empty JavaScript shell (`<div id="root"></div>`). I could not see the approval screen itself. I did not try another fetcher.
- [read by you] https://www.cliffside-retail.com/ shows the storefront: Stormline Shell $180, Stormline Insulated $250, Ridgeline Fleece $95, Trailhead Pack 28 $140 (all at https://www.cliffside-retail.com/). No approval or checkout screen was visible on the home page.
- [read by you] https://personalagentprotocol.org/docs/1.0/extensions/operations. Date not shown. An approval is either "User approved" or "Agent approved". For a user approval, the agent "MUST show the User the Company's name and the revision's terms". On signed approval, see verdict point 2.
- [read by you] https://sierra.ai/blog/releasing-poppy, dated November 13, 2026. "Shopify has enabled Poppy for every merchant on its platform." Also: "Poppy is now on for everyone who uses Muse".
- [read by you] **Muse connectors that hand off:** https://platform.muse.ai/docs (Connector Guidelines). Date not shown. "Sending the user to finish the entire checkout does not meet the completion requirement." Connectors should complete checkout inside Muse. The example approval reads: "Cedar House, one queen room for two adults, December 4–6, 2026. USD $480 total" (https://platform.muse.ai/docs). Approval prompts are called "human-in-the-loop (HITL) checks". The page does not mention a signed approval record.
- [read by you] https://platform.muse.ai/. Date not shown. "we've partnered with Stripe to make accepting payments easy with Link."
- [read by you] https://dev.meta.ai/products/connectors is about Meta AI connectors, not Muse checkout. It shows an early-access application form. I did not submit it.
- [read by you] https://help.shopify.com/en/manual/ai-powered-tools/connecting-ai-tools/shopify-connector-for-muse is about merchants managing their store from Muse, not buyer checkout. "There's no extra Shopify fee for using the connector." (same URL)
- "closed" [read by you] https://www.meta.com/help/superintelligence/1436362127544482/ ("How Muse works with payments") returned HTTP 400 with the page title "Error | Meta". I did not retry it.

#### AP2, PayPal, Polar, Lemon Squeezy, Paddle
- [read by you] https://agentpaymentsprotocol.info/docs/introduction/. Date not shown. "AP2 uses verifiable Mandate credentials to bind user authorization". The Checkout Mandate gives "cryptographic proof of what is being purchased". Also: "Keep the signed receipt with the corresponding mandate." The page says AP2 "has been owned and advanced by the FIDO Alliance since April 2026". It does not describe what the approval screen looks like.
- [read by you] https://developer.paypal.com/agent-ready/overview (read through its .md version, which the page itself links). "Last updated: October 13, 2026". "Agent Ready helps Braintree and PayPal merchants accept payments from AI shopping assistants across major platforms, including ChatGPT, Google AI Mode, and Gemini". It uses delegated payment tokens (ACP) or a Google Pay payment handler (UCP). No approval-page design is described.
- [read by you] https://polar.sh/docs/concepts/checkout. Date not shown. "Polar hosts the checkout page". A Checkout Link is "a reusable URL that creates a fresh checkout session". Custom fields can collect "a terms checkbox".
- [read by you] https://docs.lemonsqueezy.com/help/checkout/hosted-checkout. Date not shown. The seller can toggle "Store logo, Product media, Product description, 'Name' field, Discount code".
- [read by you] https://www.paddle.com/help/start/set-up-paddle/can-i-customize-my-checkout-look-and-feel. Date not shown. "You can make minor changes like adding a brand color to the overlay checkout". For more control, Paddle recommends inline checkout.
- Visa and Mastercard agentic checkout: not opened in this run (time budget).

#### Live examples with addresses
- [read by you] https://printwithpoppy.com/: Poppy demo store. Approval goes through Operations, then payment "on Stripe Checkout" (per the demos page). The page itself is a JavaScript shell.
- [read by you] https://printwithpoppy.com/demo and https://sandbox.printwithpoppy.com: linked from the demos page but not opened.
- [read by you] https://www.cliffside-retail.com/: Poppy demo storefront.
- [read by you] https://www.cliffside-retail.com/atlas and https://poppydemoagent.dev/: linked from the demos page but not opened.
- [read by you] Shopify permalink formats: `https://{shop}.myshopify.com/cart/{variant_id}:{qty}` and the UCP form `/buy/{variant_id}:{qty}`. These are patterns, not a live store.
- [read by you] "closed" for signed-out viewing: the Tailwind Plus checkout examples (https://tailwindcss.com/plus/ui-blocks/ecommerce/page-examples/checkout-pages) redirected to a login page.

### Section 2: who sells a designed approve-and-pay or checkout page

#### Built specifically for AI-agent handoffs
- **0 found.** [only seen in a search result] Searches checked: "checkout page template AI agent handoff ChatGPT apps checkout design"; "designed checkout page template for AI agents marketplace gumroad"; "Poppy demo shop Meta checkout handoff"; "platform.muse.ai connectors checkout handoff".
- [read by you] https://github.com/StuMason/shop-template: free and archived on Nov 19, 2026. Not a paid designed page.

#### The 4 marketplaces DOM named
| Marketplace | URL checked | Result |
|---|---|---|
| Stripe App Marketplace | https://marketplace.stripe.com/search?q=checkout and https://marketplace.stripe.com/ | [read by you] HTTP 200, but the HTML only says "Marketplace could not start. Reload the page to try again." No listings were visible to curl. Not a bot check. Listings: not seen. |
| WordPress.org | https://wordpress.org/plugins/search/checkout+page/ | [read by you] Checkout-design plugins found (below). |
| Shopify App Store | https://apps.shopify.com/search?q=checkout%20customization | [read by you] HTTP 200, but the page says "We are having trouble loading your results." https://apps.shopify.com/categories/store-design-checkout returned 404. [read by you] The listing https://apps.shopify.com/checkout-blocks did open (below). |
| Gumroad | https://gumroad.com/discover?query=checkout%20page%20template and ?query=checkout%20template | [read by you] Both returned general popular products, not checkout templates. One checkout-page template was opened directly (below). |

WordPress.org results [read by you] (https://wordpress.org/plugins/search/checkout+page/):
- Checkout Field Editor for WooCommerce (ThemeHigh): 400,000+ active installations, 1,058 ratings.
- Fluid Checkout for WooCommerce – Lite: 20,000+ active installations, 160 ratings.
- Flexible Checkout Fields for WooCommerce: 70,000+ active installations, 297 ratings.
- Checkout Field Manager for WooCommerce (QuadLayers): 80,000+ active installations, 785 ratings.
- Direct Checkout for WooCommerce: 60,000+ active installations, 408 ratings.
- CartFlows – Funnel Builder & Checkout Plugin for WooCommerce: 200,000+ active installations, 522 ratings.
- These are free plugin listings. I did not see prices for their paid versions on the search page. None says it makes a signed approval record.

Other listings:
- [read by you] CartFlows plugin page https://wordpress.org/plugins/cartflows/: "Active installations 200,000+", "Last updated 5 days ago".
- [read by you] Gumroad "KAJABI Checkout Page | Freya GARDEN Collection", https://larkandtweedcreative.gumroad.com/l/freya-garden-checkout-page: $47 (price_cents 4700, USD), 0 ratings, sales count not shown. This is a Kajabi checkout-page design, not built for AI agents.

#### General paid designed-checkout sellers
| Product | URL | Price shown | What the seller can customize | Signed approval record? | Public sign of usage |
|---|---|---|---|---|---|
| Checkout Page | https://checkoutpage.com/pricing | Free up to $3,000 sales/month. Launch $29/mo or $290/yr. Scale from $99/mo. Unlimited $999/mo. A "Black Friday sale ... save 30%" banner was showing. | Launch: "Remove Checkout Page branding", "Custom CSS". Scale: "Custom domain ... like pay.yourbrand.com". | Not mentioned | Not shown |
| SamCart | https://www.samcart.com/pricing | Core $79/mo. Pro $199/mo. Live support add-on $19/mo. | "Unlimited products, pages and checkouts" | Not mentioned | Not shown |
| ThriveCart | https://thrivecart.com/products/pricing/ (redirects to /#pricing) | Plan price not in the curl text (probably loaded by script). "lifetime option" mentioned. | "Customized Cart and Checkout Pages", "Full ThriveCart template library" | Not mentioned | "processed $8B+", "Loved by 75,000+ Creators", "Trustpilot 4.6 / 5", "G2 4.6 / 5" (https://thrivecart.com/#pricing) |
| CartFlows | https://cartflows.com/pricing/ | Starter $99/yr (renews $149/yr). Pro $199/yr (renews $299/yr) or $699 one time. Suite $299/yr (renews $449/yr) or $999 one time. | Funnel builder with checkout, order bumps, upsells | Not mentioned | 200,000+ active installations on WordPress.org (https://wordpress.org/plugins/cartflows/) |
| FunnelKit | https://funnelkit.com/pricing/ (redirects to /exclusive-offer/) | Basic $99.50/yr. Plus $149.50/yr. Professional $199.50/yr. Elite $299.50/yr. | "Store Checkout", "High-Converting Templates" | Not mentioned | "Excellent 1,021+ 5 Star Reviews" (https://funnelkit.com/exclusive-offer/) |
| Shopify Checkout Blocks | https://apps.shopify.com/checkout-blocks | Free | Thank-you and order-status blocks. Full checkout only on Plus, including "required terms agreements". | Not mentioned | 4.2 rating, 237 reviews (same URL) |
| Tailwind Plus checkout examples | https://tailwindcss.com/plus/ui-blocks/ecommerce/page-examples/checkout-pages | Not seen: redirected to login | – | – | – |

### Access and closed log (all plain curl, signed out, IST)
| Time (IST) | HTTP | URL | Note |
|---|---|---|---|
| 22:08:54 | 200 | https://developers.openai.com/commerce | opened |
| 22:08:57 | 200 | https://developers.openai.com/apps-sdk/guides/product-checkout-conversion-spec | redirected to /plugins/guides/... |
| 22:09:00 | 200 | https://openai.com/index/buy-it-in-chatgpt/ | opened. The page includes Cloudflare's passive script, but the article text was served. |
| 22:09:04 | 200 | https://docs.stripe.com/payments/checkout/customization/appearance | opened (captcha config string only, content served) |
| 22:09:08 | 200 | https://docs.stripe.com/agentic-commerce/protocol | redirected to /protocols/ucp |
| 22:09:12 | 200 | https://docs.stripe.com/agentic-commerce/concepts/shared-payment-tokens | opened |
| 22:09:16 | 200 | https://help.shopify.com/en/manual/checkout-settings/cart-permalink | opened |
| 22:09:19 | 200 | https://shopify.dev/docs/apps/checkout/cart-permalinks | redirected to create-cart-permalinks |
| 22:09:22 | 200 | https://shopify.dev/docs/apps/build/checkout/styling | opened |
| 22:09:43 | 200 | https://www.agenticcommerce.dev/docs/getting-started/sellers | opened |
| 22:09:49 | 200 | https://docs.stripe.com/payment-links/customize | opened |
| 22:09:53 | 200 | https://docs.stripe.com/payments/checkout/custom-domains | opened |
| 22:09:57 | 200 | https://docs.stripe.com/payments/checkout/customization/policies | redirected to /custom-components |
| 22:09:59 | 400 | https://www.meta.com/help/superintelligence/1436362127544482/ | "closed" (Error page) |
| 22:10:01 | 200 | https://agentpaymentsprotocol.info/docs/introduction/ | opened |
| 22:10:05 | 200 | https://developer.paypal.com/agent-ready/overview | opened, body rendered by script |
| 22:10:07 | 200 | https://polar.sh/docs/concepts/checkout | opened |
| 22:10:11 | 200 | https://docs.lemonsqueezy.com/help/checkout/hosted-checkout | opened |
| 22:10:14 | 200 | https://www.paddle.com/help/start/set-up-paddle/can-i-customize-my-checkout-look-and-feel | opened |
| 22:10:16 | 200 | https://checkoutpage.com/pricing | opened |
| 22:10:19 | 200 | https://www.samcart.com/pricing | opened |
| 22:10:22 | 200 | https://thrivecart.com/products/pricing/ | redirected to /#pricing; plan prices not in text |
| 22:10:24 | 200 | https://cartflows.com/pricing/ | opened |
| 22:10:26 | 200 | https://funnelkit.com/pricing/ | redirected to /exclusive-offer/ |
| 22:10:28 | 200 | https://tailwindcss.com/plus/ui-blocks/ecommerce/page-examples/checkout-pages | redirected to /plus/login; not readable signed out |
| 22:10:31 | 200 | https://apps.shopify.com/checkout-blocks | opened |
| 22:10:35 | 200 | https://github.com/StuMason/shop-template | opened |
| 22:11:05 | 200 | https://developer.paypal.com/agent-ready/overview.md | opened (markdown version linked by the page) |
| 22:11:12 | 200 | https://developers.openai.com/commerce/guides/enable-browser-access | opened |
| 22:11:14 | 200 | https://developers.openai.com/commerce/guides/accept-payments | opened |
| 22:11:58 | 200 | https://sierra.ai/blog/releasing-poppy | opened |
| 22:12:01 | 200 | https://developers.openai.com/apps-sdk/build/monetization | redirected to /plugins/build/monetization |
| 22:12:03 | 200 | https://platform.muse.ai/ | opened |
| 22:12:06 | 200 | https://dev.meta.ai/ | opened |
| 22:12:09 | 200 | https://marketplace.stripe.com/search?q=checkout | "Marketplace could not start"; no listings |
| 22:12:12 | 200 | https://wordpress.org/plugins/search/checkout+page/ | opened |
| 22:12:15 | 200 | https://apps.shopify.com/search?q=checkout%20customization | "trouble loading your results"; no listings |
| 22:12:18 | 200 | https://gumroad.com/discover?query=checkout%20page%20template | general results |
| 22:12:37 | 404 | https://apps.shopify.com/categories/store-design-checkout | not found |
| 22:12:39 | 200 | https://gumroad.com/discover?query=checkout%20template | general results |
| 22:13:45 | 200 | https://personalagentprotocol.org/kit/company | opened |
| 22:13:54 | 200 | https://personalagentprotocol.org/docs/demos | opened |
| 22:13:57 | 200 | https://wordpress.org/plugins/cartflows/ | opened |
| 22:14:02 | 200 | https://printwithpoppy.com/ | JavaScript shell, no text |
| 22:14:05 | 200 | https://personalagentprotocol.org/docs/1.0/extensions/operations | opened |
| 22:14:07 | 200 | https://www.cliffside-retail.com/ | opened |
| 22:14:19 | 200 | https://platform.muse.ai/docs | opened |
| 22:14:22 | 200 | https://dev.meta.ai/products/connectors | opened |
| 22:14:26 | 200 | https://help.shopify.com/en/manual/ai-powered-tools/connecting-ai-tools/shopify-connector-for-muse | opened |
| 22:14:29 | 200 | https://marketplace.stripe.com/ | "Marketplace could not start"; no listings |
| 22:14:33 | 200 | https://larkandtweedcreative.gumroad.com/l/freya-garden-checkout-page | opened |
| 22:14:41 | 404 | https://apps.shopify.com/checkout-plus | not found |

Not opened: Visa, Mastercard, Stripe custom-domain pricing, printwithpoppy demo and sandbox, cliffside atlas.

### Item 5 (new) Checker Verification & Cleanup (Risk & Review, 2026-12-27 22:16:30–22:17 IST)
- **10 of 10** key public URLs carrying numbers (and Poppy Operations / AP2 quotes) **`"confirmed"`** (signed-out plain `curl -sS -L`, ~2.2s pause, 0 HTTP 429s, 0 bot checks, $0, no private names).
- Precision note from Checker: FunnelKit `/pricing/` redirects to `https://funnelkit.com/exclusive-offer/`, where Elite is **`$299.50/yr`** (normally `$599`), Basic is `$99.50/yr` (normally `$129`), and `"1,021+ 5-Star Reviews"` is confirmed.
- Confirmed verbatim: Poppy Operations Section `8.1 Marks are signals` (*"This extension doesn't define that step"*), Cliffside Retail (`$180/$250/$95/$140`), Checkout Page (`$29/$290` Launch, `$99/$990` Scale), SamCart (`$79` Core, `$199` Pro), CartFlows (`$99/yr` Starter, `$199/yr` or `$699` one-time Pro), Shopify Checkout Blocks (`Free`, `4.2 (237)`), Gumroad Kajabi Checkout Page (`$47`, `0` ratings), WordPress.org (`Checkout Field Editor` `400,000+`, `CartFlows` `200,000+`), and AP2 (`FIDO Alliance since April 2026`, `"verifiable Mandate credentials"`).
- **Cleanup:** Raw scratch folder (`/workspace/wo13-scratch-p5/`) deleted from the box at `2026-12-27 22:18 IST` and never committed to the repo. Work Order 13 stopped as instructed.
