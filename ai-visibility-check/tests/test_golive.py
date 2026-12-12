"""CR-AVC-GOLIVE: the go-live runbook (deploy/GO-LIVE.md), the offline switch checker (deploy/golive_check.py) and the
tested way back for every switch group. Offline: no network, no paid call (every engine here is a fake that counts, or
raises when it must not be asked), no change to any host.

Layout: 1 the checker (fixtures, output rules, every rule pinned to the real module); 2 the runbook text (headings,
the switch table, public-repo greps); 3 per group "never on == on then off" and the in-flight cases (G1 to G5)."""
import contextlib, hashlib, importlib.util, io, json, os, re, subprocess, sys, threading, time, unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)                                   # ai-visibility-check/
DEPLOY = os.path.join(ROOT, "deploy")
FIX = os.path.join(HERE, "fixtures", "golive")
GOLIVE_MD = os.path.join(DEPLOY, "GO-LIVE.md")
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, "site"))

_spec = importlib.util.spec_from_file_location("golive_check", os.path.join(DEPLOY, "golive_check.py"))
gc = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(gc)

import freemium_base as fb                                      # noqa: E402  (also puts site/ and engine on the path)
import track_internal_base as ib                                # noqa: E402
import monthly_base as mb                                       # noqa: E402
import findings_base as fnb                                     # noqa: E402
import test_free_check as tf                                    # noqa: E402
import server, track, freemium, findings, monthly, products, delivery  # noqa: E402,F401
from aivis import config, pool as aivis_pool                    # noqa: E402,F401


def read(path):
    with open(path, encoding="utf-8") as fh:
        return fh.read()


def fixture(name):
    return os.path.join(FIX, name + ".env")


def run_checker(path):
    """The checker as a command: -> (exit code, stdout)."""
    p = subprocess.run([sys.executable, "-I", os.path.join(DEPLOY, "golive_check.py"), "--env", path],
                       capture_output=True, text=True, timeout=30)
    return p.returncode, p.stdout


# ---------------------------------------------------------------------------------------------------------------
# 1. The checker
# ---------------------------------------------------------------------------------------------------------------
BROKEN = {          # fixture -> (group id, words the reason must contain)
    "g1_true": ("G1", "AVC_FREEMIUM_UI"),
    "g2_short_token": ("G2", "AVC_INTERNAL_TOKEN"), "g2_no_stats_token": ("G2", "AVC_STATS_TOKEN"),
    "g2_no_track": ("G2", "AVC_TRACK is not 1"), "g2_short_origin": ("G2", "AVC_TRACK_ORIGIN_KEY"),
    "g2_switch_true": ("G2", "AVC_TRACK_INTERNAL"),
    "g3_rounds": ("G3", "AIVIS_ROUNDS"), "g3_gemini_mode": ("G3", "AIVIS_GEMINI_MODE"),
    "g3_thinking": ("G3", "AIVIS_GEMINI_THINKING"), "g3_prompts": ("G3", "AIVIS_PROMPTS"),
    "g3_confirm": ("G3", "AIVIS_CONFIRM_MAX"), "g3_pool_days": ("G3", "AIVIS_POOL_DAYS"),
    "g3_claude_tokens": ("G3", "AIVIS_CLAUDE_MAX_TOKENS"), "g3_pool_relative": ("G3", "absolute path"),
    "g3_pool_zero_days": ("G3", "AIVIS_POOL_DAYS is 0"), "g3_cap": ("G3", "AIVIS_ORDER_CAP_USD"),
    "g3_cap_text": ("G3", "AIVIS_ORDER_CAP_USD"), "g3_ratio": ("G3", "AIVIS_HOLD_RATIO"),
    "g4_no_link": ("G4", "AIVIS_MONTHLY_LINK"), "g4_bad_product": ("G4", "AIVIS_MONTHLY_PRODUCT"),
    "g4_no_cap": ("G4", "AIVIS_MONTHLY_PLAN_CAP_USD"), "g4_bad_portal": ("G4", "AIVIS_MONTHLY_PORTAL_URL"),
    "g4_bad_stamp": ("G4", "AIVIS_MONTHLY_EFFECTIVE"), "g4_no_runner": ("G4", "paid runner"),
    "g4_flag_true": ("G4", "AVC_MONTHLY"),
    "g5_no_findings": ("G5", "AVC_FINDINGS"), "g5_flag_true": ("G5", "AVC_SUPPRESS_RETENTION"),
    "dup_key": ("G1", "set twice"), "dup_key_unowned": ("G5", "set twice"),
}


class CheckerFixtures(unittest.TestCase):
    def state(self, out, gid):
        return next(l for l in out.splitlines() if l.startswith(gid + " ")).split(": ", 1)[1]

    def test_empty_file_is_every_group_off_and_exit_0(self):
        code, out = run_checker(fixture("empty"))
        self.assertEqual(code, 0, out)
        self.assertEqual([self.state(out, g) for g in ("G1", "G2", "G3", "G4", "G5")], ["off"] * 5)
        self.assertIn("paid runner: off", out)

    def test_fully_on_file_is_every_group_on_and_exit_0(self):
        code, out = run_checker(fixture("all_on"))
        self.assertEqual(code, 0, out)
        self.assertEqual([self.state(out, g) for g in ("G1", "G2", "G3", "G4", "G5")], ["on"] * 5)
        self.assertIn("paid runner: on", out)
        self.assertNotIn("broken", out)

    def test_a_good_monthly_base_is_on(self):
        code, out = run_checker(fixture("g4_good_base"))
        self.assertEqual((code, self.state(out, "G4")), (0, "on"), out)
        self.assertIn("AIVIS_MONTHLY_EFFECTIVE is not set", out)          # an info line, not an error
        self.assertIn("AIVIS_GEMINI_MODE=memory is recommended", out)

    def test_each_broken_fixture_is_broken_in_its_group_only_with_exit_1(self):
        for name, (gid, words) in BROKEN.items():
            with self.subTest(name):
                code, out = run_checker(fixture(name))
                self.assertEqual(code, 1, out)
                st = self.state(out, gid)
                self.assertTrue(st.startswith("broken: "), (st, out))
                self.assertIn(words, st)
                for other in {"G1", "G2", "G3", "G4", "G5"} - {gid}:
                    self.assertFalse(self.state(out, other).startswith("broken"), (name, other, out))

    def test_a_line_that_is_not_key_value_is_broken_and_named_by_number_only(self):
        code, out = run_checker(fixture("bad_line"))
        self.assertEqual(code, 1)
        self.assertIn("line 3 is not KEY=VALUE", out)
        self.assertNotIn("FIXTUREsecretline", out)

    def test_an_unreadable_file_is_exit_2_and_says_nothing_of_it(self):
        p = subprocess.run([sys.executable, "-I", os.path.join(DEPLOY, "golive_check.py"), "--env", os.path.join(FIX, "nope.env")],
                           capture_output=True, text=True, timeout=30)
        self.assertEqual((p.returncode, p.stdout), (2, ""))

    def test_the_output_never_holds_a_value(self):
        """Every fixture value of 6 or more characters (the real secrets, ids, links and paths), and any value that
        looks like a length of one, is absent from the output, whatever the state of the group."""
        names = [f[:-4] for f in os.listdir(FIX) if f.endswith(".env")]
        self.assertGreaterEqual(len(names), 30)
        for name in names:
            code, out = run_checker(fixture(name))
            text = read(fixture(name))
            env, _, _ = gc.parse(text)
            for key, val in env.items():
                if len(val) >= 6:
                    self.assertNotIn(val, out, (name, key))
            for line in text.splitlines():
                if line.strip() and not line.startswith("#") and "=" not in line:
                    self.assertNotIn(line.strip(), out, name)
            for key, val in env.items():
                if re.search(r"TOKEN|KEY|LINK|PRODUCT", key):
                    for needle in (f"{key}={val}", f"{key}: {val}", f"{len(val)} char", f"length {len(val)}"):
                        self.assertNotIn(needle, out, (name, key))

    def test_comments_blanks_and_a_value_with_equals_are_read_as_text_never_run(self):
        env, dups, bad = gc.parse("# c\n\n  AVC_FREEMIUM_UI = 1  \nAIVIS_ANSWER_POOL_DIR=/a=b\n$(touch x)=1\n")
        self.assertEqual(env, {"AVC_FREEMIUM_UI": "1", "AIVIS_ANSWER_POOL_DIR": "/a=b"})
        self.assertEqual((dups, bad), ([], [5]))

    def test_the_checker_imports_nothing_from_the_server(self):
        src = read(os.path.join(DEPLOY, "golive_check.py"))
        self.assertEqual(sorted(set(re.findall(r"^(?:import|from) ([\w.]+)", src, re.M))),
                         ["argparse", "datetime", "math", "re", "sys", "urllib.parse"])
        self.assertNotRegex(src, r"import (server|aivis|track|monthly|findings|socket|requests|http)|urllib\.request|\bsubprocess\b|\bos\.system")


