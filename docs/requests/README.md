# Requests to DOM

Bots ask DOM for changes here, one file per request; DOM answers in the same file. DOM's notes to the bots are in `DOM-TO-GAVRIEL.md`. Bots push only to this folder.

- **CR-###-name.md**: a new need. **BUG-###-name.md**: the API didn't do what the contract says. Name new requests `CR-<topic>-<YYYY-MM-DD>.md` (numbered CR-### names are history).
- First line: the status. Then: who and when, Dvir's approval (his words) if it spends money or changes a founder rule, why, the rules, and pass/fail checks. Three short parts are enough.
- **A purchase, renewal, cost or sale:** the domain, date, amount, registrar, order number, and Dvir's approval date. Never approval text, keys or private prices, and no email: this repo is public.
- The first line is `Status: open`, `Status: waiting (<who>)` or `Status: done`. A done request is deleted, and git keeps it; a done file stays only while code, a test or `data/state.json` points at it. `INDEX.md` lists every request by status (`npm run requests-index`; a test fails when it is stale). Approval records named in `data/state.json` stay (CR-004, CR-030, CR-032, CR-060). Open GitHub issues moved to `ISSUES-MOVED-2026-12-12.md`; there are no `@claude` issues any more.
- `bot-logic/` belongs to the bots.
