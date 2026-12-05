"""The CRM side: contacts, notes, tags, usage charges, the 'report ready' event. One class, one injectable transport,
so tests record calls and never touch the network. Tokens come from a provider callable; none are stored here."""
import json, socket, urllib.error, urllib.parse, urllib.request

import netguard

API = "https://services.leadconnectorhq.com"
VERSION_HEADER = "2021-07-28"


class CRMError(Exception):
    pass


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):        # a 3xx is returned as an error status, never followed (the bearer token stays put)
        return None


_OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}), _NoRedirect)     # no proxy env vars, no redirects


def default_transport(method, url, headers, body):
    """Calls to HighLevel's own API only (fixed https host). Installer-supplied URLs go through netguard instead."""
    req = urllib.request.Request(url, data=None if body is None else json.dumps(body).encode(), method=method,
                                 headers={**headers, "Content-Type": "application/json", "User-Agent": "AIVisibilityProspectAudit/0.1"})
    try:
        with _OPENER.open(req, timeout=15) as r:
            raw = r.read()
            return r.status, json.loads(raw) if raw else {}
    except urllib.error.HTTPError as e:
        return e.code, {}
    except (urllib.error.URLError, OSError, ValueError):
        raise CRMError("network")


def webhook_allowed(url, resolve=socket.getaddrinfo):
    """https, port 443, no userinfo, and every address the host resolves to must be public."""
    try:
        netguard.vet(netguard.parse_url(url)[0], resolve)
        return True
    except netguard.NetError:
        return False


TRIGGER_HOST = "services.leadconnectorhq.com"


def trigger_target_ok(url):
    """A trigger target is accepted only when it is https on HighLevel's own host."""
    try:
        return netguard.parse_url(url)[0] == TRIGGER_HOST
    except netguard.NetError:
        return False


class CRM:
    def __init__(self, token_provider, transport=default_transport, webhook_resolver=socket.getaddrinfo, connector=None, tls_wrapper=None):
        self.token_provider, self.transport, self.resolver = token_provider, transport, webhook_resolver
        self.connector, self.tls_wrapper = connector, tls_wrapper

    def installed(self, installer_id):
        return bool(self.token_provider(installer_id))

    def _call(self, installer_id, method, path, body=None):
        token = self.token_provider(installer_id)
        if not token:
            raise CRMError("not_installed")
        status, data = self.transport(method, API + path, {"Authorization": f"Bearer {token}", "Version": VERSION_HEADER, "Accept": "application/json"}, body)
        if status >= 300:
            raise CRMError(f"http_{status}")
        return data

    def get_contact(self, iid, contact_id):                       # contacts.readonly
        c = self._call(iid, "GET", f"/contacts/{urllib.parse.quote(contact_id, safe='')}").get("contact") or {}
        return {"id": contact_id, "name": c.get("name") or c.get("firstName") or "", "email": c.get("email") or "",
                "business": c.get("companyName") or "", "website": c.get("website") or "", "city": c.get("city") or ""}

    def upsert_contact(self, iid, location_id, lead):             # contacts.write
        body = {"locationId": location_id, "email": lead["email"], "name": lead.get("name") or "", "companyName": lead["business"]}
        if lead.get("website"):
            body["website"] = lead["website"]
        c = self._call(iid, "POST", "/contacts/upsert", body).get("contact") or {}
        if not c.get("id"):
            raise CRMError("no_contact_id")
        return c["id"]

    def add_note(self, iid, contact_id, text):                    # contacts.write
        self._call(iid, "POST", f"/contacts/{urllib.parse.quote(contact_id, safe='')}/notes", {"body": text})

    def add_tag(self, iid, contact_id, tag):                      # contacts.write
        self._call(iid, "POST", f"/contacts/{urllib.parse.quote(contact_id, safe='')}/tags", {"tags": [tag]})

    def set_field(self, iid, contact_id, field_id, value):        # contacts.write
        self._call(iid, "PUT", f"/contacts/{urllib.parse.quote(contact_id, safe='')}", {"customFields": [{"id": field_id, "field_value": value}]})

    def charge(self, iid, payload):                               # charges.write; eventId = scan id, so a retry is one charge
        self._call(iid, "POST", "/marketplace/billing/charges", payload)

    def _post_out(self, url, payload):
        try:
            status = netguard.post_json(url, payload, self.resolver, self.connector, self.tls_wrapper)
        except netguard.NetError as e:
            raise CRMError("webhook_blocked" if e.code.startswith("blocked:") else "webhook_" + e.code.replace(":", "_"))
        if status >= 300:                       # includes every redirect: never followed
            raise CRMError(f"webhook_http_{status}")

    def send_webhook(self, url, payload):
        self._post_out(url, payload)

    def fire_report_ready(self, iid, target_url, payload):
        """Fires the app's 'report ready' trigger by POSTing the event to the targetUrl HighLevel gave us when the
        installer added the trigger to a workflow (POST /trigger/subscribe stores it)."""
        if not trigger_target_ok(target_url):
            raise CRMError("trigger_target_blocked")
        self._post_out(target_url, payload)
