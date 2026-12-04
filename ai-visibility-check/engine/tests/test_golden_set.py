"""CR-avc-golden-set-2026-12-04: the golden set replays stored answers at $0 and every number the summary states
is the number the HTML and PDF show. No network, no engine calls. Pins live in fixtures/golden/expected.json."""
import io, json, os, re, socket, subprocess, sys, tempfile, unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", ".."))
GOLD = os.path.join(HERE, "fixtures", "golden")
SCRIPT = os.path.join(ROOT, "scripts", "golden.py")
sys.path.insert(0, os.path.join(ROOT, "scripts"))
sys.path.insert(0, os.path.join(HERE, ".."))

import golden  # noqa: E402

CASE_KINDS = {"raleigh-dental": "real", "raleigh-zero-mentions": "real", "raleigh-blank-engine": "derived",
              "phoenix-hvac-often": "real", "synthetic-dental-often": "synthetic"}
# public review/ratings sites that the real answers cite; none is a business of the set
PUBLIC_DIRECTORIES = {"bbb.org", "yelp.com", "mapquest.com", "healthgrades.com", "homeguide.com", "homeadvisor.com",
                      "angi.com", "modernize.com", "expertise.com", "www.bbb.org", "www.yelp.com"}
# a trade phrase that site/data lists as a name but is plain wording in the answers
GENERIC_PHRASES = {"emergency air"}
FIXTURE_FILES = ["raleigh/raleigh-run-anon.json", "raleigh/roster-anon.csv", "golden/phoenix-hvac-run-anon.json",
                 "golden/synthetic-dental-often.json", "golden/cases.json"]


def _j(*p):
    with open(os.path.join(*p), encoding="utf-8") as f:
        return json.load(f)


def _pdf_text(path):
    from pypdf import PdfReader
    return " ".join(pg.extract_text() for pg in PdfReader(path).pages)


_CACHE = {}


def generate():
    """One run of every case, shared by the tests (a second run is made only by the determinism test)."""
    if "out" not in _CACHE:
        tmp = tempfile.TemporaryDirectory()
        _CACHE["tmp"] = tmp
        _CACHE["out"] = tmp.name
        _CACHE["code"] = _run(tmp.name)
    return _CACHE["out"]


def _run(out):
    from aivis.providers import paid
    boom = mock.Mock(side_effect=AssertionError("a paid provider was constructed"))
    with mock.patch.object(socket, "socket", side_effect=AssertionError("a socket was opened")), \
            mock.patch.object(paid, "OpenAIWebSearchProvider", boom), \
            mock.patch.object(paid, "GeminiGroundedProvider", boom), \
            mock.patch.object(paid, "ClaudeWebSearchProvider", boom), \
            mock.patch("sys.stdout", io.StringIO()):
        return golden.main(["--out", out])


def summary(out, cid):
    return _j(out, cid, "summary.json")


