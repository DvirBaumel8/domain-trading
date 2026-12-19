"""HighLevel Marketplace OAuth v2 install, token refresh and app lifecycle webhooks. Webhook signatures use the `cryptography` package (Ed25519);
the legacy RSA fallback is pure stdlib.
Plans: INSTALL (planId) and PLAN_CHANGE (newPlanId) set the stored plan when the id is listed in GHL_PRO_PLAN_IDS
(pro) or GHL_FREE_PLAN_IDS (free); an unknown id changes nothing (an install stays "trial").

Routes: GET /oauth/callback?code=, GET /oauth/success, POST /webhooks/ghl.

Store interface used (the shared Store from store.get_store()):
  save_install(location_id, company_id, access_token, refresh_token, expires_at, user_type, scopes)
  get_install(location_id, with_tokens=True) -> dict with those keys, or None
  save_company_token(company_id, access_token, refresh_token, expires_at)
  get_company_token(company_id) -> dict or None
  update_location(location_id, name, website, city)
  delete_location(location_id): removes the tokens and every stored row of that location (and the company token when it was the company's last install)
expires_at is epoch seconds. Tokens and secrets are never logged."""
import json, logging, re, threading, time, urllib.parse

import _libpath  # noqa: F401
import config
import opslog
import store
from ghl_common import oauth as gc_oauth, webhook as gc_webhook
from ghl_common.http import error as _err
from ghl_common.oauth import API, API_VERSION, OAuthError

log = logging.getLogger("ghl.oauth")

SCOPES = ("locations.readonly",)
REFRESH_MARGIN = 300            # refresh when under 5 minutes remain
SUCCESS_PATH = "/oauth/success"


def _now():
    return time.time()


def _snippet(raw, limit=160):
    """Short, single-line body excerpt for the log; any configured secret is masked first."""
    text = (raw or b"").decode("utf-8", "replace")
    for k in ("GHL_CLIENT_SECRET", "GHL_SHARED_SECRET"):
        v = config.get().get(k)
        if v:
            text = text.replace(v, "***")
    text = re.sub(r'("(?:access|refresh)_token"\s*:\s*")[^"]+', r"\1***", text)
    return " ".join(text.split())[:limit]


def _on_error(method, url, status, raw):
    path = urllib.parse.urlsplit(url).path
    opslog.log("vendor_call_failed", "warning", logger=log.name, method=method, path=path, status=status,
               message=f"vendor {method} {path} -> {status}: {_snippet(raw)}")


_default_http = gc_oauth.make_http(config.USER_AGENT, on_error=_on_error)       # tests patch _http itself


def _http(method, url, form=None, headers=None):
    """One HTTP call -> (status, dict). Tests replace this. Never logs bodies (they hold tokens)."""
    return _default_http(method, url, form=form, headers=headers)


def _token_call(form):
    cfg = config.get()
    status, data = gc_oauth.token_call(_http, cfg["GHL_CLIENT_ID"], cfg["GHL_CLIENT_SECRET"], form)
    if status != 200 or not gc_oauth.tokens_ok(data):
        raise OAuthError(f"token endpoint returned {status}")
    return data


def _expires_at(data):
    return gc_oauth.expires_at(data, _now())


_pending_plan = {}              # plan seen in a webhook before the install row existed (in memory; applied at save)


def _ids(name):
    return {x.strip() for x in config.get()[name].split(",") if x.strip()}


def _plan_for(plan_id):
    """"pro" / "free" for a plan id the owner listed in env, else None (unknown ids never change a plan)."""
    if not isinstance(plan_id, str) or not plan_id:
        return None
    if plan_id in _ids("GHL_PRO_PLAN_IDS"):
        return "pro"
    if plan_id in _ids("GHL_FREE_PLAN_IDS"):
        return "free"
    return None


def _apply_plan(location_id, plan):
    if not store.get_store().set_plan(location_id, plan):
        _pending_plan[location_id] = plan
        if len(_pending_plan) > MAX_SEEN:
            _pending_plan.pop(next(iter(_pending_plan)))


