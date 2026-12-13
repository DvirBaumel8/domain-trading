"""Helpers shared by the scenarios and by humans: service URLs, HTTP calls (loopback only), webhook signing.

Signing:
  polar_headers(body_bytes, secret=None)  Standard Webhooks headers (webhook-id / -timestamp / -signature), secret from qa/env/avc.env
  ghl_signature(body_bytes)               X-GHL-Signature (Ed25519, base64) with the QA private key in qa/.state/keys (never committed)
  ghl_context(location_id)                the encrypted user context the in-app page needs (CryptoJS format, QA shared secret)
"""
import base64, hashlib, hmac, json, os, sys, time, urllib.error, urllib.parse, urllib.request, uuid

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import safe_http  # noqa: E402

QA = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(QA)


def state_dir():
    d = os.environ.get("QA_STATE") or os.path.join(QA, ".state", "current")
    return os.path.realpath(d)


def services():
    with open(os.path.join(state_dir(), "services.json")) as f:
        return json.load(f)


def url(name):
    return services()["urls"][name]


def read_env(name):
    out = {}
    for line in open(os.path.join(QA, "env", name + ".env"), encoding="utf-8"):
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k, v = line.split("=", 1)
            out[k] = v
    return out


class Resp:
    def __init__(self, status, body, headers):
        self.status, self.body, self.headers = status, body, headers

    @property
    def text(self):
        return self.body.decode("utf-8", "replace")

    def json(self):
        return json.loads(self.body or b"{}")


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):
        return None


_OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}), _NoRedirect)


def call(method, full_url, body=None, headers=None, form=None, json_body=None, timeout=60):
    """One HTTP call. Refuses anything that is not loopback. Never follows redirects. Returns Resp (also for 4xx/5xx)."""
    host = urllib.parse.urlsplit(full_url).hostname
    if host not in ("127.0.0.1", "localhost"):
        raise RuntimeError("qa.call refuses non-loopback url " + full_url)
    safe_http.assert_safe_url(full_url)         # never a /go/ or Polar checkout URL, even on loopback (INC-2026-12-13-01)
    h = dict(headers or {})
    if json_body is not None:
        body = json.dumps(json_body).encode(); h.setdefault("Content-Type", "application/json")
    if form is not None:
        body = urllib.parse.urlencode(form).encode(); h.setdefault("Content-Type", "application/x-www-form-urlencoded")
    if isinstance(body, str):
        body = body.encode()
    req = urllib.request.Request(full_url, data=body, method=method, headers=h)
    try:
        with _OPENER.open(req, timeout=timeout) as r:
            return Resp(r.status, r.read(), dict(r.headers))
    except urllib.error.HTTPError as e:
        return Resp(e.code, e.read(), dict(e.headers))


# ---- Polar ----------------------------------------------------------------------------------------------------------------
def polar_secret():
    return read_env("avc")["POLAR_WEBHOOK_SECRET"]


def polar_headers(body, secret=None, mid=None, ts=None):
    secret = secret or polar_secret()
    mid = mid or "evt-qa-" + uuid.uuid4().hex[:12]
    ts = str(int(ts if ts is not None else time.time()))
    key = base64.b64decode(secret[len("whsec_"):])
    mac = hmac.new(key, f"{mid}.{ts}.".encode() + body, hashlib.sha256).digest()
    return {"webhook-id": mid, "webhook-timestamp": ts, "webhook-signature": "v1," + base64.b64encode(mac).decode(), "Content-Type": "application/json"}


# ---- GHL ------------------------------------------------------------------------------------------------------------------
def ghl_signature(body):
    from cryptography.hazmat.primitives.serialization import load_pem_private_key
    with open(os.path.join(QA, ".state", "keys", "ghl_ed25519_private.pem"), "rb") as f:
        k = load_pem_private_key(f.read(), None)
    return base64.b64encode(k.sign(body)).decode()


def ghl_webhook_headers(body):
    return {"X-GHL-Signature": ghl_signature(body), "Content-Type": "application/json"}


def ghl_context(location_id):
    sys.path.insert(0, os.path.join(ROOT, "ghl-app"))
    import page  # the product's own CryptoJS-compatible encrypt helper (read only use)
    return page.encrypt_context({"activeLocation": location_id}, read_env("ghl-app")["GHL_SHARED_SECRET"])
