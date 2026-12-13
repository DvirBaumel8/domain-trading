"""HighLevel OAuth v2 client helpers: the token endpoint (code exchange and refresh), the company-to-location token, and the
location lookup. HTTP goes through an injected `http(method, url, form=None, headers=None) -> (status, dict)`; storing tokens is
the app's job (callbacks), nothing here touches a store or logs a body. Stdlib only."""
import json, urllib.error, urllib.parse, urllib.request

API = "https://services.leadconnectorhq.com"
API_VERSION = "2021-07-28"


class OAuthError(Exception):
    pass


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):
        return None


def make_opener(proxy=False, redirects=False):
    """An opener; by default no proxy env vars and no redirects (a token must never follow a redirect)."""
    handlers = []
    if not proxy:
        handlers.append(urllib.request.ProxyHandler({}))
    if not redirects:
        handlers.append(NoRedirect)
    return urllib.request.build_opener(*handlers)


def make_http(user_agent, opener=None, timeout=15, on_error=None):
    """-> http(method, url, form=None, headers=None) -> (status, dict). `opener` has .open(req, timeout=) (default: urllib's
    urlopen). Bodies are never logged here; `on_error(method, url, status, raw)` is called for status >= 400 when given."""
    def http(method, url, form=None, headers=None):
        data = urllib.parse.urlencode(form).encode() if form is not None else None
        h = {"Accept": "application/json", "Version": API_VERSION, "User-Agent": user_agent, **(headers or {})}
        if data is not None:
            h["Content-Type"] = "application/x-www-form-urlencoded"
        req = urllib.request.Request(url, data=data, method=method, headers=h)
        try:
            with (opener.open(req, timeout=timeout) if opener else urllib.request.urlopen(req, timeout=timeout)) as r:
                status, raw = r.status, r.read()
        except urllib.error.HTTPError as e:
            status, raw = e.code, e.read()
        if status >= 400 and on_error:
            on_error(method, url, status, raw)
        try:
            body = json.loads(raw or b"{}")
        except ValueError:
            body = {}
        return status, body if isinstance(body, dict) else {}
    return http


def tokens_ok(data):
    return isinstance(data.get("access_token"), str) and isinstance(data.get("refresh_token"), str) and bool(data["access_token"]) and bool(data["refresh_token"])


def expires_at(data, now):
    """Epoch seconds the access token expires; `now` when expires_in is missing or unreadable."""
    try:
        return int(now + int(data.get("expires_in") or 0))
    except (TypeError, ValueError):
        return int(now)


def token_call(http, client_id, client_secret, form):
    """POST /oauth/token -> (status, dict); (0, {}) on a network failure."""
    try:
        return http("POST", API + "/oauth/token", form={"client_id": client_id, "client_secret": client_secret, **form})
    except (OSError, ValueError):
        return 0, {}


def exchange_code(http, client_id, client_secret, code, redirect_uri=None):
    form = {"grant_type": "authorization_code", "code": code}
    if redirect_uri:
        form["redirect_uri"] = redirect_uri
    return token_call(http, client_id, client_secret, form)


def refresh(http, client_id, client_secret, refresh_token, user_type="Location"):
    return token_call(http, client_id, client_secret, {"grant_type": "refresh_token", "refresh_token": refresh_token, "user_type": user_type})


def refresh_rejected(status):
    """A 4xx refresh answer never recovers by itself (408 and 429 do); a network failure or 5xx is worth a retry."""
    return 400 <= status < 500 and status not in (408, 429)


def location_token_from_company(http, company_token, company_id, location_id):
    """POST /oauth/locationToken -> (status, dict)."""
    return http("POST", API + "/oauth/locationToken", form={"companyId": company_id, "locationId": location_id},
                headers={"Authorization": "Bearer " + company_token})


def connect_location(http, company_token, company_id, location_id):
    """The company-to-location flow: the location's token data, or OAuthError."""
    status, data = location_token_from_company(http, company_token, company_id, location_id)
    if status not in (200, 201) or not tokens_ok(data):
        raise OAuthError(f"locationToken returned {status}")
    return data


def installed_locations(http, company_token, company_id, app_id, limit=100):
    """Ids of the company's locations that installed the app (needs the oauth.readonly scope)."""
    status, data = http("GET", API + "/oauth/installedLocations?" + urllib.parse.urlencode(
        {"companyId": company_id, "appId": app_id, "isInstalled": "true", "limit": limit}),
        headers={"Authorization": "Bearer " + company_token})
    if status != 200:
        raise OAuthError(f"installedLocations returned {status}")
    return [loc["_id"] for loc in data.get("locations", []) if loc.get("_id")]


def location_info(http, token, location_id):
    """GET /locations/<id> -> (status, location dict)."""
    status, data = http("GET", f"{API}/locations/{urllib.parse.quote(location_id, safe='')}", headers={"Authorization": "Bearer " + token})
    loc = data.get("location") if isinstance(data.get("location"), dict) else data
    return status, loc