def _save_location(data, location_id, company_id, user_type="Location"):
    store.get_store().save_install(location_id=location_id, company_id=company_id or data.get("companyId"),
                       access_token=data["access_token"], refresh_token=data["refresh_token"],
                       expires_at=_expires_at(data), user_type=user_type,
                       scopes=data.get("scope") or " ".join(SCOPES))
    if location_id in _pending_plan:
        store.get_store().set_plan(location_id, _pending_plan.pop(location_id))


def _app_id():
    return config.get()["GHL_CLIENT_ID"].split("-")[0]


def _location_token_from_company(company_token, company_id, location_id):
    data = gc_oauth.connect_location(_http, company_token, company_id, location_id)
    _save_location(data, location_id, company_id)
    log.info("saved install for location %s", location_id)


def _installed_locations(company_token, company_id):
    return gc_oauth.installed_locations(_http, company_token, company_id, _app_id())


def _fresh_company_token(company_id):
    rec = store.get_store().get_company_token(company_id)
    if not rec:
        return None
    if rec["expires_at"] - _now() >= REFRESH_MARGIN:
        return rec["access_token"]
    data = _token_call({"grant_type": "refresh_token", "refresh_token": rec["refresh_token"], "user_type": "Company"})
    store.get_store().save_company_token(company_id, data["access_token"], data["refresh_token"], _expires_at(data))
    return data["access_token"]


_locks = {}
_locks_guard = threading.Lock()


def _lock_for(key):
    with _locks_guard:
        return _locks.setdefault(key, threading.Lock())


def get_location_token(location_id):
    """Access token for a location; refreshes (and stores the rotated refresh token) when <5 min remain."""
    with _lock_for(location_id):
        rec = store.get_store().get_install(location_id, with_tokens=True)
        if not rec:
            raise OAuthError("location not installed")
        if rec["expires_at"] - _now() >= REFRESH_MARGIN:
            return rec["access_token"]
        data = _token_call({"grant_type": "refresh_token", "refresh_token": rec["refresh_token"],
                            "user_type": "Location"})
        _save_location(data, location_id, rec.get("company_id"))
        log.info("refreshed token for location %s", location_id)
        return data["access_token"]


# ---- routes ----

def _install_error(status, code):
    """Install errors open in the installer's browser: a small HTML page (legal.install_error), never JSON, nothing echoed."""
    import legal                                    # legal imports page; import here to keep oauth light
    return status, legal.install_error(code)


def handle_callback(req):
    code = (req.query.get("code") or [""])[0]
    if not code:
        return _install_error(400, "missing_code")
    if config.status("oauth") != config.CONFIGURED:
        return _install_error(503, "not_configured")
    try:
        data = _token_call({"grant_type": "authorization_code", "code": code})
        user_type = data.get("userType") or data.get("user_type")
        company_id = data.get("companyId")
        if user_type == "Company":
            store.get_store().save_company_token(company_id, data["access_token"], data["refresh_token"], _expires_at(data))
            ids = _installed_locations(data["access_token"], company_id)
            for loc in ids:
                _location_token_from_company(data["access_token"], company_id, loc)
            count = len(ids)
        elif user_type == "Location" and data.get("locationId"):
            _save_location(data, data["locationId"], company_id)
            log.info("saved install for location %s", data["locationId"])
            count = 1
        else:
            return _install_error(400, "bad_user_type")
    except OAuthError as e:
        opslog.log("install_failed", "warning", logger=log.name, message=f"install failed: {e}")
        return _install_error(502, "oauth_failed")
    return 302, {"location": SUCCESS_PATH, "installed": count}


def handle_success(req):
    """The next-steps page after install (HTML, static; the query string is never read)."""
    import legal                                    # legal imports page; import here to keep oauth light
    return legal.installed()


# ---- webhooks ----

MAX_SEEN = 5000                 # cap on the in-memory pending-plan map


