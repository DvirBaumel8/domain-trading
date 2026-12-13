"""HighLevel install and connection: OAuth callback, encrypted tokens per location, refresh, install and uninstall webhooks,
the installer setup page. Needs the `cryptography` package (Fernet for tokens at rest, Ed25519 for webhook signatures).

Routes (wired in app.py): GET /oauth/callback?code=, POST /webhooks/ghl, GET /setup/<location>?k=<signed>.
A location's token is only ever read by that location's id (the CRM asks `Installs.token(location_id)`), the ciphertext is
bound to its location, and a status other than `connected` yields no token at all: the form then answers not_installed.
Tokens, codes and secrets are never logged: only location ids, statuses and HTTP status numbers.
Every HighLevel doc point that was not verified is tagged UNVERIFIED and listed in README.md."""
import hashlib, hmac, json, logging, re, threading, time, urllib.parse

import _libpath  # noqa: F401
import opslog
import config, crm, texts
from ghl_common import oauth as gc_oauth, webhook as gc_webhook
from ghl_common.http import error as _error
from ghl_common.oauth import API, API_VERSION
from ghl_common.tokens import Cipher as _Cipher, ConfigError, TokenError

log = logging.getLogger("audit.install")

CHOOSE_LOCATION = "https://marketplace.gohighlevel.com/v2/oauth/chooselocation"       # official Authorization page; white-label: marketplace.leadconnectorhq.com/v2/oauth/chooselocation
SCOPES = ("charges.write", "contacts.readonly", "contacts.write", "workflows.readonly", "locations.readonly")
REFRESH_MARGIN = 600            # refresh when under 10 minutes remain
ID = re.compile(r"^[A-Za-z0-9_-]{1,64}$")

FUTURE_SKEW = gc_webhook.FUTURE_SKEW


class HtmlOut(str):
    """An HTML body (app.py turns it into a page)."""


class RedirectTo(str):
    """A 302 target."""


def _err(code, message):
    return _error(code, message)


_default = gc_oauth.make_http("AIVisibilityProspectAudit/0.1", opener=crm._OPENER)


def default_http(method, url, form=None, headers=None):
    """One call to HighLevel -> (status, dict). No proxy, no redirects, bodies never logged. Tests inject their own."""
    return _default(method, url, form=form, headers=headers)


class InstallError(Exception):
    pass


TOKEN_KDF_INFO = b"audit-app token encryption v1"


def webhook_keys():
    """Usable Ed25519 public keys: AUDIT_WEBHOOK_ED25519_KEYS (PEM blocks or base64 SPKI, comma separated), else the published two."""
    return gc_webhook.load_ed25519_keys(config.get()["WEBHOOK_KEYS"])


def setup_signature(location_id):
    secret = config.get()["SETUP_SECRET"]
    return hmac.new(secret.encode(), f"setup:{location_id}".encode(), hashlib.sha256).hexdigest()[:40] if secret else ""


def setup_url(location_id):
    return f'{config.get()["BASE_URL"]}/setup/{location_id}?k={setup_signature(location_id)}'


def form_url(location_id):
    return f'{config.get()["BASE_URL"]}/f/{location_id}'


def embed_snippet(location_id):
    return f'<iframe src="{form_url(location_id)}" title="Prospect audit" width="100%" height="900" style="border:0"></iframe>'


