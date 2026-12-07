#!/usr/bin/env python3
"""Pre-push step: copy live env values into empty actor.json environmentVariables so `apify push` does not wipe them.

`apify push` replaces a version's env vars with actor.json environmentVariables when that key is present.
This repo may declare names without values (and a @secret name only). The runner fills empty values from the
live actor into the worktree copy only. Values are never printed or written to the job log.

Usage: apify_env_fill.py <actor-folder-name> ...   (token from APIFY_TOKEN, never printed)
Exit 1 on any failure, 2 on bad usage / not allowed.
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

from apify_guard import LIVE, PRIVATE, fetch

ROOT = Path(__file__).resolve().parents[1]  # apify-actors/


def live_env(actor: dict) -> dict:
    """Latest version env vars as {name: var dict}. Values stay inside this dict and are never printed."""
    versions = actor.get("versions") or [{}]
    return {var["name"]: var for var in (versions[-1].get("envVars") or []) if var.get("name")}


def fill_file(path: Path, actor: dict) -> list[str]:
    """Write live values over empty local env entries. Returns the names filled. Raises if an empty name cannot be filled."""
    raw = path.read_text()
    data = json.loads(raw)
    env = data.get("environmentVariables")
    if not isinstance(env, dict) or not env:
        return []
    live = live_env(actor)
    filled, missing = [], []
    for name, local in list(env.items()):
        local = "" if local is None else str(local)
        if local.startswith("@") or local != "":
            continue
        var = live.get(name)
        value = (var or {}).get("value")
        if not var or var.get("isSecret") or value in (None, ""):
            missing.append(name)
            continue
        env[name] = value
        filled.append(name)
    if missing:
        raise RuntimeError(f"cannot fill empty env var(s) from the live actor: {', '.join(missing)}")
    if filled:
        text = json.dumps(data, indent=2)
        if raw.endswith("\n"):
            text += "\n"
        path.write_text(text)
    return filled


def main(argv: list[str], fetch_fn=fetch, root: Path | None = None) -> int:
    token = os.environ.get("APIFY_TOKEN", "")
    if not token:
        print("APIFY_TOKEN is not set", file=sys.stderr)
        return 2
    allowed = set(LIVE) | set(PRIVATE)
    names = list(argv)
    if not names or any(n not in allowed for n in names):
        print("actor not allowed", file=sys.stderr)
        return 2
    base = Path(root) if root is not None else ROOT
    bad = 0
    for name in names:
        path = base / name / ".actor" / "actor.json"
        try:
            actor = fetch_fn(name, token)
            filled = fill_file(path, actor)
        except RuntimeError as e:  # message lists names only; never include a value in the exception text
            print(f"{name}: env fill failed ({e})", file=sys.stderr)
            bad = 1
            continue
        except Exception as e:  # never echo the request: it carries the token and may carry values
            print(f"{name}: env fill failed ({type(e).__name__})", file=sys.stderr)
            bad = 1
            continue
        if filled:
            print(f"{name}: filled {', '.join(filled)} from the live actor (values not printed)")
        else:
            print(f"{name}: no empty env values to fill")
    return bad


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
