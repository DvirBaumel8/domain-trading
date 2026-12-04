# Scopes

The app requests the minimum. Anything not listed is not requested.

| Scope | Why |
|---|---|
| `locations.readonly` | Reads the business name, website and city of the business account where the app is installed. These are the only account fields the app needs, to know which business to ask the AI engines about. Read-only: the app never changes anything in the account. |

No contacts, conversations, opportunities, calendars or write scopes are requested.

Note: the company-level calls used for bulk install (`/oauth/installedLocations`, `/oauth/locationToken`) are OAuth plumbing. Check in the Marketplace app settings whether the platform requires extra `oauth.*` scopes for them; if it does, add them here with a reason before submitting.
