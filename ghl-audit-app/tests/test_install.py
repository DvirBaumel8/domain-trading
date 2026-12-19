"""Install and connection: OAuth callback, encrypted tokens, refresh, uninstall, reinstall, webhook signatures, isolation, logs.
Every HighLevel endpoint is a mock; nothing touches the network."""
import base64, json, logging, os, threading, time
from urllib.parse import urlencode

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from tests.base import Base, app, botcheck, config, crm_mod, install, texts

CLIENT_SECRET, TOKEN_KEY, SETUP_SECRET = "cs-very-secret", "tk-very-secret", "ss-very-secret"
PRIV = Ed25519PrivateKey.generate()
PUB_PEM = PRIV.public_key().public_bytes(serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo).decode()


def sign(body, key=PRIV):
    return base64.b64encode(key.sign(body)).decode()


class FakeHL:
    """HighLevel's token, location and listing endpoints. Records every call; a failure body deliberately carries token-like text."""
    def __init__(self):
        self.calls, self.codes, self.n = [], {}, 0
        self.refresh_status, self.owner, self.gate = 200, {}, None

    def tokens(self, loc, **extra):
        self.n += 1
        t = {"access_token": f"ACC-{loc}-{self.n}", "refresh_token": f"REF-{loc}-{self.n}", "expires_in": 86400, "scope": " ".join(install.SCOPES), **extra}
        self.owner[t["refresh_token"]] = loc
        return t

    def add_code(self, code, loc, **extra):
        self.codes[code] = (200, self.tokens(loc, userType="Location", locationId=loc, companyId="co1", **extra))

    def __call__(self, method, url, form=None, headers=None):
        self.calls.append((method, url, dict(form or {}), dict(headers or {})))
        path = url[len(install.API):]
        if path == "/oauth/token":
            if form["client_secret"] != CLIENT_SECRET or form["client_id"] != "app1-client":
                return 401, {}
            if form["grant_type"] == "authorization_code":
                if form.get("redirect_uri") != "https://audit.example/oauth/callback":
                    return 400, {"error": "redirect_uri_mismatch"}
                return self.codes.get(form["code"], (400, {"error": "invalid_grant", "access_token": "LEAKY-ACCESS", "refresh_token": "LEAKY-REFRESH"}))
            if self.gate:                                                   # a refresh held in flight until the test lets it go
                self.gate[0].set()
                self.gate[1].wait(10)
            if self.refresh_status != 200:
                return self.refresh_status, {"error": "invalid_grant", "access_token": "LEAKY-ACCESS", "refresh_token": "LEAKY-REFRESH"}
            loc = self.owner.get(form["refresh_token"])
            return (200, self.tokens(loc, userType=form["user_type"], **({"locationId": loc} if form["user_type"] == "Location" else {"companyId": loc}))) if loc else (400, {})
        if path.startswith("/locations/"):
            return 200, {"location": {"name": f"Agency {path.split('/')[-1]}"}}
        if path == "/oauth/locationToken":
            return 201, self.tokens(form["locationId"], userType="Location", locationId=form["locationId"])
        return 404, {}


class Transport:
    """The CRM transport: records the bearer token of every call."""
    def __init__(self):
        self.calls = []

    def __call__(self, method, url, headers, body):
        self.calls.append((method, url[len(crm_mod.API):], headers.get("Authorization"), body))
        return 200, {"contact": {"id": "c1"}}

    def bearers(self):
        return [c[2] for c in self.calls]


class LogCatcher(logging.Handler):
    def __init__(self):
        super().__init__(logging.DEBUG)
        self.lines = []

    def emit(self, record):
        self.lines.append(record.getMessage())


