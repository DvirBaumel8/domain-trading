# Scopes (draft app, not submitted)

Request only these. Names checked against HighLevel's marketplace docs on 5 Dec 2026.

| Scope | Why | Verified |
|---|---|---|
| `contacts.readonly` | Workflow action reads the contact's business name, website and city | named in the API docs |
| `contacts.write` | Create or update the lead contact, add the note and the tag, set the optional score field | named in the API docs |
| `charges.write` | `POST /marketplace/billing/charges`: one usage charge per completed scan | official doc for "Create a new wallet charge" lists `charges.write` |
| `workflows.readonly` | Documented prerequisite for marketplace workflow actions and triggers; the "report ready" trigger needs it | the Workflow Actions and Triggers page says to enable it |
| `locations.readonly` | After install, reads the sub-account's name to label the default form | named in the API docs (Get Location); UNVERIFIED that the install flow needs it |

Not requested: `charges.readonly` (only needed to read charges back; our own ledger holds the charge state), `locations/customFields.*` (the score and link are in the note; the optional field is written by id the installer sets), any conversations, opportunities or calendar scope.

Install types: with these five the supported path is a location-level install (token response `userType` = `Location`). An agency-level install also needs `oauth.write` (`POST /oauth/locationToken`, also used on the INSTALL webhook for future locations); the install listing call would need `oauth.readonly` and is not used. That is one more scope than Dvir approved, so it stays off until he says yes.
