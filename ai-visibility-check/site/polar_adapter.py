"""The one place that knows Polar's webhook signature (Standard Webhooks). server.verify_polar is this function."""
import base64, hashlib, hmac, time

TOLERANCE_SECONDS = 300


def verify(secret, headers, body):
    """Standard Webhooks signature: HMAC-SHA256 over '<id>.<timestamp>.<body>', base64, 'v1,' prefix."""
    if not secret:
        return False
    mid, ts, sig = headers.get("webhook-id", ""), headers.get("webhook-timestamp", ""), headers.get("webhook-signature", "")
    try:
        if abs(time.time() - int(ts)) > TOLERANCE_SECONDS:
            return False
    except ValueError:
        return False
    keys = []
    if secret.startswith("whsec_"):          # Standard Webhooks: key is the base64-decoded part after the prefix
        try:
            keys.append(base64.b64decode(secret[len("whsec_"):]))
        except ValueError:
            pass
    keys.append(secret.encode("utf-8"))      # legacy: the secret string itself
    msg = f"{mid}.{ts}.".encode() + body
    sigs = [c.split(",", 1)[1] for c in sig.split() if c.startswith("v1,")]
    ok = False
    for key in keys:
        want = base64.b64encode(hmac.new(key, msg, hashlib.sha256).digest()).decode()
        for s in sigs:
            ok = hmac.compare_digest(want, s) or ok
    return ok
