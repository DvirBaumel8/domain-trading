"""HighLevel install and connection: OAuth callback, encrypted tokens per location, refresh, install and uninstall webhooks,
plan capture. Needs the `cryptography` package (Fernet for tokens at rest, Ed25519 for webhook signatures).

Routes (wired in app.py): GET /oauth/callback?code=, POST /webhooks/ghl.
A location's token is only ever read by that location's id (the CRM asks `Installs.token(location_id)`), the ciphertext is
bound to its location, and a status other than `connected` yields no token at all: the form then answers not_installed.
Tokens, codes and secrets are never logged: only location ids, statuses and HTTP status numbers.
Unverified platform details are listed in README.md."""
import base64, datetime, hashlib, json, logging, re, threading, time, urllib.error, urllib.parse, urllib.request

import config, domains

log = logging.getLogger("health.install")

class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):        # a 3xx is returned as an error status, never followed (the bearer token stays put)
        return None


_OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}), _NoRedirect)     # no proxy env vars, no redirects

API = "https://services.leadconnectorhq.com"
API_VERSION = "2021-07-28"
CHOOSE_LOCATION = "https://marketplace.gohighlevel.com/v2/oauth/chooselocation"       # official Authorization page; white-label: marketplace.leadconnectorhq.com/v2/oauth/chooselocation
SCOPES = ("locations.readonly", "workflows.readonly")
REFRESH_MARGIN = 600            # refresh when under 10 minutes remain
SIGNATURE_HEADER = "X-GHL-Signature"
ID = re.compile(r"^[A-Za-z0-9_-]{1,64}$")

# HighLevel's published Ed25519 webhook keys (SPKI DER, base64), same two as ghl-app/config.py; override with HEALTH_WEBHOOK_ED25519_KEYS.
PUBLISHED_ED25519_KEYS = (
    "MCowBQYDK2VwAyEAzhX2Zu2n99HuGVhwjXS13e9gkypdaI/p6YN8XLpFLOY=",
    "MCowBQYDK2VwAyEAi2HR1srL4o18O8BRa7gVJY7G7bupbN3H9AwJrHCDiOg=",
)


FUTURE_SKEW = 60                # seconds a webhook timestamp may be ahead of our clock


def _event_time(value):
    """Epoch seconds from a payload timestamp (ISO 8601 string, or epoch seconds or milliseconds, number or digit string); None when absent or unreadable."""
    if isinstance(value, bool) or value is None:
        return None
    try:
        if isinstance(value, str):
            v = value.strip()
            if not v:
                return None
            try:
                value = float(v)
            except ValueError:
                d = datetime.datetime.fromisoformat(v.replace("Z", "+00:00").replace("z", "+00:00"))
                if d.tzinfo is None:
                    d = d.replace(tzinfo=datetime.timezone.utc)
                return d.timestamp()
        value = float(value)
        if value != value or value in (float("inf"), float("-inf")) or value <= 0:
            return None
        return value / 1000.0 if value >= 1e11 else value
    except (ValueError, TypeError, OverflowError, OSError):
        return None


class HtmlOut(str):
    """An HTML body (app.py turns it into a page)."""


class RedirectTo(str):
    """A 302 target."""


def _err(code, message):
    return {"error": {"code": code, "message": message, "details": {}}}


def default_http(method, url, form=None, headers=None):
    """One call to HighLevel -> (status, dict). No proxy, no redirects, bodies never logged. Tests inject their own."""
    data = urllib.parse.urlencode(form).encode() if form is not None else None
    h = {"Accept": "application/json", "Version": API_VERSION, "User-Agent": "DomainSiteHealth/0.1", **(headers or {})}
    if data is not None:
        h["Content-Type"] = "application/x-www-form-urlencoded"
    req = urllib.request.Request(url, data=data, method=method, headers=h)
    try:
        with _OPENER.open(req, timeout=15) as r:
            status, raw = r.status, r.read()
    except urllib.error.HTTPError as e:
        status, raw = e.code, e.read()
    try:
        body = json.loads(raw or b"{}")
    except ValueError:
        body = {}
    return status, body if isinstance(body, dict) else {}


