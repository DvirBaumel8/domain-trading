#!/usr/bin/env python3
"""Post-push check for `apify-push`. GET-only.

Usage: apify_guard.py [--live --baseline FILE] <actor-folder-name> ...   (token from APIFY_TOKEN, never printed)
Private path (default, PRIVATE allow-list): fails (exit 1) if isPublic is true, any pricing info exists, or
defaultRunOptions.memoryMbytes != 256, or if wayback-domain-history timeoutSecs != 300, or (the two RapidAPI backends)
timeoutSecs != 180 or env var RAPIDAPI_TRUST_INPUT_TIER is set (names only, never values).
Live path (--live, LIVE allow-list, already public and priced): fails if isPublic is not true, if any listing field
(title, description, SEO text, categories, pricing) differs from the baseline taken before the push, if memory != 256
(podcast-transcriber: 1024), if broken-link-auditor or podcast-transcriber timeoutSecs != 7200, or if an env var name went
missing or changed (podcast-transcriber also needs its three required names; only names are printed, never values). Being public or priced is fine there.
Both paths: fails if the actor's permission level is anything but LIMITED_PERMISSIONS (CR-apify-limited-permissions, 13 Dec 2026).
The level is an actor setting, not an actor.json key; an API answer without the field is not a failure.
Prints id, name and build version, and writes them to the job summary plus a ready line for docs/requests/DOM-TO-GAVRIEL.md.
"""
from __future__ import annotations

import hashlib
import json
import os
import sys
import urllib.error
import urllib.request
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

BASE = "https://api.apify.com"
RAPIDAPI_PRIVATE = ("rapidapi-bulk-domain-availability-checker", "rapidapi-bulk-dns-email-auth-checker")  # RapidAPI backends: manual push only (CR-apify-push-rapidapi-manual-dispatch, 22 Dec 2026)
PRIVATE = ("wayback-domain-history",) + RAPIDAPI_PRIVATE  # stay private, unpriced; never rebuilt by a merge (apify_changed.py reads LIVE only)
LIVE = ("bulk-domain-availability-checker", "sitemap-url-extractor", "broken-link-auditor", "domain-checkup-report",
        "podcast-transcriber", "bulk-dns-email-auth-checker", "ai-brand-mention-check",
        "bulk-pagespeed-checker")  # the 8 public, priced Store actors (state of record: ops/live-manifest.json; bulk-pagespeed-checker pay-per-event since 26 Nov 2026)
MANUAL_ONLY = ("podcast-transcriber", "ai-brand-mention-check", "bulk-pagespeed-checker")  # live, but never rebuilt by a merge to main (apify_changed.py skips it)
FORBIDDEN_ENV = {"ai-brand-mention-check": ("FREE_PLAN_MAX_ROWS",)}  # a live env var with this name blocks the push (C2: it could re-open free-plan AI spend)
LIVE_TIMEOUTS = {"broken-link-auditor": 7200, "podcast-transcriber": 7200}  # timeoutSecs the live path sets and checks; other actors keep theirs
REQUIRED_ENV = {"podcast-transcriber": ("ASSEMBLYAI_API_KEY", "STT_ENGINE_ORDER", "OPERATOR_USER_IDS")}  # names that must exist on the live actor
LISTING_FIELDS = ("isPublic", "title", "description", "seoTitle", "seoDescription", "categories", "pricingInfos")
PRICE_KEY_HINTS = ("pric", "monetiz")
LIMITED = "LIMITED_PERMISSIONS"  # every actor here reads its input and writes its own default storages, nothing more
PERMISSION_KEYS = ("actorPermissionLevel", "permissionLevel")
TARGET_MEMORY_MB = 256
MEMORY_MB = {"podcast-transcriber": 1024}  # ffmpeg and audio files; every other actor stays at TARGET_MEMORY_MB
PRIVATE_TIMEOUTS = {"wayback-domain-history": 300, **{n: 180 for n in RAPIDAPI_PRIVATE}}  # timeoutSecs the private path sets and checks
PRIVATE_FORBIDDEN_ENV = {n: ("RAPIDAPI_TRUST_INPUT_TIER",) for n in RAPIDAPI_PRIVATE}  # set, it would put paying callers on the free caps (10)