class InstallBase(Base):
    def setUp(self):
        super().setUp()
        os.environ.update({"AUDIT_GHL_CLIENT_ID": "app1-client", "AUDIT_GHL_CLIENT_SECRET": CLIENT_SECRET, "AUDIT_TOKEN_KEY": TOKEN_KEY,
                           "AUDIT_SETUP_SECRET": SETUP_SECRET, "AUDIT_WEBHOOK_ED25519_KEYS": PUB_PEM, "AUDIT_IP_DAILY": "100"})
        self.now = [1_000_000.0]
        self.hl, self.transport = FakeHL(), Transport()
        self.installs = app.STATE["installs"] = install.Installs(self.store, http=self.hl, clock=lambda: self.now[0])
        app.STATE["crm"] = crm_mod.CRM(self.installs.token, transport=self.transport)
        self.catcher = LogCatcher()
        logging.getLogger().addHandler(self.catcher)
        logging.getLogger().setLevel(logging.DEBUG)

    def tearDown(self):
        logging.getLogger().removeHandler(self.catcher)
        super().tearDown()

    def install_location(self, loc, code=None):
        code = code or f"code-{loc}"
        self.hl.add_code(code, loc)
        return app.route("GET", "/oauth/callback", {"code": [code]}, {}, b"", None)

    def hook(self, payload, key=PRIV, sig=True):
        body = json.dumps(payload).encode()
        return app.route("POST", "/webhooks/ghl", {}, {"X-GHL-Signature": sign(body, key)} if sig else {}, body, None)

    def scan(self, loc, n=0):
        body = urlencode({"business": "Bright Smile Dental", "city": "Raleigh", "category": "dentist", "email": f"lead{n}@example.com", "consent": "yes",
                          "ft": botcheck.issue(time.time() - 60, loc)}).encode()
        return app.route("POST", f"/f/{loc}/scan", {}, {}, body, f"9.9.9.{n}")

    def action_for(self, loc):
        return app.route("POST", "/action/run", {}, {"X-Audit-Action-Secret": "s3cret"}, json.dumps({"installer_id": loc, "contact_id": "c1"}).encode(), None)

    def raw_row(self, loc):
        return dict(self.store.db.execute("SELECT * FROM installs WHERE location_id=?", (loc,)).fetchone())


class TestInstall(InstallBase):
    def test_install_connects_the_location(self):
        self.store.ensure_installer("locA", "x")
        self.store.db.execute("DELETE FROM installers"); self.store.db.commit()          # a fresh location: no settings row yet
        self.assertEqual(app.route("POST", "/f/locA/scan", {}, {}, b"", None)[0], 404)
        status, out = self.install_location("locA")
        self.assertEqual(status, 302)
        self.assertEqual(out.location, install.setup_url("locA"))
        self.assertEqual(self.installs.status("locA"), "connected")
        self.assertEqual(self.store.installer("locA")["brand"], "Agency locA")        # from locations.readonly
        status, page = self.scan("locA")
        self.assertEqual(status, 200, page.body)
        self.assertIn("/r/", page.body.decode())
        self.assertEqual(set(self.transport.bearers()), {f"Bearer {self.installs.token('locA')}"})

    def test_form_is_not_installed_before_install(self):
        self.store.ensure_installer("locA", "Agency")
        status, page = self.scan("locA")
        self.assertEqual(status, 503)
        self.assertIn(texts.MSG["not_installed"], page.body.decode())
        self.assertEqual(self.transport.calls, [])

    def test_tokens_encrypted_at_rest(self):
        self.install_location("locA")
        row = self.raw_row("locA")
        dump = json.dumps(row) + json.dumps([dict(r) for r in self.store.db.execute("SELECT * FROM installs")])
        self.assertNotIn("ACC-locA", dump); self.assertNotIn("REF-locA", dump)
        self.assertTrue(row["access_enc"].startswith("gAAAA"))
        self.assertEqual(self.installs.token("locA"), self.hl.codes["code-locA"][1]["access_token"])

    def test_bad_code_installs_nothing(self):
        status, body = app.route("GET", "/oauth/callback", {"code": ["nope"]}, {}, b"", None)
        self.assertEqual((status, body["error"]["code"]), (502, "oauth_failed"))
        self.assertEqual(app.route("GET", "/oauth/callback", {}, {}, b"", None)[0], 400)
        self.assertEqual(self.store.db.execute("SELECT COUNT(*) FROM installs").fetchone()[0], 0)

    def test_not_configured_without_env(self):
        del os.environ["AUDIT_TOKEN_KEY"]
        self.hl.add_code("c", "locA")
        self.assertEqual(app.route("GET", "/oauth/callback", {"code": ["c"]}, {}, b"", None)[0], 503)
        self.assertEqual(self.store.db.execute("SELECT COUNT(*) FROM installs").fetchone()[0], 0)

    def test_company_install_connects_each_sub_account(self):
        self.hl.codes["cc"] = (200, self.hl.tokens("co1", userType="Company", companyId="co1", approvedLocations=["locA", "locB", "bad id!", 7]))
        status, page = app.route("GET", "/oauth/callback", {"code": ["cc"]}, {}, b"", None)
        self.assertEqual(status, 200)
        self.assertIn("/setup/locA?k=", page.body.decode())
        self.assertEqual([self.installs.status(i) for i in ("locA", "locB")], ["connected", "connected"])
        self.assertEqual(self.store.db.execute("SELECT COUNT(*) FROM installs").fetchone()[0], 2)        # invalid ids in approvedLocations are dropped
        self.assertFalse([c for c in self.hl.calls if "installedLocations" in c[1]])                    # that call needs oauth.readonly: never made
        exchange = [c for c in self.hl.calls if c[2].get("grant_type") == "authorization_code"][0][2]
        self.assertEqual(exchange["redirect_uri"], "https://audit.example/oauth/callback")
        self.assertNotIn("ACC-co1", json.dumps([dict(r) for r in self.store.db.execute("SELECT * FROM company_tokens")]))
        self.assertEqual(self.hook({"type": "INSTALL", "locationId": "locC", "companyId": "co1", "webhookId": "w1"})[0], 200)
        self.assertEqual(self.installs.status("locC"), "connected")
        self.hook({"type": "UNINSTALL", "companyId": "co1", "webhookId": "w2"})
        self.assertEqual([self.installs.status(i) for i in ("locA", "locB", "locC")], ["uninstalled"] * 3)
        self.assertIsNone(self.store.get_company("co1"))


