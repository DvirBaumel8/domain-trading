# social_charts

Offline tool: branded PNG charts (and one bonus MP4) for the @DomainTrading8 X posts, from real repo data. It posts nothing and calls no network or API. Pillow only; `ffmpeg` (subprocess) for the MP4; `git` (subprocess) for history.

```
python3 tools/social_charts/render.py --out <dir> [--asof YYYY-MM-DD] [--repo .] [--no-video]
```

`--asof` (default today, Asia/Jerusalem) sets the weekly axis end and labels; the same value gives identical output. Exit code is 0 when a source is missing. The run prints, and `<dir>/summary.json` holds, each chart (written or skipped, and why) and each source (`real`, `empty`, `missing`).

## Outputs (each PNG has `<name>.png.json`, the video `<name>.mp4.json`)
- `portfolio-weekly-{1080x1080,1600x900}.png`: tiles (domains held, spent, listed value, views) and weekly bars of domains held and a line of dollars spent.
- `bots-at-work-{1080x1080,1600x900}.png`: tiles (commits last 8 weeks, requests filed, names checked on the last day), stacked commits per ISO week by bot, the AVC sample-run line, and on 1600x900 the daily pre-filter panel (names read and checked, last 11 days). The 1080x1080 version drops that panel; the sidecar `dropped` says so.
- `cards/domain-card-<domain>-{1080x1080,1600x900}.png`: name, price, "Buy now on Afternic", link text, for each owned domain that has a price.
- `bots-at-work-1600x900.mp4`: bars grow week by week (12 s, 30 fps, H.264 `yuv420p`), final frame held 2 s. Frames come from the same code as the PNG.

## Data sources
| Source | Used for |
|---|---|
| `data/state.json` | domains, purchase and cost rows (held, spent) |
| `docs/internal/pricing.md` | the "Today (Afternic ...)" table: prices, listed value (one snapshot, never a weekly series) |
| `data/afternic-views.json` | views (optional, see below) |
| `git log --since=2026-10-01` | commits per week by author group |
| `docs/requests/` | requests filed (count of top-level files) |
| `origin/shadow-log` `runs/<date>.json` | names read (`files.<kind>.counts.read`) and checked (`files.<kind>.checked`), summed over kinds |
| `docs/requests/assets/avc-sample-2026-12-04/raleigh-run-anon.json` | AVC sample-run tile (`len(answers)`, distinct `provider`) |

Not stored in the repo today: Afternic views, and any weekly history of listed prices. The charts say so and never fill them in. A shallow clone has little `git log` history and no `shadow-log` branch (use `fetch-depth: 0` and `git fetch origin shadow-log`): the panel then says "shadow-log not available".

### Adding views
Create `data/afternic-views.json` with the same shape as `/listings`: `{"checked_at": "...", "listings": [{"domain": "...", "views": 12}]}`. The portfolio tile then shows the sum.

## Provenance
Every drawn number comes from a value object (`id`, `label`, `value`, `unit`, `source{kind, path, locator}`) and is listed in the sidecar's `values`; scale ticks and week labels are not data. `missing` lists what a chart said it lacks. Author groups: Gavriel, DOM Architect (names starting `DOM`), Claude, Buyer, Other, Dvir (muted).

## Font
Inter if installed under `/usr/share/fonts`, else DejaVu Sans, else Pillow's default. No font file is committed. Only `assets/logo-bars-512.png` is committed; generated images never are.

## Tests
`python3 -m pytest -q tools/social_charts` (offline; the MP4 test skips without ffmpeg). `ci/social-charts-tests.yml` is a staged workflow: copy it to `.github/workflows/` by hand.
