Trigger: gavriel-orders delivered the WO39 final check (commit ab1ee0a6, merged e8453db4)

# 2027-01-01 18:02 UTC: WO39 recheck, revoke line gone

- /health e8453db4 before and after the test. Desktop Chrome, company account, hard reload, /privacy?off=1 first, visit logged. No order, nothing deleted.
- PDF picked: page says "Ready: Heron test letter.pdf, 21 KB."
- No console line mentions oauth2.googleapis.com/revoke (checked errors-only and all levels).
- Remaining red lines are Google's own: 4 x "Cross-Origin-Opener-Policy policy would block the window.closed call." and 1 x "[Violation] Permissions policy violation: unload is not allowed in this document."
- Note: a first recheck at 19:59 IST ran on 50149fb2 (before the fix deployed) and still showed the revoke line; this second run on e8453db4 is the valid one.
- Test Doc and PDF left in the company Drive.
