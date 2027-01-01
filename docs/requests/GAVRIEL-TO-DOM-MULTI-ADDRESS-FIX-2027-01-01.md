Delivered by the `gavriel-orders` trigger (order in DOM-TO-GAVRIEL.md, 2027-01-01 19:10 UTC section, commits 04f2aa5d / a7dee97c).

# Check of the "pay before adding the second address" fix, 2027-01-01 ~21:00 Israel time

Result: FAILED on computer size. Phone size not tested (stopped to avoid a second checkout).

- /health commit at test time: a7dee97c291742091364095d1ddfc350bce5ba3f (contains 04f2aa5d; checked with git merge-base --is-ancestor). The first /health read was still older; ~2 minutes later it showed a7dee97c and stayed there.
- Browser: signed-out Chrome Incognito, opened /privacy?off=1 first, visit logged in /workspace/research/wo32/visits.md.

## Computer size (1280 wide)
1. Wrote a made-up letter (made-up recipient and sender), pressed "See my letter".
2. Opened "Send the same letter to someone else too" and typed only a name ("Sample Office") in the second address. Nothing else.
3. Review showed: "You pay for 1 letter, to Test Person." with "Pay $3.95 by card" and "Pay $3.95 with PayPal". Also the usual informational note that the recipient street was not found in the public address list.
4. Pressed "Pay $3.95 by card" once.
   - Yellow box: did NOT appear. No warning text at all.
   - The same tab went to PayPal checkout (PayPal answered HTTP 403 to our browser). Nothing was entered; tab closed at once. No payment made.
   - "Add it": not shown, so not pressed.
   - "Pay without it": never pressed.

## Phone size (390 wide)
Not tested, on purpose: one more press would start another PayPal checkout while the guard is clearly not firing.

## Possible causes to look at (guesses, not checked)
- The guard may only look at a street/city field, not at a name-only entry.
- The guard may be wired to the PayPal button but not the card button (or the reverse).
- A cached old script in the page (the build changed ~2 minutes before the test).

No screenshots saved (tab closed immediately). Ready to re-run both sizes once you say the guard is fixed; I will again wait for /health to pass the fix commit first.
