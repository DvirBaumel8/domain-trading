# How people find us (measured 26 Dec 2026)

Dvir's question: how do we reach people, and how do we show up? Status: findings are measured; the new Store titles below are **live since 26 Dec 2026** (his yes), checked on all 8 tools.

## Why the Apify Store does not show us
1. **Search follows lifetime users.** In 12 searches (public Store API, 100 results each) rank correlated with lifetime users at 0.19 to 0.78 (median about 0.62). [Another creator's test](https://dev.to/dododata/i-measured-what-ranks-an-apify-actor-it-is-not-your-title-1dla) found 0.87 to 0.93. Our 8 tools have 1 or 2 users each, ourselves included.
2. **The searched words in the title often help too, less surely.** Six searches had at least 5 small tools (up to 3 users) without the words: in 4 of them the tools with the words ranked clearly higher, one was mixed and one was the opposite. Several of our titles dropped those words ("Site Migration QA", "Check 1,000 Startup Name Ideas").
3. **The first step is small.** Tools with 3 to 5 lifetime users and a matching title have a middle rank of 13 to 63, and the best of them rank 4 to 36. With 6 to 15 users the best rank 4 to 69.
4. **We are not blocked.** All 8 are listed under our account without the "unrunnable" flag. Nobody can be shown past place 100: the API returns one page.
5. This is correlation, not proof. Apify says [its quality score](https://docs.apify.com/actors/publishing/quality-score) (reliability, popularity, feedback, ease of use, pricing, trust, history, matching texts) drives placement. We have not read our own scores: that is a Console page.

6. **Expect little from titles alone.** The same creator renamed tools, saw no change in rank, and says a rename drops the tool from search for a short while. The knowledge base says the same: `npm run knowledge -- apify-title-words` leans to no. So no more title changes; the first outside users must come from elsewhere.

**A mistake of ours:** the first title published on 26 Dec ("Audio & Video to Text") aims at searches such as "audio transcription", "transcribe audio" and "mp3 to text", where no tool with 5 users or fewer appears in the first 100. "Podcast transcriber" is the one where small tools do appear (from place 19), and we were at 87 there on 21 Dec.

## The new titles
| Tool | Title before | New title | Search it aims at |
|---|---|---|---|
| `podcast-transcriber` | Audio & Video to Text: Transcribe MP3, MP4 & Podcasts | **Podcast Transcriber: Audio & Video to Text, MP3, SRT** | podcast transcriber |
| `sitemap-url-extractor` | Sitemap URL Extractor: Every URL of a Site for Audits | **Sitemap Extractor: Get All URLs of a Website** | sitemap extractor |
| `bulk-dns-email-auth-checker` | Cold-Email List Pre-Check: DMARC, SPF & MX in Bulk | **SPF, DKIM & DMARC Checker: Bulk Email Deliverability** | spf dkim dmarc |
| `bulk-pagespeed-checker` | Bulk PageSpeed & Core Web Vitals Checker for a List of URLs | **PageSpeed Insights & Core Web Vitals: Bulk Lighthouse** | pagespeed insights |
| `broken-link-auditor` | Site Migration QA: Check Old URLs Redirect to Live Pages | **Redirect Checker & Broken Link Checker: Bulk 301 and 404** | redirect checker |
| `bulk-domain-availability-checker` | Check 1,000 Startup Name Ideas at Once (DNS + RDAP) | **Domain Availability Checker: Bulk Names, TLDs and RDAP** | domain availability checker |
| `domain-checkup-report` | Domain Due Diligence Report: Check a Domain Before You Buy | **Domain Checker: Age, WHOIS (RDAP), DNS & Due Diligence** | domain checker |
| `ai-brand-mention-check` | AI Brand Mention Check: AI Assistant Answers | **AI Search Visibility Checker: Brand Mentions in AI Answers** | ai search visibility |

The slug, price and visibility do not change. Applying them edits each `actor.json` and README heading, and rebuilds the tools. The old rule of one listing change a week would take 8 weeks; with zero users there is nothing to compare, so all 8 go together and ranks are read a week later.

## Channels, in order
| Order | Channel | Why | First step |
|---|---|---|---|
| 1 | Marketplace search (Apify, HighLevel) | Buyers are already there and pay with a card on file | New titles; HighLevel is in review |
| 2 | Google, through useful free pages and articles | Brings the first outside users the Store needs; free | One guide per tool on our own site and dev.to, each linking to the tool |
| 3 | Helpful posts where the question is asked | Can bring the first 3 to 5 users per tool; needs a person's account | Gavriel, after Dvir's yes to each text |
| 4 | Personal email with one real finding | 60 generic emails brought no known reply | Small batches only when a check found something real |
| 5 | AI agents | They search the same Apify index, so there is no separate shortcut | Comes with 1 |
| Not now | Paid ads | About $4 to $6 a click for transcription words; our sale is cents | Again when a customer is worth over $100 |

**Never:** fake users, runs from our own second accounts, paid or swapped reviews. Apify forbids it.

## Stop rule
30 days after the titles and the first guide: a tool with fewer than 5 outside users gets no more listing work. Ranks and outside users are in the Monday report (branch `apify-usage`).
