# ops/

- `live-manifest.json`: the single source of truth for what is live (schema `live-manifest/1`). One entry per customer-facing surface: every Apify actor (name and actor id), AVC, GHL App 1, GHL App 2, the domain API and the Chrome extension, each with `expected_public`, the expected build, version or commit (or `unknown` with its reason), where the live value is read from (`live_source`), any labelled `known_drift`, and a note.
- **Rule:** the manifest is updated in the same change that deploys, pushes or publishes. Prose notes (requests, QA reports, comments in workflows) never override it; when they disagree, the manifest wins and the prose is fixed.
- `live-drift.yml` (`scripts/live-drift-check.ts`) compares it with live state every day; contract `docs/contract/ops-monitors.md`.
- `host-version-check.sh`: read-only, for Gavriel on the VM: prints the deployed AVC, App 1 and App 2 SHAs (loopback only, secrets never printed). DOM copies them into the manifest.
