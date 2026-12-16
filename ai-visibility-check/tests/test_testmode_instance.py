"""The test instance (CR-avc-e2e-customer-test-mode-2026-12-14, Amendments 1-5): free check from stored scenarios -> /go/ to
a Polar SANDBOX link -> intake -> signed sandbox order.paid -> scenario report -> email to an allowlisted address only.
$0: no socket to any vendor (pytest --disable-socket, plus every provider builder replaced by a failing stand-in); placeholder
sandbox ids and links only (never Polar's); no Polar checkout URL is ever opened."""
import email
import glob
import json
import os
import subprocess
import sys
import tempfile
import time
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
for _p in (os.path.join(ROOT, "site"), os.path.join(ROOT, "engine"), os.path.join(ROOT, "scripts"), os.path.join(ROOT, "deploy")):
    sys.path.insert(0, _p)
os.environ.setdefault("ORDERS_LOCAL_DIR", tempfile.mkdtemp())
import attrib  # noqa: E402
import delivery  # noqa: E402
import golive_check  # noqa: E402
import onsale  # noqa: E402
import products  # noqa: E402
import server  # noqa: E402
import testmode  # noqa: E402
import track  # noqa: E402
import build_test_scenarios  # noqa: E402
from server_base import go_dest  # noqa: E402

INBOX = "test-inbox@example.com"
SECOND = "second-tester@example.org"            # stands for the second allowlisted address Gavriel sets (never a real one here)
SANDBOX_PID = "11111111-2222-4333-8444-555555555555"
SANDBOX_LINK = "https://sandbox-api.polar.sh/v1/checkout-links/polar_cl_TESTplaceholderCheck/redirect"
SECRET = "whsec_dGVzdC1zZWNyZXQtMDEyMzQ1Njc4OWFiY2RlZg=="
SCEN = ("named_first", "named_among", "not_named", "wrong_facts", "outdated", "refusal", "non_english", "error")
TEST_ENV = {"AIVIS_TEST_MODE": "1", "AVC_TEST_INSTANCE": "1", "AVC_TEST_INBOX": INBOX, "AVC_TEST_EMAIL_ALLOWLIST": f"{INBOX}, {SECOND.upper()}",
            "AVC_POLAR_SANDBOX_LINKS": json.dumps({"payLinkCheck": SANDBOX_LINK}), "AVC_POLAR_SANDBOX_PRODUCT_CHECK": SANDBOX_PID,
            "POLAR_WEBHOOK_SECRET": SECRET, "AIVIS_PUBLIC_BASE_URL": "https://test.check.answertrackerai.com"}
CLEAR = ("AIVIS_TEST_MODE", "AVC_TEST_INSTANCE", "AVC_TEST_INBOX", "AVC_TEST_EMAIL_ALLOWLIST", "AVC_TEST_TOKEN", "AVC_TEST_SEED", "AVC_OUTBOX_DIR",
         "AVC_POLAR_SANDBOX_LINKS", "AVC_POLAR_SANDBOX_PRODUCT_CHECK", "POLAR_SANDBOX_TOKEN", "AIVIS_PUBLIC_BASE_URL",
         "AIVIS_AUTORUN", "AIVIS_ALLOW_PAID", "AIVIS_BUYER_EMAIL", "ORDERS_REPO", "ORDERS_GITHUB_TOKEN", "AIVIS_AGENCY",
         "ORDER_ALERT_WEBHOOK_URL", "ALERT_GITHUB_TOKEN", "POLAR_WEBHOOK_SECRET", *testmode.SMTP_VARS)


def boom(*a, **k):
    raise AssertionError("a vendor provider or register lookup was built in test mode")


