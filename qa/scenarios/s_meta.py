"""QA's own consistency checks on the repo's QA inputs."""
import json, os

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))


def test_meta_01_checklist_test_files_exist():
    """QA 2026-12-13: docs/qa/checklist.json lists ai-visibility-check/tests/test_agency_claim_needs_order_id.py, which no longer exists."""
    rows = json.load(open(os.path.join(ROOT, "docs", "qa", "checklist.json")))["rows"]
    missing = [t for r in rows for t in r["tests"] if not os.path.exists(os.path.join(ROOT, t))]
    assert not missing, missing