def _refresh_location_info(location_id, payload):
    name, website, city = payload.get("name"), payload.get("website"), payload.get("city")
    if name is None and website is None and city is None:
        token = get_location_token(location_id)
        status, loc = gc_oauth.location_info(_http, token, location_id)
        if status != 200:
            raise OAuthError(f"locations returned {status}")
        name, website, city = loc.get("name"), loc.get("website"), loc.get("city")
    store.get_store().update_location(location_id, name, website, city)


def _on_install(payload):
    location_id, company_id = payload.get("locationId"), payload.get("companyId")
    if not location_id:
        return
    plan = _plan_for(payload.get("planId"))          # pro / free if listed; on trial or unknown: stay "trial"
    if plan:
        _apply_plan(location_id, plan)
    if store.get_store().get_install(location_id):
        return
    token = _fresh_company_token(company_id) if company_id else None
    if not token:
        opslog.log("install_webhook_no_company_token", "warning", logger=log.name, location_id=location_id,
                   message=f"install webhook for {location_id}: no company token on file")
        return
    _location_token_from_company(token, company_id, location_id)


def _on_plan_change(payload):
    location_id, new_id = payload.get("locationId"), payload.get("newPlanId")
    if not location_id:
        return False
    plan = _plan_for(new_id)
    if plan is None:
        opslog.log("plan_change_unknown_plan", "warning", logger=log.name, location_id=location_id,
                   message=f"plan change for {location_id}: unknown plan id {str(new_id)[:64]!r}, plan left as is")
        return True
    _apply_plan(location_id, plan)
    return True


def handle_webhook(req):
    cfg = config.get()
    if not gc_webhook.verify(req.headers, req.body, cfg["GHL_WEBHOOK_ED25519_KEYS"], cfg["GHL_WEBHOOK_PUBLIC_KEY"]):
        return 401, _err("bad_signature", "invalid webhook signature")
    try:
        payload = json.loads(req.body or b"{}")
        if not isinstance(payload, dict):
            raise ValueError
    except ValueError:
        return 400, _err("bad_json", "body must be a JSON object")
    kind = payload.get("type")
    # Replay: a stale or far-future timestamp is refused; then the webhookId (else the hash of the signed body) is claimed once, persisted.
    replay = gc_webhook.screen(payload, req.body, _now(), cfg["GHL_WEBHOOK_MAX_AGE"], store.get_store().claim_webhook)
    if replay.status == "stale":
        return 400, _err("stale_webhook", "the webhook is too old or dated in the future")
    if replay.status == "duplicate":
        return 200, {"ok": True, "duplicate": True}
    wid = replay.key
    try:
        location_id = payload.get("locationId") or payload.get("id")
        if kind == "INSTALL":
            _on_install(payload)
        elif kind == "PLAN_CHANGE" and _on_plan_change(payload):
            pass
        elif kind == "UNINSTALL" and location_id:
            store.get_store().delete_location(location_id)
            log.info("uninstalled location %s", location_id)
        elif kind == "UNINSTALL" and payload.get("companyId"):
            store.get_store().delete_company(payload["companyId"])
            log.info("uninstalled company %s", payload["companyId"])
        elif kind == "LocationUpdate" and location_id:
            _refresh_location_info(location_id, payload)
        else:
            return 200, {"ok": True, "ignored": True}
    except Exception as e:
        store.get_store().unclaim_webhook(wid)  # let HighLevel retry
        opslog.log("webhook_failed", "warning", logger=log.name, kind=kind, error=type(e).__name__,
                   message=f"webhook {kind} failed: {type(e).__name__}")
        return 500, _err("webhook_failed", "could not process webhook")
    return 200, {"ok": True}


def register(routes):
    """routes maps (METHOD, path) -> handler(req) -> (status, json-able dict)."""
    routes[("GET", "/oauth/callback")] = handle_callback
    routes[("GET", SUCCESS_PATH)] = handle_success
    routes[("POST", "/webhooks/ghl")] = handle_webhook