class TestRefresh(InstallBase):
    def test_no_refresh_while_fresh(self):
        self.install_location("locA")
        n = len(self.hl.calls)
        self.now[0] += 3600
        self.installs.token("locA")
        self.assertEqual(len(self.hl.calls), n)

    def test_refresh_before_expiry_rotates_tokens(self):
        self.install_location("locA")
        first = self.installs.token("locA")
        self.now[0] += 86400 - install.REFRESH_MARGIN + 1            # not yet expired, inside the margin
        second = self.installs.token("locA")
        self.assertNotEqual(first, second)
        refresh_calls = [c for c in self.hl.calls if c[2].get("grant_type") == "refresh_token"]
        self.assertEqual(len(refresh_calls), 1)
        self.assertEqual(refresh_calls[0][2]["refresh_token"], self.hl.codes["code-locA"][1]["refresh_token"])
        self.now[0] += 86400 - install.REFRESH_MARGIN + 1
        self.installs.token("locA")                                  # the rotated refresh token is the one used next
        self.assertEqual([c for c in self.hl.calls if c[2].get("grant_type") == "refresh_token"][1][2]["refresh_token"].startswith("REF-locA-"), True)
        self.assertEqual(self.installs.status("locA"), "connected")

    def test_refresh_due_sweep(self):
        self.install_location("locA"); self.install_location("locB")
        self.now[0] += 86400 - 100
        self.assertEqual(self.installs.refresh_due(), 2)

    def test_failed_refresh_needs_reconnect_and_form_says_not_installed(self):
        self.install_location("locA")
        self.assertEqual(self.scan("locA", 1)[0], 200)
        scans, calls = self.store.db.execute("SELECT COUNT(*) FROM scans").fetchone()[0], len(self.transport.calls)
        self.now[0] += 86400 - 60
        self.hl.refresh_status = 400
        status, page = self.scan("locA", 2)
        self.assertEqual(status, 503)
        self.assertIn(texts.MSG["not_installed"], page.body.decode())
        self.assertEqual(self.installs.status("locA"), "needs_reconnect")
        self.assertEqual(self.store.db.execute("SELECT COUNT(*) FROM scans").fetchone()[0], scans)      # no scan
        self.assertEqual(len(self.transport.calls), calls)                                              # no CRM call, no charge
        self.assertIsNone(self.raw_row("locA")["access_enc"])
        self.assertEqual(app.route("GET", "/f/locA", {}, {}, b"", None)[0], 503)
        _, setup = app.route("GET", "/setup/locA", {"k": [install.setup_signature("locA")]}, {}, b"", None)
        self.assertIn("Needs reconnect", setup.body.decode())
        self.assertEqual(self.action_for("locA")[0], 503)
        self.install_location("locA", "again")                                                          # reconnecting restores it
        self.assertEqual(self.scan("locA", 3)[0], 200)

    def test_temporary_failure_keeps_a_valid_token_then_gives_up_after_expiry(self):
        self.install_location("locA")
        good = self.installs.token("locA")
        self.hl.refresh_status = 503
        self.now[0] += 86400 - 60
        self.assertEqual(self.installs.token("locA"), good)
        self.assertEqual(self.installs.status("locA"), "connected")
        self.now[0] += 120
        self.assertIsNone(self.installs.token("locA"))
        self.assertEqual(self.installs.status("locA"), "needs_reconnect")

    def test_refresh_answering_for_another_location_is_refused(self):
        self.install_location("locA")
        self.hl.owner[self.hl.codes["code-locA"][1]["refresh_token"]] = "locB"       # the platform hands back locB's token
        self.now[0] += 86400 - 60
        self.assertIsNone(self.installs.token("locA"))
        self.assertEqual(self.installs.status("locA"), "needs_reconnect")


