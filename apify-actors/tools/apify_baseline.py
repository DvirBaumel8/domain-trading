#!/usr/bin/env python3
"""Pre-push step of a live rebuild: record each actor's listing fields and env var names (GET-only; hashes of non-secret values, never a value) so `apify_guard.py --live` can compare after the push.

Usage: apify_baseline.py <out.json> <actor-folder-name> ...   (token from APIFY_TOKEN, never printed)
Fails (exit 1) if a FORBIDDEN_ENV name is set on the live actor (names only), if an actor is not public (it belongs on the private path) or a GET fails; exit 2 on bad usage / not allowed.
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

from apify_guard import FORBIDDEN_ENV, LIVE, REQUIRED_ENV, env_view, fetch, listing_view


def main(argv: list[str], fetch_fn=fetch) -> int:
    token = os.environ.get("APIFY_TOKEN", "")
    if not token or len(argv) < 2:
        print("usage: apify_baseline.py <out.json> <actor> ...  (APIFY_TOKEN must be set)", file=sys.stderr)
        return 2
    out, names = argv[0], argv[1:]
    if any(n not in LIVE for n in names):
        print("actor not allowed", file=sys.stderr)
        return 2
    baselines = {}
    for name in names:
        try:
            actor = fetch_fn(name, token)
        except Exception as e:  # never echo the request: it carries the token
            print(f"{name}: GET failed ({type(e).__name__})", file=sys.stderr)
            return 1
        if actor.get("isPublic") is not True:
            print(f"{name}: not public, use the private path", file=sys.stderr)
            return 1
        missing = [n for n in REQUIRED_ENV.get(name, ()) if n not in env_view(actor)]
        if missing:
            print(f"{name}: env var missing before the push: {', '.join(missing)}", file=sys.stderr)
            return 1
        blocked = [n for n in FORBIDDEN_ENV.get(name, ()) if n in env_view(actor)]
        if blocked:
            print(f"{name}: env var {', '.join(blocked)} is set on the live actor; not pushing (Gavriel removes it on Apify with Dvir's yes)", file=sys.stderr)
            return 1
        baselines[name] = listing_view(actor)
    Path(out).write_text(json.dumps(baselines))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
