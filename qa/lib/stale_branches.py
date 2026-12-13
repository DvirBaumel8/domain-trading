"""Branches with commits and no PR after 24 h (CR-qa-pr-required-and-stale-branches, 12 Dec 2026).

Read-only. `python3 qa/lib/stale_branches.py` prints the QA report line and the list.
It reads branches and pull requests through the GitHub REST API with `gh api`.
"""
from __future__ import annotations

import json
import subprocess
import sys
from datetime import datetime, timedelta, timezone

REPO = "DvirBaumel8/domain-trading"
DATA_BRANCHES = {"main", "shadow-log", "deploy-log", "apify-usage", "outcomes"}
MAX_AGE = timedelta(hours=24)


def stale(branches: list[dict], prs: list[dict], now: datetime) -> list[dict]:
    """branches: {name, last_commit (ISO)}; prs: {head, state, merged}. Returns the stale ones, oldest first."""
    with_pr = {p["head"] for p in prs if p.get("state") == "open" or p.get("merged")}
    out = []
    for b in branches:
        name = b["name"]
        if name in DATA_BRANCHES or name in with_pr:
            continue
        when = datetime.fromisoformat(b["last_commit"].replace("Z", "+00:00"))
        age = now - when
        if age > MAX_AGE:
            out.append({"name": name, "last_commit": when.strftime("%Y-%m-%d"), "age_days": round(age.total_seconds() / 86400, 1)})
    return sorted(out, key=lambda r: -r["age_days"])


def render(rows: list[dict], limit: int = 30) -> str:
    lines = [f"Branches with commits and no PR > 24h: {len(rows)}"]
    lines += [f"- `{r['name']}`: last commit {r['last_commit']}, {r['age_days']} days" for r in rows[:limit]]
    if len(rows) > limit:
        lines.append(f"- and {len(rows) - limit} more")
    return "\n".join(lines)


def _pages(path: str) -> list:
    out, page = [], 1
    while True:
        sep = "&" if "?" in path else "?"
        got = json.loads(subprocess.run(["gh", "api", f"{path}{sep}per_page=100&page={page}"], check=True, capture_output=True, text=True).stdout)
        out += got
        if len(got) < 100:
            return out
        page += 1


def main() -> None:
    prs = [{"head": p["head"]["ref"], "state": p["state"], "merged": bool(p.get("merged_at"))} for p in _pages(f"repos/{REPO}/pulls?state=all")]
    branches = []
    for b in _pages(f"repos/{REPO}/branches"):
        if b["name"] in DATA_BRANCHES:
            continue
        c = json.loads(subprocess.run(["gh", "api", f"repos/{REPO}/commits/{b['commit']['sha']}"], check=True, capture_output=True, text=True).stdout)
        branches.append({"name": b["name"], "last_commit": c["commit"]["committer"]["date"]})
    print(render(stale(branches, prs, datetime.now(timezone.utc))))


if __name__ == "__main__":
    sys.exit(main())