def target_memory(name: str) -> int:
    return MEMORY_MB.get(name, TARGET_MEMORY_MB)


def permission_problems(actor: dict) -> list[str]:
    """The permission level drifted from LIMITED_PERMISSIONS (empty list = ok or not reported by the API)."""
    return [f"{k} is {actor[k]}, expected {LIMITED}" for k in PERMISSION_KEYS if k in actor and actor[k] != LIMITED]


def problems(actor: dict, name: str = "") -> list[str]:
    """Reasons this actor is not private-and-unpriced (empty list = ok)."""
    out = permission_problems(actor)
    if actor.get("isPublic") is True:
        out.append("isPublic is true")
    if actor.get("pricingInfos"):
        out.append("pricingInfos is not empty")
    for key, value in actor.items():
        if key != "pricingInfos" and any(h in key.lower() for h in PRICE_KEY_HINTS) and value not in (None, False, [], {}, ""):
            out.append(f"pricing field set: {key}")
    options = actor.get("defaultRunOptions") or {}
    memory, want_mb = options.get("memoryMbytes"), target_memory(name)
    if memory != want_mb:
        out.append(f"defaultRunOptions.memoryMbytes is {memory}, expected {want_mb}")
    want = PRIVATE_TIMEOUTS.get(name)
    if want is not None and options.get("timeoutSecs") != want:
        out.append(f"defaultRunOptions.timeoutSecs is {options.get('timeoutSecs')}, expected {want}")
    env = env_view(actor)
    out += [f"env var {n} is set" for n in PRIVATE_FORBIDDEN_ENV.get(name, ()) if n in env]
    return out


def env_view(actor: dict) -> dict:
    """Env vars of the latest version as {name: {"secret": bool, "sha256": hash of a non-secret value}}. Never holds a value."""
    versions = actor.get("versions") or [{}]
    out = {}
    for var in (versions[-1].get("envVars") or []):
        if not var.get("name"):
            continue
        entry = {"secret": bool(var.get("isSecret"))}
        if not entry["secret"] and var.get("value") is not None:
            entry["sha256"] = hashlib.sha256(str(var["value"]).encode()).hexdigest()
        out[var["name"]] = entry
    return out


def env_problems(actor: dict, baseline_env: dict | None, name: str = "") -> list[str]:
    """Names only, never values: env vars that went missing or changed against the baseline, or are required and absent."""
    now = env_view(actor)
    out = [f"env var {n} is missing" for n in REQUIRED_ENV.get(name, ()) if n not in now]
    for n in sorted(baseline_env or {}):
        if n not in now:
            if f"env var {n} is missing" not in out:
                out.append(f"env var {n} is missing")
        elif now[n] != baseline_env[n]:
            out.append(f"env var {n} changed")
    return out


def listing_view(actor: dict) -> dict:
    """The fields a rebuild must leave alone: listing text, categories, visibility and every pricing-looking field."""
    view = {k: actor.get(k) for k in LISTING_FIELDS}
    view["envVars"] = env_view(actor)
    for key, value in actor.items():
        if key not in view and any(h in key.lower() for h in PRICE_KEY_HINTS):
            view[key] = value
    return view


def live_problems(actor: dict, baseline: dict, name: str = "") -> list[str]:
    """Reasons a live rebuild went wrong (empty list = ok). Public and priced are expected, not problems."""
    out = permission_problems(actor)
    if actor.get("isPublic") is not True:
        out.append("isPublic is not true")
    now = listing_view(actor)
    for key in sorted(set(now) | set(baseline)):
        if key not in ("isPublic", "envVars") and now.get(key) != baseline.get(key):
            out.append(f"{key} changed")
    out += env_problems(actor, baseline.get("envVars"), name)
    options = actor.get("defaultRunOptions") or {}
    want_mb = target_memory(name)
    if options.get("memoryMbytes") != want_mb:
        out.append(f"defaultRunOptions.memoryMbytes is {options.get('memoryMbytes')}, expected {want_mb}")
    want = LIVE_TIMEOUTS.get(name)
    if want is not None and options.get("timeoutSecs") != want:
        out.append(f"defaultRunOptions.timeoutSecs is {options.get('timeoutSecs')}, expected {want}")
    return out


