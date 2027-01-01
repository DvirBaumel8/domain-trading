"""The daily reading of Google's search numbers: how we get in, what we ask, and the one-time setup run with a pretend `gcloud`."""
import datetime
import json
import os
import pathlib
import re
import stat
import subprocess
import tempfile
import unittest

from quality import google_numbers as g

ROOT = pathlib.Path(__file__).resolve().parents[2]
SETUP, JOB = ROOT / "deploy/google/setup.sh", ROOT / ".github/workflows/google-numbers.yml"


class GoogleNumbersTest(unittest.TestCase):
    def test_we_get_in_with_githubs_signature_and_ask_to_read_only(self):
        asked = []

        def ask(url, body=None, token=None):
            asked.append((url, body, token))
            return {"value": "signed", "access_token": "passed", "accessToken": "reads"}
        got = g.enter("12", "p-1", ask, {"ACTIONS_ID_TOKEN_REQUEST_URL": "https://gh/x?v=1", "ACTIONS_ID_TOKEN_REQUEST_TOKEN": "t"})
        self.assertEqual(got, "reads")
        self.assertIn("&audience=https%3A%2F%2Fiam.googleapis.com%2Fprojects%2F12%2F", asked[0][0])
        self.assertEqual(asked[1][1]["subjectToken"], "signed")
        self.assertEqual((asked[2][1]["scope"], asked[2][2]), (["https://www.googleapis.com/auth/webmasters.readonly"], "passed"))
        self.assertIn("reader@p-1.iam.gserviceaccount.com", asked[2][0])

    def test_the_numbers_are_days_searches_pages_countries_and_site_maps(self):
        def ask(url, body=None, token=None):
            self.assertEqual(token, "reads")
            self.assertIn("/sc-domain%3Aletterheron.com/", url)
            if body is None:
                return {"sitemap": [{"path": "https://letterheron.com/sitemap.xml", "errors": "0", "other": 1}]}
            self.assertEqual((body["startDate"], body["endDate"]), ("2026-12-04", "2027-01-01"))
            return {"rows": [{"keys": ["a"], "impressions": 10.0, "clicks": 1.0, "position": 7.26}]} if body["dimensions"] == ["query"] else {}
        got = g.numbers("reads", datetime.date(2027, 1, 1), ask)
        self.assertEqual(got["searches"], [{"query": "a", "shown": 10, "came": 1, "place": 7.3}])
        self.assertEqual((got["days"], got["pages"], got["countries"]), ([], [], []))
        self.assertNotIn("other", got["site_maps"][0])

    def test_becoming_an_owner_and_stopping_are_steps_by_hand_and_never_part_of_the_daily_reading(self):
        asked = []

        def ask(url, body=None, token=None, method=None):
            asked.append((method or ("GET" if body is None else "POST"), url, body))
            return {"token": "google-site-verification=abc"}
        self.assertEqual(g.owner("word", "t", ask), "google-site-verification=abc")
        g.owner("on", "t", ask)
        g.owner("off", "t", ask)
        self.assertEqual([m for m, _, _ in asked], ["POST", "POST", "PUT", "DELETE"])
        self.assertTrue(asked[3][1].endswith("/webResource/dns%3A%2F%2Fletterheron.com"))
        self.assertEqual(asked[1][2], {"site": {"type": "INET_DOMAIN", "identifier": "letterheron.com"}})
        with self.assertRaises(SystemExit):
            g.owner("else", "t", ask)
        self.assertIn("default: ''", JOB.read_text())

    def test_the_setup_lets_in_exactly_the_job_that_exists(self):
        text = SETUP.read_text()
        self.assertTrue(JOB.exists())
        self.assertIn(f"/.github/workflows/{JOB.name}@refs/heads/main", text)
        self.assertIn("id-token: write", JOB.read_text())
        self.assertNotIn("keys create", text)

    def test_the_setup_runs_to_the_end_twice_and_makes_things_once(self):
        with tempfile.TemporaryDirectory() as d:
            d = pathlib.Path(d)
            fake = d / "gcloud"
            fake.write_text(f"""#!/usr/bin/env bash
echo "$*" >> {d}/log
case "$*" in
  "projects list"*) cat {d}/project 2>/dev/null || true;;
  "projects create"*) echo "$3" > {d}/project;;
  "projects describe"*) echo 4242;;
  *" describe "*) [ -f {d}/done ];;
  *create-oidc*) touch {d}/done;;
esac
""")
            fake.chmod(fake.stat().st_mode | stat.S_IXUSR)
            runs = [subprocess.run(["bash"], input=SETUP.read_text(), capture_output=True, text=True, env=os.environ | {"PATH": f"{d}:{os.environ['PATH']}"}, timeout=30) for _ in range(2)]
            log = (d / "log").read_text()
        for r in runs:
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertRegex(r.stdout, r"\nGOOGLE 4242 search-numbers-\d+\n$")
        self.assertEqual(runs[0].stdout.splitlines()[-1], runs[1].stdout.splitlines()[-1])
        for once in ("projects create", "service-accounts create", "workload-identity-pools create", "create-oidc"):
            self.assertEqual(len(re.findall(once, log)), 1, once)

    def test_the_connection_file_holds_no_secret(self):
        self.assertEqual(set(json.loads((ROOT / "letters/quality/google.json").read_text())), {"number", "project"})


if __name__ == "__main__":
    unittest.main()
