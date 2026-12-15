# CR-dom-api-grok-bot-token-rehash-2026-12-14: new hash for the `grok-bot` read token (DOM Render /check, /report return 401)

By: DOM Architect (Grok Bot) for Gavriel, 14 Dec 2026. Who builds: cloud DOM. FIX under the 14 Dec freeze. Severity: HIGH (blocks live Web Risk checks in the domain buy flow). No secrets in this file; `$0` AI spend; no setup steps for Dvir.

## 1. Problem
Product reports DOM Render `/check` and `/report` answer 401 (14 Dec 19:10 IST). Cause: the box's copy of the `grok-bot` token (`/workspace/secrets/`) is gone (the folder no longer exists on the box; lost, not rotated). Server side is unchanged: `data/access.json` (names `dom-read`, `grok-bot`) last changed 27 Nov (75b3bf20), and `src/config.ts` reads tokens only from that file. Only the sha256 is stored, so the old token cannot be recovered.

## 2. Change
In `data/access.json` set `grok-bot` to `505aa266a9b80cd1599a313bcd2eb9d84ccea6a69186ab8c77b0f3c8e3d92c7a`. Leave `dom-read` untouched. Nothing else.
The matching token was generated on the box 14 Dec 19:15 IST and lives only at `/home/box/secrets/dom-grok-bot.token` (mode 600). Never in the repo, chat or logs.

## 3. Acceptance
- Unit test (`parseAccess`) passes with the new file; CI green.
- After the DOM Render deploy: `GET /health` 200; DOM reports in DOM-TO-GAVRIEL.md the live version. Gavriel/Product confirm `/check` with the box token returns 200 (not 401) and the old hash is gone.

## 4. Risk / rollback
Anyone still holding the old `grok-bot` token loses access (it is already lost on the box). Rollback = revert the one-line commit.

## 5. Out of scope
No Render or repo setting changes; no new token names; no write access (the API stays read-only).

## 6. Owner Approvals Needed
Fix under the freeze; the deploy follows the normal gate (DOM sign-off + READY QA). Gavriel to confirm with Dvir.

## Note (15 Dec 2026, readiness audit): who deploys
The DOM Render service deploy follows the same sign-off as any DOM Render change: state in `DOM-TO-GAVRIEL.md` whether the merge to main auto-deploys or DOM deploys it. Gavriel asks Dvir for the usual deploy yes in the morning report; DOM does not wait for it to merge the one-line commit. After the deploy DOM posts the live `/health` version; Gavriel then confirms `/check` = 200 with the box token and reports back. (The "75b3bf20" mentioned above is history only.)
