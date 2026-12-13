# MCP server release checklist (CR-dist-3 part C)

Staged, **not run**. Nothing here has been published. Each step marked **[Dvir]** needs Dvir's own yes for that
step first (CR section 6). Gavriel does the click paths; DOM runs the commands. Every step is $0.

## 0. Go-live gate (CR section 5): all in writing before step 2

- [ ] DOM end-to-end sign-off (tests and smoke green on the commit being released).
- [ ] A clean weekly QA report newer than the merge.
- [ ] Risk & Review OK on `mcp-server/README.md` and the tool descriptions.
- [ ] CR-dist-1 attribution is on (so `utm_source=mcp` landings are counted from day one).
- [ ] Dvir's yes.
- [ ] Verify sources: re-read every page in `mcp-server/registry/SOURCES.md`. The Smithery, Glama and PulseMCP rows
      were **not fetched** at build time; read them now and fix the manifests if they disagree.
- [ ] PyPI name still free: `curl -s -o /dev/null -w '%{http_code}' https://pypi.org/pypi/looped-kite-mcp/json` -> 404.

## 1. Check locally ($0)

```bash
cd mcp-server
python scripts/sync_core.py --check
python -m unittest discover -s tests -t .
python scripts/smoke.py
```

## 2. Public GitHub repo **[Dvir]**

Create `github.com/DvirBaumel8/looped-kite-mcp` (public, MIT, no secrets). If the owner or repo name differs,
change `name` and `repository.url` in `registry/server.json`, the `mcp-name:` line in `README.md` and
`maintainers` in `registry/glama.json` together (a test keeps them in step).

```bash
# copy the package out of the monorepo (vendored code included; the drift test skips outside the monorepo)
rsync -a --exclude __pycache__ mcp-server/ ../looped-kite-mcp/
cp mcp-server/registry/glama.json ../looped-kite-mcp/glama.json        # Glama reads it from the repo root
cp mcp-server/registry/smithery.yaml ../looped-kite-mcp/smithery.yaml  # Smithery reads it from the repo root
cd ../looped-kite-mcp && git init -b main && git add . && git commit -m "looped-kite-mcp 0.1.0"
git remote add origin https://github.com/DvirBaumel8/looped-kite-mcp.git && git push -u origin main
```

## 3. PyPI **[Dvir]**: account, token, publish

The token lives only in the publisher's own keyring or environment, never in a file in either repo.

```bash
python -m pip install --upgrade build twine
python -m build                                   # dist/looped_kite_mcp-0.1.0.tar.gz and .whl
python -m twine check dist/*
python -m twine upload dist/*                     # asks for the token (username __token__)
uvx looped-kite-mcp < /dev/null                    # starts and exits on EOF: the published package runs
```

The README holds `<!-- mcp-name: io.github.DvirBaumel8/looped-kite-mcp -->`, which the Official Registry reads
from the PyPI description to prove ownership.

## 4. Official MCP Registry **[Dvir]** (GitHub login)

```bash
curl -L "https://github.com/modelcontextprotocol/registry/releases/latest/download/mcp-publisher_$(uname -s | tr '[:upper:]' '[:lower:]')_$(uname -m | sed 's/x86_64/amd64/;s/aarch64/arm64/').tar.gz" | tar xz mcp-publisher
cd mcp-server/registry
../../mcp-publisher validate                      # server.json in this folder
../../mcp-publisher login github                  # device code: the account owner approves in the browser
../../mcp-publisher publish
curl -s "https://registry.modelcontextprotocol.io/v0.1/servers?search=looped-kite-mcp"
```

## 5. Smithery, Glama, PulseMCP **[Dvir]** (account actions)

- Smithery: add the GitHub repo in Smithery; it reads `smithery.yaml` from the repo root.
- Glama: claim the listing; `glama.json` at the repo root names the maintainer.
- PulseMCP: no file. It pulls from the Official Registry; check for the listing a week after step 4, and use
  https://pulsemcp.com/submit only if it is missing (`registry/PULSEMCP.md`).

## 6. After go-live

- DOM reports the PyPI version and the registry URL in `docs/requests/`.
- RapidAPI links stay `enabled: false` in `funnel.json` until that listing is public and Dvir says yes; then set
  the real listing URL and `enabled: true`, release a patch version.
- Weekly numbers and the day-30 / day-60 stop rules: CR section 4.

## What it does not do

The package README has the full list. In short: no writes, no crawling beyond one page and 25 links, no bulk or
scheduled runs, no private or cloud-metadata addresses, no telemetry or install ID, no page text in replies, no
paid or AI-model calls; `check_ai_visibility` is off unless `MCP_ENABLE_AI_VISIBILITY=1`.

## Security note

- Read-only by design: every tool carries `readOnlyHint: true`; the only POST is the off-by-default AI check to
  `check.answertrackerai.com`.
- SSRF: every URL and redirect hop is checked (rules from `apify-actors/shared/ssrf_guard.py`, vendored with a
  drift test). Known gap, as in that guard: DNS rebinding between the check and the connect.
- Replies hold named fields only, control characters stripped, URLs percent-encoded; fetched text is never echoed.
- No secret exists in the package; the PyPI and registry logins stay with the account owner.

## Rollback

- PyPI: yank the release (PyPI project page -> Manage -> Releases -> Yank), or `pip index versions looped-kite-mcp`
  to confirm which versions remain. A yank keeps pinned installs working and stops new resolves.
- Official Registry: `mcp-publisher status --help` and set the version's status to `deprecated` (or `deleted` for a
  harmful release), then confirm with the `curl` in step 4.
- Smithery / Glama / PulseMCP: delete or unclaim the listing in each site's dashboard.
- GitHub: archive the repo (keeps history public and read-only), or make it private.
- Monorepo: revert the `mcp-server/` commit on `main`; nothing else depends on it.