class Installs:
    def __init__(self, store, http=default_http, clock=time.time):
        self.store, self.http, self.clock = store, http, clock
        self._locks, self._guard = {}, threading.Lock()

    def _lock(self, key):
        with self._guard:
            return self._locks.setdefault(key, threading.RLock())

    def _cipher(self):
        return _Cipher(config.get()["TOKEN_KEY"], info=TOKEN_KDF_INFO)

    cipher_ok = True

    def _config_problem(self):
        if self.cipher_ok:
            opslog.log("token_key_unavailable", "error", logger=log.name,
                       message="token key or cryptography module unavailable: tokens are left untouched")
        self.cipher_ok = False

    def configured(self):
        c = config.get()
        try:
            self._cipher()
        except (ConfigError, ImportError):
            return False
        return bool(c["CLIENT_ID"] and c["CLIENT_SECRET"])

    # ---- tokens ----
    def _token_call(self, form):
        c = config.get()
        return gc_oauth.token_call(self.http, c["CLIENT_ID"], c["CLIENT_SECRET"], form)

    _tokens_ok = staticmethod(gc_oauth.tokens_ok)

    def _expires_at(self, data):
        return gc_oauth.expires_at(data, self.clock())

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
            except (ConfigError, ImportError):         # configuration problem, not this location's: touch nothing
                self._config_problem()
                return None
            self.cipher_ok = True
            try:
                access, refresh = cipher.open(location_id, row["access_enc"]), cipher.open(location_id, row["refresh_enc"])
            except TokenError as e:
                opslog.log("tokens_unreadable", "warning", logger=log.name, location_id=location_id,
                           message=f"tokens for location {location_id} cannot be read ({e}); needs reconnect")
                if str(e) == "wrong_owner":
                    self.store.drop_install(location_id, "needs_reconnect")
                else:                                   # undecryptable (e.g. a wrong key): flag only, the ciphertext stays
                    self.store.flag_install(location_id, "needs_reconnect")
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
            rejected = mismatch or gc_oauth.refresh_rejected(status)
            if rejected or row["expires_at"] <= self.clock():
                opslog.log("token_refresh_failed", "warning", logger=log.name, location_id=location_id, status=status, needs_reconnect=True,
                           message=f"refresh failed for location {location_id} (http {status}); needs reconnect")
                self.store.drop_install(location_id, "needs_reconnect")
                return None
            opslog.log("token_refresh_failed", "warning", logger=log.name, location_id=location_id, status=status, needs_reconnect=False,
                       message=f"refresh failed for location {location_id} (http {status}); will retry")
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
            except TokenError:
                return None
            if row["expires_at"] - self.clock() >= REFRESH_MARGIN:
                return access
            status, data = self._token_call({"grant_type": "refresh_token", "refresh_token": refresh, "user_type": "Company"})
            if status != 200 or not self._tokens_ok(data):
                opslog.log("company_refresh_failed", "warning", logger=log.name, company_id=company_id, status=status,
                       message=f"company refresh failed for company {company_id} (http {status})")
                return None
            self._save_company(company_id, data)
            return data["access_token"]

    def _save_company(self, company_id, data):
        cipher, owner = self._cipher(), "company:" + company_id
        self.store.put_company(company_id, cipher.seal(owner, data["access_token"]), cipher.seal(owner, data["refresh_token"]), self._expires_at(data))

    def _brand(self, location_id, token):
        try:
            status, loc = gc_oauth.location_info(self.http, token, location_id)
        except (OSError, ValueError):
            return "Your business"
        name = loc.get("name") if status == 200 else None
        return " ".join(name.split())[:80] if isinstance(name, str) and name.strip() else "Your business"

    def _connect_from_company(self, company_id, location_id):
        company_token = self._company_token(company_id)
        if not company_token:
            raise InstallError("no_company_token")
        try:
            data = gc_oauth.connect_location(self.http, company_token, company_id, location_id)
        except gc_oauth.OAuthError as e:
            raise InstallError(str(e))
        self._finish_location(location_id, company_id, "Location", data)

    def _finish_location(self, location_id, company_id, user_type, data):
        with self._lock(location_id):
            self._save_location(location_id, company_id, user_type, data)
            self.store.ensure_installer(location_id, self._brand(location_id, data["access_token"]), company_id)
        log.info("connected location %s", location_id)

    def callback(self, query):
        code = (query.get("code") or [""])[0]
        if not code:
            return 400, _err("missing_code", "code is required")
        if not self.configured():
            return 503, _err("not_configured", "Install is not configured")
        status, data = self._token_call({"grant_type": "authorization_code", "code": code, "redirect_uri": config.get()["BASE_URL"] + "/oauth/callback"})
        if status != 200 or not self._tokens_ok(data):
            opslog.log("install_failed", "warning", logger=log.name, status=status, message=f"install failed: token endpoint http {status}")
            return 502, _err("oauth_failed", "The platform rejected the install")
        user_type, company_id = data.get("userType") or data.get("user_type"), data.get("companyId")
        company_id = company_id if isinstance(company_id, str) and ID.match(company_id) else None
        try:
            if user_type == "Location" and isinstance(data.get("locationId"), str) and ID.match(data["locationId"]):
                self._finish_location(data["locationId"], company_id, "Location", data)
                return 302, RedirectTo(setup_url(data["locationId"]) if config.get()["SETUP_SECRET"] else config.get()["BASE_URL"] + "/oauth/success")
            if user_type == "Company" and company_id:
                self._save_company(company_id, data)
                # approvedLocations is in the token response; /oauth/installedLocations would need oauth.readonly, which is not requested
                approved = data.get("approvedLocations")
                ids = [x for x in approved if isinstance(x, str) and ID.match(x)] if isinstance(approved, list) else []
                for loc in ids:
                    self._connect_from_company(company_id, loc)
                return 200, HtmlOut(self.success_page(ids))
        except InstallError as e:
            opslog.log("install_failed", "warning", logger=log.name, message=f"install failed: {e}")
            return 502, _err("oauth_failed", "The platform rejected the install")
        return 400, _err("bad_user_type", "unsupported user type")

    def success_page(self, location_ids):
        links = "".join(f'<li><a href="{texts.esc(setup_url(i))}">{texts.esc(i)}</a></li>' for i in location_ids) if config.get()["SETUP_SECRET"] else ""
        body = f'<p class="card">Connected {len(location_ids)} sub-account(s). Open a setup page for the embed code and the form link.</p><ul>{links}</ul>'
        return texts._style({"brand": texts.PRODUCT}, body)

    # ---- webhooks ----
    def webhook(self, headers, body):
        if not gc_webhook.verify(headers, body, webhook_keys()):
            return 401, _err("bad_signature", "invalid webhook signature")
        try:
            payload = json.loads(body or b"{}")
            if not isinstance(payload, dict):
                raise ValueError
        except ValueError:
            return 400, _err("bad_json", "body must be a JSON object")
        kind = payload.get("type")
        loc = payload.get("locationId") or payload.get("id")
        company = payload.get("companyId")
        loc = loc if isinstance(loc, str) and ID.match(loc) else None
        company = company if isinstance(company, str) and ID.match(company) else None
        # Replay: a stale or far-future timestamp is refused; then the webhookId (else the hash of the signed body) is claimed once.
        scope = loc or ("company:" + company if company else None)
        replay = gc_webhook.screen(payload, body, self.clock(), config.get()["WEBHOOK_MAX_AGE"], lambda k: self.store.claim_webhook(k, scope))
        if replay.status == "stale":
            return 400, _err("stale_webhook", "the webhook is too old or dated in the future")
        if replay.status == "duplicate":
            return 200, {"ok": True, "duplicate": True}
        fresh, has_id, key = replay.fresh, replay.has_id, replay.key
        try:
            if kind == "INSTALL" and loc:
                if self.store.install_status(loc) == "uninstalled" and not (fresh or has_id):
                    return 200, {"ok": True, "ignored": True}     # a bare replay cannot reconnect: only the OAuth callback does
                self.on_install(loc, company)
            elif kind == "UNINSTALL" and loc:
                self.uninstall_location(loc)
            elif kind == "UNINSTALL" and company:
                self.uninstall_company(company)
            else:
                return 200, {"ok": True, "ignored": True}
        except Exception as e:
            self.store.unclaim_webhook(key)         # let HighLevel retry
            opslog.log("webhook_failed", "warning", logger=log.name, kind=kind, error=type(e).__name__,
                       message=f"webhook {kind} failed: {type(e).__name__}")
            return 500, _err("webhook_failed", "could not process webhook")
        return 200, {"ok": True}

    def on_install(self, location_id, company_id):
        if self.store.install_status(location_id) == "connected":
            return
        if not company_id or not self.store.get_company(company_id):
            log.info("install webhook for %s: waiting for the OAuth callback", location_id)
            return
        self._connect_from_company(company_id, location_id)

    def uninstall_location(self, location_id):
        with self._lock(location_id):
            if self.store.install_status(location_id) is None:
                self.store.put_install(location_id, None, None, None, None, None, None)     # tombstone for a location we never saw
            self.store.drop_install(location_id, "uninstalled")
        log.info("uninstalled location %s", location_id)

    def uninstall_company(self, company_id):
        for loc in self.store.company_locations(company_id):
            self.uninstall_location(loc)
        self.store.delete_company(company_id)
        log.info("uninstalled company %s", company_id)

    # ---- setup page ----
    def setup(self, location_id, query):
        secret = config.get()["SETUP_SECRET"]
        if not secret:
            return 503, _err("not_configured", "Setup links are not configured")
        k = (query.get("k") or [""])[0]
        if not ID.match(location_id) or not hmac.compare_digest(k.encode(), setup_signature(location_id).encode()):
            return 404, _err("not_found", "Not found")
        state = self.status(location_id)
        inst = self.store.installer(location_id) or {"id": location_id, "brand": texts.PRODUCT}
        if state == "connected":
            body = (f'<p class="card">Status: <strong>Connected</strong></p><p>Form link</p><pre>{texts.esc(form_url(location_id))}</pre>'
                    f'<p>Embed snippet</p><pre>{texts.esc(embed_snippet(location_id))}</pre>')
        else:
            label = "Needs reconnect" if state == "needs_reconnect" else "Not connected"
            body = (f'<p class="card">Status: <strong>{label}</strong></p><p>The form shows a "not connected" message until the app is installed again.</p>'
                    f'<p><a href="{texts.esc(self.install_link())}">Install or reconnect</a></p>')
        return 200, HtmlOut(texts._style(inst, body))

    def install_link(self):
        c = config.get()
        return CHOOSE_LOCATION + "?" + urllib.parse.urlencode({"response_type": "code", "redirect_uri": c["BASE_URL"] + "/oauth/callback",
                                                              "client_id": c["CLIENT_ID"], "scope": " ".join(SCOPES)})
