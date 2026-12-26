# AI Search Visibility Checker: Brand Mentions in AI Answers

AI search visibility checker: is your brand named when people ask AI? The Actor asks AI assistants buyer-style questions through their official APIs, with web search on, and tells you per question and engine whether your brand appears, at which rank and how many other brands are named. Export the dataset as CSV, Excel or JSON. **Free Apify plan: 1 answer only (1 question, 1 engine), not charged.** On the free plan each run asks 1 question of one engine only (the first in the default Engines list, whatever you chose). Example rows (illustrative, made up to show the shape; the first is the example further down):

| brand | prompt | mentioned | mentionType | rank | competitorCount | competitors | sentiment |
|---|---|---|---|---|---|---|---|
| Acme Tasks | Which project management software would you recommend? | true | listed | 1 | 2 | Globex Boards, Initech Planner | positive |
| Example Co | Which accounting software would you recommend? | false |  |  | 4 | Ledger One, Books Two, Tally Three, Sum Four |  |

**Returns** one row per question and engine: `brand`, `engine`, `prompt`, `status`, `mentioned`, `mentionType`, `rank`, `listLength`, `competitorCount`, `competitors`, `brandCited`, `citedUrls`, `answerText`, `searchUsed`, `sentiment`, `errorCode`, `checkedAt`. A SUMMARY record in the key-value store holds the mention rate and average rank per engine.

**Cost:** pay per result. An answer that came back is a result; error rows are not charged. Reference price on the Apify Starter plan: $60.00 per 1,000 result rows (Pricing tab, 19 Dec 2026). The "from" price on the Store card is the cheapest tier, for higher Apify plans; the Pricing tab always has the current prices.

```json
{ "brand": "Acme Tasks", "domain": "example.com", "category": "project management software", "promptCount": 3, "engines": ["chatgpt", "gemini", "claude"] }
```

## What it is, and what it is not

This is a fast sampling check, one answer per question. Uses the providers' official APIs; API answers can differ from the consumer chat apps people open in a browser or on a phone, and the same question can get a different answer on another run. Use it to see patterns across many questions and engines, not to prove what one person would see.

## What a row looks like

Each answer that came back is one row. `answerText` is the first 1,500 characters of the answer, `citedUrls` the web addresses the engine cited, and `competitors` the other brands the answer names, in its order. Rows of one engine carry none of the three (see below). Error rows, and runs with `includeAnswerText` off, leave `answerText` empty. Shortened example:

```json
{
  "brand": "Acme Tasks", "domain": "example.com", "category": "project management software", "promptIndex": 1,
  "prompt": "Which project management software would you recommend?", "engine": "chatgpt", "model": "gpt-6-luna",
  "status": "ok", "errorCode": null, "mentioned": true, "mentionType": "listed", "rank": 1, "listLength": 3,
  "competitorCount": 2, "competitors": ["Globex Boards", "Initech Planner"], "brandCited": true,
  "citedUrls": ["https://example.com/pricing"], "searchUsed": true, "sentiment": "positive", "extraction": "llm",
  "answerText": "Here are some options:\n\n1. **Acme Tasks** - flexible task and project views\n2. **Globex Boards** - simple boards\n3. **Initech Planner** - customisable workflows",
  "latencyMs": 2140, "checkedAt": "2026-12-14T09:30:00+00:00"
}
```

Set `includeAnswerText` to false to leave `answerText` empty; the URLs and competitor names are still given. Error rows carry no answer, URLs or names. For one engine whose search-grounded answers may only be shown next to its own search suggestions, which a dataset cannot do, rows never carry `answerText` or `citedUrls`, and their `competitors` is null. Their mention, rank and `competitorCount` fields are filled as usual.

## How a row is decided

- **Questions.** Give your own in `prompts` (up to 20), or give a `category` and the Actor asks the first `promptCount` of eight fixed buyer-style questions, for example "Which project management software would you recommend?". Add a `location` to ask for a place; engines that support it also get it as the approximate search location.
- **Mentioned yes or no** is plain text matching, never an AI. A name matches on whole words, in any letter case, when it has several words, a digit, a dot or a hyphen, or is not an everyday English word. A name that is also an everyday word (such as Linear, Notion or Apple) counts only when it is written exactly as you typed it and stands in a list item, bold text, heading or table cell, or when your `domain` appears in the answer or in a cited URL. "A linear workflow" is not Linear.
- **Rank and competitors** are read from the answer by a small model that treats the answer as data only. Every name it returns must appear in the answer text, and it can never change `mentioned`. If that call fails, a simple list parser is used instead and the row says `extraction: heuristic`.
- **Sentiment** is an AI judgement of the tone toward your brand, not a measurement. It is empty when the brand is not mentioned.
- **Web search.** `searchUsed` tells you whether the engine searched. Answers without a search are counted in the summary warnings.
- **`brandCited`** is true when a cited URL is on your domain or one of its subdomains.

## Limits

- Up to 60 rows per run (20 questions on 3 engines).
- **Free Apify plan: 1 answer only (1 question, 1 engine).** On the free Apify plan each run asks 1 question of one engine only (the first in the default Engines list), whatever you chose, and the row is not charged. This limit is set by the Actor developer, not by Apify, because every answer costs money to produce. Upgrade to a paid Apify plan to ask all engines, up to 60 rows per run.
- Each engine gets at most 2 requests at a time, each request has a 60 second limit, and a timeout, a rate limit or a server error is tried once more.
- An engine can be switched off on the server; its rows then carry `engine_not_configured`.
- Not included: other AI search products, repeated asks of the same question, history, and your own provider keys.

## Error codes

| `errorCode` | Meaning |
|---|---|
| `timeout` | No answer within 60 seconds, after one retry |
| `rate_limited` | The provider asked for fewer requests, after one retry |
| `quota_exhausted` | The provider reports that its quota or credit is used up |
| `provider_error` | Another provider failure; no provider text is stored |
| `engine_not_configured` | The engine is switched off or has no key on the server |
| `budget_cap` | The spend guard for the run was reached |
| `charge_limit` | Your maximum charge for the run was reached |

If every row fails the run is marked failed and nothing is charged. If one engine fails and the others work, the run succeeds and the final message names the failed engine and the error.

## Other Actors by the same author

- Sitemap URL Extractor: every page URL from a website's sitemaps.
- Cold-Email List Pre-Check: SPF, DKIM, DMARC and MX for many domains.

## Permissions

This Actor needs only limited permissions: it reads its input and writes to its own default dataset. The provider keys it uses come from the Actor's environment; they are not an Apify permission and never appear in the results.