class Instance(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.saved_env = dict(os.environ)
        for k in CLEAR:
            os.environ.pop(k, None)
        os.environ.update(TEST_ENV, AVC_OUTBOX_DIR=os.path.join(self.tmp, "outbox"))
        self.saved = (server.LOCAL_ORDERS, delivery.LOCAL_ORIGIN, delivery.MAILER, delivery.SYNC, server.DATA)
        server.LOCAL_ORDERS, delivery.SYNC, delivery.LOCAL_ORIGIN = self.tmp, True, "http://127.0.0.1:1"
        testmode._alerted.clear()
        self.alerts = []
        testmode.install(self.alerts.append)
        from aivis import order
        for target, name in ((order, "build_providers"), (order, "build_free_provider"), (server, "fetch_roster")):
            p = mock.patch.object(target, name, boom)
            p.start()
            self.addCleanup(p.stop)
        p = mock.patch.dict(order.REGISTRY, {k: boom for k in list(order.REGISTRY)})
        p.start()
        self.addCleanup(p.stop)

    def tearDown(self):
        server.LOCAL_ORDERS, delivery.LOCAL_ORIGIN, delivery.MAILER, delivery.SYNC, server.DATA = self.saved
        os.environ.clear()
        os.environ.update(self.saved_env)

    def http(self, method, path, obj=None, headers=None):
        body = json.dumps(obj).encode() if obj is not None else b""
        return onsale.http(server, method, path, body, {"Content-Type": "application/json", **(headers or {})})

    def free_check(self, business="Acme Dental"):
        st, _, raw = self.http("POST", "/api/check", {"business": business, "city": "Austin, TX", "niche": "dentist",
                                                      "email": SECOND, "consent": True})
        self.assertEqual(st, 200, raw)
        got = json.loads(raw)
        self.assertEqual((got["status"], got["test"]), ("queued", True))
        end = time.time() + 30
        while server.JOBS.get(got["id"], {}).get("status") == "running" and time.time() < end:
            time.sleep(0.02)
        st, _, raw = self.http("GET", "/api/check/" + got["id"])
        return st, json.loads(raw)

    def sandbox_paid(self, email_addr, pid=SANDBOX_PID, ref="pol_sb_1", mid="evt-sb-1"):
        body = json.dumps({"type": "order.paid", "data": {"id": ref, "product_id": pid, "billing_reason": "purchase",
                                                          "net_amount": 14900, "customer": {"email": email_addr}}}).encode()
        return server.handle_polar(testmode.sign(SECRET, body, mid), body)

    def order(self, oid):
        return server.Store().get(f"orders/{oid}.json")[0]


class WalkTests(Instance):
    def test_1_whole_customer_walk_costs_nothing_and_counts_nothing(self):
        os.environ.update(AVC_TRACK="1")            # tracking on: the test host still counts nothing
        counters = lambda: json.dumps([sorted(map(str, track._MEM.items())), sorted(map(str, track._IMEM.items())),
                                       sorted(map(str, track._OMEM.items()))])
        before = counters()
        leads = server.lead_path()
        lead_size = os.path.getsize(leads) if os.path.exists(leads) else None
        if True:
            st, res = self.free_check()
            self.assertEqual((st, res["status"], res["test"]), (200, "done", True))
            st, _, page = self.http("GET", "/go/payLinkCheck")
            self.assertEqual(st, 200)
            self.assertEqual(go_dest(page), SANDBOX_LINK)       # the sandbox link, shown and never opened
            st, _, raw = self.http("POST", "/api/intake", {"business": "Acme Dental", "city": "Austin, TX", "niche": "dentist",
                                                          "email": SECOND, "consent": True})
            oid = json.loads(raw)["order_id"]
            code, out = self.sandbox_paid(SECOND)
            self.assertEqual((code, out["status"]), (200, "paid"))
        o = self.order(oid)
        self.assertEqual((o["status"], o["test"], o["delivery_status"]), ("ready", True, "outbox"))
        self.assertTrue(o["test_case"].startswith("scenarios:"))
        self.assertEqual(o["business_name"], "Acme Dental")
        self.assertEqual(float(o.get("spent_usd") or 0), 0)
        log = json.loads(server.Store().get_text(f"reports/{oid}/order-log.json"))
        self.assertEqual((log["new_calls"], log["spent_usd"]), (0, 0))
        files = glob.glob(os.path.join(self.tmp, "outbox", "*.eml"))
        self.assertEqual(len(files), 1)
        self.assertEqual(email.message_from_bytes(open(files[0], "rb").read())["To"], SECOND)
        self.assertEqual(counters(), before)                     # stats, snapshot and funnel memory unchanged
        self.assertFalse(attrib.record("check_start", "", "ref"))   # the attribution counter is off on the test host
        self.assertEqual(os.path.getsize(leads) if os.path.exists(leads) else None, lead_size)   # no lead kept

    def test_2_a_production_product_id_is_refused_on_the_test_instance(self):
        code, out = self.sandbox_paid(SECOND, pid=products.BASE_PRODUCT_ID, ref="pol_prod", mid="evt-prod")
        self.assertEqual((code, out["status"]), (200, "unknown_product"))

    def test_3_a_payment_that_is_not_the_sandbox_product_keeps_the_gate(self):
        st, _, raw = self.http("POST", "/api/intake", {"business": "Acme Dental", "city": "Austin, TX", "niche": "dentist",
                                                      "email": SECOND, "consent": True})
        oid = json.loads(raw)["order_id"]
        code, out = self.sandbox_paid(SECOND, pid=testmode.base_product_id(), ref="pol_hl", mid="evt-hl")
        o = self.order(oid)
        self.assertEqual(o["status"], "queued")
        self.assertNotIn("test", o)


class ScenarioTests(Instance):
    def test_fixture_is_up_to_date_and_has_8_scenarios_per_engine(self):
        with open(build_test_scenarios.OUT, encoding="utf-8") as f:
            self.assertEqual(f.read(), build_test_scenarios.render(build_test_scenarios.build()))
        sc = testmode.scenarios()
        self.assertEqual(sorted(sc["engines"]), ["claude", "gemini", "openai"])
        for e, v in sc["engines"].items():
            self.assertEqual([r["scenario"] for r in v["scenarios"]], list(SCEN), e)
            for r in v["scenarios"]:
                self.assertEqual(r["derived"], r["scenario"] != "not_named")
                self.assertTrue(r["derived"] is False or r["edit"])
                self.assertNotIn("{TARGET}", r["text"]) if r["scenario"] in ("not_named", "refusal", "error") else \
                    self.assertIn("{TARGET}", r["text"])

    def test_seed_repeats_and_varies(self):
        a = testmode.scenario_answers(7, "Acme Dental", "Austin, TX")
        self.assertEqual(a, testmode.scenario_answers(7, "Acme Dental", "Austin, TX"))
        mix = lambda s: [x["scenario"] for x in testmode.scenario_answers(s, "A", "B, TX")]
        self.assertNotEqual(mix(7), mix(8))
        for e in ("openai", "gemini", "claude"):
            got = [x["scenario"] for x in a if x["provider"] == e]
            self.assertEqual((len(got), sorted(set(got)), got.count("error")), (10, sorted(SCEN), 1))
        self.assertTrue(all("{TARGET}" not in x["text"] and "{CITY}" not in x["prompt"] for x in a))
        os.environ["AVC_TEST_SEED"] = "42"
        self.assertEqual(testmode.seed_for("ORD-1"), testmode.seed_for("ORD-2"))

    def test_every_scenario_renders_free_and_paid_html_and_pdf(self):
        from aivis import report_pdf, report_pro
        from aivis.audit import result_from_saved
        from aivis.niches import get_niche
        sc = testmode.scenarios()["engines"]
        for name in SCEN:
            job = "00000000-0000-4000-8000-" + str(SCEN.index(name)).zfill(12)
            server.free_job(job, {"business": "Acme Dental", "city": "Austin, TX", "niche": "dentist", "email": "",
                                  "consent": False, "_test": True, "_scenario": name})
            res = server.JOBS[job]
            if name == "error":
                self.assertEqual((res["status"], res["message"]), ("failed", server.FAIL_MSG), name)
            else:
                self.assertEqual(res["status"], "done", name)
                self.assertEqual(res["named_in"] > 0, name not in ("not_named", "refusal"), name)
            answers = testmode.scenario_answers(1, "Acme Dental", "Austin, TX")
            for a in answers:
                row = next(r for r in sc[a["provider"]]["scenarios"] if r["scenario"] == name)
                a["text"] = testmode._fill(row["text"], "Acme Dental", "Austin, TX")
            r = result_from_saved(get_niche("dentist"), "Austin, TX", "Acme Dental", answers, [])
            html = report_pro.render(r, sample=False, date="2026-12-16")
            self.assertTrue(report_pdf.build(r, "2026-12-16", "AI Visibility Check").startswith(b"%PDF"), name)
            if name == "error":
                self.assertIn("no answer", html.lower())
            elif name not in ("not_named", "refusal"):
                self.assertIn("Acme Dental", html)


class SafetyTests(Instance):
    def test_headers_robots_strip_and_webhook_on_the_test_host(self):
        st, head, body = self.http("GET", "/")
        self.assertEqual(st, 200)
        self.assertIn("X-Robots-Tag: noindex, nofollow", head)
        self.assertIn(b"TEST SITE", body)
        self.assertNotIn(b"buy.polar.sh", body)
        st, head, body = self.http("GET", "/robots.txt")
        self.assertEqual(body, b"User-agent: *\nDisallow: /\n")
        for path in ("/health", "/assets/config.js", "/no-such-page"):
            self.assertEqual(self.http("GET", path)[1].count("X-Robots-Tag: noindex, nofollow"), 1, path)
        self.assertNotIn(b"buy.polar.sh", self.http("GET", "/assets/config.js")[2])
        os.environ.update({"AIVIS_AGENCY": "1", "AVC_POLAR_SANDBOX_LINKS": json.dumps(
            {"payLinkCheck": SANDBOX_LINK, **{k: SANDBOX_LINK.replace("Check", k) for k in products.AGENCY_PAY_KEYS}}),
            **{f"AIVIS_AGENCY_PRODUCT_{n}": f"11111111-2222-4333-8444-0000000000{n:02d}" for n in products.AGENCY_SIZES}})
        for page in onsale.pages(server):           # no page of the test host carries a production checkout link
            st, _, body = self.http("GET", page)
            self.assertNotIn(b"buy.polar.sh", body, page)
        self.assertEqual(onsale.problems(server), [])
        self.assertEqual(go_dest(self.http("GET", "/go/payLinkAgency5")[2]), SANDBOX_LINK.replace("Check", "payLinkAgency5"))
        st, _, _ = self.http("POST", "/api/polar/webhook", {"type": "order.paid"},
                             {"webhook-id": "x", "webhook-timestamp": "1", "webhook-signature": "v1,bad"})
        self.assertEqual(st, 401)

    def test_allowlist(self):
        self.assertEqual(testmode.allowlist(), {INBOX, SECOND})
        self.assertTrue(testmode.mailer(to=SECOND, subject="s", text="t"))
        with mock.patch("opslog.log") as log:
            self.assertFalse(testmode.mailer(to="customer@example.net", subject="s", text="t"))
        self.assertEqual(log.call_args[0][0], "refused_recipient")
        self.assertEqual(testmode.last_status()["delivery_status"], "refused")
        os.environ["AVC_TEST_EMAIL_ALLOWLIST"] = "*@example.org, example.org"       # wildcards and domains never count
        self.assertEqual(testmode.allowlist(), {INBOX})
        os.environ["AVC_TEST_EMAIL_ALLOWLIST"] = ""
        self.assertEqual(testmode.allowlist(), {INBOX})
        os.environ["AIVIS_TEST_MODE"] = "0"
        os.environ["AVC_TEST_EMAIL_ALLOWLIST"] = SECOND
        self.assertEqual(testmode.allowlist(), set())
        self.assertIn("AVC_TEST_EMAIL_ALLOWLIST is set but AIVIS_TEST_MODE is not 1", testmode.startup_problems())

    def test_smtp_and_outbox_paths(self):
        self.assertTrue(testmode.mailer(to=INBOX, subject="s", text="t"))
        self.assertEqual(testmode.last_status()["delivery_status"], "outbox")
        os.environ.update({k: "x" for k in testmode.SMTP_VARS}, AVC_SMTP_PORT="587")
        with mock.patch("smtplib.SMTP") as smtp:
            self.assertTrue(testmode.mailer(to=INBOX, subject="s", text="t"))
        smtp.return_value.__enter__.return_value.send_message.assert_called_once()
        self.assertEqual(testmode.last_status()["delivery_status"], "sent")

    def test_startup_refusals(self):
        ok = dict(TEST_ENV, AVC_TEST_TOKEN="t" * 32)
        self.assertEqual(testmode.startup_problems(ok), [])
        bad = {"ORDERS_GITHUB_TOKEN": "x", "POLAR_ACCESS_TOKEN": "x", "OPENAI_API_KEY": "x",
               "AVC_POLAR_SANDBOX_PRODUCT_CHECK": products.BASE_PRODUCT_ID,
               "AIVIS_AGENCY_PRODUCT_1": testmode.PRODUCTION_PACK_IDS[0],
               "AVC_POLAR_SANDBOX_LINKS": json.dumps({"payLinkCheck": "https://buy.polar.sh/polar_cl_TESTx"}),
               "AIVIS_PUBLIC_BASE_URL": "https://check.answertrackerai.com", "AIVIS_ALLOW_PAID": "1"}
        for k, v in bad.items():
            got = testmode.startup_problems(dict(ok, **{k: v}))
            self.assertTrue(got and all(k in g or "AIVIS" in g for g in got), (k, got))
            self.assertNotIn(v, " ".join(got)) if len(v) > 2 else None
        prod = {"AIVIS_PUBLIC_BASE_URL": "https://check.answertrackerai.com", "POLAR_WEBHOOK_SECRET": "x"}
        self.assertEqual(testmode.startup_problems(prod), [])
        for k in testmode.TEST_ONLY:
            self.assertEqual(testmode.startup_problems(dict(prod, **{k: "x"})), [f"{k} is set but AIVIS_TEST_MODE is not 1"])

    def test_the_server_process_refuses_to_start(self):
        env = {"PATH": os.environ.get("PATH", ""), "AIVIS_TEST_MODE": "1", "AVC_TEST_INSTANCE": "1", "ORDERS_GITHUB_TOKEN": "ghp_" + "z" * 20,
               "ORDERS_LOCAL_DIR": self.tmp}
        p = subprocess.run([sys.executable, os.path.join(ROOT, "site", "server.py"), "--port", "0"], env=env,
                           capture_output=True, text=True, timeout=120)
        self.assertEqual(p.returncode, 2)
        self.assertIn("ORDERS_GITHUB_TOKEN is a production setting", p.stderr)
        self.assertNotIn("z" * 20, p.stderr + p.stdout)

    def test_test_mode_alone_is_the_walk_host_not_the_instance(self):
        # The qa/ sandbox and the stub order run AIVIS_TEST_MODE=1 with fake vendor keys and no AVC_TEST_INSTANCE: startup
        # refuses nothing and the free check keeps the normal engine path (no stored-scenario provider).
        walk = {"AIVIS_TEST_MODE": "1", "AVC_TEST_INBOX": INBOX, "OPENAI_API_KEY": "qa-fake", "GEMINI_API_KEY": "qa-fake",
                "ANTHROPIC_API_KEY": "qa-fake"}
        self.assertEqual(testmode.startup_problems(walk), [])
        self.assertTrue(testmode.startup_problems(dict(walk, AVC_TEST_INSTANCE="1")))
        os.environ.pop("AVC_TEST_INSTANCE")
        self.assertTrue(testmode.on())
        self.assertFalse(testmode.instance())
        os.environ["AVC_TEST_INSTANCE"] = "1"
        self.assertTrue(testmode.instance())

    def test_golive_check_rules(self):
        lines, broken, info = golive_check.evaluate("AIVIS_TEST_MODE=1\nAIVIS_PUBLIC_BASE_URL=https://check.answertrackerai.com\n")
        self.assertTrue(broken)
        self.assertIn("test mode: broken: AIVIS_TEST_MODE is 1 and AIVIS_PUBLIC_BASE_URL is the production host", info)
        lines, broken, info = golive_check.evaluate("AVC_POLAR_SANDBOX_LINKS={}\n")
        self.assertTrue(broken)
        self.assertEqual(golive_check.TEST_ONLY_KEYS, testmode.TEST_ONLY)
        self.assertEqual(golive_check.PRODUCTION_HOSTS, testmode.PRODUCTION_HOSTS)

    def test_onsale_registry_on_the_test_host_is_sandbox_only(self):
        reg = products.on_sale()
        self.assertEqual([(e["key"], e["product_id"], e["link"]) for e in reg], [("payLinkCheck", SANDBOX_PID, SANDBOX_LINK)])
        self.assertEqual(products.paid_info(SANDBOX_PID)["type"], "base")
        self.assertEqual(onsale.problems(server), [])


class OffTests(unittest.TestCase):
    def test_with_test_mode_off_every_new_branch_is_dead(self):
        saved = dict(os.environ)
        try:
            for k in CLEAR:
                os.environ.pop(k, None)
            os.environ.update({k: v for k, v in TEST_ENV.items() if k != "AIVIS_TEST_MODE"})
            self.assertEqual((products.sandbox_links(), products.sandbox_base_id()), ({}, ""))
            self.assertEqual(products.on_sale()[0]["link"], products.PAY_LINKS["payLinkCheck"])
            self.assertEqual(products.test_product_ids([SANDBOX_PID, products.BASE_PRODUCT_ID]),
                             [SANDBOX_PID, products.BASE_PRODUCT_ID])
            self.assertFalse(products.checkout_url_ok(SANDBOX_LINK))
            st, head, body = onsale.http(server, "GET", "/robots.txt")
            self.assertNotIn(b"Disallow: /\n", body.replace(b"Disallow: /api", b""))
            self.assertNotIn(b"TEST SITE", onsale.http(server, "GET", "/")[2])
        finally:
            os.environ.clear()
            os.environ.update(saved)


if __name__ == "__main__":
    unittest.main()
