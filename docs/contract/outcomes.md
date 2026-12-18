# Outcomes report (`outcome/1`)

A weekly job writes a public report to the branch `outcomes`: `weekly/<Monday>.md` and `weekly/<Monday>.jsonl`, and nothing else. Counts and public facts only. The service never imports `src/outcomes/` and has no route for it.

**Retention:** the job's own commit deletes `weekly/` files dated more than 365 days before the run (`tools/prune_dated.mjs --days 365 --keep-newest 8 weekly`); nothing reads an older week, and git keeps them.

## Row

One JSON object per line with exactly these fields; anything else fails the job and nothing is written.

| Field | Values |
|---|---|
| `schema` | `outcome/1` |
| `week` | ISO date of a Monday (UTC) |
| `line` | `avc`, `ghl`, `apify`, `domains`, `x`, `other` |
| `metric` | counts: `visits`, `free_checks`, `checkout_clicks`, `paid_orders`, `impressions`, `likes`, `reposts`, `replies`, `clicks`, `names_ranked`, `names_closed`, `no_close_yet`; ratios: `rank_corr` (-1..1), `top_bucket_hit` (0..1) |
| `ref` | `null` or `x-<id>`, id 5-25 digits. No other source tag is ever a ref |
| `window` | `48h`, `7d`, `week` |
| `value` | finite number; a count is a non-negative integer |
| `source` | `stats`, `x_api`, `x_manual`, `shadow_log` |

Every string field is an enum, the ref shape or the ISO week, so there is no free text. A forbidden-shape scan (email, IP, phone, order id, GHL id, token) runs on each serialised row as a second check.

## outcome/2 (CR-OUTCOMES-P2 Part A; nothing writes it yet)

`src/outcomes/schema2.ts` (`problems2`, `problemsAny`: an `outcome/1` row still goes to the check above) and its Python twin `shared/outcomes_rows.py`, with the `dim` lists in `shared/outcomes_dims.json` (each Python service gets a byte-equal copy when it starts to emit rows). Fields: the seven above without `ref` being required, plus optional `ref`, `version` (`^[a-z0-9][a-z0-9._-]{0,39}$`, a code constant) and `dim` (one value from that metric's own list). Lines `avc`, `r1`, `ghl_tracker`, `ghl_audit`, `ghl_domain_health`, `apify`, `rapidapi`, `domains`, `x`, `chrome`; each line has its own metric list (`METRICS2`, the contract), sources add `outcomes_route`, `apify_usage`, `health_probe`, `dom_finals`, `own_ledger`. Values: counts and cents are non-negative integers, seconds and `format_score` non-negative numbers, `rank_corr_final` -1..1, `top_bucket_hit` and `probe_ok` 0..1, `listing_rating_x10` 0..50. The forbidden-shape scan skips allow-listed words and scans `version` on its own without the phone shape (dated model ids). `tests/fixtures/outcomes/conformance.json` (76 rows): both twins give the same verdict on every row.

## Inputs

- **A** `GET /api/stats?from=<Mon>&to=<Sun>&group=source` (UTC), only `rows` and `totals`; `page_views` is `visits`, `free_check_starts` is `free_checks`, plus `checkout_clicks`, `paid_orders`. `internal`, `all`, `origins` and `page_views_raw` are never read. `x-<id>` is a ref on line `x`; `ghl-` is line `ghl`, `apify-` is `apify`, `email-`, `dir-` and untagged are `avc`, the rest is `other`, summed and never written as a ref.
- **A2 (served, not read yet)** `GET /api/stats?by=channel|referrer|utm|landing` (same bearer, `from`, `to`, `source` on the channel, 92-day cap; 404 unless `AVC_TRACK=1` and `AVC_ATTRIB=1`): `{ok, by, from, to, generated_at, rows, excluded_total, excluded_by_reason, attributed_share}`, rows with `page_views`, `free_check_starts`, `checkout_clicks`, `paid_orders`. Channels: a ref with a campaign prefix, else `utm_source`, else `organic_search`, `ai_assistant`, `github`, `apify`, `rapidapi`, `social`, `dev_blog`, `referral_other`, else `direct` (`other` past 3,000 keys a day). The weekly job starts reading it in a later one-line change (CR-dist-1).
- **A3 (served, not read yet)** `GET /api/stats?by=share` (same bearer, `from`, `to`, default the last 7 days, 92-day cap; 404 unless `AVC_TRACK=1` and `AVC_SHARE=1`): `{from, to, days, note}`, each day `{day, share_create, share_view, badge_load, hosts}` (`hosts`: badge Referer host -> loads, 500 a day then `other`). Badge loads are an upper bound; badge clicks are A2 rows with channel `badge`, shared-page clicks channel `shared_result` (CR-dist-2).
- **A4 (served, not read yet)** With `AVC_FUNNEL=1` (and `AVC_TRACK=1`) the default `GET /api/stats` adds, after every existing key (unchanged), `pages`, `checkout_click_filtered`, `checkout_excluded_by_reason`, `suspected_bot`, `funnel_note` and, with `AVC_TRACK_INTERNAL=1`, `funnel_internal`. `checkout_clicks` (raw) stays the number A reads; `checkout_clicks_filtered` sits beside it and is never read yet. Clicks are clicks, not people (CR-avc-redesign-analytics-v1 A5).
- **B** `shadow-log` `closes/DATE.jsonl` joined with `shadow/DATE.jsonl` on `domain`, `source` and the `logged_at` day; only `final: true` closes count, the rest are `no_close_yet`. Spearman correlation of the score and the close price, and the share of the top 10 percent by score that closed above the median. Under 30 pairs: `too few`, no ratio rows.
- **C** `docs/requests/outcomes/x-posts.csv` (`post_id,posted_at`) and `x-manual.csv` (`post_id,window,impressions,likes,reposts,replies,clicks`, window `48h` or `7d`), read on `main`, written never. With `X_BEARER_TOKEN` the job makes one read to `api.x.com`; any non-200 answer or error means `x_source: manual`, no retry.
- **D** one line per service from the A rows, `no data source` where there are none.

## Never written

Email, IP, business name, GHL or company id, order id, customer text, a token. The job writes only under `weekly/`.
