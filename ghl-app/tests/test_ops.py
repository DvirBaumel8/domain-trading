"""CR-ghl-app2-compliance part C: operator version endpoint, bearer only, /health unchanged. Offline."""
import os

from tests.test_base import Base


class Req:
    def __init__(self, headers):
        self.headers = headers


class TestOpsVersion(Base):
    def setUp(self):
        super().setUp()
        import app, ops
        self.app, self.ops = app, ops

    def test_route_registered(self):
        self.assertIs(self.app.ROUTES[("GET", "/api/ops/version")], self.ops.version)

    def test_hidden_without_secret(self):
        os.environ["GIT_SHA"] = "abc1234"
        self.assertEqual(self.ops.version(Req({}))[0], 404)
        os.environ["GHL_CRON_SECRET"] = "cr0n"
        for h in ({}, {"Authorization": "Bearer x"}, {"Authorization": "cr0n"}, {"X-Cron-Secret": "cr0n"}):
            status, body = self.ops.version(Req(h))
            self.assertEqual(status, 404)
            self.assertNotIn("abc1234", str(body))

    def test_sha_with_secret(self):
        os.environ["GHL_CRON_SECRET"] = "cr0n"
        os.environ["GIT_SHA"] = "ABCDEF1234"
        status, body = self.ops.version(Req({"Authorization": "Bearer cr0n"}))
        self.assertEqual((status, body["sha"], body["app"]), (200, "abcdef1234", "AI Visibility Tracker"))
        os.environ["GIT_SHA"] = "zz"
        self.assertEqual(self.ops.version(Req({"Authorization": "Bearer cr0n"}))[1]["sha"], "unknown")

    def test_health_has_no_sha(self):
        os.environ["GIT_SHA"] = "abc1234"
        status, body = self.app.health(Req({}))
        self.assertEqual(status, 200)
        self.assertNotIn("abc1234", str(body))
