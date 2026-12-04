import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

TOOL = Path(__file__).resolve().parents[1]
REPO = TOOL.parents[1]
sys.path.insert(0, str(TOOL))

STATE = {
    "domains": [
        {"domain": "a.com", "display_name": "A.com", "status": "owned"},
        {"domain": "b.com", "display_name": "B.com", "status": "owned"},
        {"domain": "c.com", "display_name": "C.com", "status": "owned"},
        {"domain": "d.com", "display_name": "D.com", "status": "owned"},
    ],
    "ledger": [
        {"id": 1, "date": "2026-10-04", "type": "purchase", "domain": "a.com", "amount_cents": -1000},
        {"id": 2, "date": "2026-10-09", "type": "purchase", "domain": "b.com", "amount_cents": -500},
        {"id": 3, "date": "2026-10-20", "type": "purchase", "domain": "c.com", "amount_cents": -700},
        {"id": 4, "date": "2026-10-28", "type": "cost", "domain": None, "amount_cents": -300},
        {"id": 5, "date": "2026-11-05", "type": "purchase", "domain": "d.com", "amount_cents": -250},
    ],
}
PRICING = """# Pricing

## Today (Afternic, checked 27 Oct 2026)
| Name | Price |
|---|---|
| a.com, b.com | $1,488 |
| c.com (S8) | $2,488 |

other text
"""
SHADOW_DAYS = {f"2026-11-{d}": {"files": {"auction": {"counts": {"read": 1000 + d}, "checked": 10 + d},
                                           "closeout": {"counts": {"read": 500}, "checked": 5}}}
               for d in range(20, 31)}
COMMITS = [  # date, author
    ("2026-11-23", "Gavriel (Grok Bot)"), ("2026-11-24", "Gavriel (Grok Bot)"),
    ("2026-11-25", "DOM Architect (Grok Bot)"), ("2026-11-30", "claude[bot]"), ("2026-12-01", "Dvir Baumel"),
]


def run(cwd, *args, date=None, author="Dvir Baumel"):
    env = dict(os.environ, GIT_AUTHOR_NAME=author, GIT_COMMITTER_NAME=author,
               GIT_AUTHOR_EMAIL="t@example.com", GIT_COMMITTER_EMAIL="t@example.com")
    if date:
        env["GIT_AUTHOR_DATE"] = env["GIT_COMMITTER_DATE"] = f"{date}T12:00:00+02:00"
    subprocess.run(["git", "-C", str(cwd), *args], check=True, capture_output=True, env=env)


def make_repo(path, shadow=True):
    path = Path(path)
    (path / "data").mkdir(parents=True)
    (path / "docs/internal").mkdir(parents=True)
    (path / "docs/requests").mkdir(parents=True)
    (path / "data/state.json").write_text(json.dumps(STATE))
    (path / "docs/internal/pricing.md").write_text(PRICING)
    for n in ("CR-1.md", "CR-2.md", "note.md"):
        (path / "docs/requests" / n).write_text("x")
    run(path, "init", "-q", "-b", "main")
    run(path, "add", "-A")
    run(path, "commit", "-q", "-m", "init", date="2026-10-05")
    for d, a in COMMITS:
        run(path, "commit", "-q", "--allow-empty", "-m", "c", date=d, author=a)
    if shadow:
        run(path, "checkout", "-q", "-b", "shadow-log")
        (path / "runs").mkdir()
        for day, body in SHADOW_DAYS.items():
            (path / "runs" / f"{day}.json").write_text(json.dumps(body))
        run(path, "add", "-A")
        run(path, "commit", "-q", "-m", "runs", date="2026-11-30")
        run(path, "update-ref", "refs/remotes/origin/shadow-log", "HEAD")
        run(path, "checkout", "-q", "main")
    return path


@pytest.fixture()
def fixture_repo(tmp_path):
    return make_repo(tmp_path / "repo")


@pytest.fixture(scope="session")
def has_ffmpeg():
    return shutil.which("ffmpeg") is not None
