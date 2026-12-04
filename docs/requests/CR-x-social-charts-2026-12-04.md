# CR: X visuals tool (`tools/social_charts/`), 2026-12-04

**Business need.** Dvir wants the @DomainTrading8 X posts (domain investing, and a company run by AI agents) to stop being plain text and use visuals. This CR is for a small offline tool that renders PNG charts from real repo data. It posts nothing and calls no API.

## Hard rules
- **Free and local.** Python 3 with **Pillow only** (already installed on the box; matplotlib and numpy are *not*). Video through the `ffmpeg` binary, called with `subprocess`. No network, no AI image generation, no new pip dependency, nothing paid. No call to X or any other service.
- **Public repo.** Print and draw only what is already public in `data/state.json`, `docs/internal/pricing.md` and the files named below. Never draw or write a floor, walk-away, offer limit, key, token or approval text.
- **Every number traces to a file.** Never invent, estimate, smooth, pad or interpolate a number. An honest zero is fine. If a source is missing or empty, the chart says so on the image ("not stored in repo") or is skipped, and the run summary says which.
- Python 3.13, `ruff check` clean under the repo `ruff.toml`.

## The command
One command from the repo root, no arguments needed:

```
python3 tools/social_charts/render.py --out <dir> [--asof YYYY-MM-DD] [--repo .] [--no-video]
```
`--asof` defaults to today (Asia/Jerusalem) and is used only for the weekly axis end and the labels; passing it makes the output reproducible. It writes everything under `<dir>` and prints a short summary: each chart, written or skipped and why, and each data source, real, empty or missing. Exit code 0 when a source is missing (that is handled, not an error). `ffmpeg` missing means the video is skipped with a note.

## Brand style (all designs)
- Background navy `#0F285A`, accent green `#16A34A`, white text, a muted light-blue-grey (for example `#9FB3D1`) for secondary text, thin gridlines at low opacity. These are the logo colours.
- The rising-bars logo is `docs/requests/assets/ghl-logo-bars-512.png` (512x512, navy square, white and green bars). Put a small copy of it in `tools/social_charts/assets/logo-bars-512.png` and place it in a corner of every image with a short handle line `@DomainTrading8`. The logo's navy square must blend into the background (same `#0F285A`).
- Font: look for Inter, then DejaVu Sans (`/usr/share/fonts/...`), then Pillow's default sized font. No font file is committed.
- **Readable on a phone.** The image is shown about 360 px wide. So: title at least 3.5% of the shorter side, axis and legend labels at least 2.4%, no label under 22 px on the 1080 canvas, strong contrast, at most about 6 labelled elements per axis, plenty of margin (at least 5%), no text over busy areas. Draw charts with Pillow primitives (supersample 2x then downscale for smooth edges).

## Outputs
Each design is rendered at **1080x1080** and **1600x900** (exact pixel size), each PNG with a sidecar `<same name>.json` (see Provenance):
- `portfolio-weekly-1080x1080.png`, `portfolio-weekly-1600x900.png`
- `bots-at-work-1080x1080.png`, `bots-at-work-1600x900.png`
- `cards/domain-card-<domain>-1080x1080.png` and `-1600x900.png`, one pair for every owned domain that has a price in `docs/internal/pricing.md`
- Bonus: `bots-at-work-1600x900.mp4` (or the portfolio chart): 10 to 20 seconds, 1600x900, H.264 `yuv420p` (plays on X and phones), 30 fps. Bars or lines grow week by week and hold the final frame about 2 seconds. Frames are drawn by the same code as the PNG and piped to ffmpeg; the last frame must equal the static PNG's data. The sidecar `.json` for the video lists the same numbers.
- `summary.json` in `<dir>`: every chart, status, and every source with `real` / `empty` / `missing`.

## The three designs and their real data
I checked the repo on 2026-12-04. What exists:

**1. Weekly portfolio and views** (title for example "Portfolio, week by week"):
- *Domains held*: from `data/state.json` `domains[]` (5 owned) joined to the `ledger[]` purchase rows by `domain`; a domain counts as held from its purchase `date` (ledger 1 to 5: 2026-10-04 to 2026-10-16). Weekly points at ISO-week ends (Monday start) from the first purchase week to the `--asof` week.
- *Spent*: cumulative `-amount_cents` of ledger rows (purchases and costs; ledger row 6 is a cost with no domain), shown as dollars.
- *Listed value*: only the **one** snapshot in `docs/internal/pricing.md`, section "Today (Afternic, checked 27 Oct 2026)" (four names at $1,488, one at $2,488; parse the table, keep the line number). Show it as a headline tile "Listed value $8,440 (Afternic, checked 27 Oct)" and **not as a weekly series**: the repo has no weekly history of prices, and weeks cannot be filled in. If the parse fails, the tile says "not stored".
- *Views*: **not stored anywhere in the repo.** They exist only behind the live `/listings` endpoint (token needed, out of scope). The chart shows a muted tile "Afternic views: not stored in repo yet". Do not call the endpoint. If a file `data/afternic-views.json` ever exists (shape `{"checked_at": ..., "listings": [{"domain", "views"}]}`, same as `/listings`), use it instead; add a test with a temp copy of it.