class TestRefreshRace(InstallBase):
    """HighLevel rotates the refresh token on use, so a second refresh with the old one would brick the install."""
    def start(self, results, i):
        t = threading.Thread(target=lambda: results.__setitem__(i, self.installs.token("locA")))
        t.start()
        return t

    def test_two_threads_refresh_once(self):
        self.install_location("locA")
        old_refresh = self.hl.codes["code-locA"][1]["refresh_token"]
        self.now[0] += 86400 - install.REFRESH_MARGIN + 1
        entered, release = threading.Event(), threading.Event()
        self.hl.gate = (entered, release)
        results = {}
        t1 = self.start(results, 1)
        self.assertTrue(entered.wait(10))                  # the first refresh is in flight, holding the location lock
        t2 = self.start(results, 2)
        release.set()
        t1.join(10); t2.join(10)
        refreshes = [c for c in self.hl.calls if c[2].get("grant_type") == "refresh_token"]
        self.assertEqual(len(refreshes), 1)
        self.assertEqual(refreshes[0][2]["refresh_token"], old_refresh)
        self.assertTrue(results[1] and results[1] == results[2])
        row = self.raw_row("locA")
        cipher = self.installs._cipher()
        self.assertEqual(cipher.open("locA", row["access_enc"]), results[1])
        rotated = cipher.open("locA", row["refresh_enc"])
        self.assertNotEqual(rotated, old_refresh)
        self.assertIn(rotated, self.hl.owner)
        self.assertEqual(rotated, f"REF-locA-{self.hl.n}")            # the newest one issued

    def test_uninstall_during_a_refresh_leaves_nothing(self):
        self.install_location("locA")
        self.now[0] += 86400 - install.REFRESH_MARGIN + 1
        entered, release = threading.Event(), threading.Event()
        self.hl.gate = (entered, release)
        results = {}
        t1 = self.start(results, 1)
        self.assertTrue(entered.wait(10))
        hook = {}
        t2 = threading.Thread(target=lambda: hook.__setitem__("r", self.hook({"type": "UNINSTALL", "locationId": "locA", "companyId": "co1", "webhookId": "u9"})))
        t2.start()
        release.set()
        t1.join(10); t2.join(10)
        self.assertEqual(hook["r"][0], 200)
        row = self.raw_row("locA")
        self.assertEqual((row["status"], row["access_enc"], row["refresh_enc"]), ("uninstalled", None, None))
        self.hl.gate = None
        self.assertIsNone(self.installs.token("locA"))
        self.now[0] += 86400 * 3
        self.assertIsNone(self.installs.token("locA"))
        self.assertEqual(self.installs.status("locA"), "uninstalled")


