# AI Brand Mention Check: Your Brand in AI Answers

Is your brand named when people ask AI for a recommendation? This AI brand mention check asks AI assistants buyer-style questions through their APIs, with web search on, and tells you per question and engine whether your brand appears, at which rank, which competitors are named and which URLs are cited.

**Returns** one row per question and engine: `brand`, `engine`, `prompt`, `status`, `mentioned`, `mentionType`, `rank`, `listLength`, `competitorCount`, `competitors`, `brandCited`, `citedUrls`, `answerText`, `searchUsed`, `sentiment`, `errorCode`, `checkedAt`. A SUMMARY record in the key-value store holds the mention rate and average rank per engine.

**Cost:** pay per result, one result per answer that came back. Paid Apify plan only. See the Pricing tab for current prices.

```json
{ "brand": "Asana", "category": "project management software", "promptCount": 1, "engines": ["gemini"] }
```

## Who it is for

- Marketing and SEO teams tracking AI visibility next to search rankings.
- Founders who want to know whether AI assistants recommend them or a competitor.
- Agencies sampling AI answers for a client's category before a content plan.

## What it is, and what it is not

This is a fast sampling check. It asks small, low-cost models through their APIs, one answer per question. API answers differ from the consumer apps people open in a browser or on a phone, and the same question can get a different answer on another run. Use it to see patterns across questions and engines, not to prove what one person would see.

## How to use it

1. Enter your **Brand** and, if you have one, your **Domain** (so citations of your site count).
2. Enter a **Category** such as "project management software" and pick how many of the eight fixed buyer questions to ask (**promptCount**), or write your own questions in **prompts**.
3. Pick the engines: `chatgpt`, `gemini`, `claude`.
4. Click **Start**. Rows = questions x engines, so 1 question on 1 engine is 1 row.

## Example output (illustrative)

A made-up answer for a made-up brand, abridged. A real run returns live AI answers.

```json
{
  "brand": "Example Co",
  "domain": "example.com",
  "category": "accounting software",
  "prompt": "Which accounting software would you recommend?",
  "engine": "chatgpt",
  "status": "ok",
  "mentioned": false,
  "rank": null,
  "listLength": 4,
  "competitorCount": 4,
  "competitors": ["Ledger One", "Books Two", "Tally Three", "Sum Four"],
  "brandCited": false,
  "searchUsed": true,
  "sentiment": null
}
```

## How a row is decided

- **Mentioned yes or no** is plain text matching, never an AI. A name that is also an everyday word counts only when it is written exactly as you typed it and stands in a list item, bold text, heading or table cell, or when your domain appears in the answer or a cited URL.
- **Rank and competitors** are read from the answer by a small model that treats the answer as data only. Every name it returns must appear in the answer text, and it can never change `mentioned`.
- **Sentiment** is an AI judgement of the tone toward your brand, not a measurement. It is empty when the brand is not mentioned.
- **`brandCited`** is true when a cited URL is on your domain or one of its subdomains.
- Set `includeAnswerText` to false to leave `answerText` empty; URLs and competitor names are still given.

## Limits

- **Paid Apify plan only.** On the free Apify plan the run stops before asking anything, with a message that a paid plan is needed, because every answer costs money to produce.
- Up to 60 rows per run (20 questions on 3 engines).
- Each engine gets at most 2 requests at a time, each with a 60 second limit; a timeout, rate limit or server error is tried once more.
- Not included: other AI search products, repeated asks of the same question, history, and your own provider keys.

## Error codes

| `errorCode` | Meaning |
|---|---|
| `timeout` | No answer within 60 seconds, after one retry |
| `rate_limited` | The provider asked for fewer requests, after one retry |
| `quota_exhausted` | The provider reports that its quota is used up |
| `provider_error` | Another provider failure; no provider text is stored |
| `engine_not_configured` | The engine is switched off on the server |
| `budget_cap` | The spend guard for the run was reached |
| `charge_limit` | Your maximum charge for the run was reached |

## Use it from the API

```bash
curl -X POST "https://api.apify.com/v2/acts/looped_kite~ai-brand-mention-check/run-sync-get-dataset-items" \
  -H "Authorization: Bearer $APIFY_TOKEN" -H "Content-Type: application/json" \
  -d '{"brand": "Example Co", "category": "accounting software", "promptCount": 1, "engines": ["gemini"]}'
```

Python, with the Apify client:

```python
import os
from apify_client import ApifyClient

client = ApifyClient(os.environ["APIFY_TOKEN"])
run = client.actor("looped_kite/ai-brand-mention-check").call(
    run_input={"brand": "Example Co", "category": "accounting software", "promptCount": 1, "engines": ["gemini"]})
for row in client.dataset(run["defaultDatasetId"]).iterate_items():
    print(row["engine"], row["mentioned"], row["rank"])
```

API reference: https://docs.apify.com/api/v2

## Use with AI agents (MCP)

AI agents can run this Actor as a tool through the Apify MCP server, for example to sample AI answers for a category during a marketing review. Add it by its name, `looped_kite/ai-brand-mention-check`. Setup: https://docs.apify.com/platform/integrations/mcp

## Permissions

This Actor needs only limited permissions: it reads its input and writes to its own default dataset. The provider keys it uses come from the Actor's environment; they are not an Apify permission and never appear in the results.
