"""Phase 1a: switches, public pages, container recipe, Custom Page identity, plan capture, install and uninstall, scheduler.
Every class uses the NoNetwork guard; the platform's endpoints are mocks."""
import base64, hashlib, json, os, re, time

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

import context, domains, legal, page, scheduler
from tests.base import NoNetwork, Base, app, install, st

HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
ASSETS = os.path.join(HERE, "..", "docs", "requests", "assets", "ghl-app3-legal-2026-12-10")
SHA = {"privacy": "0e09627a7fc46b605713722b3a0fe09e1b49d734973a6d5458d0e6d26c4a937d", "terms": "3a79481da4f2e0cb09157bb5d0c8779d06cc603fc958c6e784e901577c236bf0",
       "support": "2aa287f74247652923f46c8dfa7980b8a417acc6237a82581dddcc2a20dbcae7"}       # the templates, placeholder included
ANY_EMAIL = re.compile(rb"[A-Za-z0-9._+-]+@[A-Za-z0-9.-]+\.[a-z]{2,}")
FORBIDDEN = re.compile(r"highlevel|\bghl\b|sub-?account|agency|location|leadconnector", re.I)
PRIV = Ed25519PrivateKey.generate()
PUB_PEM = PRIV.public_key().public_bytes(serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo).decode()


def call(method, path, body=b"", headers=None, query=None):
    return app.route(method, path, query or {}, headers or {}, body)


class TestSwitches(NoNetwork, Base):
    def test_all_off_by_default(self):
        s, h = call("GET", "/health")
        self.assertEqual(s, 200)
        for k in ("live_checks", "daily", "triggers", "site_checks", "oauth_configured"):
            self.assertIs(h[k], False)

    def test_switch_on_shows_and_secret_never_shown(self):
        os.environ.update({"HEALTH_LIVE_CHECKS": "1", "HEALTH_GHL_CLIENT_ID": "client-xyz"})
        h = call("GET", "/health")[1]
        self.assertIs(h["live_checks"], True)
        self.assertIs(h["oauth_configured"], True)
        self.assertNotIn("client-xyz", json.dumps(h))
        self.assertIs(h["daily"], False)

    def test_starts_without_any_key(self):
        self.assertEqual(call("GET", "/oauth/callback", query={"code": ["c"]})[0], 503)
        self.assertEqual(call("POST", "/cron/tick")[0], 503)


class TestPublicPages(NoNetwork, Base):
    def test_equal_assets_byte_for_byte(self):
        for name, sha in SHA.items():
            s, h = call("GET", "/" + name)
            self.assertEqual(s, 200)
            self.assertEqual(hashlib.sha256(legal.template(name)).hexdigest(), sha)
            self.assertEqual(h.body, legal.template(name).replace(b"{{SUPPORT_EMAIL}}", b"support@example.com"))
            self.assertIn(b"support@example.com", h.body)
            if os.path.isdir(ASSETS):      # the approved copy, word for word, apart from the address
                with open(os.path.join(ASSETS, name + ".html"), "rb") as f:
                    self.assertEqual(ANY_EMAIL.sub(b"X", h.body), ANY_EMAIL.sub(b"X", f.read()))
            self.assertIn("style-src 'unsafe-inline'", h.csp)
            self.assertIn("default-src 'none'", h.csp)

    def test_no_support_address_is_503(self):
        os.environ.pop("HEALTH_SUPPORT_EMAIL")
        for name in SHA:
            s, h = call("GET", "/" + name)
            self.assertEqual(s, 503)
            self.assertNotIn(b"{{", h.body)
        os.environ["HEALTH_SUPPORT_EMAIL"] = 'a@b.co"><script>'
        self.assertEqual(call("GET", "/privacy")[0], 503)

    def test_root_redirects(self):
        s, h = call("GET", "/")
        self.assertEqual((s, h.location), (302, "/support"))

    def test_no_forbidden_words_anywhere_a_user_reads(self):
        texts = [legal.page(n).decode() for n in SHA] + [page.shell()]
        with open(os.path.join(HERE, "fixtures", "sample_result.json"), encoding="utf-8") as f:
            texts.append(f.read())
        self.store.put_domain("loc1", "mail.example.com")
        texts.append(page.render_view("loc1"))
        for t in texts:
            self.assertIsNone(FORBIDDEN.search(re.sub(r"<style.*?</style>", "", t, flags=re.S)), FORBIDDEN.search(t))

    def test_unknown_route(self):
        self.assertEqual(call("GET", "/nope")[0], 404)