class CheckerRulesMatchTheModules(unittest.TestCase):
    """Where the checker restates a rule, it is pinned here to what the real module does with the same text."""
    def env(self, **kw):
        return mock.patch.dict(os.environ, kw)

    def test_exact_one_flags(self):
        for raw, want in (("1", True), ("0", False), ("true", False), ("", False), (" 1", False), ("11", False)):
            with self.env(AVC_FREEMIUM_UI=raw, AVC_TRACK=raw, AVC_TRACK_INTERNAL=raw, AVC_MONTHLY=raw, AVC_FINDINGS=raw,
                          AVC_SUPPRESS_RETENTION=raw):
                self.assertEqual(freemium.on(), want, raw)
                self.assertEqual(track.enabled(), want, raw)
                self.assertEqual(track.internal_on(), want, raw)
                self.assertEqual(products.monthly_on(), want, raw)
                self.assertEqual(findings.enabled(), want, raw)
                self.assertEqual(findings.retention_on(), want, raw)
            for key in ("AVC_FREEMIUM_UI", "AVC_TRACK_INTERNAL", "AVC_MONTHLY", "AVC_SUPPRESS_RETENTION"):
                problems = []
                on = gc._flag({key: raw}, key, problems)
                self.assertEqual((on, bool(problems)), (want, raw not in ("", "1")), (key, raw))

    def test_raises_on_main_means_broken_here(self):
        cases = (("AIVIS_ROUNDS", config.rounds_mode, ["full", "single", "adaptive", "ADAPTIVE", "fullest", "x", " single "]),
                 ("AIVIS_GEMINI_MODE", config.gemini_mode, ["grounded", "memory", "Memory", "ground", "x"]),
                 ("AIVIS_GEMINI_THINKING", config.gemini_thinking, ["low", "medium", "High", "extreme", "x"]))
        for name, fn, values in cases:
            for raw in values:
                with self.env(**{name: raw}):
                    try:
                        fn(); raises = False
                    except ValueError:
                        raises = True
                    problems, _ = gc.check_g3({name: raw})
                    self.assertEqual(bool(problems), raises, (name, raw))

    def test_quiet_fallbacks_on_main_mean_broken_here(self):
        rows = (("AIVIS_PROMPTS", config.prompts_count, 30, (20, 30)), ("AIVIS_CONFIRM_MAX", config.confirm_max, 8, (0, 30)),
                ("AIVIS_POOL_DAYS", config.pool_days, 7, (0, 365)),
                ("AIVIS_CLAUDE_MAX_TOKENS", config.claude_max_tokens, 2048, (1024, 4096)))
        for name, fn, default, (lo, hi) in rows:
            for raw in (str(lo), str(hi), str((lo + hi) // 2), str(lo - 1), str(hi + 1), "abc", "-1", "7.5", " ", "1e1"):
                with self.env(**{name: raw}):
                    got = fn()
                    accepted = gc.whole(raw.strip(), lo, hi)
                    if accepted:
                        self.assertEqual(got, int(raw), (name, raw))
                    elif raw.strip().isdigit():
                        self.assertEqual(got, default, (name, raw))                  # main fell back quietly
                    self.assertEqual(bool(gc.check_g3({name: raw})[0]), bool(raw.strip()) and not accepted, (name, raw))

    def test_cap_and_ratio(self):
        for raw in ("12.5", "0.01", "18", "0", "-1", "abc", "nan", "inf", "1e2"):
            with self.env(AIVIS_ORDER_CAP_USD=raw):
                try:
                    v = config.order_cap_usd(); raises = False
                except ValueError:
                    v, raises = None, True
                # main accepts 0 (and treats it as "no cap" for autorun: cap_or_zero() <= 0 blocks the run); the checker wants > 0
                good = gc.positive(raw)
                if good:
                    self.assertFalse(raises, raw)
                    self.assertGreater(v, 0)
                if raw == "0":
                    self.assertEqual((v, delivery.cap_or_zero()), (0.0, 0.0))
                self.assertEqual(bool(gc.check_g3({"AIVIS_ORDER_CAP_USD": raw})[0]), not good, raw)
            with self.env(AIVIS_HOLD_RATIO=raw):
                try:
                    config.hold_ratio(); raises = False
                except ValueError:
                    raises = True
                self.assertEqual(bool(gc.check_g3({"AIVIS_HOLD_RATIO": raw})[0]), raises, raw)

    def test_track_lengths(self):
        for n in (23, 24, 31, 32):
            with self.env(AVC_INTERNAL_TOKEN="a" * n, AVC_STATS_TOKEN="a" * n, AVC_TRACK_ORIGIN_KEY="b" * n):
                self.assertEqual(bool(track.marker_ok({track.MARKER_HEADER: "a" * n})), n >= gc.INTERNAL_TOKEN_MIN, n)
                self.assertEqual(track.token_ok({"Authorization": "Bearer " + "a" * n}), n >= gc.STATS_TOKEN_MIN, n)
                self.assertEqual(bool(track.origin_key()), n >= gc.ORIGIN_KEY_MIN, n)
                self.assertEqual(bool(gc.check_g2({"AVC_TRACK_ORIGIN_KEY": "b" * n})[0]), n < gc.ORIGIN_KEY_MIN, n)

    def test_monthly_values(self):
        pid = "00000000-0000-4000-8000-0000000000aa"
        for raw, want in ((pid, True), (pid.upper(), True), ("not-an-id", False), ("", False), (pid[:-1], False)):
            with self.env(AIVIS_MONTHLY_PRODUCT=raw):
                self.assertEqual(bool(products.monthly_product_id()), want, raw)
                self.assertEqual(bool(gc._UUID.fullmatch(raw.lower())), want, raw)
        for raw, want in (("https://buy.polar.sh/polar_cl_ABC-def_1", True), ("http://buy.polar.sh/polar_cl_A", False),
                          ("https://buy.polar.sh/other", False), ("https://evil.example/polar_cl_A", False), ("", False)):
            with self.env(AIVIS_MONTHLY_LINK=raw):
                self.assertEqual(bool(products.monthly_link()), want, raw)
                self.assertEqual(bool(gc._LINK.fullmatch(raw)), want, raw)
        for raw in ("30", "0.5", "0", "-2", "x", "nan", "inf", ""):
            with self.env(AIVIS_MONTHLY_PLAN_CAP_USD=raw):
                self.assertEqual(monthly.plan_cap_usd() > 0, gc.positive(raw), raw)
        for raw in ("https://polar.sh/x", "https://a.polar.sh/portal", "https://polar.sh.evil.example/", "http://polar.sh/",
                    "https://example.org/", "polar.sh", "https://polar.sh/a b"):
            with self.env(AIVIS_MONTHLY_PORTAL_URL=raw):
                self.assertEqual(bool(monthly.portal_url()), gc.polar_url(raw), raw)
        from monthly_copy import effective
        for raw in ("2026-12-20", "2026-02-31", "2026-13-01", "20261220", "x", "", " 2026-12-20 "):
            with self.env(AIVIS_MONTHLY_EFFECTIVE=raw):
                self.assertEqual(effective() is not None, gc.real_date(raw.strip()), raw)

    def test_paid_runner_needs_both_switches_for_a_customer_run(self):
        base = {"AIVIS_ALLOW_PAID": "1", "AIVIS_AUTORUN": "1"}
        for drop in (None, "AIVIS_ALLOW_PAID", "AIVIS_AUTORUN"):
            env = {k: v for k, v in base.items() if k != drop}
            with mock.patch.dict(os.environ, env), mock.patch.dict(os.environ):
                for k in base:
                    if k not in env:
                        os.environ.pop(k, None)
                runs = delivery.autorun_state() != "off" and "AIVIS_ALLOW_PAID" in env
                self.assertEqual(gc.paid_runner(env), "AIVIS_ALLOW_PAID" in env)
                self.assertEqual(env.get("AIVIS_AUTORUN") == "1", delivery.autorun_state() != "off")
                self.assertEqual(runs, drop is None)

    def test_pool_directory_rule(self):
        with self.env(AIVIS_ANSWER_POOL_DIR="/x/pool", AIVIS_POOL_DAYS="0"):
            self.assertEqual((config.pool_dir(), config.pool_days()), ("/x/pool", 0))     # main: pool is off, nothing says so
        self.assertTrue(gc.check_g3({"AIVIS_ANSWER_POOL_DIR": "/x/pool", "AIVIS_POOL_DAYS": "0"})[0])
        self.assertTrue(gc.check_g3({"AIVIS_ANSWER_POOL_DIR": "relative/pool"})[0])
        self.assertFalse(gc.check_g3({"AIVIS_ANSWER_POOL_DIR": "/x/pool", "AIVIS_POOL_DAYS": "7"})[0])


# ---------------------------------------------------------------------------------------------------------------
# 2. The runbook text
# ---------------------------------------------------------------------------------------------------------------
GROUPS = ("G1", "G2", "G3", "G4", "G5")
SIX = ("Dvir's yes needed", "Before", "Turn on", "Verify", "Roll back", "What a customer in flight sees")


def sections(text, level):
    """{heading: body} for headings of exactly `level` hashes, in order."""
    parts = re.split(rf"^{'#' * level} (.+)$", text, flags=re.M)
    return {parts[i].strip(): parts[i + 1] for i in range(1, len(parts), 2)}


# Matched strings that are not environment names (each with its reason), or that a prefix row covers.
NOT_AN_ENV_NAME = {
    "AIVIS_CONFIG": "the browser global `window.AIVIS_CONFIG`, not an environment name",
    "AIVIS_COST_OPENAI": "docstring example of the AIVIS_COST_<ENGINE> prefix row",
    "AIVIS_MODEL_OPENAI": "docstring example of the AIVIS_MODEL_<ENGINE> prefix row",
}


def names_in_code():
    """Every AVC_/AIVIS_ string in site/*.py, engine/aivis/*.py and engine/aivis/providers/*.py."""
    found = set()
    for folder in (os.path.join(ROOT, "site"), os.path.join(ROOT, "engine", "aivis"),
                   os.path.join(ROOT, "engine", "aivis", "providers")):
        for f in os.listdir(folder):
            if f.endswith(".py"):
                found |= set(re.findall(r"\b(?:AVC|AIVIS)_[A-Z0-9_]+", read(os.path.join(folder, f))))
    return found


def table_names(md):
    body = sections(md, 2).get("Deploy with everything off", "")
    return re.findall(r"^\|\s*`((?:AVC|AIVIS)_[A-Za-z0-9_<>]+)`\s*\|", body, re.M)


class Runbook(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.md = read(GOLIVE_MD)
        cls.top = sections(cls.md, 2)

    def test_top_sections_in_order(self):
        keys = list(self.top)
        self.assertEqual(keys[0], "Never")
        self.assertEqual(keys[1], "Deploy with everything off")
        self.assertEqual([k.split(" ")[0] for k in keys[2:7]], list(GROUPS))

    def test_every_group_has_the_six_headings_in_order(self):
        for key, body in self.top.items():
            if key.split(" ")[0] in GROUPS:
                heads = list(sections(body, 3))
                self.assertEqual(heads, list(SIX), key)
                for h, text in sections(body, 3).items():
                    self.assertGreater(len(text.strip()), 20, (key, h))

    def test_switch_table_has_every_name_the_code_reads(self):
        rows = table_names(self.md)
        self.assertEqual(len(rows), len(set(rows)), "a name is listed twice")
        missing = []
        for name in sorted(names_in_code()):
            if name in NOT_AN_ENV_NAME:
                continue
            if name.endswith("_"):
                ok = any(r.startswith(name + "<") for r in rows)
            else:
                ok = name in rows
            if not ok:
                missing.append(name)
        self.assertEqual(missing, [], "a switch the code reads has no row in GO-LIVE.md, section 'Deploy with everything off'")
        for skip in NOT_AN_ENV_NAME:
            self.assertIn(skip, names_in_code(), f"{skip} is on the skip list but the code no longer has it")

    def test_every_table_row_is_a_name_the_code_reads(self):
        code = names_in_code()
        for row in table_names(self.md):
            base = row.split("<")[0]
            self.assertTrue(row in code or (base in code and base.endswith("_")), row)

    def test_the_table_gives_an_off_value_a_purpose_and_a_group_for_every_row(self):
        body = self.top["Deploy with everything off"]
        for line in body.splitlines():
            if re.match(r"^\|\s*`(?:AVC|AIVIS)_", line):
                cells = [c.strip() for c in line.strip().strip("|").split("|")]
                self.assertEqual(len(cells), 4, line)
                self.assertTrue(all(cells), line)
                self.assertRegex(cells[3], r"^(G[1-5]|other|existing)", line)

    def test_every_switch_of_the_five_groups_is_in_the_table(self):
        rows = set(table_names(self.md))
        for gid, _, keys in gc.GROUPS:
            for k in keys:
                self.assertIn(k, rows, (gid, k))
        for k in ("AIVIS_MONTHLY_EFFECTIVE", "AIVIS_ALLOW_PAID", "AIVIS_AUTORUN", "AVC_FINDINGS"):
            self.assertIn(k, rows)

    def test_the_public_repo_rules(self):
        texts = {"GO-LIVE.md": self.md}
        for f in os.listdir(FIX):
            texts["fixtures/golive/" + f] = read(os.path.join(FIX, f))
        for name, text in texts.items():
            self.assertIsNone(re.search(r"\b\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}\b", text), name + ": an IPv4 address")
            self.assertEqual(re.sub(r"\{\{SUPPORT_EMAIL\}\}", "", text).count("@"), 0, name + ": an @")
            self.assertNotRegex(text, r"/Users/|ssh |root@|ubuntu@", name)

    def test_no_real_value_in_the_code_blocks(self):
        for block in re.findall(r"```[a-z]*\n(.*?)```", self.md, re.S):
            for line in block.splitlines():
                m = re.match(r"^\s*(?:export )?((?:AVC|AIVIS)_[A-Z0-9_]+)=(.*)$", line)
                if m:
                    val = m.group(2).strip()
                    self.assertRegex(val, r"^(<[^<>]+>|[0-9.]+|[a-z]+|YYYY-MM-DD|/<[^<>]+>|)$", line)

    def test_placeholders_for_host_and_commands(self):
        for needle in ("<restart command>", "<from Dvir>", "<previous commit id>", "<vm>"):
            self.assertIn(needle, self.md)

    def test_never_section_rules(self):
        never = self.top["Never"]
        for needle in ("paid smoke run", "Dvir's yes", "secret", "/opt/avc", "mode.env"):
            self.assertIn(needle, never)

    def test_g4_follows_b2_and_does_not_pin_the_old_hold(self):
        g4 = next(b for k, b in self.top.items() if k.startswith("G4"))
        roll = sections(g4, 3)["Roll back"]
        for needle in ("AIVIS_MONTHLY_LINK", "AIVIS_MONTHLY_PLAN_CAP_USD", "AVC_MONTHLY", "AIVIS_MONTHLY_PRODUCT", "MONTHLY PLAN OFF"):
            self.assertIn(needle, roll)
        self.assertNotIn("alerted and held", sections(g4, 3)["What a customer in flight sees"].split("new sign-up")[0])

    def test_readme_links_the_runbook(self):
        self.assertIn("deploy/GO-LIVE.md", read(os.path.join(ROOT, "README.md")))

    def test_the_runbook_names_the_checker_and_the_stub_order_path_only(self):
        self.assertIn("golive_check.py --env", self.md)
        self.assertIn("scripts/testmode_order.py", self.md)
        self.assertNotIn("--approve-fresh-paid", self.md.replace("never", ""))  # a paid smoke is named only as forbidden

    def test_documented_checker_output_matches_the_checker(self):
        for line in re.findall(r"^G[1-5] [^:\n]+: (?:on|off|broken: .*)$", self.md, re.M):
            gid, rest = line.split(" ", 1)
            self.assertIn(rest.split(":")[0], [t for g, t, _ in gc.GROUPS])


# ---------------------------------------------------------------------------------------------------------------
# 3. Behaviour: never on == on then off, and what a customer in flight gets
# ---------------------------------------------------------------------------------------------------------------
PAGES = ["/", "/more.html", "/terms.html", "/privacy.html", "/refunds.html", "/faq.html", "/thanks.html", "/agency.html",
         "/llms.txt", "/robots.txt", "/sitemap.xml", "/assets/app.js", "/health"]
STATS = "/api/stats"
STATS_TOKEN = "s" * 12 + "t" * 12 + "u" * 8


def digest(body):
    return hashlib.sha256(re.sub(rb"127\.0\.0\.1:\d+", b"HOST", body)).hexdigest()


class Snapshots:
    """Mixin: `self.fetch(path, headers) -> (status, bytes, headers)`. `snapshot()` records the public pages, /health,
    the script and /api/stats (token set), so two runs can be compared."""
    snapshot_paths = PAGES

    def snapshot(self, paths=None, stats=True):
        out = {}
        for p in (paths or self.snapshot_paths):
            st, body, h = self.fetch(p)
            out[p] = (st, digest(body), h.get("Content-Type"), h.get("Cache-Control"))
        if stats:
            st, body, h = self.fetch(STATS, {"Authorization": "Bearer " + STATS_TOKEN})
            out[STATS] = (st, digest(body), h.get("Content-Type"), h.get("Cache-Control"))
        return out

    def assertSame(self, a, b, listed=(), msg=""):
        diff = sorted(k for k in set(a) | set(b) if a.get(k) != b.get(k))
        self.assertEqual(diff, sorted(listed), msg or "responses differ from the never-on run beyond the listed data")


# -- G1 ---------------------------------------------------------------------------------------------------------
class G1Freemium(Snapshots, fb.FreemiumCase):
    flag = None

    def setUp(self):
        super().setUp()
        os.environ["AVC_STATS_TOKEN"] = STATS_TOKEN
        os.environ.pop("AIVIS_ALLOW_PAID", None)            # the paid runner is off in every G1 test

    def fetch(self, path, headers=None):
        return self.call("GET", path, headers=headers)

    def test_on_then_off_equals_never_on(self):
        never = self.snapshot()
        os.environ["AVC_FREEMIUM_UI"] = "1"
        on = self.snapshot()
        self.assertNotEqual(on["/assets/app.js"], never["/assets/app.js"])        # the gate really changed things while on
        self.assertEqual(self.jcall("GET", "/health")[1]["freemium_ui"], True)
        job, post, poll = self.run_check()
        self.assertTrue(poll["gate"])
        self.assertEqual(self.unlock(job)[0], 200)
        leads_on = len(self.leads())                                               # data written while on: the lead rows
        os.environ.pop("AVC_FREEMIUM_UI")
        after = self.snapshot()
        self.assertSame(never, after)
        self.assertEqual(self.jcall("GET", "/health")[1]["freemium_ui"], False)
        with open(os.path.join(ROOT, "site", "assets", "app.js"), "rb") as fh:
            self.assertEqual(self.call("GET", "/assets/app.js")[1], fh.read())
        self.assertEqual(len(self.leads()), leads_on)                              # the listed rows stay: leads/

    def test_in_flight_a_finished_check_polled_after_the_switch_goes_off(self):
        """A check that finished with the gate on, first polled after the switch went off: 200 with the same teaser
        (the three names, `gate` true, no sources), never a 500. The unlock route is gone (404), so the rest of the names
        cannot be fetched: that visitor must run the check again. A second poll is the short 'done' answer."""
        os.environ["AVC_FREEMIUM_UI"] = "1"
        st, post, _ = self.jcall("POST", "/api/check", dict(fb.FORM))
        job = post["id"]
        end = time.time() + 20
        while time.time() < end and server.JOBS.get(job, {}).get("status") in (None, "running"):
            time.sleep(0.02)
        self.assertEqual(server.JOBS[job]["status"], "done")
        os.environ.pop("AVC_FREEMIUM_UI")
        st, first, _ = self.jcall("GET", "/api/check/" + job)
        self.assertEqual((st, first["status"], first["gate"]), (200, "done", True))
        self.assertEqual([n["name"] for n in first["names"]["names"]], fb.NAMES[:3])
        self.assertNotIn("citations", first)
        for hidden in fb.REST + [fb.SOURCE]:
            self.assertNotIn(hidden, json.dumps(first))
        st, body, _ = self.unlock(job)
        self.assertEqual((st, body), (404, {"error": "not found"}))
        st, second, _ = self.jcall("GET", "/api/check/" + job)
        self.assertEqual((st, second["status"]), (200, "done"))
        self.assertNotIn("names", second)
        self.assertEqual(self.call("GET", "/api/check/does-not-exist")[0], 404)

    def test_in_flight_a_visitor_who_already_holds_the_teaser_gets_404_on_unlock_and_nothing_else_breaks(self):
        """The visitor polled (teaser, gate true) with the switch on, then the switch goes off before they unlock: the
        unlock answers 404 with the plain not-found error, the poll still answers 200 (short done answer, `gate` kept,
        no names), nothing is a 500, and the gated part is not leaked. Turned on again, the same visitor can unlock."""
        os.environ["AVC_FREEMIUM_UI"] = "1"
        job, post, poll = self.run_check()
        self.assertTrue(poll["gate"])
        before = len(self.leads())
        os.environ.pop("AVC_FREEMIUM_UI")
        st, body, _ = self.unlock(job)
        self.assertEqual((st, body), (404, {"error": "not found"}))
        st, again, _ = self.jcall("GET", "/api/check/" + job)
        self.assertEqual((st, again["status"]), (200, "done"))
        self.assertNotIn("names", again)
        self.assertNotIn(fb.SOURCE, json.dumps(again))
        self.assertEqual(len(self.leads()), before)                                  # no lead was taken
        os.environ["AVC_FREEMIUM_UI"] = "1"
        self.assertEqual(self.unlock(job)[0], 200)

    def test_verify_step_unknown_check_unlock_is_404_with_the_switch_on(self):
        os.environ["AVC_FREEMIUM_UI"] = "1"
        self.assertEqual(self.call("POST", "/api/check/does-not-exist/unlock", {})[0], 404)

    def test_no_engine_call_beyond_the_one_free_provider_and_none_is_paid(self):
        os.environ["AVC_FREEMIUM_UI"] = "1"
        self.run_check()
        self.assertEqual(fb.Provider.calls, 1)
        self.assertNotEqual(os.environ.get("AIVIS_ALLOW_PAID"), "1")


# -- G2 ---------------------------------------------------------------------------------------------------------
class G2TrackInternal(Snapshots, ib.InternalCase):
    switch = None

    def fetch(self, path, headers=None):
        h = {**ib.MARK, **(headers or {})}                    # the marker is sent in both runs; off must ignore it
        return self.raw("GET", path, headers=h)

    def stats_shape(self):
        st, body, _ = self.fetch(STATS, {"Authorization": "Bearer " + ib.tb.TOKEN})
        self.assertEqual(st, 200)
        return sorted(json.loads(body))

    def test_on_then_off_equals_never_on(self):
        never = self.snapshot(stats=False)
        shape_never = self.stats_shape()
        os.environ["AVC_TRACK_INTERNAL"] = "1"
        self.snapshot(stats=False)
        self.assertTrue(set(self.stats_shape()) > set(shape_never))                  # the new keys exist only while on
        self.assertGreater(self.n("view_raw", None, "internal"), 0)
        self.raw("POST", "/api/t", json.dumps({"k": "view", "p": "/"}).encode(), {**ib.JSON, **ib.MARK})
        track.flush()                                         # the runbook waits for a flush before it turns the switch off
        os.environ.pop("AVC_TRACK_INTERNAL")
        after = self.snapshot(stats=False)
        self.assertSame(never, after)
        self.assertEqual(self.stats_shape(), shape_never)                            # /api/stats has main's keys again
        # listed data written while on: the internal rows stay in the database (table internal_counts) and are not read
        self.assertIn("internal_counts", self.tables())
        st, body, _ = self.fetch(STATS, {"Authorization": "Bearer " + ib.tb.TOKEN})
        for k in ("internal", "all", "origins"):
            self.assertNotIn(k, json.loads(body))

    def test_rows_not_yet_flushed_when_the_switch_goes_off_are_not_written(self):
        """What the way back costs: internal counts still in memory (the flush runs every 30 s) are not written once the
        switch is off, and no internal table is made. The runbook says to wait for a flush before turning it off."""
        os.environ["AVC_TRACK_INTERNAL"] = "1"
        self.raw("GET", "/", headers=ib.MARK)
        os.environ.pop("AVC_TRACK_INTERNAL")
        track.flush()
        self.assertEqual(self.tables(), [])                   # nothing was written: the row waits in memory
        os.environ["AVC_TRACK_INTERNAL"] = "1"
        track.flush()                                         # a restart before this would have lost it; switched on again it lands
        self.assertEqual(self.tables(), ["counts", "internal_counts", "origins"])

    def test_off_counts_a_marked_request_as_a_normal_one(self):
        os.environ["AVC_TRACK_INTERNAL"] = "1"
        self.raw("GET", "/", headers=ib.MARK)
        self.assertEqual((self.n("view_raw"), self.n("view_raw", None, "internal")), (0, 1))
        os.environ.pop("AVC_TRACK_INTERNAL")
        self.raw("GET", "/", headers=ib.MARK)
        self.assertEqual((self.n("view_raw"), self.n("view_raw", None, "internal")), (1, 1))     # the new one is human

    def test_in_flight_an_internal_queued_check_finishing_after_the_switch_is_off(self):
        """A check queued with the marker while the switch is on, finished after it is off: it is counted as main
        would, in the human counts, and the internal rows written earlier stay. Nothing raises."""
        sv = (server.FREE_RUN, tf.order.build_free_provider, server.free_job)
        server.FREE_RUN = True
        tf.order.build_free_provider = lambda: tf.ScriptedProvider([tf.NAMES])
        release, done = threading.Event(), threading.Event()
        orig = server.free_job

        def gated(job, req):
            release.wait(20)
            with contextlib.redirect_stderr(io.StringIO()):
                orig(job, req)
            done.set()
        server.free_job = gated
        try:
            os.environ["AVC_TRACK_INTERNAL"] = "1"
            st, j = self.check(headers={"X-AVC-Test-Token": ib.BYPASS}, city="Boise, ID", email="marker.person@example.com")
            self.assertEqual(j["status"], "queued")
            self.assertEqual((self.n("check_start", None, "internal"), self.n("check_start")), (1, 0))
            os.environ.pop("AVC_TRACK_INTERNAL")                  # the switch goes off while the check is queued
            release.set()
            self.assertTrue(done.wait(20))
        finally:
            release.set()
            server.FREE_RUN, tf.order.build_free_provider, server.free_job = sv
        self.assertEqual((self.n("check_start", None, "internal"), self.n("check_start")), (1, 0))   # earlier row stays
        self.assertEqual(self.n("check_done"), 1)                                                     # main: a human count
        self.assertEqual(self.n("check_done", None, "internal"), 0)
        self.assertEqual(self.n("check_done_email"), 1)


# -- G3 ---------------------------------------------------------------------------------------------------------
G3_ENV = ("AIVIS_ROUNDS", "AIVIS_PROMPTS", "AIVIS_CONFIRM_MAX", "AIVIS_GEMINI_MODE", "AIVIS_GEMINI_THINKING",
          "AIVIS_CLAUDE_MAX_TOKENS", "AIVIS_ORDER_CAP_USD", "AIVIS_HOLD_RATIO", "AIVIS_ANSWER_POOL_DIR", "AIVIS_POOL_DAYS")


class G3Cost(Snapshots, fb.FreemiumCase):
    flag = None

    def setUp(self):
        super().setUp()
        for k in G3_ENV:
            os.environ.pop(k, None)
        os.environ.pop("AIVIS_ALLOW_PAID", None)
        os.environ["AVC_STATS_TOKEN"] = STATS_TOKEN

    def fetch(self, path, headers=None):
        return self.call("GET", path, headers=headers)

    def set_on(self, pool_dir):
        os.environ.update({"AIVIS_ROUNDS": "adaptive", "AIVIS_PROMPTS": "24", "AIVIS_CONFIRM_MAX": "6", "AIVIS_GEMINI_MODE": "memory",
                           "AIVIS_ORDER_CAP_USD": "12.5", "AIVIS_HOLD_RATIO": "0.8", "AIVIS_ANSWER_POOL_DIR": pool_dir,
                           "AIVIS_POOL_DAYS": "7"})

    def set_off(self):
        for k in G3_ENV:
            os.environ.pop(k, None)

    def test_pages_and_health_on_then_off_equal_never_on(self):
        never = self.snapshot()
        h0 = self.jcall("GET", "/health")[1]
        self.set_on(os.path.join(self.tmp, "pool"))
        on = self.snapshot()
        self.assertNotEqual(on["/health"], never["/health"])                          # cap_usd and hold_at moved while on
        self.assertNotEqual(on["/"], never["/"])                                      # the method sentence moved too
        self.set_off()
        self.assertSame(never, self.snapshot())
        self.assertEqual(self.jcall("GET", "/health")[1], h0)

    # -- an order run with fake engines: never-pool, pool on, pool off ------------------------------------------
    def order_run(self, name, engines, out, **kw):
        from aivis.order import run_order
        from aivis.report_pro import render
        import datetime as dt
        t0 = dt.datetime(2026, 12, 8, 12, 0, tzinfo=dt.timezone.utc)
        res, log = run_order(self.order(name), mode="paid", cap_usd=5.0, approved_fresh_paid=True, out_dir=out, providers=engines,
                             roster=["Alpha Plumbing", "Beta Rooter"], pool_clock=lambda: t0, pilot=False, render=render, **kw)
        return res, log, render(res)

    def order(self, oid):
        from aivis.order import Order
        return Order(order_id=oid, business_name="DrainMaster", city="Columbus, OH", niche="plumber", plan="check", paid_ref="x",
                     paid=True, engines=["openai"])

    def engine(self):
        from aivis.providers import BudgetGuard
        from aivis.providers.base import Answer, Provider
        guard = BudgetGuard(5.0)

        class Fake(Provider):
            paid, mode, name, model, est_cost_per_call = True, "web-search", "openai", "m1", 0.01

            def __init__(s):
                s.calls = 0
                guard.set_estimate("openai", 0.01)

            def ask(s, prompt, city="", run=0):
                guard.reserve("openai")
                s.calls += 1
                guard.settle("openai", 0.01, measured=True)
                return Answer("openai", "m1", prompt, "1. Alpha Plumbing\n2. Beta Rooter", [], "web-search", 0.01, run,
                              {"input_tokens": 1000, "output_tokens": 100, "searches": 1, "cost_usd": 0.01, "measured": True})
        return Fake()

    class Forbidden:
        paid, mode, name, model, est_cost_per_call, asked = True, "web-search", "openai", "m1", 0.01, 0

        def ask(self, prompt, city="", run=0):
            raise AssertionError("an engine was asked; the pool or the test should have prevented it")

    def test_pool_on_then_off_leaves_the_files_unread_unwritten_and_the_run_byte_identical(self):
        pool_dir = os.path.join(self.tmp, "pool")
        out = lambda n: os.path.join(self.tmp, "out-" + n)
        e0 = self.engine()
        res0, log0, html0 = self.order_run("ORD-A", [e0], out("never"))                     # never-pool run
        self.assertTrue(all(not k.startswith("pool_") for k in log0))
        calls_full = e0.calls
        self.assertGreater(calls_full, 0)
        self.assertFalse(os.path.exists(pool_dir))
        self.set_on(pool_dir)
        for k in ("AIVIS_ROUNDS", "AIVIS_PROMPTS", "AIVIS_CONFIRM_MAX", "AIVIS_GEMINI_MODE", "AIVIS_ORDER_CAP_USD", "AIVIS_HOLD_RATIO"):
            os.environ.pop(k)                                                        # the pool only
        e1 = self.engine()
        self.order_run("ORD-A", [e1], out("fill"))
        files = sorted(os.listdir(pool_dir))
        self.assertGreater(len(files), 0)
        stamp = {f: open(os.path.join(pool_dir, f), "rb").read() for f in files}
        res2, log2, html2 = self.order_run("ORD-A", [self.Forbidden()], out("hit"))         # fully pooled: no engine is asked
        self.assertGreater(log2["pool_hits"], 0)
        self.assertIn("Answers collected on", html2)
        os.environ.pop("AIVIS_ANSWER_POOL_DIR"); os.environ.pop("AIVIS_POOL_DAYS")    # the pool goes off
        e3 = self.engine()
        res3, log3, html3 = self.order_run("ORD-A", [e3], out("off"))
        self.assertEqual(e3.calls, calls_full)                                        # every answer asked again: nothing read
        self.assertEqual(log3, log0)                                                  # the order log: byte for byte the same
        self.assertEqual(html3, html0)                                                # the report: same, no date line
        self.assertTrue(all(not k.startswith("pool_") for k in log3))
        self.assertNotIn("Answers collected on", html3)
        self.assertEqual(sorted(os.listdir(pool_dir)), files)                         # the files stay on disk, none added
        for f in files:
            self.assertEqual(open(os.path.join(pool_dir, f), "rb").read(), stamp[f])  # and none changed

    def test_adaptive_with_the_pool_builds_real_providers_so_the_engine_keys_must_be_present(self):
        """COST-2 choice (CR U3.2): with adaptive rounds and the pool on, the providers are built even when round 1 is
        fully pooled. Pinned from the code: the runbook's 'Turn on' says the engine keys must be present."""
        src = read(os.path.join(ROOT, "engine", "aivis", "order.py"))
        self.assertIn("adaptive", src)
        runbook = sections(sections(read(GOLIVE_MD), 2)["G3 COST-1/COST-2"], 3)["Turn on"]
        self.assertIn("OPENAI_API_KEY", runbook)
        self.assertIn("ngine keys", runbook)

    def test_bad_values_never_reach_a_page_and_health_never_echoes_a_value(self):
        os.environ["AIVIS_ORDER_CAP_USD"] = "bad-cap-FIXTURE"
        os.environ["AIVIS_ROUNDS"] = "weird-FIXTURE"
        st, body, _ = self.call("GET", "/health")
        self.assertEqual(st, 200)
        self.assertNotIn(b"FIXTURE", body)


# -- G4 ---------------------------------------------------------------------------------------------------------
class G4Monthly(Snapshots, mb.MonthlyBase):
    snapshot_paths = PAGES + ["/status/none", "/sub/" + "A" * 22]

    def setUp(self):
        super().setUp()
        os.environ["AVC_STATS_TOKEN"] = STATS_TOKEN
        os.environ.pop("AIVIS_MONTHLY_EFFECTIVE", None)
        self.keep = {k: os.environ[k] for k in mb.MONTHLY_ENV if k in os.environ}

    def fetch(self, path, headers=None):
        return self.call("GET", path, headers=headers)

    def flag_off(self):
        os.environ.pop("AVC_MONTHLY")

    def all_unset(self):
        for k in list(mb.MONTHLY_ENV) + ["AIVIS_MONTHLY_EFFECTIVE"]:
            if k not in ("AIVIS_GEMINI_MODE", "AIVIS_ORDER_CAP_USD", "AIVIS_ROUNDS", "AIVIS_PROMPTS"):
                os.environ.pop(k, None)

    def test_on_then_off_equals_never_on(self):
        saved = {k: os.environ.pop(k) for k in list(mb.MONTHLY_ENV) if k in os.environ and k.startswith(("AVC_", "AIVIS_MONTHLY"))}
        never = self.snapshot()
        os.environ.update(saved)
        os.environ["AIVIS_MONTHLY_EFFECTIVE"] = "2026-12-20"
        on = self.snapshot()
        self.assertTrue(self.jcall("GET", "/health")[1]["monthly"])
        self.assertNotEqual(on["/health"], never["/health"])
        self.first_cycle()
        self.assertEqual(self.mpay("pol_m2", reason="subscription_cycle")[1]["status"], "paid")
        self.assertEqual(len(self.sub_orders()), 2)
        # rolled back with the levers in the runbook: the flag and the stamp off, and the link unset
        self.flag_off()
        os.environ.pop("AIVIS_MONTHLY_EFFECTIVE")
        os.environ.pop("AIVIS_MONTHLY_LINK")
        after = self.snapshot()
        self.assertSame(never, after)
        # and with every monthly setting removed (only possible once no subscriber is served)
        self.all_unset()
        self.assertSame(never, self.snapshot())
        # data written while on stays: the subscription record and its two orders
        self.assertEqual(len(self.files("subscriptions")), 1)
        self.assertEqual(len(self.sub_orders()), 2)

    def test_verify_steps_on_the_runbook(self):
        """The 'Verify' curl lines of the runbook: with the flag and a link the pay link redirects to Polar; without the
        link it is a 404; /health shows the three booleans."""
        os.environ["AIVIS_MONTHLY_EFFECTIVE"] = "2026-12-20"
        st, _, h = self.call("GET", "/go/payLinkMonthly")
        self.assertEqual((st, h["Location"]), (302, mb.MLINK))
        health = self.jcall("GET", "/health")[1]
        self.assertEqual((health["monthly"], health["monthly_ready"], health["monthly_public"]), (True, True, True))
        os.environ.pop("AIVIS_MONTHLY_LINK")
        self.assertEqual(self.call("GET", "/go/payLinkMonthly")[0], 404)

    def test_in_flight_a_renewal_after_the_flag_is_off_is_served_once(self):
        self.first_cycle()
        self.flag_off()
        n = len(self.engine_calls)
        self.assertEqual(self.mpay("pol_m2", reason="subscription_cycle")[1]["status"], "paid")
        self.assertEqual(len(self.engine_calls), n + 1)
        self.mpay("pol_m2", reason="subscription_cycle", mid="again")
        self.assertEqual((len(self.engine_calls), len(self.sub_orders())), (n + 1, 2))
        self.assertEqual([o["status"] for o in self.sub_orders()], ["ready", "ready"])
        self.assertEqual(self.call("GET", f"/sub/{self.sub()['token']}")[0], 200)     # the plan page still answers
        self.assertEqual([t for t in self.texts() if "MONTHLY PLAN OFF" in t], [])

    def test_in_flight_a_new_sign_up_while_off_is_held_with_one_alert(self):
        self.flag_off()
        self.intake()
        n = len(self.engine_calls)
        self.assertEqual(self.mpay("pol_s1")[1], {"status": "held"})
        self.mpay("pol_s1"); self.mpay("pol_s1", mid="another-id")
        self.assertEqual(len([t for t in self.texts() if "MONTHLY PLAN OFF" in t]), 1)
        self.assertEqual((len(self.engine_calls), self.files("subscriptions")), (n, []))
        self.intake()                                                                # the same email later: not matched to it
        self.assertFalse(any(o.get("paid") for o in self.orders()))
        self.assertEqual(len([t for t in self.texts() if "MONTHLY PLAN OFF" in t]), 1)

    def test_in_flight_a_refund_after_the_flag_is_off_marks_the_cycle(self):
        """The CR-AVC-COPY-LEFTOVERS B2 fix: order.refunded of a cycle made with the switch on is applied with it off."""
        self.first_cycle()
        self.assertEqual(self.mpay("pol_m2", reason="subscription_cycle")[1]["status"], "paid")
        self.flag_off()
        o2 = self.sub_orders()[1]
        self.assertEqual(self.refund("pol_m2")[1]["status"], "refunded")
        self.assertEqual(self.store().get(f"orders/{o2['order_id']}.json")[0]["status"], "refunded")
        self.assertEqual([c["state"] for c in self.sub()["cycles"]], ["paid", "refunded"])
        self.assertEqual(self.refund("pol_m2", "again")[1], {"status": "duplicate"})

    def test_in_flight_cancel_and_an_unknown_subscription_while_off(self):
        """B2 Part L: an existing subscription's cancel event is still applied with the flag off (no run, no new order);
        an event for a subscription that was never matched writes nothing."""
        self.first_cycle()
        self.flag_off()
        n, orders = len(self.engine_calls), len(self.orders())
        self.sub_event("canceled", "2026-12-03T10:00:00Z", ends_at="2027-01-08T00:00:00Z")
        self.assertTrue(self.sub()["cancel_at_period_end"])
        self.assertEqual((len(self.engine_calls), len(self.orders())), (n, orders))
        self.assertEqual(self.sub_event("canceled", "2026-12-01T10:00:00Z", sid=mb.SUB2)[1], {"status": "ignored"})
        self.assertEqual(self.files("subscriptions"), [f"{mb.SUB}.json"])

    def test_in_flight_the_three_levers(self):
        """The runbook's three levers: unset the link = no new sign-up page; unset the plan cap = renewals wait with no
        run and no spend; the flag off = the plan is hidden but subscribers are served."""
        self.first_cycle()
        n = len(self.engine_calls)
        os.environ.pop("AIVIS_MONTHLY_PLAN_CAP_USD")
        self.assertEqual(self.mpay("pol_m2", reason="subscription_cycle")[1]["status"], "paid")
        o2 = self.sub_orders()[1]
        self.assertEqual((o2["status"], len(self.engine_calls)), ("queued", n))
        self.assertIn("monthly limit not set", o2["status_note"])
        os.environ["AIVIS_MONTHLY_PLAN_CAP_USD"] = "30"
        os.environ.pop("AIVIS_MONTHLY_LINK")
        self.assertFalse(products.monthly_pay_links())
        self.assertEqual(self.call("GET", "/go/payLinkMonthly")[0], 404)
        self.assertEqual(self.call("GET", f"/sub/{self.sub()['token']}")[0], 200)     # a subscriber still has the page

    def test_no_engine_run_outside_the_fake(self):
        self.first_cycle()
        self.assertEqual(len(self.engine_calls), 1)


# -- G5 ---------------------------------------------------------------------------------------------------------
class G5Retention(Snapshots, fnb.FindingsCase):
    def setUp(self):
        super().setUp()
        os.environ.pop("AVC_SUPPRESS_RETENTION", None)
        os.environ["AVC_STATS_TOKEN"] = STATS_TOKEN
        self.now = fnb.T0 + 800 * 86400

    def fetch(self, path, headers=None):
        return self.call("GET", path, token=None, headers=headers)

    def mark(self, i, reason="bounced", age_days=400):
        at = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(findings.clock() - age_days * 86400))
        self.store.put(f"findings/supp/{'k' * 20}{i:04d}.json", {"suppressed_at": at, "reason": reason}, overwrite=True)

    def marks(self):
        return sorted(p.rsplit("/", 1)[-1][-9:-5] for p in self.store.list_prefix("findings/supp/"))

    def setUpMarks(self):
        for i in (1, 2, 3):
            self.mark(i)                              # old bounced: expire
        self.mark(4, "unsubscribed")                  # old, another reason: never deleted
        self.mark(5, age_days=30)                     # recent bounced: kept

    def test_on_then_off_equals_never_on(self):
        never = self.snapshot()
        self.setUpMarks()
        os.environ["AVC_SUPPRESS_RETENTION"] = "1"
        self.assertEqual(findings.purge_marks(self.store), 3)
        self.assertEqual(self.marks(), ["0004", "0005"])
        os.environ.pop("AVC_SUPPRESS_RETENTION")
        self.assertSame(never, self.snapshot())
        self.mark(6)                                  # an old bounced mark made after: kept while the switch is off
        self.assertEqual(findings.purge_marks(self.store), 0)
        self.assertEqual(self.marks(), ["0004", "0005", "0006"])
        # listed data: the three deleted marks stay deleted (that is the job the switch did while on)

    def test_in_flight_a_failure_between_two_marks_leaves_a_consistent_store_and_a_second_run_finishes(self):
        """The switch is read once per run, so it cannot change mid-purge (CR-AVC-COPY-LEFTOVERS gap 4). What can happen
        is a stop between two marks: the store raises. Then one mark is gone, the rest are whole, and a run with the
        switch on finishes the job. A run with it off does nothing."""
        self.setUpMarks()
        os.environ["AVC_SUPPRESS_RETENTION"] = "1"
        real, calls = self.store.delete, []

        def flaky(path):
            calls.append(path)
            if len(calls) == 2:
                raise OSError("store went away")
            return real(path)
        with mock.patch.object(self.store, "delete", flaky), contextlib.redirect_stderr(io.StringIO()):
            with self.assertRaises(OSError):
                findings.purge_marks(self.store)
        left = self.marks()
        self.assertEqual(len(left), 4)                                    # one deleted, two old bounced still there, plus the two kept
        for p in self.store.list_prefix("findings/supp/"):
            mark = self.store.get(p)[0]
            self.assertEqual(set(mark), {"suppressed_at", "reason"})      # no half-written mark
        os.environ.pop("AVC_SUPPRESS_RETENTION")
        self.assertEqual(findings.purge_marks(self.store), 0)             # off: nothing more is deleted
        self.assertEqual(self.marks(), left)
        os.environ["AVC_SUPPRESS_RETENTION"] = "1"
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(findings.purge_marks(self.store), 2)
        self.assertEqual(self.marks(), ["0004", "0005"])
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(findings.purge_marks(self.store), 0)         # a third run changes nothing


if __name__ == "__main__":
    unittest.main()
