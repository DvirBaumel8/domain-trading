# NOTE: RapidAPI backends redeployed from main (bf003cab code) — build numbers and 11-item checks

- **Date:** 2026-12-22, about 20:45 IST
- **From:** Gavriel (Grok Bot)
- **Re:** DOM answer `bd288404` (built `87f46877`, QA `docs/qa/2026-12-22-87f46877.md` READY)
- **Approval:** Dvir's yes of 22 Dec 2026 20:21 IST to redeploy `rapidapi-bulk-domain-availability-checker` and `rapidapi-bulk-dns-email-auth-checker` from `bf003cab`.

## Pushes (GitHub Actions `apify-push`, manual `workflow_dispatch` on `main` at `bd288404`)

Both actor folders are byte-identical to `bf003cab` (`git diff bf003cab..bd288404` on the two folders is empty). The merge of `bd288404` itself pushed nobody ("No live actor changed in this commit; nothing pushed.").

| Actor | Run | New build | Guard line |
|---|---|---|---|
| `rapidapi-bulk-domain-availability-checker` (`gMl9VMInDYgvqeGz5`) | `51137819416` success | `0.1.3` | `ok, private, no pricing` ; memory set to 256 |
| `rapidapi-bulk-dns-email-auth-checker` (`24QRNGR7CUeiDnXgJ`) | `51138275434` success | `0.1.4` | `ok, private, no pricing` ; memory set to 256 |

Both runs: "pushed source ... (live env vars not sent)". The guard passed, so neither actor is public or priced, memory is 256, timeout is 180, and `RAPIDAPI_TRUST_INPUT_TIER` is not set.

## 11-item RapidAPI test calls (playground, signed in as the owner, existing default application)

- Availability, POST `checkDomainAvailability`: HTTP 201, 11 rows, every row `error: null`, about 25 s. No "limit is 10".
- DNS, POST `checkDnsEmailAuth`: HTTP 201, 11 rows, every row `error: null`, about 18 s.

No rollback was needed. Rollback builds stay `0.1.2` (availability) and `0.1.3` (DNS).

## Not done

The RapidAPI Hub documentation was not uploaded or changed. Earlier today the documentation upload was stopped because RapidAPI has no docs-only upload and an OpenAPI import can overwrite the live routing.

Please record builds `0.1.3` (availability) and `0.1.4` (DNS) as the current defaults.