class TestContainer(NoNetwork, Base):
    def test_dockerfile(self):
        with open(os.path.join(HERE, "Dockerfile")) as f:
            d = f.read()
        self.assertIn("ENV HEALTH_DB=/data/health.db", d)
        self.assertIn("COPY --chown=app:app libs/py/ghl_common /app/ghl_common", d)
        self.assertRegex(d, r"(?m)^USER app$")
        self.assertIn("useradd", d)

    def test_dockerignore(self):
        with open(os.path.join(HERE, "Dockerfile.dockerignore")) as f:
            lines = f.read().split()
        for x in ("**/tests/", "**/__pycache__/", "**/*.db"):
            self.assertIn(x, lines)


class TestCustomPage(NoNetwork, Base):
    SECRET = "shared-very-secret"

    def setUp(self):
        super().setUp()
        os.environ["HEALTH_SHARED_SECRET"] = self.SECRET
        self.good = context.encrypt_context({"activeLocation": "locA", "userId": "u1"}, self.SECRET)

    def view(self, token, path="/page/view"):
        return call("POST", path, json.dumps({"context": token}).encode())

    def test_valid_context_shows_labelled_sample(self):
        s, h = self.view(self.good)
        self.assertEqual(s, 200)
        self.assertIn(b"Sample mode", h.body)
        self.assertIn(b"MX", h.body)
        self.assertIn(b"DMARC", h.body)

    def test_forged_or_missing_context_shows_no_data(self):
        self.store.put_domain("locA", "secret-domain.example.com")
        wrong = context.encrypt_context({"activeLocation": "locA"}, "other-secret")
        for tok in (None, "", "garbage", wrong, base64.b64encode(b"Salted__12345678" + b"x" * 16).decode()):
            s, h = self.view(tok)
            self.assertEqual(s, 401)
            self.assertNotIn(b"secret-domain", h.body)
            self.assertNotIn(b"Sample mode", h.body)

    def test_query_parameter_is_ignored(self):
        self.store.put_domain("locB", "other.example.com")
        s, h = call("GET", "/page", query={"location_id": ["locB"], "locationId": ["locB"]})
        self.assertNotIn(b"other.example.com", h.body)
        s, h = call("POST", "/page/view", json.dumps({"context": "bad", "location_id": "locB"}).encode(), query={"location_id": ["locB"]})
        self.assertEqual(s, 401)
        self.assertNotIn(b"other.example.com", h.body)

    def test_save_domain_only_for_signed_account(self):
        s, h = call("POST", "/page/domain", json.dumps({"context": self.good, "domain": "https://Mail.Example.com/path"}).encode())
        self.assertEqual(s, 200)
        self.assertEqual(self.store.domain_of("locA")["domain"], "mail.example.com")
        self.assertIsNone(self.store.domain_of("locB"))
        s, _ = call("POST", "/page/domain", json.dumps({"context": "bad", "domain": "x.example.com"}).encode())
        self.assertEqual(s, 401)
        s, _ = call("POST", "/page/domain", json.dumps({"context": self.good, "domain": "not a domain"}).encode())
        self.assertEqual(s, 422)
        self.assertEqual(self.store.domain_of("locA")["domain"], "mail.example.com")

    def test_page_csp_allows_framing_over_https_only(self):
        h = call("GET", "/page")[1]
        self.assertIn("frame-ancestors https:", h.csp)
        self.assertIn(b"/page/static/page.js", h.body)
        self.assertEqual(call("GET", "/page/static/page.js")[0], 200)
        self.assertEqual(call("GET", "/page/static/../app.py")[0], 404)


class TestDomains(NoNetwork, Base):
    def test_normalize(self):
        n = domains.normalize
        self.assertEqual(n("HTTPS://Mail.Example.COM:443/a?b#c"), "mail.example.com")
        self.assertEqual(n("www.example.com"), "www.example.com")
        self.assertEqual(n("bücher.example"), "xn--bcher-kva.example")
        for bad in ("", "localhost", "1.2.3.4", "a b.com", "user@example.com", "https://u:p@example.com", None, 5, "-a.example.com"):
            self.assertIsNone(n(bad), bad)

    def test_one_email_domain_per_account(self):
        a = self.store.put_domain("locA", "a.example.com")
        self.assertEqual(self.store.put_domain("locA", "a.example.com", selectors=["s1"]), a)
        self.assertEqual(self.store.domain_of("locA")["dkim_selectors"], ["s1"])
        b = self.store.put_domain("locA", "b.example.com")
        self.assertNotEqual(a, b)
        self.assertEqual(self.store.domain_of("locA")["domain"], "b.example.com")


