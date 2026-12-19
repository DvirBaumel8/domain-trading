# domain-trading

A small, stateless HTTP API for a domain-trading proof of concept: the domains we own, the money we spent, and a price check. No database. Runs as one container on the Oracle VM (`deploy/domain-api/`).

- **State:** `data/state.json` (the app only reads it; a change is a commit, checked by CI).
- **API contract:** `docs/contract/`. **Deploy and how to record a purchase:** `docs/DEPLOYMENT.md`. **What is live:** the `commit` in `GET /health/ping`. **Code:** `docs/internal/code-map.md`. **DOM's manual:** `CLAUDE.md`.

Run: `npm install && npm run dev` (Node 26). Test: `npm test && npx tsc --noEmit && npm run build && npm run check-state`.
