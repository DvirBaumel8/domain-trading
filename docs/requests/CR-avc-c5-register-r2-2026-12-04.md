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