class InstallError(Exception):
    pass


class Cipher:
    """Fernet (AES-128-CBC + HMAC-SHA256) with a key derived from HEALTH_TOKEN_KEY. The plaintext carries the location id, so a
    ciphertext copied into another location's row does not decrypt for it."""
    def __init__(self, raw_key):
        from cryptography.fernet import Fernet
        from cryptography.hazmat.primitives import hashes
        from cryptography.hazmat.primitives.kdf.hkdf import HKDF
        if not raw_key:
            raise InstallError("no_token_key")
        key = HKDF(algorithm=hashes.SHA256(), length=32, salt=None, info=b"health-app token encryption v1").derive(raw_key.encode())
        self.f = Fernet(base64.urlsafe_b64encode(key))

    def seal(self, owner, value):
        return self.f.encrypt(json.dumps({"o": owner, "v": value}).encode()).decode()

    def open(self, owner, blob):
        try:
            d = json.loads(self.f.decrypt(blob.encode()))
        except Exception:
            raise InstallError("undecryptable")
        if d.get("o") != owner:
            raise InstallError("wrong_owner")
        return d["v"]


def webhook_keys():
    """Usable Ed25519 public keys: HEALTH_WEBHOOK_ED25519_KEYS (PEM blocks or base64 SPKI, comma separated), else the published two."""
    try:
        from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
        from cryptography.hazmat.primitives.serialization import load_der_public_key, load_pem_public_key
    except ImportError:
        return []
    raw = config.get()["WEBHOOK_KEYS"]
    entries = list(PUBLISHED_ED25519_KEYS) if not raw else re.findall(r"-----BEGIN PUBLIC KEY-----.*?-----END PUBLIC KEY-----", raw, re.S)
    if raw:
        entries += [e.strip() for e in re.sub(r"-----BEGIN PUBLIC KEY-----.*?-----END PUBLIC KEY-----", "", raw, flags=re.S).split(",") if e.strip()]
    keys = []
    for e in entries:
        try:
            k = load_pem_public_key(e.encode()) if e.startswith("-----BEGIN") else load_der_public_key(base64.b64decode("".join(e.split()), validate=True))
        except Exception:
            continue
        if isinstance(k, Ed25519PublicKey):
            keys.append(k)
    return keys


def verify_webhook(body, signature_b64):
    """Ed25519 over the raw body (X-GHL-Signature) against any configured key."""
    try:
        sig = base64.b64decode(signature_b64 or "", validate=True)
    except Exception:
        return False
    for key in webhook_keys():
        try:
            key.verify(sig, body)
            return True
        except Exception:
            continue
    return False


def _header(headers, name):
    try:
        items = headers.items()
    except AttributeError:
        return ""
    for k, v in items:
        if str(k).lower() == name.lower():
            return (v or "").strip()
    return ""


def plan_kind_for(plan_id):
    """"paid" / "free" for a plan id the owner listed in env, else None (unknown ids never change a plan)."""
    if not isinstance(plan_id, str) or not plan_id:
        return None
    c = config.get()
    if plan_id in c["PAID_PLAN_IDS"]:
        return "paid"
    if plan_id in c["FREE_PLAN_IDS"]:
        return "free"
    return None


def features(plan_kind):
    """Option A (CR section 6): the paid plan adds the workflow trigger and change history. Only changes what is offered, never a charge."""
    return "all" if plan_kind == "paid" else "basic"


