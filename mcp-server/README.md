# looped-kite-mcp

A small, read-only MCP server for AI assistants (Claude, Cursor and others). Ask it to check one domain's email
setup or the links on one web page. Python standard library only, stdio transport, MIT licence, no account or key.

<!-- mcp-name: io.github.DvirBaumel8/looped-kite-mcp -->

## Tools

| Tool | What it does |
|---|---|
| `check_email_auth` | SPF, DKIM (common selectors only), DMARC and MX for one domain over public DNS-over-HTTPS, a 0-100 score and plain-English issues. |
| `check_url_links` | Status and redirect chain of one URL, the sitemaps its robots.txt declares, and the status of at most 25 links on that one page. |

All tools are `readOnlyHint: true`. Each reply ends with a `next_steps` block: links to the paid bulk versions
(Apify actors by looped_kite), tagged `utm_source=mcp&utm_medium=tool&utm_campaign=<tool>`.

A third tool, `check_ai_visibility`, exists in the code but is **off**: it is not registered unless
`MCP_ENABLE_AI_VISIBILITY=1`.

## Run

```bash
uvx looped-kite-mcp            # or: pip install looped-kite-mcp && looped-kite-mcp
```

Client config (Claude Desktop and similar):

```json
{"mcpServers": {"looped-kite": {"command": "uvx", "args": ["looped-kite-mcp"]}}}
```

## Limits (local, per install)

20 checks an hour; 3 AI-visibility checks a day when that tool is on. A counter file with timestamps only
(`<cache dir>/looped-kite-mcp/limits.json`) keeps them; it holds no identity.

## Environment variables read (the complete list)

| Name | Use |
|---|---|
| `MCP_ENABLE_AI_VISIBILITY` | `1` registers `check_ai_visibility`; anything else leaves it off. |
| `MCP_REF` | Listing tag in the AI check's `ref=dir-mcp-<tag>` (default `pypi`). |
| `XDG_CACHE_HOME`, `LOCALAPPDATA`, `HOME` | Where the counter file goes (first one set wins; `HOME` means `~/.cache`). |

## What it does not do

- No writes anywhere: no forms, no POST to the checked site, nothing changed on any server.
- No crawling: one page and at most 25 of its links. No bulk or scheduled runs (that is the paid actor's job).
- No private addresses: loopback, private, link-local and cloud-metadata addresses are refused, also after a redirect.
- No telemetry: no phone-home, no install ID, no analytics. The only hosts contacted are the URL you gave (and its
  links), `cloudflare-dns.com` / `dns.google` for DNS, and, only when the AI tool is on, `check.answertrackerai.com`.
- No page text in replies: only named fields (status codes, URLs, counts, the SPF/DMARC records). Fetched page text,
  titles and anchor text are never returned.
- No paid calls and no AI model calls.

## Security note

Every fetched URL and every redirect hop is checked against the address rules before the request. The check
resolves the host and the HTTP client resolves it again, so a DNS answer that changes between the two (rebinding)
is not covered. Responses are size-capped (page 1 MB, robots.txt 256 KB) and control characters are stripped.
Report a problem by opening an issue in the repository.

## Development

```bash
python -m unittest discover -s tests -t .      # offline, no install
python scripts/sync_core.py --check            # vendored code matches the actor sources (monorepo only)
python scripts/smoke.py                        # $0 stdio smoke with canned fixtures
```