class TestUninstall(InstallBase):
    def test_uninstall_stops_everything_for_that_location(self):
        self.install_location("locA")
        self.store.put_installer(id="locA", brand="A", questions=[], webhook_url="https://hooks.example/lead", company_id="co1")
        self.store.put_target("locA", "wf1", "t1", "https://services.leadconnectorhq.com/x/y")
        self.assertEqual(self.scan("locA", 1)[0], 200)
        calls = len(self.transport.calls)
        status, _ = self.hook({"type": "UNINSTALL", "locationId": "locA", "companyId": "co1", "webhookId": "u1"})
        self.assertEqual(status, 200)
        row = self.raw_row("locA")
        self.assertEqual((row["status"], row["access_enc"], row["refresh_enc"]), ("uninstalled", None, None))
        self.assertEqual(self.store.targets("locA"), [])
        sent = []
        app.STATE["crm"].send_webhook = lambda *a: sent.append(a)                 # even the lead webhook must stay silent
        status, page = self.scan("locA", 2)
        self.assertEqual(status, 503)
        self.assertIn(texts.MSG["not_installed"], page.body.decode())
        self.assertEqual(self.action_for("locA")[0], 503)
        self.assertEqual(app.route("GET", "/f/locA", {}, {}, b"", None)[0], 503)
        self.assertEqual((len(self.transport.calls), sent), (calls, []))
        self.assertEqual(self.store.db.execute("SELECT COUNT(*) FROM scans WHERE installer_id='locA'").fetchone()[0], 1)
        self.assertEqual(service_pending(self.store, app.STATE["crm"]), 0)         # no charge retry goes out either
        self.assertEqual(len(self.transport.calls), calls)

    def test_uninstall_of_an_unknown_location_is_harmless(self):
        self.assertEqual(self.hook({"type": "UNINSTALL", "locationId": "locZ", "webhookId": "u9"})[0], 200)
        self.assertEqual(self.installs.status("locZ"), "uninstalled")

    def test_reinstall_is_clean(self):
        self.install_location("locA")
        old = self.installs.token("locA")
        self.hook({"type": "UNINSTALL", "locationId": "locA", "webhookId": "u1"})
        self.assertIsNone(self.installs.token("locA"))
        status, _ = self.install_location("locA", "second")
        self.assertEqual(status, 302)
        self.assertEqual(self.installs.status("locA"), "connected")
        new = self.installs.token("locA")
        self.assertNotEqual(old, new)
        self.assertEqual(self.scan("locA", 1)[0], 200)
        self.assertEqual(set(self.transport.bearers()), {f"Bearer {new}"})
        self.assertEqual(self.store.db.execute("SELECT COUNT(*) FROM installs").fetchone()[0], 1)


def service_pending(store, crm):
    import service
    return service.retry_pending_charges(store, crm)


class TestWebhookSignature(InstallBase):
    def test_bad_signatures_change_nothing(self):
        self.install_location("locA")
        payload = {"type": "UNINSTALL", "locationId": "locA", "webhookId": "bad1"}
        body = json.dumps(payload).encode()
        other = Ed25519PrivateKey.generate()
        for headers in ({}, {"X-GHL-Signature": "not base64!!"}, {"X-GHL-Signature": sign(body, other)}, {"X-GHL-Signature": sign(body + b" ")}):
            status, out = app.route("POST", "/webhooks/ghl", {}, headers, body, None)
            self.assertEqual((status, out["error"]["code"]), (401, "bad_signature"))
        self.assertEqual(self.installs.status("locA"), "connected")
        self.assertTrue(self.store.claim_webhook("bad1"))                    # a rejected webhook is not remembered

    def test_good_signature_and_duplicates(self):
        self.install_location("locA")
        self.assertEqual(self.hook({"type": "UNINSTALL", "locationId": "locA", "webhookId": "d1"}), (200, {"ok": True}))
        self.install_location("locA", "second")
        self.assertEqual(self.hook({"type": "UNINSTALL", "locationId": "locA", "webhookId": "d1"}), (200, {"ok": True, "duplicate": True}))
        self.assertEqual(self.installs.status("locA"), "connected")           # the replay did not uninstall the reinstall

    def test_unknown_type_ignored_and_bad_json(self):
        self.assertEqual(self.hook({"type": "PLAN_CHANGE", "locationId": "locA"})[1], {"ok": True, "ignored": True})
        body = b"[1]"
        self.assertEqual(app.route("POST", "/webhooks/ghl", {}, {"X-GHL-Signature": sign(body)}, body, None)[0], 400)

    def test_published_keys_are_used_when_none_configured(self):
        del os.environ["AUDIT_WEBHOOK_ED25519_KEYS"]
        self.assertEqual(len(install.webhook_keys()), 2)
        self.assertEqual(self.hook({"type": "UNINSTALL", "locationId": "locA"})[0], 401)


