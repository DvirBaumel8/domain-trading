"""The CRM side: contacts, notes, tags, usage charges, the 'report ready' event. One class, one injectable transport,
so tests record calls and never touch the network. Tokens come from a provider callable; none are stored here."""
import ipaddress, json, socket, urllib.parse, urllib.request

API = "https://services.leadconnectorhq.com"
VERSION_HEADER = "2021-07-28"


class CRMError(Exception):
    pass


def default_transport(method, url, headers, body):
    req = urllib.request.Request(url, data=None if body is None else json.dumps(body).encode(), method=method,
                                 headers={**headers, "Content-Type": "application/json", "User-Agent": "AIVisibilityProspectAudit/0.1"})
    try:
        with urllib.request.urlopen(req, timeout=15) as r:    # noqa: S310 (https checked by callers)
            raw = r.read()
            return r.status, json.loads(raw) if raw else {}
    except urllib.error.HTTPError as e:
        return e.code, {}
    except (urllib.error.URLError, OSError, ValueError):
        raise CRMError("network")


def webhook_allowed(url, resolve=socket.getaddrinfo):
    """https only, no userinfo, and every address the host resolves to must be public."""
    try:
        u = urllib.parse.urlsplit(url)
        if u.scheme != "https" or not u.hostname or u.username or u.password:
            return False
        for info in resolve(u.hostname, u.port or 443, proto=socket.IPPROTO_TCP):
            ip = ipaddress.ip_address(info[4][0])
            if not ip.is_global:
                return False
        return True
    except (ValueError, OSError):
        return False


class CRM:
    def __init__(self, token_provider, transport=default_transport, webhook_resolver=socket.getaddrinfo):
        self.token_provider, self.transport, self.resolver = token_provider, transport, webhook_resolver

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

    def send_webhook(self, url, payload):
        if not webhook_allowed(url, self.resolver):
            raise CRMError("webhook_blocked")
        status, _ = self.transport("POST", url, {}, payload)
        if status >= 300:
            raise CRMError(f"webhook_http_{status}")

    def fire_report_ready(self, iid, trigger_url, payload):
        """Fires the app's 'report ready' workflow trigger. HighLevel's docs we could read do not show how an app
        raises a custom trigger, so the target is configuration (AUDIT_TRIGGER_URL) until verified in a draft app."""
        if not trigger_url:
            raise CRMError("trigger_not_configured")
        self.send_webhook(trigger_url, payload)
