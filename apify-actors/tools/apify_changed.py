#!/usr/bin/env python3
"""Which LIVE actors changed in a commit range. Prints their folder names, space separated (empty = push nobody).

Usage: apify_changed.py <before-sha> <after-sha> [<built-ref>]
With <built-ref> (the tag of the last successfully built commit) the diff runs from it, so a run replaced in the queue never skips a rebuild;
when the ref is missing or not an ancestor of <after-sha> it falls back to <before-sha>..<after-sha>.
A change that touches only private actors, other folders or the workflow file selects nothing. No network.
"""
from __future__ import annotations

import subprocess
import sys

from apify_guard import LIVE, MANUAL_ONLY

ZERO = "0" * 40


def select(files: list[str]) -> list[str]:
    """Live actors that a merge rebuilds (in allow-list order; manual-only ones never) with at least one changed file under apify-actors/<name>/."""
    return [n for n in LIVE if n not in MANUAL_ONLY and any(f.startswith(f"apify-actors/{n}/") for f in files)]


def usable_base(built: str | None, after: str) -> str | None:
    """The built ref as a commit sha when it exists and is an ancestor of `after`, else None."""
    if not built:
        return None
    r = subprocess.run(["git", "rev-parse", "--verify", "--quiet", f"{built}^{{commit}}"], capture_output=True, text=True)
    sha = r.stdout.strip()
    if r.returncode != 0 or not sha:
        return None
    ok = subprocess.run(["git", "merge-base", "--is-ancestor", sha, after], capture_output=True).returncode == 0
    return sha if ok else None


def changed_files(before: str, after: str, built: str | None = None) -> list[str]:
    base = usable_base(built, after)
    if base:
        before = base
    if before and before != ZERO:
        cmd = ["git", "diff", "--name-only", before, after]
    else:  # new branch or unknown base: just the head commit
        cmd = ["git", "show", "--name-only", "--format=", after]
    return subprocess.run(cmd, check=True, capture_output=True, text=True).stdout.split()


def main(argv: list[str]) -> int:
    if len(argv) not in (2, 3):
        print("usage: apify_changed.py <before> <after> [<built-ref>]", file=sys.stderr)
        return 2
    print(" ".join(select(changed_files(*argv))))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
