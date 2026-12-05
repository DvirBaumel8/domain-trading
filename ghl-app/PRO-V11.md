# Pro v1.1 (build only, behind `GHL_PRO_V11_ENABLED`, default off)

Not deployed. App 1 is in review at v1.0.0; nothing here changes its scopes, listing, pricing or version. With the flag
off every new path answers `404 not_found` like an unknown route, the page, `tick()` and the schedule are v1.0.0, and the
new tables (migration 4) stay empty. The one exception is deliberate: `/report/unsubscribe` keeps working so the stop link
in an email already sent never dies (it needs a brand row, which only exists if the flag was once on).

| Piece | Where | Plan |
|---|---|---|
| White-label monthly report page and email | `report.py`, `v11.py` (`/report`, `/page/brand`) | Pro and trial |
| Workflow events (stored, then delivered) | `events.py`, `v11.py` (`/workflow/trigger/*`) | Pro and trial |
| Workflow action "Check AI visibility" | `action.py`, `v11.py` (`/workflow/action/check`, `/result`) | Pro and trial |
| AI-readiness site check | `sitecheck.py`, `v11.py` (`/page/sitecheck`) | every plan |

## Flags and secrets
- Events and mail also need `GHL_APP_ENABLED=1`: both are sent from `POST /cron/tick`, and a tick does nothing while `GHL_APP_ENABLED` is off, so with only `GHL_PRO_V11_ENABLED=1` nothing is stored, delivered or mailed. Mail also needs the `GHL_SMTP_*` settings below.
- Outbound event POSTs are unsigned by default. Set `GHL_EVENT_SIGNING_SECRET` to add the header `X-Event-Signature: sha256=<hex>`, the HMAC-SHA256 of the exact request body bytes with that secret as key. Unset = no header.

## Rules the code enforces
- No AI call in the report, events, email or site check. Only the action calls engines, through `runs.CALLERS`, so tests stub it.
- Report: needs 2 completed checks; mention share = mean of the per-check share over the last 6 checks; trend = newer half minus older half (up or down at 3 points or more). PDF is not built: the page prints cleanly.
- Email: only to the one address the installer typed, only if they ticked the box, on the day of the month they chose, once per month (atomic claim, released if the send fails), never in the month they opted in. Every email has `Date`, `Message-ID`, `List-Unsubscribe` (one click) and a stop link; the footer adds the installer's optional postal-address line (`postal_address`, up to 200 characters). Needs `GHL_SMTP_*`, `GHL_MAIL_FROM`, `GHL_PUBLIC_URL`, `GHL_TOKEN_KEY`; without them nothing is sent.
- Events: each stored event is posted to each subscribed target exactly once, even with overlapping ticks (one delivery pass at a time; each target is remembered per event); a failed target is retried on the next tick for up to 7 days. Default `GHL_EVENT_DROP_POINTS=20`. Compared per engine, latest completed run against the one before it. Dedup by a unique key of type, engine, question and the two run ids. Only a latest check from the last 8 days counts, so switching the flag on never replays old history.
- Action: Pro only; same one-per-UTC-day slot as Run now (key `manual-YYYY-MM-DD`), spend caps checked before every call; one action run is one check. Header `X-Workflow-Secret` (`GHL_WORKFLOW_SECRET`), fail closed.
- Site check: any stored website text returns a result or "no website" (never a 500); `file:` and `ftp:` say the address cannot be checked; the whole check has one 20 s limit and then says "could not check". The `Server` header of every response is `httpd`.
- Client-facing text avoids the vendor and account words; `tests/test_v11.py` scans the report, email, result page, site check and panel.

## Deferred HighLevel steps (do NOT apply to the in-review app)
1. Add the scope `workflows.readonly` to the app version that ships this.
2. Add a Workflow module: action "Check AI visibility" (execution URL `POST {GHL_PUBLIC_URL}/workflow/action/check`, header `X-Workflow-Secret`, fields `business_name`, `city`, `website`, `question_1..3`, `competitors`) and three triggers (`ai_share_dropped`, `ai_competitor_ahead`, `ai_first_named`; subscription URL `/workflow/trigger/subscribe`).
3. Publish as a Major version after v1.0.0 is approved; set the server secrets and `GHL_PRO_V11_ENABLED=1` only then.
4. Unverified: the exact body HighLevel expects when a server fires a trigger (docs only show the `targetUrl`). `events.DELIVER` posts our event JSON there; confirm with a test workflow before go-live.
