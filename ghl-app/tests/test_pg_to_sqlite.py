"""tools/pg_to_sqlite.py: the old Postgres data (0b36de36 schema) into a new SQLite file, verified.

Two sources: a synthetic export shaped exactly like psql's row_to_json lines (always runs), and a real Postgres 16
started from the local binaries with tools/pg_export.sql (runs where initdb is installed; skipped otherwise).
Synthetic keys and data only. Offline.
"""
import glob, io, json, os, shutil, socket, subprocess, sys, tempfile, unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import store
from store import Store
from tools import pg_to_sqlite as tool

KEY = "synthetic-test-key-not-real"
TOOLS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools")
TOKENS = ("AT-loc-secret", "RT-loc-secret", "AT-co-secret", "RT-co-secret")


def dataset():
    """Rows shaped like live: 1 active Pro install, 1 uninstalled trial, 1 company token, id gaps, an orphan answer."""
    e = store.encrypt
    installs = [
        {"location_id": "LOC-pro", "company_id": "CO-1", "business_name": "Riverbend O'Sample Plumbing \u00e9",
         "business_website": "https://example.com", "business_category": "Plumber", "business_city": "Austin",
         "access_token_enc": e(TOKENS[0]), "refresh_token_enc": e(TOKENS[1]), "installed_at": "2026-12-18T14:01:00+00:00",
         "trial_started_at": None, "status": "active", "expires_at": 1798000000, "user_type": "Location",
         "scopes": "locations.readonly", "plan": "pro"},
        {"location_id": "LOC-old", "company_id": "CO-1", "business_name": None, "business_website": None,
         "business_category": None, "business_city": None, "access_token_enc": None, "refresh_token_enc": None,
         "installed_at": "2026-12-04T10:00:00+00:00", "trial_started_at": "2026-12-04T10:00:00+00:00",
         "status": "uninstalled", "expires_at": None, "user_type": None, "scopes": None, "plan": "trial"},
    ]
    company = [{"company_id": "CO-1", "access_token_enc": e(TOKENS[2]), "refresh_token_enc": e(TOKENS[3]),
                "expires_at": 1798000001}]
    prompts = [{"id": 1, "location_id": "LOC-pro", "text": "best plumber in Austin"},
               {"id": 3, "location_id": "LOC-pro", "text": "emergency plumber \"near me\""},
               {"id": 4, "location_id": "LOC-pro", "text": "line one\nline two"}]
    runs = [{"id": 1, "location_id": "LOC-pro", "started_at": "2026-12-18T14:05:00+00:00", "engine": "openai",
             "status": "done", "cost_usd": 0},
            {"id": 2, "location_id": "LOC-pro", "started_at": "2026-12-18T14:05:01+00:00", "engine": "gemini",
             "status": "done", "cost_usd": 0.03},
            {"id": 5, "location_id": "LOC-pro", "started_at": "2026-12-18T14:05:02+00:00", "engine": "anthropic",
             "status": "failed", "cost_usd": 1e-05}]
    answers = [
        {"run_id": 1, "prompt_id": 1, "engine": "openai", "mentioned": True, "position": 2, "competitors": '["A"]',
         "excerpt": "x", "sources": "[]", "list_size": 5},
        {"run_id": 1, "prompt_id": 3, "engine": "openai", "mentioned": False, "position": None, "competitors": "[]",
         "excerpt": "y", "sources": '["https://a.example"]', "list_size": None},
        {"run_id": 2, "prompt_id": 4, "engine": "gemini", "mentioned": True, "position": 1, "competitors": "[]",
         "excerpt": "z", "sources": "[]", "list_size": 3},
        {"run_id": 99, "prompt_id": 1, "engine": "openai", "mentioned": False, "position": None, "competitors": "[]",
         "excerpt": "orphan", "sources": "[]", "list_size": None},
    ]
    spend = [{"date": "2026-12-18", "engine": "gemini", "usd": 0.03, "location_id": "LOC-pro"},
             {"date": "2026-12-04", "engine": "openai", "usd": 0, "location_id": None}]
    claims = [{"location_id": "LOC-pro", "run_key": "2026-W51", "claimed_at": "2026-12-18T14:05:00+00:00"}]
    return {"installs": installs, "company_tokens": company, "prompts": prompts, "runs": runs, "answers": answers,
            "spend": spend, "run_claims": claims}