class Golden(unittest.TestCase):
    def test_1_zero_cost_for_every_case(self):
        out = generate()
        self.assertEqual(_CACHE["code"], 0)
        overall = _j(out, "golden-summary.json")
        self.assertEqual(overall["schema"], "avc-golden/1")
        self.assertEqual([r["case"] for r in overall["cases"]], list(CASE_KINDS))
        for cid in CASE_KINDS:
            s = summary(out, cid)
            self.assertEqual(s["schema"], "avc-golden/1")
            self.assertEqual((s["engine_calls"], s["spent_usd"], s["status"]), (0, 0, "rendered"), cid)
            for name in ("report.html", "report.pdf", "summary.json"):
                self.assertTrue(os.path.getsize(os.path.join(out, cid, name)) > 0, cid + "/" + name)

    def test_2_summary_numbers_are_what_the_report_shows(self):
        from aivis.report_parts import engine_name
        out = generate()
        for cid in CASE_KINDS:
            s = summary(out, cid)
            with open(os.path.join(out, cid, "report.html"), encoding="utf-8") as f:
                html = f.read()
            pdf = _pdf_text(os.path.join(out, cid, "report.pdf"))
            hits, total = s["target_hits"], s["answers_counted"]
            self.assertEqual(s["answers_counted"], s["answers_total"] - s["answers_blank"], cid)
            self.assertIn(f"<b>{s['score']}</b><span>out of 100", html, cid + " score")
            self.assertIn(f"<b>{hits}/{total}</b><span>answers that named this business", html, cid + " hits")
            self.assertIn(f"<b>{s['other_businesses']}</b><span>other businesses named", html, cid + " others")
            if s["register"]:
                self.assertIn(f"<b>{s['register']['confirmed']} of {s['register']['named']}</b>"
                              "<span>practices AI named that we confirmed exist", html, cid + " register")
            else:
                self.assertIn("names for this trade are not register-checked", html, cid)
            for prov, e in s["engines"].items():
                name = engine_name(prov)
                if not e["counted"]:  # an all-blank engine has no row
                    self.assertNotIn(f"<td>{name}</td>", html, cid + " blank engine " + prov)
                    continue
                self.assertEqual(e["counted"], e["answers"] - e["blank"], cid)
                rate = round(100 * e["target_hits"] / e["counted"])
                self.assertIn(f"<td>{name}</td><td>{e['target_hits']}/{e['counted']} ({rate}%)</td>", html,
                              cid + " engine " + prov)
            self.assertEqual(sum(e.get("target_hits", 0) for e in s["engines"].values()), hits, cid)
            self.assertEqual(sum(e["answers"] for e in s["engines"].values()), s["answers_total"], cid)
            self.assertEqual(sum(e["blank"] for e in s["engines"].values()), s["answers_blank"], cid)
            self.assertIn(f"{s['score']} / 100", pdf, cid + " pdf score")
            self.assertIn(f"{hits} of {total} answers named this business", pdf, cid + " pdf hits")
            for prov, e in s["engines"].items():
                if not e["counted"]:
                    self.assertNotIn(f"{engine_name(prov)}: named you", pdf, cid + " pdf blank engine " + prov)
                    continue
                self.assertIn(f"{engine_name(prov)}: named you {e['target_hits']}/{e['counted']}", pdf, cid + " pdf engine " + prov)
            self.assertEqual(s["sha256"]["report.html"],
                             __import__("hashlib").sha256(html.encode("utf-8")).hexdigest(), cid)

    def test_3_pins(self):
        out = generate()
        exp = _j(GOLD, "expected.json")
        self.assertEqual(sorted(exp), sorted(CASE_KINDS))
        for cid, want in exp.items():
            got = summary(out, cid)
            for k, v in want.items():
                self.assertEqual(got.get(k), v, f"case {cid}: field {k} moved (run golden.py --update-expected if intended)")

    def test_4_case_shapes_from_the_cr(self):
        out = generate()
        s = {c: summary(out, c) for c in CASE_KINDS}
        self.assertEqual(s["raleigh-dental"]["answers_blank"], 2)
        self.assertEqual(s["raleigh-zero-mentions"]["target_hits"], 0)
        self.assertEqual((s["raleigh-blank-engine"]["answers_blank"], s["raleigh-blank-engine"]["engines"]["gemini"]["blank"]), (7, 5))
        self.assertEqual((s["phoenix-hvac-often"]["target_hits"], s["phoenix-hvac-often"]["answers_total"]), (7, 16))
        self.assertFalse(s["phoenix-hvac-often"]["has_register"])
        self.assertEqual((s["synthetic-dental-often"]["target_hits"], s["synthetic-dental-often"]["answers_total"]), (12, 15))

    def test_5_provenance_and_leak_guard(self):
        cases = _j(GOLD, "cases.json")["cases"]
        self.assertEqual({c["id"]: c["kind"] for c in cases}, CASE_KINDS)
        self.assertTrue(all(c["provenance"].strip() for c in cases))
        syn = _j(GOLD, "synthetic-dental-often.json")
        self.assertIs(syn["synthetic"], True)
        self.assertTrue(syn["note"].startswith("SYNTHETIC:"))
        self.assertEqual((len(syn["answers"]), {a["provider"] for a in syn["answers"]}), (15, {"openai", "gemini", "claude"}))
        names = set()
        data = os.path.join(ROOT, "site", "data")

        def walk(o, key=""):
            if isinstance(o, dict):
                for k, v in o.items():
                    walk(v, k)
            elif isinstance(o, list):
                for v in o:
                    walk(v, key)
            elif isinstance(o, str) and key in ("names", "raw", "name", "business", "competitors") and len(o) >= 8:
                names.add(o.lower())
        for dp, _, fs in os.walk(data):
            for fn in fs:
                if fn.endswith(".json"):
                    walk(_j(dp, fn))
        names -= GENERIC_PHRASES
        self.assertTrue(names)
        for rel in FIXTURE_FILES:
            with open(os.path.join(HERE, "fixtures", rel), encoding="utf-8") as f:
                text = f.read()
            low = text.lower()
            for n in names:
                self.assertNotIn(n, low, f"{rel}: a site/data business name appears")
            for dom in set(re.findall(r"\b((?:[a-z0-9-]+\.)+(?:com|org|net|io|us|co|biz|info|example))\b", text, re.I)):
                d = dom.lower()
                self.assertTrue(d.endswith(".example") or d in PUBLIC_DIRECTORIES, f"{rel}: non-.example domain {dom}")
            for m in re.finditer(r"\(?\b(\d{3})\)?[ .-]?(\d{3})[ .-](\d{4})\b", text):
                self.assertEqual(m.group(2), "555", f"{rel}: phone {m.group(0)} is not a 555 number")

    def test_6_deterministic_bytes(self):
        first = generate()
        with tempfile.TemporaryDirectory() as second:
            self.assertEqual(_run(second), 0)
            for cid in CASE_KINDS:
                for name in ("report.html", "report.pdf"):
                    with open(os.path.join(first, cid, name), "rb") as a, open(os.path.join(second, cid, name), "rb") as b:
                        self.assertEqual(a.read(), b.read(), f"{cid}/{name} differs between runs")

    def test_7_command_line(self):
        with tempfile.TemporaryDirectory() as out:
            r = subprocess.run([sys.executable, SCRIPT, "--out", out, "--case", "phoenix-hvac-often"],
                               capture_output=True, text=True, cwd=tempfile.gettempdir())
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertEqual(r.stdout.strip(), os.path.join(out, "golden-summary.json"))
            self.assertEqual(len(_j(out, "golden-summary.json")["cases"]), 1)


if __name__ == "__main__":
    unittest.main()
