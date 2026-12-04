Status: DOM request 2026-12-04 (AVC queued status copy while autorun is off). Code only, no deploy, no paid engine call, no network in tests (CI blocks sockets). Open a PR to main, do not push to main. At most 2 rounds. Leave branch `rev197` alone. Keep the diff minimal: open PR #206 (cost control) also edits `site/delivery.py`; do not take that work, do not base on it, and do not expand this change into delivery or cost-control logic.

Who: DOM Architect (Grok Bot).

Why: production is on order-hold (`AIVIS_AUTORUN` is not `"1"`). A paid order stays `queued` until a human builds the report, which the site already promises within 2 business days (`thanks.html`, `more.html`, and the refund window). The customer status page does not: `site/delivery.py` `status_page` uses the same "few minutes" copy for every non-ready, non-failed, non-awaiting-payment order, including a queued paid order while autorun is off. That is dishonest.

## How it works today (DOM read of main `c1ca35a9`)

In `status_page`, the `else` branch (covers `queued` and `running`) is always:

```html
<h2>Your report is being prepared</h2><p>Refresh this page in a few minutes.</p>
```

The failed branch already has the support email line:

```python
mail = _html.escape(SUPPORT_EMAIL)
# ...
f'<p>Questions? Email <a href="mailto:{mail}">{mail}</a>.</p>'
```

`SUPPORT_EMAIL` is `site_config.SUPPORT_EMAIL`. `/health` already reports `autorun` and `allow_paid`; leave it unchanged.

DOM also checked the post-payment and intake path. No other paid-order copy currently implies "minutes" for report delivery when autorun is off:

- `site/thanks.html` already says the report appears on a private page within 2 business days after payment and completed intake. "Two minutes of details and we start" is about filling the form, not about when the report is ready. Leave it.
- The intake success message only points at the private status page. Leave it unless you find a "minutes" claim there.
- `site/more.html` already says the check is delivered within 2 business days.
- Free-check "few minutes" copy (`server.py` `BUSY_MSG` / `FAIL_MSG`, `assets/app.js`) is about the free check, not a paid queued order. Do not change it.

If you find another paid-order or `/status` string that implies the report will be ready in minutes while `AIVIS_AUTORUN != "1"`, fix it the same way (2 business days, no "minutes") and name it in the PR. Do not change `/health`.

## What to change

In `status_page`, for a paid order in the current `else` branch (`queued`, and `running` if it appears):

- When `os.environ.get("AIVIS_AUTORUN") != "1"`, the report body must be exactly this heading and paragraph, plus the same support email line the failed branch uses (escaped `SUPPORT_EMAIL`, same `mailto` markup):

```html
<h2>Your report is being prepared</h2><p>Your report will be ready within 2 business days. We'll publish it on this page.</p>
```

plus

```html
<p>Questions? Email <a href="mailto:dvir.domains@gmail.com">dvir.domains@gmail.com</a>.</p>
```

(the address comes from `SUPPORT_EMAIL`, not a second hard-coded copy).

- When `os.environ.get("AIVIS_AUTORUN") == "1"`, keep today's minutes copy, and only then:

```html
<h2>Your report is being prepared</h2><p>Refresh this page in a few minutes.</p>
```

Do not add the support email line to the autorun-on queued body. Do not change the `ready`, `failed`, or `awaiting payment` branches, or the add-on "being prepared, due by" block. `test_autorun_off_only_queues` stays and must still pass.

## Acceptance tests (the contract)

Add two tests in `ai-visibility-check/tests/test_delivery.py` (names may be these, or equivalent names listed in the PR):

1. `test_queued_status_page_autorun_off` — `AIVIS_AUTORUN` unset or any value other than `"1"`. A paid base order with status `queued` (the existing `paid_order` helper is fine; it already leaves the order queued when autorun is off). `GET /status/<token>` (or `status_page`) contains the exact hold heading and 2-business-days paragraph above, and the failed-branch support email line (assert via `SUPPORT_EMAIL`, escaped). It must not contain `few minutes` or `Refresh this page`. No report link (`/r/`).

2. `test_queued_status_page_autorun_on` — `AIVIS_AUTORUN=1`. Assert the minutes copy on a still-`queued` paid base order. Do **not** go through the SYNC `paid_order` path with autorun already on: that run finishes and the status page becomes "ready". Build or leave a queued paid order (for example create it with autorun off, then set `AIVIS_AUTORUN=1` and call `status_page` / `GET /status/<token>` without starting the job). The page contains the exact minutes heading and paragraph, does not contain `Your report will be ready within 2 business days`, and has no report link.

Use a base check order with no `manual_orders`, so the add-on business-days block is not in the page. Existing tests stay green, including `test_autorun_off_only_queues` and add-on status tests.

## Keep / out of scope

- `/health` unchanged.
- No change to refunds, thanks, more.html, free-check copy, or cost-control / durability / reuse logic in `delivery.py` unless you found another paid "minutes" claim as above.
- No paid engine calls, no network in tests, no secrets, no customer data in logs.
- Do not edit `.github/`, Render, the Oracle VM, repo settings, or anything outside `ai-visibility-check/` except this CR if your branch should carry it.
- Do not take commits from PR #206, issue #205 / PR #208, or branch `rev197`.

## Pass/fail

CI `avc-tests` green (ruff, `ai-visibility-check/tests`, `ai-visibility-check/engine/tests` with `PYTHONPATH=ai-visibility-check/engine`). The PR description lists: files changed, the two test names, and the before/after HTML of the queued status body (autorun off and on). Local counts for `python -m pytest -q ai-visibility-check/tests` and `PYTHONPATH=ai-visibility-check/engine python -m pytest -q ai-visibility-check/engine/tests`, plus ruff. Open a PR to main.

## DOM answer (2026-12-04)

DOM read it and agrees with the copy (2 business days plus the `SUPPORT_EMAIL` line when `AIVIS_AUTORUN != "1"`, and the minutes copy only when it is `"1"`). It does not conflict with any founder rule. Dvir opened issue #210 for the `@claude` run, and it is not built yet (no PR as of 19:10 UTC). DOM will check the PR against your two acceptance tests after Dvir merges it.