class SignedBase(NoNetwork, Base):
    def setUp(self):
        super().setUp()
        os.environ.update({"HEALTH_WEBHOOK_ED25519_KEYS": PUB_PEM, "HEALTH_PAID_PLAN_IDS": "plan-paid", "HEALTH_FREE_PLAN_IDS": "plan-free"})

    def hook(self, payload):
        body = json.dumps({"webhookId": f"w{time.time_ns()}", "timestamp": int(time.time() * 1000), **payload}).encode()
        sig = base64.b64encode(PRIV.sign(body)).decode()
        return app.route("POST", "/webhooks/ghl", {}, {"X-GHL-Signature": sig}, body)


class TestPlanCapture(SignedBase):
    def test_install_paid_then_change_to_free(self):
        self.assertEqual(self.hook({"type": "INSTALL", "locationId": "locA", "planId": "plan-paid"})[0], 200)
        self.assertEqual(self.store.plan_kind("locA"), "paid")
        self.assertEqual(self.hook({"type": "PLAN_CHANGE", "locationId": "locA", "currentPlanId": "plan-paid", "newPlanId": "plan-free"})[0], 200)
        self.assertEqual(self.store.plan_kind("locA"), "free")
        self.assertEqual(self.store.get_install("locA")["plan_id"], "plan-free")

    def test_unknown_plan_changes_nothing(self):
        self.hook({"type": "INSTALL", "locationId": "locA", "planId": "plan-paid"})
        self.hook({"type": "PLAN_CHANGE", "locationId": "locA", "newPlanId": "plan-mystery"})
        self.assertEqual(self.store.plan_kind("locA"), "paid")
        self.hook({"type": "INSTALL", "locationId": "locB", "planId": "plan-mystery"})
        self.assertEqual(self.store.plan_kind("locB"), "unknown")

    def test_features_by_plan(self):
        self.assertEqual(install.features("paid"), "all")
        self.assertEqual(install.features("free"), "basic")
        self.assertEqual(install.features("unknown"), "basic")

    def test_bad_signature_refused(self):
        s, _ = app.route("POST", "/webhooks/ghl", {}, {"X-GHL-Signature": base64.b64encode(b"x" * 64).decode()}, b'{"type":"INSTALL","locationId":"locA"}')
        self.assertEqual(s, 401)
        self.assertIsNone(self.store.get_install("locA"))

    def test_uninstall_deletes_account_data(self):
        self.hook({"type": "INSTALL", "locationId": "locA", "planId": "plan-paid"})
        did = self.store.put_domain("locA", "a.example.com")
        self.store.put_install("locA", "co1", "Location", "enc", "enc", time.time() + 100, "s")
        with self.store._tx() as db:
            db.execute("INSERT INTO trigger_targets VALUES('locA','wf','t','https://x','k','now')")
            db.execute("INSERT INTO event_outbox(location_id, domain_id, payload) VALUES('locA',?,'{}')", (did,))
            db.execute("INSERT INTO checks(domain_id, started_at) VALUES(?, 'now')", (did,))
        self.assertEqual(self.hook({"type": "UNINSTALL", "locationId": "locA"})[0], 200)
        row = self.store.get_install("locA")
        self.assertEqual(row["status"], "uninstalled")
        self.assertIsNone(row["access_enc"])
        self.assertIsNotNone(row["uninstalled_at"])
        for t in ("domains", "checks", "trigger_targets", "event_outbox"):
            self.assertEqual(self.store._one(f"SELECT COUNT(*) FROM {t}")[0], 0, t)


