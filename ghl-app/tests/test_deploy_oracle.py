"""deploy/oracle: the SQLite deploy script and its compose check (CR-ghl-app1-postgres-safe-deploy-2026-12-18). Offline."""
import io, json, os, subprocess, sys, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
APP = os.path.dirname(HERE)
ORACLE = os.path.join(APP, "deploy", "oracle")
sys.path.insert(0, ORACLE)
import check_config  # noqa: E402

REPO = "/opt/ghl/repo"


def good():
    return {"services": {"app": {
        "environment": {"DATABASE_URL": "sqlite:////data/ghl-app.db", "GHL_TOKEN_KEY": "s3cret-value", "GHL_CRON_SECRET": "c"},
        "volumes": [{"type": "volume", "source": "ghl-data", "target": "/data"}],
        "build": {"context": REPO, "dockerfile": "ghl-app/Dockerfile"},
        "ports": [{"host_ip": "127.0.0.1", "published": "8080", "target": 8080}]}}}


def run(cfg):
    out = io.StringIO()
    code = check_config.main([REPO], stdin=io.StringIO(json.dumps(cfg)), out=out)
    return code, out.getvalue()


class TestCheckConfig(unittest.TestCase):
    def test_good_config_passes_and_prints_no_values(self):
        code, text = run(good())
        self.assertEqual(code, 0, text)
        self.assertTrue(text.endswith("config: ok\n"))
        self.assertNotIn("s3cret-value", text)

    def test_each_old_layout_override_fails(self):
        def pg(c):
            c["services"]["app"]["environment"]["DATABASE_URL"] = "postgresql://ghl:pw@db:5432/ghl"

        def dep(c):
            c["services"]["app"]["depends_on"] = {"db": {"condition": "service_started"}}

        def ctx(c):
            c["services"]["app"]["build"] = {"context": REPO + "/ghl-app", "dockerfile": "Dockerfile"}

        def port(c):
            c["services"]["app"]["ports"][0]["host_ip"] = "0.0.0.0"

        def vol(c):
            c["services"]["app"]["volumes"] = []

        def key(c):
            del c["services"]["app"]["environment"]["GHL_TOKEN_KEY"]
        for name, f in (("postgres", pg), ("depends_on", dep), ("context", ctx), ("port", port), ("volume", vol), ("key", key)):
            with self.subTest(name):
                c = good()
                f(c)
                code, text = run(c)
                self.assertEqual(code, 1)
                self.assertIn("FAIL", text)
                self.assertNotIn("pw@", text)
                self.assertNotIn("s3cret-value", text)


class TestUpScript(unittest.TestCase):
    PATH = os.path.join(ORACLE, "up-sqlite.sh")

    def test_syntax_and_safety(self):
        subprocess.run(["bash", "-n", self.PATH], check=True)
        src = open(self.PATH).read()
        code = "\n".join(line for line in src.splitlines() if not line.lstrip().startswith("#"))
        for banned in ("git pull", "--remove-orphans", " down", "volume rm", "cat /opt/ghl/.env"):
            self.assertNotIn(banned, code)
        self.assertIn("sparse-checkout add libs/py", src)
        self.assertIn("checkout --quiet --detach", src)
        self.assertIn("up -d --no-deps --no-build app", src)
        self.assertIn('export GIT_SHA="$SHA"', src)

    def test_bad_arguments_refused_before_any_git(self):
        for args in ([], ["XYZ", "build"], ["abc", "build"], ["abcdef1", "deploy"], ["ABCDEF1", "start"]):
            with self.subTest(args):
                p = subprocess.run(["bash", self.PATH, *args], capture_output=True, text=True,
                                   env=dict(os.environ, GHL_REPO="/nonexistent"))
                self.assertEqual(p.returncode, 2, p.stderr)

    def test_image_carries_git_sha_and_libs(self):
        dockerfile = open(os.path.join(APP, "Dockerfile")).read()
        self.assertIn("ARG GIT_SHA=unknown", dockerfile)
        self.assertIn("GIT_SHA=$GIT_SHA", dockerfile)
        for lib in ("ghl_common", "opslog", "aicore"):
            self.assertIn(f"COPY --chown=app:app libs/py/{lib}", dockerfile)
        compose = open(os.path.join(APP, "docker-compose.yml")).read()
        self.assertIn("GIT_SHA: ${GIT_SHA:-unknown}", compose)

    def test_runbook_names_every_step(self):
        book = open(os.path.join(ORACLE, "MIGRATE-PG-TO-SQLITE.md")).read()
        for must in ("sparse-checkout", "pg_export.sql", "pg_to_sqlite.py", "--expect-active-pro 1", "ghl-rehearsal-pg",
                     "pg_dump", "docker stop ghl-app-1", "up-sqlite.sh SHA start", "ghl-tick.timer", "Rollback",
                     "ghl-app:rollback-0b36de36", "/oauth/success"):
            self.assertIn(must, book)
        self.assertNotIn("/opt/ghl/up.sh SHA", book)


if __name__ == "__main__":
    unittest.main()