class TestIsolation(InstallBase):
    def test_each_location_uses_only_its_own_token(self):
        self.install_location("locA"); self.install_location("locB")
        a, b = self.installs.token("locA"), self.installs.token("locB")
        self.assertNotEqual(a, b)
        self.assertEqual(self.scan("locA", 1)[0], 200)
        self.assertEqual(set(self.transport.bearers()), {f"Bearer {a}"})
        self.transport.calls.clear()
        self.assertEqual(self.scan("locB", 2)[0], 200)
        self.assertEqual(set(self.transport.bearers()), {f"Bearer {b}"})
        charge = [c for c in self.transport.calls if c[1].endswith("/charges")][0]
        self.assertEqual(charge[3]["locationId"], "locB")
        counts = dict(self.store.db.execute("SELECT installer_id, COUNT(*) FROM scans GROUP BY installer_id").fetchall())
        self.assertEqual(counts, {"locA": 1, "locB": 1})

    def test_uninstalling_one_leaves_the_other_working(self):
        self.install_location("locA"); self.install_location("locB")
        self.hook({"type": "UNINSTALL", "locationId": "locA", "webhookId": "u1"})
        self.assertEqual(self.scan("locA", 1)[0], 503)
        self.assertEqual(self.scan("locB", 2)[0], 200)

    def test_a_ciphertext_moved_to_another_location_is_useless(self):
        self.install_location("locA"); self.install_location("locB")
        rb = self.raw_row("locB")
        self.store.db.execute("UPDATE installs SET access_enc=?, refresh_enc=? WHERE location_id='locA'", (rb["access_enc"], rb["refresh_enc"]))
        self.store.db.commit()
        self.assertIsNone(self.installs.token("locA"))
        self.assertEqual(self.installs.status("locA"), "needs_reconnect")
        self.assertIsNotNone(self.installs.token("locB"))

    def test_the_wrong_key_reads_nothing(self):
        self.install_location("locA")
        before = self.raw_row("locA")
        os.environ["AUDIT_TOKEN_KEY"] = "another-key"
        self.assertIsNone(self.installs.token("locA"))
        self.assertEqual(self.scan("locA", 1)[0], 503)
        self.assertEqual(self.raw_row("locA")["access_enc"], before["access_enc"])      # flagged, ciphertext kept
        os.environ["AUDIT_TOKEN_KEY"] = TOKEN_KEY
        self.assertEqual(self.installs.status("locA"), "needs_reconnect")

    def test_a_missing_token_key_does_not_wipe_the_stored_tokens(self):
        self.install_location("locA")
        before = self.raw_row("locA")
        key = os.environ.pop("AUDIT_TOKEN_KEY")
        self.assertIsNone(self.installs.token("locA"))
        self.assertIsNone(self.installs.token("locA"))
        after = self.raw_row("locA")
        self.assertEqual((after["status"], after["access_enc"], after["refresh_enc"]), ("connected", before["access_enc"], before["refresh_enc"]))
        self.assertEqual(sum("token key" in l for l in self.catcher.lines), 1)         # logged once
        from tests.base import health_detail
        self.assertIn("token_key_missing", health_detail()["warnings"])
        os.environ["AUDIT_TOKEN_KEY"] = key
        self.assertIsNotNone(self.installs.token("locA"))

    def test_a_missing_cryptography_module_does_not_wipe_the_stored_tokens(self):
        self.install_location("locA")
        before = self.raw_row("locA")
        orig = self.installs._cipher
        def no_module():
            raise ImportError("cryptography")
        self.installs._cipher = no_module
        self.assertIsNone(self.installs.token("locA"))
        self.assertEqual(self.raw_row("locA")["access_enc"], before["access_enc"])
        self.assertEqual(self.installs.status("locA"), "connected")

    def test_odd_ids_never_get_a_token(self):
        for bad in ("", "a/b", "../x", "x" * 65, None, 5):
            self.assertIsNone(self.installs.token(bad))


