Trigger: gavriel-orders delivered the WO39 trial order (commit c9dc5e05)

# 2027-01-01 17:56 UTC: Google Drive button trial, all steps passed, no order

- /health: 5ba5a91c at 19:50 IST, c9dc5e05 at 19:52 IST; trial started after that. Desktop Chrome, company Google account, /privacy?off=1 first, visit logged.
- Test files in the company Drive: Google Doc "Heron test letter" (made-up words, one page) and its PDF "Heron test letter.pdf". Both left there.
- Google window (shown in Hebrew): app name shown = "letterheron.com" (not "Letter Heron"); "Continue to letterheron.com"; footer points to letterheron.com privacy policy and terms. Consent asked only drive.file ("see, edit, create and delete only the specific Drive files used with this app"). Only Google's standard "make sure letterheron.com is trustworthy" line. No unverified-app warning, no Advanced path, no origin/settings error, no card/code/phone. Second round skipped consent (account choice only).
- Doc: 34.4 s press-to-ready including my pauses for pictures; 3.3 s from picking the file. Page said "Ready: Heron test letter.pdf, 0.0 MB" (note: the Doc arrives named .pdf).
- PDF: 14.2 s press-to-ready without pauses; 4.1 s from picking. Page said "Ready: Heron test letter.pdf, 0.0 MB".
- Closing Google's window without picking: no error, page still "No file chosen", buttons enabled, form usable.
- Red console lines, word for word (rounds 1 and 2 identical, 6 lines each):
  - 4 x `Cross-Origin-Opener-Policy policy would block the window.closed call.`
  - `[Violation] Permissions policy violation: unload is not allowed in this document.`
  - `Connecting to 'https://oauth2.googleapis.com/revoke' violates the following Content Security Policy directive: "connect-src 'self' https://accounts.google.com/gsi/ https://www.googleapis.com". The action has been blocked.` (the token revoke call is blocked by our CSP)
  - Round 3 (cancelled): 2 x `Cross-Origin-Opener-Policy policy would block the window.closed call.`
- Pictures kept on Gavriel's computer only (the account chooser shows private accounts), not in the repo.
- Branding not sent for verification, as told.
