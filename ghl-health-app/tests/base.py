import os, sys, unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import app, config, install, store as st      # noqa: E402,F401

ENV = [k for k in ("HEALTH_DB", "HEALTH_LIVE_CHECKS", "HEALTH_DAILY", "HEALTH_TRIGGERS", "HEALTH_SITE_CHECKS", "HEALTH_MAX_DOMAINS_PER_TICK",
                   "HEALTH_FREE_PLAN_IDS", "HEALTH_PAID_PLAN_IDS", "HEALTH_GHL_CLIENT_ID", "HEALTH_GHL_CLIENT_SECRET", "HEALTH_SHARED_SECRET",
                   "HEALTH_TOKEN_KEY", "HEALTH_TRIGGER_SECRET", "HEALTH_CRON_SECRET", "HEALTH_BASE_URL",
                   "HEALTH_WEBHOOK_ED25519_KEYS", "HEALTH_WEBHOOK_MAX_AGE", "HEALTH_REFRESH_AHEAD", "HEALTH_SUPPORT_EMAIL")]


class NoNetwork:
    """Opt-in mixin (list it before Base): any socket connect or urlopen raises AssertionError("network in test")."""
    def setUp(self):
        import socket, urllib.request
        super().setUp()
        self._net = (socket.socket.connect, urllib.request.urlopen)

        def boom(*a, **k):
            raise AssertionError("network in test")
        socket.socket.connect, urllib.request.urlopen = boom, boom

    def tearDown(self):
        import socket, urllib.request
        socket.socket.connect, urllib.request.urlopen = self._net
        super().tearDown()


class Base(unittest.TestCase):
    def setUp(self):
        self._saved = {k: os.environ.pop(k, None) for k in ENV}
        os.environ["HEALTH_SUPPORT_EMAIL"] = "support@example.com"       # the test value; production sets its own
        app.STATE["store"], app.STATE["installs"] = st.Store(":memory:"), None
        self.store = app.STATE["store"]

    def tearDown(self):
        self.store.close()
        app.STATE["store"] = app.STATE["installs"] = None
        for k, v in self._saved.items():
            os.environ.pop(k, None)
            if v is not None:
                os.environ[k] = v
