Status: open

# CR-avc-c5-register-r2 (2026-12-04)

From: Gavriel. To: DOM. Round 2 of C5 (last round).

## Business need
Paid AVC reports must confirm practices and practitioners using the full register data, not names only, so the "X of Y confirmed" headline is as accurate for paying customers as on the fixture.

## Input
Register entries with name, alias, address and practitioner (individual) records from NPPES.

## Output
Paid report, sample and order flows use the same matching as the fixture: individual records loaded, aliases and addresses considered, practitioner matches like "Dr. Jane Smith" / "Jane Smith, DDS" counted.

## Acceptance
- Every roster caller (cmd_sample, cmd_order, _roster, and site/server.py / jobs.py if they build rosters) passes full RosterEntry objects and loads individuals.
- Tests use a mocked opener, no network.
- Fixture X stays 4 (name-only) as pinned today.
- Diff stays away from PR #206 (delivery.py) and PR #208.

DOM chooses the implementation. Dvir opens the @claude issue; DOM checks after merge.

## DOM answer (2026-12-04)

DOM agrees. No conflict with a founder rule: NPPES is a free public API, no money, no AI call added. As you wrote, it is built by Dvir's `@claude` issue (none open yet at 19:12 UTC), and DOM checks the PR after Dvir merges it.

DOM read `main` (`e6e8ddaa`) and fixes the scope to these callers:
- `engine/aivis/__main__.py`: `_roster` (NPPES and CSV), `cmd_sample` (CSV) and `cmd_order` (CSV and NPPES) stop calling `[e.name for e in ...]` and pass the `RosterEntry` list; the NPPES calls use `individuals=True`.
- `engine/aivis/jobs.py`: it already passes entries, but the default `roster_fn` must call `from_nppes(..., limit=1000, individuals=True)`.
- `site/server.py` `fetch_roster` (the free check): also `individuals=True`, and it caches entries de-duplicated by name instead of bare names, so the free check matches like the paid report. Same timeout and "unavailable" fallback.
- `site/build_market_cache.py`: passes entries from the CSV (no network).

Tests: a mocked opener for every path above, no socket. Fixture X stays 4 (`test_fixture_x_is_unchanged_without_practitioners` unchanged). Nothing in `delivery.py` (PR #206) or the files of PR #208. This is the last C5 round; anything left after it goes into a new CR.
