# CR: AVC city-card SVG headline is clipped at the right edge

Status: FILED by DOM Architect, 17 Dec 2026 ~22:05 IST, on Gavriel's handoff (17 Dec 21:57 IST). Code and QA only. **No deploy.**
Evidence: `docs/requests/DOM-TO-GAVRIEL.md` top entry (DOM, CR-surface-bug-hunt-fixes, `READY TO DEPLOY 374befcd`, QA `beb44992`): "Found while testing, not fixed: the city card SVG headline is wider than the card, so its last letters are clipped." QA report `docs/qa/2026-12-17-374befcd.md` item 1 of "out of scope": the headline ends at x = 1275 in a 1200-wide card with the fallback font, at any size.
Verified by DOM Architect on `origin/main` `beb44992`. No earlier CR covers this.

## Goal (What & Why)
The share card `/city/<slug>/card.svg` (1200x630, shown on every `/city/*` page and usable as a social share image) cuts off the end of its headline. On the only live city page, the headline "Who does AI name for dentists in Austin, TX?" loses its last letters: a headless-Chrome render on the box (17 Dec ~22:00 IST, fallback font) shows "Who does AI name for dentists in Austin, T". A share card with a cut-off title looks broken to buyers and on social shares.

## Scope & Constraints

### Verified facts (`ai-visibility-check/site/cities.py` on `beb44992`)
- `card_svg(m)` is at `:227-242`. The SVG is `width="1200" height="630" viewBox="0 0 1200 630"`, `font-family="Inter, Segoe UI, Arial, sans-serif"` (`:238-239`).
- The headline is one `<text>` at `x="70" y="150"`, `font-size="54"`, `font-weight="800"` (`:229`).
- `headline(m)` (`:158-159`) = `"Who does AI name for {label} in {city}?"`.
- The second line (`:230`) is `"{Label} · {city} · data date {date}"` at 30 px, y 250. The other lines (`:231-234`) are short.
- Input limits: `label` matches `[A-Za-z][A-Za-z &'-]{1,40}` (`:22`), `city` matches `[A-Za-z][A-Za-z .'-]{1,39}, [A-Z]{2}` (`:23`). Only one market file exists today: `site/data/markets/dentist__austin-tx.json`.
- Existing card tests: `tests/test_cities.py:152-161` (`test_card_svg_valid_xml`, joins all `<text>` content) and `:181` (no business names on the card).

### Measured widths (DOM Architect, PIL font metrics, box fonts; end x = 70 + text width; safe right edge = 1130, i.e. 70 px margin)
| Headline | Inter 800 | Arial-metric (Arimo / Liberation Sans Bold) |
|---|---|---|
| dentists in Austin, TX (live) | ends 1128: fits, 2 px to spare | ends 1236: **clipped** (matches DOM's 1275 in its fallback font) |
| dentists in San Francisco, CA | ends 1312: clipped | ends 1448: clipped |
| cosmetic dentists in Austin, TX | ends 1355: clipped | ends 1485: clipped |
| criminal defense lawyers in Rancho Santa Margarita, CA | ends 1938: clipped | ends 2129: clipped |
| longest allowed by the input limits | ~5000 | ~4990 |

So even with Inter the live card barely fits, and any longer trade or city clips in every font. Shrinking the font alone cannot cover the longest allowed strings. Second line: a long combo ("Criminal defense lawyers · Rancho Santa Margarita, CA · data date ...") ends ~1089 in Inter and ~1178 in Arial-metric, so it can clip too.

### Wanted
- The headline fits cleanly inside the card, ending at or before x = 1130, for every `/city/*` card, including the longest label and city the input limits allow.
- Fit by wrapping the headline onto two lines (or three if needed) at word boundaries, and/or reducing its font size. Keep it readable on the 600 px page display (half size). Keep the headline words unchanged; no truncation with "…" unless DOM shows wrapping cannot fit, and says so.
- Do not overlap the second line (y 250) or the top bar (`rect` height 14).
- Apply the same fit check to the second line (`:230`) and any other text line that can be long.
- Fonts differ by viewer (Inter, Segoe UI, Arial, others), so size for the widest common fallback (Arial-metric bold for weight 800), not only Inter. DOM may choose the method (estimate table, measured widths, or `textLength`/`lengthAdjust` as a last-resort guard) and states it.
- Keep `viewBox`, size 1200x630, colours, the other lines, `<title>`, XML escaping and `SHOW_NAMES` behaviour unchanged.
- **Before/after render check:** render the card before and after (headless Chrome or similar, $0) for the live dentists/Austin card and for long trade/city combos made in a test market folder. Put both images in the QA report or `docs/requests/assets/`.

### Out of scope
- Any deploy to the Oracle VM `/opt/avc`. Any other city-page change. Pricing or copy changes.
- $0 AI spend. No setup steps for Dvir. No ship dates.

## Acceptance Tests (offline)
1. New test in `ai-visibility-check/tests/test_cities.py`: for the live market and for test markets covering short, medium and the longest allowed label/city (limits at `:22-23`), every `<text>`/`<tspan>` line of `card_svg` ends at or before x = 1130, measured with a conservative Arial-metric bold/regular width estimate (or real font metrics if available in CI), and starts at x >= 70.
2. The headline text, joined across lines, equals `headline(m)` for each case (no lost words).
3. Headline lines stay between y 30 and y 240, so they do not hit the top bar or the second line.
4. `test_card_svg_valid_xml` and the no-names tests still pass; the SVG is valid XML.
5. Before/after renders: before shows the clipped headline; after shows the full headline and full second line inside the card, for the live card and the long combos.
6. AVC and engine suites green; QA sandbox 87/87; $0.

## Feedback Loop
The width test in CI runs over every market file in `site/data/markets/` plus the longest-allowed cases, so a future longer city or trade name fails CI instead of shipping a clipped card. The weekly QA report can re-render one card and check the right edge.

## Go-Live Gate
**NO deploy to the Oracle VM `/opt/avc`.** Cloud DOM stops at `READY TO DEPLOY <sha>` in `docs/requests/DOM-TO-GAVRIEL.md`, with written end-to-end sign-off and a QA READY report `docs/qa/<date>-<sha>.md` ($0 AI). Deploy stays behind Risk & Review CLEAR and Dvir's fresh yes. If `374befcd` is not deployed yet, DOM says whether this fix is built on top of it.

## Owner Approvals Needed
- Dvir's fresh yes before deploying AVC to the Oracle VM `/opt/avc`, routed through Gavriel. Nothing needed from Dvir now.