class FakeHL:
    def __init__(self, website="https://www.Example.com/home"):
        self.calls, self.website = [], website

    def __call__(self, method, url, form=None, headers=None):
        self.calls.append((method, url))
        if url.endswith("/oauth/token"):
            if form.get("code") == "good":
                return 200, {"access_token": "ACC-1", "refresh_token": "REF-1", "expires_in": 86400, "userType": "Location", "locationId": "locA", "companyId": "co1"}
            return 400, {"error": "invalid_grant"}
        if "/locations/locA" in url:
            return 200, {"location": {"name": "Acme", "website": self.website}}
        return 404, {}


class TestInstall(NoNetwork, Base):
    def setUp(self):
        super().setUp()
        os.environ.update({"HEALTH_GHL_CLIENT_ID": "cid", "HEALTH_GHL_CLIENT_SECRET": "csec", "HEALTH_TOKEN_KEY": "tkey", "HEALTH_BASE_URL": "https://health.example"})
        self.hl = FakeHL()
        app.STATE["installs"] = install.Installs(self.store, http=self.hl)

    def test_callback_stores_encrypted_tokens_and_prefills_domain(self):
        s, h = call("GET", "/oauth/callback", query={"code": ["good"]})
        self.assertEqual(s, 200)
        row = self.store.get_install("locA")
        self.assertEqual(row["status"], "connected")
        self.assertNotIn("ACC-1", row["access_enc"])
        self.assertEqual(app.get_installs().token("locA"), "ACC-1")
        self.assertEqual(self.store.domain_of("locA")["domain"], "www.example.com")
        self.assertNotIn(b"locA", h.body)
        self.assertEqual(install.SCOPES, ("locations.readonly", "workflows.readonly"))

    def test_saved_domain_is_not_overwritten_by_reinstall(self):
        self.store.put_domain("locA", "mail.example.com")
        call("GET", "/oauth/callback", query={"code": ["good"]})
        self.assertEqual(self.store.domain_of("locA")["domain"], "mail.example.com")

    def test_rejected_code_stores_nothing(self):
        s, _ = call("GET", "/oauth/callback", query={"code": ["bad"]})
        self.assertEqual(s, 502)
        self.assertIsNone(self.store.get_install("locA"))

    def test_plan_survives_reinstall(self):
        self.store.set_plan("locA", "plan-paid", "paid")
        call("GET", "/oauth/callback", query={"code": ["good"]})
        self.assertEqual(self.store.plan_kind("locA"), "paid")
        self.assertEqual(self.store.install_status("locA"), "connected")

    def test_no_website_means_no_domain(self):
        self.hl.website = ""
        call("GET", "/oauth/callback", query={"code": ["good"]})
        self.assertIsNone(self.store.domain_of("locA"))


class TestTokenKey(NoNetwork, Base):
    """A missing or wrong key never drops tokens (12 Dec fix, as in ghl_common users)."""
    def setUp(self):
        super().setUp()
        os.environ.update({"HEALTH_GHL_CLIENT_ID": "cid", "HEALTH_GHL_CLIENT_SECRET": "csec", "HEALTH_TOKEN_KEY": "tkey", "HEALTH_BASE_URL": "https://health.example"})
        app.STATE["installs"] = install.Installs(self.store, http=FakeHL())
        call("GET", "/oauth/callback", query={"code": ["good"]})
        self.before = self.store.get_install("locA")

    def test_missing_key_touches_nothing(self):
        os.environ.pop("HEALTH_TOKEN_KEY")
        self.assertIsNone(app.get_installs().token("locA"))
        self.assertEqual(self.store.get_install("locA"), self.before)
        self.assertEqual(call("GET", "/health")[1]["warnings"], ["token_key_missing"])
        os.environ["HEALTH_TOKEN_KEY"] = "tkey"
        self.assertEqual(app.get_installs().token("locA"), "ACC-1")

    def test_wrong_key_flags_but_keeps_ciphertext(self):
        os.environ["HEALTH_TOKEN_KEY"] = "other"
        self.assertIsNone(app.get_installs().token("locA"))
        row = self.store.get_install("locA")
        self.assertEqual(row["status"], "needs_reconnect")
        self.assertEqual(row["access_enc"], self.before["access_enc"])


