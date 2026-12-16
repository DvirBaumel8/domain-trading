#!/usr/bin/env python3
"""Push actor source to Apify without replacing live env vars.

`apify push` sends actor.json environmentVariables as the version's env vars, which would
wipe live values (and fails when a @secret name is not in the CLI secret store). This tool
PUTs source files only (no envVars field) and starts a build. Version: the repo's actor.json version when Apify
has it, else the latest existing version (keeps its env vars); a version is created only when none exists at all. Live env vars, listing,
price, memory and timeout stay as they are (memory/timeout are applied later by apify_memory.py).

Usage: apify_push_source.py <actor-folder-name> ...   (token from APIFY_TOKEN, never printed)
Exit 1 on any failure, 2 on bad usage / not allowed.
"""
from __future__ import annotations

import base64
import json
import os
import sys
import time
import urllib.request
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import urlencode

from apify_guard import BASE, LIVE, PRIVATE, fetch

ROOT = Path(__file__).resolve().parents[1]  # apify-actors/
SKIP_DIRS = {".git", "__pycache__", ".pytest_cache", ".venv", "storage", ".ruff_cache"}
SKIP_NAMES = {".DS_Store"}
PUT_TIMEOUT = 120
BUILD_WAIT_SECS = 900
BUILD_POLL_SECS = 5


def collect_source_files(root: Path) -> list[dict]:
    """Actor folder as Apify sourceFiles (TEXT or BASE64). Skips cache/venv; includes tests."""
    files = []
    for path in sorted(root.rglob("*")):
        if not path.is_file() or path.name in SKIP_NAMES:
            continue
        if any(part in SKIP_DIRS for part in path.relative_to(root).parts):
            continue
        rel = path.relative_to(root).as_posix()
        raw = path.read_bytes()
        try:
            text = raw.decode("utf-8")
        except UnicodeDecodeError:
            text = None
        if text is not None and "\0" not in text:
            files.append({"name": rel, "format": "TEXT", "content": text})
        else:
            files.append({"name": rel, "format": "BASE64", "content": base64.b64encode(raw).decode("ascii")})
    return files


def request(method: str, path: str, token: str, body: dict | None = None, timeout: int = 30, query: dict | None = None) -> dict:
    url = f"{BASE}{path}"
    if query:
        params = {k: ("true" if v is True else "false" if v is False else str(v)) for k, v in query.items()}
        url = f"{url}?{urlencode(params)}"
    data = None if body is None else json.dumps(body).encode()
    headers = {"Authorization": f"Bearer {token}", "Accept": "application/json"}
    if data is not None:
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, method=method, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            payload = json.loads(r.read())
    except HTTPError as e:
        e.read()  # drain; do not log the body
        raise RuntimeError(f"HTTP {e.code} on {method} {path}") from None
    return payload["data"] if isinstance(payload, dict) and "data" in payload else payload


def _version_key(v: str) -> tuple:
    return tuple(int(p) if p.isdigit() else 0 for p in str(v).split("."))


def existing_versions(actor: dict, actor_id: str, token: str, request_fn) -> list[str]:
    """Version numbers that exist on Apify: GET /v2/acts/{id}/versions (falls back to the fetched actor's list)."""
    try:
        listed = request_fn("GET", f"/v2/acts/{actor_id}/versions", token)
        items = listed.get("items") if isinstance(listed, dict) else listed
    except RuntimeError:
        items = None
    if not isinstance(items, list):
        items = actor.get("versions") or []
    return [str(v["versionNumber"]) for v in items if isinstance(v, dict) and v.get("versionNumber")]


def pick_version(actor_dir: Path, existing: list[str]) -> tuple[str, bool]:
    """(version, create). The repo's actor.json version when Apify has it; else the LATEST EXISTING version, which keeps
    its live env vars (Amendment 1, 15 Dec 2026); a new version is created only when the actor has no version at all."""
    try:
        declared = json.loads((actor_dir / ".actor" / "actor.json").read_text()).get("version")
    except (OSError, json.JSONDecodeError):
        declared = None
    if declared and str(declared) in existing:
        return str(declared), False
    if existing:
        return max(existing, key=_version_key), False
    return str(declared or "0.1"), True


def push_one(name: str, token: str, root: Path, fetch_fn=fetch, request_fn=request, sleep_fn=time.sleep) -> str:
    """Upload source (no envVars) and wait for a successful build. Returns the build number."""
    actor_dir = root / name
    actor = fetch_fn(name, token)
    actor_id = actor["id"]
    ver, create = pick_version(actor_dir, existing_versions(actor, actor_id, token, request_fn))
    files = collect_source_files(actor_dir)
    if not files:
        raise RuntimeError("no source files")
    body = {"sourceType": "SOURCE_FILES", "sourceFiles": files, "buildTag": "latest"}  # never an envVars field
    if create:
        request_fn("POST", f"/v2/acts/{actor_id}/versions", token, {"versionNumber": ver, **body}, timeout=PUT_TIMEOUT)
    else:
        request_fn("PUT", f"/v2/acts/{actor_id}/versions/{ver}", token, body, timeout=PUT_TIMEOUT)
    build = request_fn("POST", f"/v2/acts/{actor_id}/builds", token, query={"version": ver, "tag": "latest", "useCache": True})
    build_id = build.get("id")
    if not build_id:
        raise RuntimeError("build not started")
    deadline = time.monotonic() + BUILD_WAIT_SECS
    status = build.get("status") or "READY"
    while status not in {"SUCCEEDED", "FAILED", "ABORTING", "ABORTED", "TIMING-OUT", "TIMED-OUT"}:
        if time.monotonic() > deadline:
            raise RuntimeError("build timed out")
        sleep_fn(BUILD_POLL_SECS)
        build = request_fn("GET", f"/v2/actor-builds/{build_id}", token)
        status = build.get("status") or "UNKNOWN"
    number = str(build.get("buildNumber") or "unknown")
    if status != "SUCCEEDED":
        raise RuntimeError(f"build {number} {status}")
    return f"{number} (version {ver})"


def main(argv: list[str], fetch_fn=fetch, request_fn=request, root: Path | None = None, sleep_fn=time.sleep) -> int:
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
        try:
            number = push_one(name, token, base, fetch_fn=fetch_fn, request_fn=request_fn, sleep_fn=sleep_fn)
        except Exception as e:  # never echo the request: it carries the token and source
            if isinstance(e, RuntimeError):
                print(f"{name}: source push failed ({e})", file=sys.stderr)
            else:
                print(f"{name}: source push failed ({type(e).__name__})", file=sys.stderr)
            bad = 1
            continue
        print(f"{name}: pushed source, build {number} (live env vars not sent)")
    return bad


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