class Installs:
    def __init__(self, store, http=default_http, clock=time.time):
        self.store, self.http, self.clock = store, http, clock
        self._locks, self._guard = {}, threading.Lock()

    def _lock(self, key):
        with self._guard:
            return self._locks.setdefault(key, threading.RLock())

    def _cipher(self):
        return Cipher(config.get()["TOKEN_KEY"])

    def configured(self):
        c = config.get()
        try:
            self._cipher()
        except (InstallError, ImportError):
            return False
        return bool(c["CLIENT_ID"] and c["CLIENT_SECRET"])

    # ---- tokens ----
    def _token_call(self, form):
        c = config.get()
        try:
            return self.http("POST", API + "/oauth/token", form={"client_id": c["CLIENT_ID"], "client_secret": c["CLIENT_SECRET"], **form})
        except (OSError, ValueError):
            return 0, {}

    @staticmethod
    def _tokens_ok(data):
        return isinstance(data.get("access_token"), str) and isinstance(data.get("refresh_token"), str) and data["access_token"] and data["refresh_token"]

    def _expires_at(self, data):
        try:
            return self.clock() + int(data.get("expires_in") or 0)
        except (TypeError, ValueError):
            return self.clock()

    def _save_location(self, location_id, company_id, user_type, data, scopes=None):
        cipher = self._cipher()
        self.store.put_install(location_id, company_id, user_type, cipher.seal(location_id, data["access_token"]),
                               cipher.seal(location_id, data["refresh_token"]), self._expires_at(data),
                               data.get("scope") or scopes or " ".join(SCOPES))

    def token(self, location_id):
        """The location's access token, refreshed first when under REFRESH_MARGIN remain. None when the location is not connected."""
        if not isinstance(location_id, str) or not ID.match(location_id):
            return None
        with self._lock(location_id):
            row = self.store.get_install(location_id)
            if not row or row["status"] != "connected" or not row["access_enc"]:
                return None
            try:
                cipher = self._cipher()
                access, refresh = cipher.open(location_id, row["access_enc"]), cipher.open(location_id, row["refresh_enc"])
            except (InstallError, ImportError):
                log.warning("tokens for location %s cannot be read; needs reconnect", location_id)
                self.store.mark_needs_reconnect(location_id)
                return None
            if row["expires_at"] - self.clock() >= REFRESH_MARGIN:
                return access
            status, data = self._token_call({"grant_type": "refresh_token", "refresh_token": refresh, "user_type": row["user_type"] or "Location"})
            if status == 200 and self._tokens_ok(data) and data.get("locationId", location_id) == location_id:
                self._save_location(location_id, row["company_id"], row["user_type"], data, row["scopes"])
                log.info("refreshed token for location %s", location_id)
                return data["access_token"]
            # A rejected refresh (4xx) never recovers by itself. A network or 5xx failure is retried on the next call
            # while the current token is still valid; once it has expired the install needs reconnecting too.
            mismatch = status == 200 and data.get("locationId", location_id) != location_id      # never keep a token for another location
            rejected = mismatch or (400 <= status < 500 and status not in (408, 429))
            if rejected or row["expires_at"] <= self.clock():
                log.warning("refresh failed for location %s (http %s); needs reconnect", location_id, status)
                self.store.mark_needs_reconnect(location_id)
                return None
            log.warning("refresh failed for location %s (http %s); will retry", location_id, status)
            return access

    def refresh_due_report(self, within=3600, now=None):
        """For the scheduler: refreshes every connected location that expires within `within` seconds.
        -> {"tried", "renewed", "failed"} (failed = the install now needs a reconnect)."""
        at = self.clock() if now is None else now
        rep = {"tried": 0, "renewed": 0, "failed": 0}
        for loc, expires_at in self.store.due_installs():
            if (expires_at or 0) - at >= within:
                continue
            rep["tried"] += 1
            self.token(loc)
            row = self.store.get_install(loc)
            if row and row["status"] == "needs_reconnect":
                rep["failed"] += 1
            elif row and row["status"] == "connected" and (row["expires_at"] or 0) > (expires_at or 0):
                rep["renewed"] += 1
        return rep

    def refresh_due(self, within=3600):
        """Returns how many were tried."""
        return self.refresh_due_report(within)["tried"]

    def status(self, location_id):
        """connected | needs_reconnect | uninstalled | not_installed"""
        return self.store.install_status(location_id) or "not_installed"

    # ---- install ----
    def _company_token(self, company_id):
        with self._lock("company:" + company_id):
            row = self.store.get_company(company_id)
            if not row:
                return None
            cipher = self._cipher()
            try:
                access, refresh = cipher.open("company:" + company_id, row["access_enc"]), cipher.open("company:" + company_id, row["refresh_enc"])
            except InstallError:
                return None
            if row["expires_at"] - self.clock() >= REFRESH_MARGIN:
                return access
            status, data = self._token_call({"grant_type": "refresh_token", "refresh_token": refresh, "user_type": "Company"})
            if status != 200 or not self._tokens_ok(data):
                log.warning("company refresh failed for company %s (http %s)", company_id, status)
                return None
            self._save_company(company_id, data)
            return data["access_token"]

    def _save_company(self, company_id, data):
        cipher, owner = self._cipher(), "company:" + company_id
        self.store.put_company(company_id, cipher.seal(owner, data["access_token"]), cipher.seal(owner, data["refresh_token"]), self._expires_at(data))

    def _website(self, location_id, token):
        """The business account's website (to prefill the domain), or None. Any failure means no prefill."""
        try:
            status, data = self.http("GET", f"{API}/locations/{urllib.parse.quote(location_id, safe='')}", headers={"Authorization": "Bearer " + token})
        except (OSError, ValueError):
            return None
        loc = data.get("location") if isinstance(data.get("location"), dict) else data
        return domains.normalize(loc.get("website")) if status == 200 and isinstance(loc.get("website"), str) else None

    def _connect_from_company(self, company_id, location_id):
        company_token = self._company_token(company_id)
        if not company_token:
            raise InstallError("no_company_token")
        status, data = self.http("POST", API + "/oauth/locationToken", form={"companyId": company_id, "locationId": location_id},
                                 headers={"Authorization": "Bearer " + company_token})
        if status not in (200, 201) or not self._tokens_ok(data):
            raise InstallError(f"locationToken http {status}")
        self._finish_location(location_id, company_id, "Location", data)

    def _finish_location(self, location_id, company_id, user_type, data):
        with self._lock(location_id):
            self._save_location(location_id, company_id, user_type, data)
            site = self._website(location_id, data["access_token"])
            if site and not self.store.domain_of(location_id):
                self.store.put_domain(location_id, site)
        log.info("connected location %s", location_id)

    def callback(self, query):
        code = (query.get("code") or [""])[0]
        if not code:
            return 400, _err("missing_code", "code is required")
        if not self.configured():
            return 503, _err("not_configured", "Install is not configured")
        status, data = self._token_call({"grant_type": "authorization_code", "code": code, "redirect_uri": config.get()["BASE_URL"] + "/oauth/callback"})
        if status != 200 or not self._tokens_ok(data):
            log.warning("install failed: token endpoint http %s", status)
            return 502, _err("oauth_failed", "The platform rejected the install")
        user_type, company_id = data.get("userType") or data.get("user_type"), data.get("companyId")
        company_id = company_id if isinstance(company_id, str) and ID.match(company_id) else None
        try:
            if user_type == "Location" and isinstance(data.get("locationId"), str) and ID.match(data["locationId"]):
                self._finish_location(data["locationId"], company_id, "Location", data)
                return 200, HtmlOut(self.success_page(1))
            if user_type == "Company" and company_id:
                self._save_company(company_id, data)
                # approvedLocations is in the token response; /oauth/installedLocations would need oauth.readonly, which is not requested
                approved = data.get("approvedLocations")
                ids = [x for x in approved if isinstance(x, str) and ID.match(x)] if isinstance(approved, list) else []
                for loc in ids:
                    self._connect_from_company(company_id, loc)
                return 200, HtmlOut(self.success_page(len(ids)))
        except InstallError as e:
            log.warning("install failed: %s", e)
            return 502, _err("oauth_failed", "The platform rejected the install")
        return 400, _err("bad_user_type", "unsupported user type")

    def success_page(self, n):
        return ('<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
                f'<title>Connected - {config.APP_NAME}</title></head><body><main><h1>Connected</h1>'
                f'<p>{n} business account(s) connected. Open the app from your menu to see the email domain health.</p></main></body></html>')

    # ---- webhooks ----
    def webhook(self, headers, body):
        if not verify_webhook(body, _header(headers, SIGNATURE_HEADER)):
            return 401, _err("bad_signature", "invalid webhook signature")
        try:
            payload = json.loads(body or b"{}")
            if not isinstance(payload, dict):
                raise ValueError
        except ValueError:
            return 400, _err("bad_json", "body must be a JSON object")
        wid, kind = payload.get("webhookId"), payload.get("type")
        loc = payload.get("locationId") or payload.get("id")
        company = payload.get("companyId")
        loc = loc if isinstance(loc, str) and ID.match(loc) else None
        company = company if isinstance(company, str) and ID.match(company) else None
        # Replay: a stale or far-future timestamp is refused; then the webhookId (else the hash of the signed body) is claimed once.
        sent = _event_time(payload.get("timestamp"))
        fresh = False
        if sent is not None:
            age = self.clock() - sent
            if age > config.get()["WEBHOOK_MAX_AGE"] or age < -FUTURE_SKEW:
                return 400, _err("stale_webhook", "the webhook is too old or dated in the future")
            fresh = True
        has_id = isinstance(wid, str) and bool(wid)
        key = wid[:200] if has_id else "wh:" + hashlib.sha256(body or b"").hexdigest()
        if not self.store.claim_webhook(key, loc or ("company:" + company if company else None)):
            return 200, {"ok": True, "duplicate": True}
        try:
            if kind == "INSTALL" and loc:
                self.plan_from(loc, payload.get("planId"))
                if self.store.install_status(loc) == "uninstalled" and not (fresh or has_id):
                    return 200, {"ok": True, "ignored": True}     # a bare replay cannot reconnect: only the OAuth callback does
                self.on_install(loc, company)
            elif kind == "PLAN_CHANGE" and loc:
                self.plan_from(loc, payload.get("newPlanId"))
            elif kind == "UNINSTALL" and loc:
                self.uninstall_location(loc)
            elif kind == "UNINSTALL" and company:
                self.uninstall_company(company)
            else:
                return 200, {"ok": True, "ignored": True}
        except Exception as e:
            self.store.unclaim_webhook(key)         # let HighLevel retry
            log.warning("webhook %s failed: %s", kind, type(e).__name__)
            return 500, _err("webhook_failed", "could not process webhook")
        return 200, {"ok": True}

    def plan_from(self, location_id, plan_id):
        """Plan capture from INSTALL (planId) and PLAN_CHANGE (newPlanId). An id that is not listed in env changes nothing."""
        kind = plan_kind_for(plan_id)
        if kind is None:
            if plan_id:
                log.warning("plan for %s: unknown plan id, plan left as is", location_id)
            return
        self.store.set_plan(location_id, plan_id, kind)

    def on_install(self, location_id, company_id):
        if self.store.install_status(location_id) == "connected":
            return
        if not company_id or not self.store.get_company(company_id):
            log.info("install webhook for %s: waiting for the OAuth callback", location_id)
            return
        self._connect_from_company(company_id, location_id)

    def uninstall_location(self, location_id):
        with self._lock(location_id):
            self.store.uninstall(location_id)
        log.info("uninstalled location %s", location_id)

    def uninstall_company(self, company_id):
        for loc in self.store.company_locations(company_id):
            self.uninstall_location(loc)
        self.store.delete_company(company_id)
        log.info("uninstalled company %s", company_id)

    def install_link(self):
        c = config.get()
        return CHOOSE_LOCATION + "?" + urllib.parse.urlencode({"response_type": "code", "redirect_uri": c["BASE_URL"] + "/oauth/callback",
                                                              "client_id": c["CLIENT_ID"], "scope": " ".join(SCOPES)})