def build_version(actor: dict) -> str:
    tagged = actor.get("taggedBuilds") or {}
    latest = tagged.get("latest") or {}
    return str(latest.get("buildNumber") or (actor.get("versions") or [{}])[-1].get("versionNumber") or "unknown")


def summary_line(actor: dict, now: datetime, live: bool = False) -> str:
    kind = "rebuilt LIVE, still public, listing and price unchanged" if live else "pushed PRIVATE, unpublished, no price"
    return (f"- {now:%Y-%m-%d %H:%M} IST (DOM): {kind}: `{actor.get('name')}` "
            f"id `{actor.get('id')}` build `{build_version(actor)}`.")


def get(path: str, token: str) -> dict:
    req = urllib.request.Request(f"{BASE}{path}", headers={"Authorization": f"Bearer {token}", "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read())["data"]


def fetch(name: str, token: str, get_fn=get) -> dict:
    """Resolve by `me~name`; on 404 use `<username>~name` with the username from /v2/users/me."""
    try:
        return get_fn(f"/v2/acts/me~{name}", token)
    except urllib.error.HTTPError as e:
        if e.code != 404:
            raise
    username = get_fn("/v2/users/me", token).get("username")
    if not username:
        raise LookupError("no username from /v2/users/me")
    return get_fn(f"/v2/acts/{username}~{name}", token)


def main(argv: list[str], fetch_fn=fetch) -> int:
    token = os.environ.get("APIFY_TOKEN", "")
    if not token:
        print("APIFY_TOKEN is not set", file=sys.stderr)
        return 2
    args, live, baseline_path = list(argv), False, None
    if "--live" in args:
        live = True
        args.remove("--live")
    if "--baseline" in args:
        i = args.index("--baseline")
        baseline_path = args[i + 1] if i + 1 < len(args) else None
        del args[i:i + 2]
    allowed = LIVE if live else PRIVATE
    names = args or list(allowed)
    if any(n not in allowed for n in names):
        print("actor not allowed", file=sys.stderr)
        return 2
    baselines = {}
    if live:
        try:
            baselines = json.loads(Path(baseline_path).read_text())
        except Exception:
            print("live check needs --baseline FILE from apify_baseline.py", file=sys.stderr)
            return 2
        if any(n not in baselines for n in names):
            print("baseline is missing an actor", file=sys.stderr)
            return 2
    now = datetime.now(ZoneInfo("Asia/Jerusalem"))
    lines, bad = [], 0
    for name in names:
        try:
            actor = fetch_fn(name, token)
        except Exception as e:  # never echo the request: it carries the token
            print(f"{name}: GET failed ({type(e).__name__})", file=sys.stderr)
            bad = 1
            continue
        found = live_problems(actor, baselines[name], name) if live else problems(actor, name)
        if found:
            print(f"{name}: FAIL: {'; '.join(found)}", file=sys.stderr)
            bad = 1
            continue
        state = "live, listing and price unchanged" if live else "private, no pricing"
        print(f"{name}: ok, {state} (id {actor.get('id')}, build {build_version(actor)})")
        lines.append(summary_line(actor, now, live))
    if lines and not bad:
        text = "\n".join(lines) + "\n"
        summary = os.environ.get("GITHUB_STEP_SUMMARY")
        if summary:
            with open(summary, "a") as f:
                f.write(f"### Pushed {'live' if live else 'private'}\n\nAppend to `docs/requests/DOM-TO-GAVRIEL.md` (via PR):\n\n" + text)
        Path("dom-to-gavriel-line.md").write_text(text)
    return bad


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