class TestCompanyInstall(SignedBase):
    """No /oauth/locationToken call without an approved oauth.write scope (PR #342 review, 10 Dec 2026)."""
    def setUp(self):
        super().setUp()
        os.environ.update({"HEALTH_GHL_CLIENT_ID": "cid", "HEALTH_GHL_CLIENT_SECRET": "csec", "HEALTH_TOKEN_KEY": "tkey", "HEALTH_BASE_URL": "https://health.example"})
        self.calls = []

        def http(method, url, form=None, headers=None):
            self.calls.append(url)
            if url.endswith("/oauth/token"):
                return 200, {"access_token": "CO-ACC", "refresh_token": "CO-REF", "expires_in": 86400, "userType": "Company",
                             "companyId": "co1", "approvedLocations": ["locA", "locB"]}
            return 200, {"access_token": "LOC", "refresh_token": "R", "expires_in": 86400}
        app.STATE["installs"] = install.Installs(self.store, http=http)

    def test_scopes_have_no_oauth_write(self):
        self.assertNotIn("oauth.write", install.SCOPES)

    def test_company_callback_stores_nothing_and_calls_no_location_token(self):
        s, h = call("GET", "/oauth/callback", query={"code": ["good"]})
        self.assertEqual(s, 200)
        self.assertIn(b"one business account at a time", h.body)
        self.assertFalse([u for u in self.calls if "locationToken" in u])
        self.assertEqual([u for u in self.calls if not u.endswith("/oauth/token")], [])
        self.assertIsNone(self.store.get_company("co1"))
        for loc in ("locA", "locB"):
            self.assertIsNone(self.store.get_install(loc))
        self.assertIsNone(FORBIDDEN.search(h.body.decode()))

    def test_install_webhook_with_company_makes_no_call(self):
        self.assertEqual(self.hook({"type": "INSTALL", "locationId": "locA", "companyId": "co1"})[0], 200)
        self.assertEqual(self.calls, [])
        self.assertIsNone(self.store.get_install("locA"))


class TestScheduler(NoNetwork, Base):
    def test_requires_secret_and_runs_once(self):
        os.environ["HEALTH_CRON_SECRET"] = "cron-secret"
        self.assertEqual(call("POST", "/cron/tick", headers={"X-Cron-Secret": "nope"})[0], 401)
        s, out = call("POST", "/cron/tick", headers={"X-Cron-Secret": "cron-secret"})
        self.assertEqual((s, out["ran"], out["errors"]), (200, True, 0))
        s, st_ = call("GET", "/cron/status", headers={"X-Cron-Secret": "cron-secret"})
        self.assertIsNotNone(st_["last_run"])

    def test_lease_blocks_second_caller(self):
        self.assertTrue(self.store.acquire_lease("tick", "a", 1000, 600))
        self.assertFalse(self.store.acquire_lease("tick", "b", 1100, 600))
        self.assertTrue(self.store.acquire_lease("tick", "b", 1700, 600))

    def test_retention_deletes_old_checks_only(self):
        did = self.store.put_domain("locA", "a.example.com")
        now = time.time()
        old = st.datetime.fromtimestamp(now - 91 * 86400, st.timezone.utc).isoformat()
        new = st.datetime.fromtimestamp(now - 89 * 86400, st.timezone.utc).isoformat()
        with self.store._tx() as db:
            db.execute("INSERT INTO checks(domain_id, started_at) VALUES(?,?)", (did, old))
            db.execute("INSERT INTO checks(domain_id, started_at) VALUES(?,?)", (did, new))
        scheduler.tick(self.store, install.Installs(self.store), now)
        self.assertEqual(self.store._one("SELECT COUNT(*) FROM checks")[0], 1)
        self.assertEqual(self.store.latest_check(did)["started_at"], new)


class TestV1Cleanup(NoNetwork, Base):
    """CR-ghl-app2-compliance part B: v1 name, env-driven support address, no action secret."""
    def test_zero_occurrences(self):
        bad = (b"Domain & Site" + b" Health", b"Domain &amp; Site" + b" Health", b"dvir.domains@" + b"gmail.com", b"HEALTH_ACTION" + b"_SECRET")
        for root, dirs, files in os.walk(HERE):
            dirs[:] = [d for d in dirs if d not in ("__pycache__", ".ruff_cache")]
            for fn in files:
                with open(os.path.join(root, fn), "rb") as f:
                    raw = f.read()
                for b in bad:
                    self.assertNotIn(b, raw, os.path.join(root, fn))

    def test_name(self):
        self.assertEqual(__import__("config").APP_NAME, "Email Domain Health")
        self.assertIn(b"Email Domain Health", legal.page("terms"))