**2. Bots at work.** Real sources, all read with `git` (a subprocess, no network) or files:
- *Commits per ISO week by bot*: `git log --since=2026-10-01 --format='%ad|%an'` grouped into bot groups: "Gavriel" (author contains Gavriel), "DOM Architect" (DOM Architect or DOM), "Claude" (Claude, claude[bot]), "Buyer" (Buyer*), and "Dvir" (Dvir Baumel, DvirBaumel8) shown as one muted group so the bot shares are honest. Show the last 8 weeks up to `--asof`. Show the exact counts. Commit counts are real but a measure of activity, not value; the subtitle should say "commits per week". Do not mix in "runs".
- *Requests*: count files in `docs/requests/` (top level, `CR-*.md` and others) by the date of the first commit that added each file (`git log --diff-filter=A`). A second small series or tile: "requests filed: N".
- *Daily pre-filter (the bot that checks auction and closeout names)*: the branch `shadow-log` (`origin/shadow-log`, read with `git show origin/shadow-log:runs/<date>.json`; each file has `files.<kind>.checked`, `files.<kind>.counts.read`, `totals`). Show names **read** and names **checked** per day for the last 11 days available. If the branch is not there (shallow CI clone), the panel says "shadow-log not available" and is skipped.
- *AVC stats*: only if a stable machine-readable source exists. `docs/requests/assets/avc-sample-2026-12-04/raleigh-run-anon.json` holds a real run (15 answers: 5 questions x 3 engines; count per engine). Show one small tile "AVC sample run: 15 answers, 3 AI engines" with that file as source. Do not add a score you cannot read from a JSON file.
- Layout: one headline row of 3 tiles (commits last 8 weeks, requests filed, names checked in the last day) and one main chart (stacked bars: commits per week by bot). Keep it readable; drop the pre-filter panel on the 1080x1080 version if it does not fit, and record in the sidecar what was dropped.

**3. Domain card** (one per priced domain):
- Big domain name (`display_name` from `data/state.json`, for example `MineUnited.com`), price (`$2,488`, from `pricing.md` "Today" table; format as whole dollars), a "Buy now on Afternic" line, and the sale link text `afternic.com/domain/<domain>` (the pattern `https://www.afternic.com/domain/<domain>` is a code constant and is not stored in the repo; the sidecar marks it `"kind": "derived_pattern"` with the note "not stored in repo"). A small QR code is **not** required (no dependency); skip it.
- Also show `expiry_date` year? No: keep the card to name, price, link and logo. Do not show floor, offers, registrar or cost.
- An optional `--price-from` is not needed. Cards for domains with no price in `pricing.md` are skipped and listed in `summary.json`.

## Provenance sidecar
`<png>.json` next to every image:
```
{"image": "portfolio-weekly-1080x1080.png", "size": [1080,1080], "asof": "2026-12-04", "generated_by": "tools/social_charts/render.py",
 "values": [ {"id": "held_2026-W41", "label": "Domains held, week of 2026-10-05", "value": 4, "unit": "domains",
              "source": {"kind": "file", "path": "data/state.json", "locator": "ledger[0..3].date (purchase rows, id 1-4)"}} , ...],
 "missing": [ {"what": "views", "reason": "not stored in repo"} ],
 "dropped": [] }
```
- Every number drawn on the image (bar heights, tiles, tick values that are data, prices) has an entry in `values` with a `path` and a `locator` (JSON pointer or key for json, line number for markdown, `git log` command string and the commit sha range for git data, a `shadow-log:runs/<date>.json` path with the key for the branch). Axis ticks that are only scale (0, 5, 10) need no entry.
- Build the image **from the `values` list** (the same objects that are drawn), so a plotted value cannot exist without provenance by construction. The test checks it anyway.

## Tests (`tools/social_charts/tests/`, pytest, no network)
1. Sizes: every PNG is exactly 1080x1080 or 1600x900 as named; the MP4 is 1600x900, between 10 and 20 s (use `ffprobe`; skip the test if ffmpeg is absent).
2. Provenance covers everything: for each image, the set of numbers the renderer asked to draw equals the set in `values`; every `source.path` exists (or is a `shadow-log:` path read from the temp git repo) and the cited value really is at the locator (re-read the file and compare, for `state.json`, `pricing.md` and the git counts).
3. Missing source: copy a fixture repo into a temp dir with `pricing.md` missing, with `shadow-log` absent, with empty `domains: []`, and with `ffmpeg` hidden from `PATH`. The run exits 0, the affected image says so (sidecar `missing` entry) or is skipped (listed in `summary.json`), nothing crashes, and no invented number appears.
4. A real-data golden: on a small fixture repo (build it in the test with `git init` and fixed dates and authors), the weekly series, spent total ($76.15 on the real repo: purchases 1373+1108+1108+1108+2419 and cost 499 cents) and held counts equal hand-computed values.
5. No secrets: the sidecars and images' text never contain `floor`, `walk`, `token`, `key`.
6. Determinism: two runs with the same `--asof` give identical sidecars.

## Also
- `tools/social_charts/README.md`: the command, what each chart shows, data sources and what is missing today (views, weekly listed value), how to add the views file, and the font note.
- Update `docs/internal/code-map.md` in the same PR (new folder, files, tests).
- Add a CI path for the tests if you can (a small workflow, `social-charts-tests.yml`, running `python -m pytest -q tools/social_charts` on changes to that folder). If you cannot push a workflow file, say so in the PR and leave it out.
- **Do not generate outputs into the repo** (no PNG or MP4 from the run is committed, except the small logo asset). I run the tool afterwards on the box.
- No change to `data/`, `src/`, `ai-visibility-check/`, `ghl-app/`, workflows other than the new one, or anything else.

## Definition of done
`python3 -m pytest -q tools/social_charts` is green; the command above produces all files with a sidecar each; PR description lists the files, the test count, and which data sources were real, empty or missing in a run on this repo.
