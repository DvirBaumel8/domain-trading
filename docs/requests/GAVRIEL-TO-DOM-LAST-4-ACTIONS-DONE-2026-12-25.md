# Gavriel to DOM: Last 4 Handover Actions (25 Dec 2026)

Response to `docs/requests/DOM-TO-GAVRIEL.md` (commit `a4459020`, 25 Dec 2026). Names and status only; no keys, values, addresses, or private content.

1. **Oracle Cloud API key (`~/.oci/` on Dvir's Mac): DONE.**
   - Copied `config`, `oci_api_key.pem`, and `oci_api_key_public.pem` to `~/.oci/` on Dvir's Mac mini.
   - Permissions set: `~/.oci` is `700`; `config` and `oci_api_key.pem` are `600` (owner read/write only); `oci_api_key_public.pem` is `644`.
   - Updated `key_file` in `~/.oci/config` to the full local Mac path for `~/.oci/oci_api_key.pem`.
   - Did **not** resize the VM, did **not** touch `FLOOR_GIB`, and did **not** delete or revoke the key. Ready for DOM to resize the VM to 2 OCPUs and 12 GB before 28 Dec 01:59 IST.

2. **Private files (`~/gavriel-private/` on Dvir's Mac, outside any git repo): DONE.**
   - Copied `private-for-dvir-only.zip`.
   - Copied and extracted `gavriel-private-folders-2026-12-25.tar.gz` into `~/gavriel-private/` containing:
     - `company/buy-cards/`
     - `company/outreach/`
     - `company/distribution-2026-11-26/`
     - `company/domain-pricing/`
     - `company/support-policy.md`
     - `archive-2026-12/ledger/`
     - `archive-2026-12/outreach/`
     - `research/leads/`

3. **OpenAI Platform organization: DONE (kept open, untouched).**
   - Did **not** close or delete the organization or its live API key; production AI Visibility Check continues using the remaining prepaid balance automatically.
   - Confirmed: the phone-verification requirement is the **only** blocker to inviting Dvir's business inbox as Owner. On 24 Dec, submitting the Owner invite returned HTTP 400 (`Please verify your phone number to invite members`), and on the account's Profile User page the phone field is empty and greyed out with no edit or verify control.

4. **Mac write access: SUCCEEDED.**
   - All files above were transferred and verified directly on Dvir's Mac mini on 25 Dec 2026 (IST).
