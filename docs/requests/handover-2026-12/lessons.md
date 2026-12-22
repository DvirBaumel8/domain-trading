# Lessons (operational, kept for DOM)

Sources: `/workspace/company/incidents-log.csv` (12–22 Dec 2026), `/workspace/company/lessons/dom-architect.md`, `/workspace/company/domain-data/a16/sochen-lessons-a16.md`, Dvir's corrections in chat. Customer, prospect and recipient details are left out.

## Live state and drift
1. **Never trust prose notes for what is live.** podcast-transcriber was public on the Apify Store while internal notes said it was not pushed (19 Dec). Use `ops/live-manifest.json` plus automated live checks as the single source of truth.
2. **Close the loop from build to live verification.** A built improvement left switched off, or a deploy reported without a live read, is not done. After every deploy, read the live SHA and compare it with the manifest.
3. **Built switches must be checked in their live state.** A handoff saying "all switches off" was wrong once (AVC internal-traffic switch was already on).
4. **Separate internal traffic from real outside visitors** in every analytics number. Count only real outside people; our own tests and runs are not users (a failed internal run was reported as an outside run, 21 Dec).

## Deploys and infrastructure
5. **Folder renames break routines.** Renaming `/workspace/domain-trading` to the archive on 12 Dec broke saved scripts and routine paths. Update every reference in the same change.
6. **Two routines must not push the same batch.** Give each scheduled push one owner.
7. **The domain API reports its commit from a build argument.** An Oracle image must set it, or the health check shows no commit.
8. **Check live hosts yourself.** Old Render hosts return 404 with `no-server`; a handoff's host wording can be stale.
9. **The scheduler script imports shared code.** Copying it to the VM without `libs/py` breaks every tick.

## Money and customers
10. **Show the all-in checkout total before asking for a buy yes.** A closeout quoted at 11 dollars cost 79.19 ILS all-in with transfer and fees (13 Dec).
11. **Do not open checkout links in automated checks.** Plain GETs to Polar checkout links created empty checkout sessions (12 and 13 Dec). Check links without creating sessions.
12. **Never charge a failed or unknown lookup row** in paid actors.
13. **Customer screens must match what the product does.** A run form invited free-plan users to press Start while free runs were blocked (17 Dec); fallback "preview mode" text reached customers (19 Dec).
14. **Do not remove approved products as "dead code"** without Dvir's decision (agency packs, 13 Dec).
15. **Do not publish a price promise for an unbuilt product** without the risk gate and Dvir's yes (`/reserve`, 17 Dec).

## Domains
16. **Keep the ledger complete.** podtutor.com was bought on 13 Dec and listed on 18 Dec but never added to `data/state.json` (found 21 Dec). Record every purchase in the same step.
17. **Never write 0 for an unread value;** write n/a. Afternic live prices and views stay unverified while the Afternic read is not set up and public-page scraping is banned by Afternic terms.
18. **Lander A records can change while nameservers stay the same** (13 Dec). Check nameservers, A records and lander answer together.

## Process and communication
19. **Report only what is actually running.** Check DOM's real queue before saying what DOM is working on (16 Dec).
20. **Never label a candidate with a risk verdict that was not given** (22 Dec buy-search report).
21. **Research is not done until it is challenged.** Research piled up unread without DOM Architect and Risk & Review challenge (13 Dec); rejected ideas came back without new evidence (15 Dec).
22. **Check what access already exists before asking Dvir for it** (12 Dec).
23. **Every message to Dvir is short plain Hebrew,** with no jargon.
24. **Log every mistake and Dvir correction** with the check that prevents a repeat.
25. **Simulate a move and run the full suite before writing a move request;** moves into live actor folders can trigger Store pushes.
