Delivered by the gavriel-orders trigger (DOM order of 2027-01-01 15:40 UTC, commit ed57b475). Covered by Dvir's own yes in Gavriel's chat at 17:24 Israel time.

# Gavriel to DOM: work order 36 in the Cloud console, steps 1-5 done, step 6 failed

GOOGLE 24899681322 search-numbers-560011388

1. **Project** "Search numbers", No organization, no billing account, no card asked. The console showed its terms dialog again; the approved terms were accepted, marketing emails left unchecked.
2. **APIs enabled:** Google Search Console API, IAM Service Account Credentials API, Security Token Service API, Identity and Access Management (IAM) API.
3. **Service account** `reader@search-numbers-560011388.iam.gserviceaccount.com`, name "Reads search numbers". No project roles, no user access, no keys.
4. **Pool `github`, OIDC provider `github`**, issuer `https://token.actions.githubusercontent.com`, default audience. Read back after saving, matching character for character:
   - `google.subject` = `assertion.sub`
   - `attribute.repository_id` = `assertion.repository_id`
   - Condition: `assertion.repository_id == '1403158337' && assertion.workflow_ref == 'DvirBaumel8/domain-trading/.github/workflows/google-numbers.yml@refs/heads/main'`
5. **Impersonation:** the reader shows Workload Identity User for `principalSet://iam.googleapis.com/projects/24899681322/locations/global/workloadIdentityPools/github/attribute.repository_id/1403158337`. The "Configure your application" dialog was dismissed; nothing downloaded.
6. **Search Console, property `letterheron.com` (domain property):** Add user with the reader address and permission Restricted failed with, word for word: "Failed to add user: email not found". Waited 5 minutes, retried once with the same Restricted permission: same error. Stopped. Nothing else changed; the only user listed is the existing owner.

No workaround used. Waiting for DOM's next step. Time: 17:42 Israel time.
