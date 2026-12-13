"""HighLevel install and connection: OAuth callback, encrypted tokens per location, refresh, install and uninstall webhooks,
plan capture. Needs the `cryptography` package (Fernet for tokens at rest, Ed25519 for webhook signatures).

Routes (wired in app.py): GET /oauth/callback?code=, POST /webhooks/ghl.
A location's token is only ever read by that location's id (the CRM asks `Installs.token(location_id)`), the ciphertext is
bound to its location, and a status other than `connected` yields no token at all: the form then answers not_installed.
Tokens, codes and secrets are never logged: only location ids, statuses and HTTP status numbers.
Unverified platform details are listed in README.md."""
import json, logging, re, threading, time, urllib.parse

import _libpath  # noqa: F401
import opslog
import config, domains
from ghl_common import oauth as gc_oauth, webhook as gc_webhook
from ghl_common.http import error as _err
from ghl_common.tokens import Cipher as _Cipher, ConfigError, TokenError

log = logging.getLogger("health.install")

CHOOSE_LOCATION = "https://marketplace.gohighlevel.com/v2/oauth/chooselocation"       # official Authorization page; white-label: marketplace.leadconnectorhq.com/v2/oauth/chooselocation
SCOPES = ("locations.readonly", "workflows.readonly")
REFRESH_MARGIN = 600            # refresh when under 10 minutes remain
ID = re.compile(r"^[A-Za-z0-9_-]{1,64}$")
TOKEN_KDF_INFO = b"health-app token encryption v1"


class HtmlOut(str):
    """An HTML body (app.py turns it into a page)."""


class RedirectTo(str):
    """A 302 target."""


_default = gc_oauth.make_http("DomainSiteHealth/0.1", opener=gc_oauth.make_opener())


def default_http(method, url, form=None, headers=None):
    """One call to HighLevel -> (status, dict). No proxy, no redirects, bodies never logged. Tests inject their own."""
    return _default(method, url, form=form, headers=headers)


def webhook_keys():
    """Usable Ed25519 public keys: HEALTH_WEBHOOK_ED25519_KEYS (PEM blocks or base64 SPKI, comma separated), else the published two."""
    return gc_webhook.load_ed25519_keys(config.get()["WEBHOOK_KEYS"])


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
                    self.store.mark_needs_reconnect(location_id)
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
                self.store.mark_needs_reconnect(location_id)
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
    def _website(self, location_id, token):
        """The business account's website (to prefill the domain), or None. Any failure means no prefill."""
        try:
            status, loc = gc_oauth.location_info(self.http, token, location_id)
        except (OSError, ValueError):
            return None
        return domains.normalize(loc.get("website")) if status == 200 and isinstance(loc.get("website"), str) else None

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
            opslog.log("install_failed", "warning", logger=log.name, status=status, message=f"install failed: token endpoint http {status}")
            return 502, _err("oauth_failed", "The platform rejected the install")
        user_type, company_id = data.get("userType") or data.get("user_type"), data.get("companyId")
        company_id = company_id if isinstance(company_id, str) and ID.match(company_id) else None
        try:
            if user_type == "Location" and isinstance(data.get("locationId"), str) and ID.match(data["locationId"]):
                self._finish_location(data["locationId"], company_id, "Location", data)
                return 200, HtmlOut(self.success_page(1))
            if user_type == "Company":
                # A company-level install would need /oauth/locationToken, which needs oauth.write: not requested in v1 (CR-ghl-app2-compliance
                # part B). Nothing is stored and no further call is made; each business account installs on its own.
                log.info("company-level install refused: install per business account")
                return 200, HtmlOut(self.company_page())
        except ConfigError as e:
            opslog.log("install_failed", "warning", logger=log.name, message=f"install failed: {e}")
            return 502, _err("oauth_failed", "The platform rejected the install")
        return 400, _err("bad_user_type", "unsupported user type")

    def company_page(self):
        return ('<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
                f'<title>Not connected - {config.APP_NAME}</title></head><body><main><h1>Not connected yet</h1>'
                '<p>This app connects one business account at a time. Please install it again from the business account whose email '
                'domain you want to check.</p></main></body></html>')

    def success_page(self, n):
        return ('<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
                f'<title>Connected - {config.APP_NAME}</title></head><body><main><h1>Connected</h1>'
                f'<p>{n} business account(s) connected. Open the app from your menu to see the email domain health.</p></main></body></html>')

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
        scope = loc or ("company:" + company if company else None)
        replay = gc_webhook.screen(payload, body, self.clock(), config.get()["WEBHOOK_MAX_AGE"], lambda k: self.store.claim_webhook(k, scope))
        if replay.status == "stale":
            return 400, _err("stale_webhook", "the webhook is too old or dated in the future")
        if replay.status == "duplicate":
            return 200, {"ok": True, "duplicate": True}
        fresh, has_id, key = replay.fresh, replay.has_id, replay.key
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
            opslog.log("webhook_failed", "warning", logger=log.name, kind=kind, error=type(e).__name__,
                       message=f"webhook {kind} failed: {type(e).__name__}")
            return 500, _err("webhook_failed", "could not process webhook")
        return 200, {"ok": True}

    def plan_from(self, location_id, plan_id):
        """Plan capture from INSTALL (planId) and PLAN_CHANGE (newPlanId). An id that is not listed in env changes nothing."""
        kind = plan_kind_for(plan_id)
        if kind is None:
            if plan_id:
                opslog.log("plan_unknown_plan", "warning", logger=log.name, location_id=location_id,
                           message=f"plan for {location_id}: unknown plan id, plan left as is")
            return
        self.store.set_plan(location_id, plan_id, kind)

    def on_install(self, location_id, company_id):
        """The INSTALL webhook never fetches a token (no /oauth/locationToken without oauth.write): the OAuth callback connects."""
        if self.store.install_status(location_id) != "connected":
            log.info("install webhook for %s: waiting for the OAuth callback", location_id)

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