def export_lines(data, versions=(1, 2, 3), seqs=None, end=True):
    out = [{"table": "schema_migrations", "row": {"version": v, "applied_at": "2026-12-04T10:00:00+00:00"}} for v in versions]
    for t in tool.TABLES:
        out += [{"table": t, "row": r} for r in data[t]]
    for name, v in (seqs or {"prompts": 6, "runs": 5}).items():
        out.append({"table": "_sequence", "row": {"name": name, "value": v}})
    if end:
        out.append({"table": "_end", "row": {"ok": True}})
    return "".join(json.dumps(r) + "\n" for r in out)


class Base(unittest.TestCase):
    def setUp(self):
        self._key = os.environ.get(store.KEY_ENV)
        os.environ[store.KEY_ENV] = KEY
        self.dir = tempfile.mkdtemp()
        self.target = os.path.join(self.dir, "ghl-app.db")

    def tearDown(self):
        os.environ.pop(store.KEY_ENV, None)
        if self._key is not None:
            os.environ[store.KEY_ENV] = self._key
        shutil.rmtree(self.dir, ignore_errors=True)

    def write_export(self, text, name="export.jsonl"):
        p = os.path.join(self.dir, name)
        with open(p, "w", encoding="utf-8") as f:
            f.write(text)
        return p

    def run_tool(self, source, target=None, **kw):
        buf = io.StringIO()
        try:
            code = tool.run(source, target or self.target, out=buf, **kw)
        except tool.Fail as e:
            buf.write(json.dumps({"result": "refused", "reason": str(e)}) + "\n")
            code = 2
        return code, buf.getvalue(), [json.loads(x) for x in buf.getvalue().splitlines()]

    def assertNoSecrets(self, text):
        for s in TOKENS + (KEY, "O'Sample", "Riverbend"):
            self.assertNotIn(s, text)
        self.assertNotIn("v2:", text)

    def assertCopied(self, data, target):
        s = Store("sqlite:///" + target)
        try:
            inst = s.get_install("LOC-pro", with_tokens=True)
            self.assertEqual((inst["status"], inst["plan"]), ("active", "pro"))
            self.assertEqual((inst["access_token"], inst["refresh_token"]), TOKENS[:2])
            self.assertEqual(s.get_install("LOC-old")["status"], "uninstalled")
            co = s.get_company_token("CO-1")
            self.assertEqual((co["access_token"], co["refresh_token"]), TOKENS[2:])
            self.assertEqual([p["id"] for p in s.list_prompts("LOC-pro")], [1, 3, 4])
            self.assertEqual(s.schema_version(), 6)
            raw = s.conn.execute("SELECT access_token_enc FROM installs WHERE location_id='LOC-pro'").fetchone()[0]
            self.assertEqual(raw, data["installs"][0]["access_token_enc"])           # byte for byte
            hist = s.history("LOC-pro", 12)
            got = sorted((a["prompt_id"], a["mentioned"], a["list_size"]) for rs in hist.values() for r in rs for a in r["answers"])
            self.assertEqual(got, [(1, True, 5), (3, False, None), (4, True, 3)])
            self.assertEqual(s.add_prompt("LOC-pro", "new one"), 7)          # sequence was 6: no id reused
            self.assertTrue(s.claim_run("LOC-pro", "2026-W52"))
            self.assertFalse(s.claim_run("LOC-pro", "2026-W51"))                    # copied claim still holds
        finally:
            s.close()


