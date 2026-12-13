# Registry sources (read 13 Dec 2026)

This CR asserts no registry rule. Each manifest follows only what is cited here. Re-read every source before a
submit: the Official Registry says it is in preview.

## Official MCP Registry: read in full

`modelcontextprotocol.io` was not reachable from the build session (network policy), so the same pages were read
from their source in the registry repository, `github.com/modelcontextprotocol/registry` at commit
`5d21edfb3968d76a4858e6d8d97b9a732a491232` (11 Dec 2026). The site pages are built from these files.

| Page | Source file read | Used for |
|---|---|---|
| https://modelcontextprotocol.io/registry/package-types (PyPI section) | `docs/modelcontextprotocol-io/package-types.mdx` | PyPI: `"registryType": "pypi"`; only `https://pypi.org`; ownership is an `mcp-name: <server name>` string in the package README (an HTML comment is fine; it must end at a boundary such as `-->`). There is no `mcpName` field for PyPI (that is npm's `package.json`). |
| https://modelcontextprotocol.io/registry/quickstart | `docs/modelcontextprotocol-io/quickstart.mdx` | GitHub auth: the name must start `io.github.<github-user>/`; `description` at most 100 characters; commands `mcp-publisher login github`, `mcp-publisher validate`, `mcp-publisher publish`; install of `mcp-publisher`. |
| (reference) | `docs/reference/server-json/official-registry-requirements.md` | Only `https://pypi.org` for PyPI; only `_meta["io.modelcontextprotocol.registry/publisher-provided"]` is kept (we put the tool list there). |
| (reference) | `docs/modelcontextprotocol-io/registry-aggregators.mdx` | Aggregators pull `GET /v0.1/servers` from the Official Registry. |
| https://static.modelcontextprotocol.io/schemas/2025-12-11/server.schema.json | fetched directly (HTTP 200) | Vendored as `server.schema.json` (sha256 `3fba09590c99f61735d234822279f4223fab9e300c0a81e81c91ab62a4114de0`); `tests/test_registry.py` validates `server.json` against it. This is the `$schema` URL the package-types page uses. |

## Smithery, Glama, PulseMCP: NOT fetched

`smithery.ai`, `glama.ai` and `pulsemcp.com` were refused by the build session's network policy on 13 Dec 2026.
What follows comes from web-search result summaries of those pages, not from reading them. Treat each line as
unverified until someone reads the page itself before the submit (release checklist step "verify sources").

| Registry | Page (not fetched) | What the search summary said | Our file |
|---|---|---|---|
| Smithery | https://smithery.ai/docs/config/smithery.yaml | `startCommand` is required; `type: stdio` for local servers; `commandFunction` is a JavaScript function returning `command`, `args`, `env`; `configSchema` is a JSON Schema for user options. | `smithery.yaml` |
| Glama | https://glama.ai/blog/2025-07-08-what-is-glamajson | `glama.json` at the repository root claims the listing; it holds `$schema` (`https://glama.ai/mcp/schemas/server.json`) and `maintainers` (GitHub user names). | `glama.json` |
| PulseMCP | https://pulsemcp.com/api/docs/v0.1 and https://pulsemcp.com/submit | Its sub-registry API carries server.json files published to the Official Registry; the direct submit form was reported paused. | `PULSEMCP.md` (no manifest) |

Neither Smithery's nor Glama's file format carries a tool list in what was seen, so the canonical tool list lives
in `server.json` (`_meta`), in the README table and in the server's own `tools/list`; a test keeps them equal.

## PyPI name check

`GET https://pypi.org/pypi/looped-kite-mcp/json` on 13 Dec 2026: HTTP 404 (the name was free). Not claimed.
