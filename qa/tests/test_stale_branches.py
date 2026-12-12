"""`python3 -m unittest discover -s qa/tests` (stdlib only, no network)."""
import sys
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "lib"))
from stale_branches import render, stale  # noqa: E402

NOW = datetime(2026, 12, 13, 12, 0, tzinfo=timezone.utc)


def ago(hours):
    return (NOW - timedelta(hours=hours)).isoformat()


class StaleBranches(unittest.TestCase):
    def test_rules(self):
        branches = [
            {"name": "old-no-pr", "last_commit": ago(25)},
            {"name": "young-no-pr", "last_commit": ago(23)},
            {"name": "open-pr", "last_commit": ago(100)},
            {"name": "merged-pr", "last_commit": ago(100)},
            {"name": "closed-unmerged-pr", "last_commit": ago(50)},
            {"name": "shadow-log", "last_commit": ago(500)},
            {"name": "apify-usage", "last_commit": ago(500)},
        ]
        prs = [
            {"head": "open-pr", "state": "open", "merged": False},
            {"head": "merged-pr", "state": "closed", "merged": True},
            {"head": "closed-unmerged-pr", "state": "closed", "merged": False},
        ]
        got = stale(branches, prs, NOW)
        self.assertEqual([r["name"] for r in got], ["closed-unmerged-pr", "old-no-pr"])
        self.assertEqual(got[1], {"name": "old-no-pr", "last_commit": "2026-12-12", "age_days": 1.0})

    def test_render(self):
        rows = [{"name": f"b{i}", "last_commit": "2026-12-01", "age_days": 12.0} for i in range(32)]
        text = render(rows)
        self.assertTrue(text.startswith("Branches with commits and no PR > 24h: 32\n"))
        self.assertIn("- `b0`: last commit 2026-12-01, 12.0 days", text)
        self.assertTrue(text.endswith("- and 2 more"))
        self.assertEqual(render([]), "Branches with commits and no PR > 24h: 0")


if __name__ == "__main__":
    unittest.main()