class TestSyntheticExport(Base):
    def test_copy_verifies_and_reads_back(self):
        data = dataset()
        code, text, lines = self.run_tool(self.write_export(export_lines(data)), expect_active_pro=1)
        self.assertEqual(code, 0, text)
        self.assertEqual(lines[-1]["result"], "ok")
        self.assertTrue(all(x.get("ok", True) for x in lines))
        rows = {x["table"]: x for x in lines if x.get("check") == "rows"}
        self.assertEqual(rows["answers"]["target"], 4)
        self.assertEqual({x["table"]: x["checked"] for x in lines if x.get("check") == "tokens"},
                         {"installs": 2, "company_tokens": 2})
        self.assertEqual([x for x in lines if x.get("check") == "orphan_answers"][0]["source"], 1)
        self.assertNoSecrets(text)
        self.assertFalse(os.path.exists(self.target + ".partial"))
        self.assertCopied(data, self.target)

    def test_second_run_same_result_and_refuses_overwrite(self):
        src = self.write_export(export_lines(dataset()))
        _, _, first = self.run_tool(src)
        other = os.path.join(self.dir, "second.db")
        code, _, second = self.run_tool(src, other)
        self.assertEqual(code, 0)
        hashes = lambda ls: [(x["table"], x["target"]) for x in ls if x.get("check") == "content_hash"]
        self.assertEqual(hashes(first), hashes(second))
        code, text, _ = self.run_tool(src)
        self.assertEqual(code, 2)
        self.assertIn("--replace", text)
        code, _, _ = self.run_tool(src, replace=True)
        self.assertEqual(code, 0)

    def test_wrong_key_fails_without_secrets(self):
        src = self.write_export(export_lines(dataset()))
        os.environ[store.KEY_ENV] = "a-different-key"
        code, text, lines = self.run_tool(src)
        self.assertEqual(code, 1)
        self.assertEqual(lines[-1]["result"], "fail")
        self.assertTrue(any(x.get("error") == "bad_ciphertext" for x in lines))
        self.assertNoSecrets(text)
        self.assertFalse(os.path.exists(self.target))
        self.assertFalse(os.path.exists(self.target + ".partial"))

    def test_no_key_refused(self):
        src = self.write_export(export_lines(dataset()))
        os.environ.pop(store.KEY_ENV)
        code, _, _ = self.run_tool(src)
        self.assertEqual(code, 2)

    def test_lost_or_changed_row_fails_verify(self):
        data = dataset()
        src = self.write_export(export_lines(data))
        real_copy = tool.copy

        def lossy(conn, rows, cols, seqs):
            real_copy(conn, rows, cols, seqs)
            conn.execute("DELETE FROM answers WHERE run_id=2")
            conn.execute("UPDATE runs SET cost_usd=0.04 WHERE id=2")
            conn.execute("UPDATE company_tokens SET access_token_enc=?", (store.encrypt("other"),))
            conn.commit()
        tool.copy = lossy
        try:
            code, text, lines = self.run_tool(src)
        finally:
            tool.copy = real_copy
        self.assertEqual(code, 1)
        failed = {(x["check"], x.get("table")) for x in lines if x.get("ok") is False}
        self.assertTrue({("rows", "answers"), ("content_hash", "answers"), ("content_hash", "runs"),
                         ("tokens", "company_tokens")} <= failed, failed)
        self.assertNoSecrets(text)
        self.assertFalse(os.path.exists(self.target))

    def test_wrong_active_pro_count_fails(self):
        code, _, _ = self.run_tool(self.write_export(export_lines(dataset())), expect_active_pro=2)
        self.assertEqual(code, 1)

    def test_bad_exports_refused(self):
        data = dataset()
        cases = {
            "no end": export_lines(data, end=False),
            "new schema": export_lines(data, versions=(1, 2, 3, 4)),
            "no v2": export_lines(data, versions=(1,)),
            "junk": "not json\n",
        }
        data2 = dataset()
        data2["installs"][0]["surprise"] = 1
        cases["extra column"] = export_lines(data2)
        for name, text in cases.items():
            with self.subTest(name):
                code, _, lines = self.run_tool(self.write_export(text, name.replace(" ", "_")))
                self.assertEqual(code, 2)
                self.assertEqual(lines[-1]["result"], "refused")
                self.assertFalse(os.path.exists(self.target))

    def test_source_before_migration_3_has_null_list_size(self):
        data = dataset()
        for a in data["answers"]:
            a.pop("list_size")
        code, text, _ = self.run_tool(self.write_export(export_lines(data, versions=(1, 2))))
        self.assertEqual(code, 0, text)
        s = Store("sqlite:///" + self.target)
        self.assertEqual(s.conn.execute("SELECT COUNT(*) FROM answers WHERE list_size IS NULL").fetchone()[0], 4)
        s.close()

    def test_cli_exit_codes(self):
        src = self.write_export(export_lines(dataset()))
        env = dict(os.environ, **{store.KEY_ENV: KEY})
        script = os.path.join(TOOLS, "pg_to_sqlite.py")
        p = subprocess.run([sys.executable, script, "--source", src, "--target", self.target, "--expect-active-pro", "1"],
                           capture_output=True, text=True, env=env)
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        self.assertNoSecrets(p.stdout + p.stderr)
        p = subprocess.run([sys.executable, script, "--source", src, "--target", self.target],
                           capture_output=True, text=True, env=env)
        self.assertEqual(p.returncode, 2)


