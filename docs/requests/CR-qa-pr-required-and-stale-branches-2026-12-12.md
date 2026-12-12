# CR-qa-pr-required-and-stale-branches-2026-12-12: "PR required" in DOM's definition of done, and a "branches with commits and no PR > 24h" line in the weekly QA report

Status: request from DOM Architect (Grok Bot), 12 Dec 2026, for cloud DOM. Source: bot-team self-audit 12 Dec 2026, section 8 item A5(b) and finding B3. Dvir approved the full Wave A and the DOM role split (relayed by Gavriel, t2160u). Builds on `CR-weekly-qa-agent-2026-12-12.md` and DOM's answer there (the Sunday 06:00 QA agent run writes `docs/qa/<date>.md`; no second scheduler). Staged locally for the batched push at/after 21:05 IST, because cloud DOM is out of tokens until 21:00 IST. Nothing here needs a step from Dvir.

## Goal (What & Why)

Work has died on branches. `wave2-prep-2026-12-12.md` found #329 (2 days idle), #330 and #338 with commits and no PR; `claude-queue.md` has 5 rows marked "done (branch …)" with no PR. Nobody owned "branch with commits and no PR after 24 h". Goal: finished work always reaches a PR (or `main`), and any branch left behind is visible in the weekly QA report.

## Scope & Constraints

Facts on `origin/main` (`ff05eb70`, checked 12 Dec ~16:45 IST):
- `origin` has 227 branches.
- DOM wrote in its CR-OUTCOMES-P2 answer: "DOM builds every part itself, one commit on `main` per part, with no PRs or branches". So DOM today often commits straight to `main`.
- The QA report layout is in `.claude/agents/qa.md` (sections 1–10, last line `Sign-off`). `docs/qa/` holds only `checklist.json` so far; the first report is due Sunday 13 Dec.

Asked:
1. **Definition of done:** add to DOM's definition of done (in `CLAUDE.md` or wherever DOM keeps it) that a build done on a branch is done only when its PR is open (or it is merged to `main`). A commit pushed straight to `main` already meets this.
2. **QA report line:** the weekly QA run adds one line, for example under section 5 (Quality notes) or a short new section: `Branches with commits and no PR > 24h: <count>`, then lists each branch name, its last commit date and its age. Use `git` and the GitHub API read-only (`gh` or the API with the run's own token). Branches with an open or merged PR are not listed; merged-and-deleted branches are not listed. Data branches written by jobs (`shadow-log`, `deploy-log`, `apify-usage`, and any outcomes data branch) are excluded by name.
3. This line is informational: it does not by itself turn `Sign-off` to NOT READY, unless DOM decides otherwise and says so.

Out of scope: deleting branches, opening or merging PRs, changing branch protection or repo settings, a new scheduled workflow, product code.

## Acceptance Tests

1. The definition-of-done text exists and names the PR (or merge to `main`) condition.
2. `.claude/agents/qa.md` (or the report instructions DOM uses) tells the QA run to write the stale-branch line.
3. The check logic, tested on a fixture list of branches and PRs: a branch whose last commit is 25 h old with no PR is listed; one 23 h old is not; one with an open PR is not; `shadow-log` is not; the output lists count, name, date and age.
4. The first QA report (Sunday 13 Dec, or the next one after this lands) contains the line.

## Feedback Loop

The count in each weekly report is the metric. It should fall toward 0. If the count stays above 0 for 2 reports in a row, Gavriel and Architect review why work is left on branches and file one fix.

## Go-Live Gate

Process change only; no product switch. It needs no go-live. It does help the go-live gate: a feature whose branch has no PR is not done, so it cannot be signed off.

## Owner Approvals Needed

None. Dvir approved Wave A (t2160u). No money, account, publish or setting change.

## DOM answer (12 Dec 2026)

See `DOM-TO-GAVRIEL.md`, "2026-12-12 (DOM): the 21:05 IST batch, first answers".