class TestSetupPage(InstallBase):
    def get(self, loc, k):
        return app.route("GET", f"/setup/{loc}", {"k": [k]} if k is not None else {}, {}, b"", None)

    def test_connected_page_shows_snippet_link_and_status(self):
        self.install_location("locA")
        status, page = self.get("locA", install.setup_signature("locA"))
        html = page.body.decode()
        self.assertEqual(status, 200)
        self.assertIn("Connected", html)
        self.assertIn("https://audit.example/f/locA", html)
        self.assertIn("&lt;iframe src=&quot;https://audit.example/f/locA&quot;", html)
        for secret in (CLIENT_SECRET, TOKEN_KEY, SETUP_SECRET, self.installs.token("locA")):
            self.assertNotIn(secret, html)

    def test_link_is_signed_per_location(self):
        self.install_location("locA"); self.install_location("locB")
        self.assertEqual(self.get("locA", install.setup_signature("locB"))[0], 404)
        self.assertEqual(self.get("locA", None)[0], 404)
        self.assertEqual(self.get("locA", "")[0], 404)

    def test_uninstalled_page_offers_reinstall(self):
        self.install_location("locA")
        self.hook({"type": "UNINSTALL", "locationId": "locA", "webhookId": "u1"})
        html = self.get("locA", install.setup_signature("locA"))[1].body.decode()
        self.assertIn("Not connected", html)
        self.assertNotIn("<iframe", html)
        self.assertIn("scope=charges.write", html)

    def test_no_secret_no_page(self):
        del os.environ["AUDIT_SETUP_SECRET"]
        self.assertEqual(self.get("locA", "")[0], 503)

    def test_scopes_are_exactly_the_five(self):
        self.assertEqual(set(install.SCOPES), {"charges.write", "contacts.readonly", "contacts.write", "workflows.readonly", "locations.readonly"})
        with open(os.path.join(os.path.dirname(__file__), "..", "SCOPES.md")) as f:
            doc = f.read()
        for s in install.SCOPES:
            self.assertIn(f"`{s}`", doc)

    def test_install_link_uses_the_v2_choose_location_page(self):
        link = self.installs.install_link()
        self.assertTrue(link.startswith("https://marketplace.gohighlevel.com/v2/oauth/chooselocation?"))
        self.assertIn("redirect_uri=https%3A%2F%2Faudit.example%2Foauth%2Fcallback", link)

    def test_live_switches_default_off(self):
        c = config.get()
        os.environ.pop("AUDIT_LIVE_BILLING", None)
        self.assertEqual((c["LIVE_AI"], config.get()["LIVE_BILLING"]), (False, False))


class TestLogsAreTokenFree(InstallBase):
    def test_no_secret_ever_reaches_a_log(self):
        self.install_location("locA")
        app.route("GET", "/oauth/callback", {"code": ["bad-code-123"]}, {}, b"", None)
        self.hl.codes["cc"] = (200, self.hl.tokens("co1", userType="Company", companyId="co1", approvedLocations=["locC"]))
        app.route("GET", "/oauth/callback", {"code": ["cc"]}, {}, b"", None)
        self.scan("locA", 1)
        self.hook({"type": "INSTALL", "locationId": "locD", "companyId": "co1", "webhookId": "w1"})
        app.route("POST", "/webhooks/ghl", {}, {"X-GHL-Signature": "AAAA"}, b"{}", None)
        self.now[0] += 86400 - 60
        self.hl.refresh_status = 400
        self.installs.token("locA")
        self.hook({"type": "UNINSTALL", "locationId": "locC", "webhookId": "u1"})
        self.hook({"type": "UNINSTALL", "companyId": "co1", "webhookId": "u2"})
        secrets = [CLIENT_SECRET, TOKEN_KEY, SETUP_SECRET, "bad-code-123", "code-locA", "LEAKY-ACCESS", "LEAKY-REFRESH", "ACC-", "REF-", "Bearer"]
        log_text = "\n".join(self.catcher.lines)
        self.assertTrue(self.catcher.lines)
        for s in secrets:
            self.assertNotIn(s, log_text)