def _pg_bin():
    found = shutil.which("initdb")
    if found:
        return os.path.dirname(found)
    hits = sorted(glob.glob("/usr/lib/postgresql/*/bin/initdb"))
    return os.path.dirname(hits[-1]) if hits else None


def _free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def _lit(v):
    if v is None:
        return "NULL"
    if isinstance(v, bool):
        return "TRUE" if v else "FALSE"
    if isinstance(v, (int, float)):
        return repr(v)
    return "'" + str(v).replace("'", "''") + "'"


@unittest.skipUnless(_pg_bin() and (os.geteuid() != 0 or shutil.which("runuser")), "Postgres binaries not installed")
class TestRealPostgres(Base):
    """The 0b36de36 schema (migrations 1-3 with BIGSERIAL ids, the same statements) in a real Postgres 16."""

    def setUp(self):
        super().setUp()
        self.bin = _pg_bin()
        self.as_pg = ["runuser", "-u", "postgres", "--"] if os.geteuid() == 0 else []
        self.pgdir = tempfile.mkdtemp()
        os.chmod(self.pgdir, 0o777)
        self.port = str(_free_port())
        self.pg(["initdb", "-D", self.pgdir + "/data", "-U", "ghl", "--auth=trust", "-E", "UTF8"])
        self.pg(["pg_ctl", "-D", self.pgdir + "/data", "-l", self.pgdir + "/log", "-w", "-o",
                 f"-p {self.port} -k {self.pgdir} -c listen_addresses=''", "start"])

    def tearDown(self):
        self.pg(["pg_ctl", "-D", self.pgdir + "/data", "-m", "immediate", "stop"], check=False)
        shutil.rmtree(self.pgdir, ignore_errors=True)
        super().tearDown()

    def pg(self, cmd, check=True, **kw):
        return subprocess.run(self.as_pg + [os.path.join(self.bin, cmd[0])] + cmd[1:], check=check,
                              capture_output=True, text=True, **kw)

    def psql(self, sql):
        return self.pg(["psql", "-X", "-q", "-At", "-v", "ON_ERROR_STOP=1", "-h", self.pgdir, "-p", self.port,
                        "-U", "ghl", "-d", "postgres"], input=sql).stdout

    def test_real_postgres_export_and_copy(self):
        data = dataset()
        sql = ["CREATE TABLE schema_migrations (version INTEGER PRIMARY KEY, applied_at TEXT NOT NULL);"]
        for version, stmts in store.MIGRATIONS[:3]:
            sql += [s.replace("{ID}", "BIGSERIAL PRIMARY KEY") + ";" for s in stmts]
            sql.append(f"INSERT INTO schema_migrations VALUES ({version}, '2026-12-04T10:00:00+00:00');")
        for t in tool.TABLES:
            for r in data[t]:
                sql.append(f"INSERT INTO {t} ({', '.join(r)}) VALUES ({', '.join(_lit(v) for v in r.values())});")
        sql += ["SELECT setval('prompts_id_seq', 6);", "SELECT setval('runs_id_seq', 5);"]
        self.psql("\n".join(sql))
        with open(os.path.join(TOOLS, "pg_export.sql")) as f:
            exported = self.psql(f.read())
        self.assertIn('"mentioned":true', exported)
        before = self.psql("SELECT md5(string_agg(row_to_json(t)::text, '' ORDER BY run_id, prompt_id)) FROM answers t;")
        code, text, lines = self.run_tool(self.write_export(exported), expect_active_pro=1)
        self.assertEqual(code, 0, text)
        self.assertNoSecrets(text)
        self.assertCopied(data, self.target)
        # the export never wrote: same rows after, and a write inside the export transaction is refused
        self.assertEqual(before, self.psql("SELECT md5(string_agg(row_to_json(t)::text, '' ORDER BY run_id, prompt_id)) FROM answers t;"))
        p = self.pg(["psql", "-X", "-q", "-At", "-v", "ON_ERROR_STOP=1", "-h", self.pgdir, "-p", self.port, "-U", "ghl",
                     "-d", "postgres"], check=False, input="BEGIN ISOLATION LEVEL REPEATABLE READ READ ONLY;\nDELETE FROM spend;\n")
        self.assertNotEqual(p.returncode, 0)


if __name__ == "__main__":
    unittest.main()
