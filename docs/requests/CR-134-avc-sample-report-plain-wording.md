Status: waiting (Dvir)

Status: Dvir yes 29 Nov 2026 09:50 IST for a branch only. No merge, no Render deploy, live site must not change. Merge and deploy are a later separate yes after he sees the three files.

Who: DOM Architect, via Gavriel. DEC-083 narrowed A.

Why: Live sample (`ai-visibility-check/site/sample-report.html`, `.pdf`, `assets/sample-report.png`) still shows the internal name `pollinations` and `model-memory`, and a `0 out of 100` gauge on the placeholder Sample Dental Practice. Index and agency pages open the PDF; the index image is the PNG. The three files must stay in lockstep.

Scope: rewrite the frozen published sample only. Do not regenerate or rescore. Do not change `report_pro.py`, index, agency, hero, or pricing. Do not run B10, open forum accounts, or use v1/v2 videos.

Change:
1. Every `pollinations` and every `model-memory` (Engines line, Assistant cell, Mode column, example answer) becomes plain wording such as "Free AI model, answering from memory (no web search)." Keep the 25 Nov memory / no web search notice.
2. Drop the 0 out of 100 gauge. Put nothing in its place.
3. Keep `0/20`, the KPI `8` (`local competitors named instead`), and `12%` (`of named businesses matched an official register`) as they are.
4. Leave `91 of 104` where it sits, still labeled memory / 25 Nov. Do not move it up. Do not add 13/104.
5. Names stay Practice A–L only.

Baseline origin/main `921a6066`, sha256 prefixes html `b1a0e9ab` / pdf `55d4bee2` / png `19a8888f`. Live matched these on 29 Nov 09:51 IST.

Pass/fail: no `pollinations` or `model-memory` in html, pdf, or png; `91 of 104`, `0/20`, and `8` still present; only Practice aliases; the three files agree; live site still equals origin/main for those three files after the branch exists. At most 2 rounds. Branch only, no PR merge.

@claude issue: https://github.com/DvirBaumel8/domain-trading/issues/158 Claude edits only the three sample files plus `ai-visibility-check/tests/test_sample_report.py`, on a `claude/` branch. No PR, no merge, no Render.
