#!/usr/bin/env python3
"""Offline go-live switch checker (CR-AVC-GOLIVE). Reads one `KEY=VALUE` env file and says, for each switch group,
`on`, `off` or `broken: <reason>`. Exit 0 when no group is broken, 1 when one is, 2 when the file cannot be read.

    python3 golive_check.py --env <path>

The file is only read: never sourced, never executed. Standard library only; it imports nothing from the server, so it
has no side effect and makes no network call. It also runs the on-sale guard (`site/onsale.py`, the same check as CI) in a
separate process with an empty environment: the registry of what is on sale, the /go/ keys, the Buy buttons and the order.paid
delivery mapping must agree, with every switch unset and with the agency packs on (test-only values, never the file's). It prints names and fixed words only: never a value, never the length of a
value. The rules below restate what the site and the engine do with each setting; `tests/test_golive.py` pins every
rule to the real module, so a rule cannot drift.
"""
import argparse
import datetime
import math
import os
import re
import subprocess
import sys
import urllib.parse

GROUPS = (
    ("G1", "FREEMIUM A", ("AVC_FREEMIUM_UI",)),
    ("G2", "TRACK-INTERNAL", ("AVC_TRACK", "AVC_TRACK_INTERNAL", "AVC_INTERNAL_TOKEN", "AVC_TRACK_ORIGIN_KEY",
                              "AVC_INTERNAL_REFS", "AVC_STATS_TOKEN")),
    ("G3", "COST-1/COST-2", ("AIVIS_ROUNDS", "AIVIS_PROMPTS", "AIVIS_CONFIRM_MAX", "AIVIS_GEMINI_MODE",
                             "AIVIS_GEMINI_THINKING", "AIVIS_CLAUDE_MAX_TOKENS", "AIVIS_ORDER_CAP_USD", "AIVIS_HOLD_RATIO",
                             "AIVIS_ANSWER_POOL_DIR", "AIVIS_POOL_DAYS", "AIVIS_ALLOW_PAID")),
    ("G4", "monthly", ("AVC_MONTHLY", "AIVIS_MONTHLY_PRODUCT", "AIVIS_MONTHLY_LINK", "AIVIS_MONTHLY_PLAN_CAP_USD",
                       "AIVIS_MONTHLY_PORTAL_URL", "AIVIS_MONTHLY_EFFECTIVE", "AIVIS_AUTORUN")),
)
OWNER = {k: g for g, _, keys in GROUPS for k in keys}

_UUID = re.compile(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}")
_LINK = re.compile(r"https://buy\.polar\.sh/polar_cl_[A-Za-z0-9_-]+")
_URL = re.compile(r"https://[A-Za-z0-9.-]+(/[^\s\"'<>\\]*)?")
_STAMP = re.compile(r"\d{4}-\d{2}-\d{2}")
_KEY = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")

INTERNAL_TOKEN_MIN, STATS_TOKEN_MIN, ORIGIN_KEY_MIN = 24, 24, 32


def parse(text):
    """-> (values {key: value}, duplicates [key], bad_lines [line numbers]). Comments and blank lines are skipped."""
    values, dups, bad = {}, [], []
    for n, line in enumerate(text.splitlines(), 1):
        s = line.strip()
        if not s or s.startswith("#"):
            continue
        key, eq, val = s.partition("=")
        key = key.strip()
        if not eq or not _KEY.fullmatch(key):
            bad.append(n)
            continue
        if key in values and key not in dups:
            dups.append(key)
        values[key] = val.strip()
    return values, dups, bad


def _num(raw):
    try:
        v = float(raw)
    except ValueError:
        return None
    return v if math.isfinite(v) else None


def positive(raw):
    v = _num(raw)
    return v is not None and v > 0


def whole(raw, lo, hi):
    return bool(re.fullmatch(r"[0-9]+", raw)) and lo <= int(raw) <= hi


def real_date(raw):
    if not _STAMP.fullmatch(raw):
        return False
    try:
        datetime.date.fromisoformat(raw)
    except ValueError:
        return False
    return True


def polar_url(raw):
    if not _URL.fullmatch(raw):
        return False
    host = (urllib.parse.urlsplit(raw).hostname or "").lower()
    return host == "polar.sh" or host.endswith(".polar.sh")


def _flag(env, key, out):
    """Exactly `1` is on; any other non-empty value is broken. -> True when on."""
    v = env.get(key, "")
    if v and v != "1":
        out.append(f"{key} must be exactly 1 when set")
    return v == "1"


def check_g1(env):
    out = []
    on = _flag(env, "AVC_FREEMIUM_UI", out)
    return out, on or bool(out)


def check_g2(env):
    out = []
    on = _flag(env, "AVC_TRACK_INTERNAL", out)
    if env.get("AVC_TRACK") and env["AVC_TRACK"] != "1":
        out.append("AVC_TRACK must be exactly 1 when set")
    if on:
        if env.get("AVC_TRACK") != "1":
            out.append("AVC_TRACK is not 1")
        if len(env.get("AVC_INTERNAL_TOKEN", "")) < INTERNAL_TOKEN_MIN:
            out.append("AVC_INTERNAL_TOKEN is missing or too short")
        if len(env.get("AVC_STATS_TOKEN", "")) < STATS_TOKEN_MIN:
            out.append("AVC_STATS_TOKEN is missing or too short")
    if env.get("AVC_TRACK_ORIGIN_KEY") and len(env["AVC_TRACK_ORIGIN_KEY"]) < ORIGIN_KEY_MIN:
        out.append("AVC_TRACK_ORIGIN_KEY is set but too short")
    return out, on or bool(out)


def check_g3(env):
    out = []

    def v(key):
        return env.get(key, "").strip()
    if v("AIVIS_ROUNDS") and v("AIVIS_ROUNDS").lower() not in ("full", "single", "adaptive"):
        out.append("AIVIS_ROUNDS is not full, single or adaptive")
    if v("AIVIS_GEMINI_MODE") and v("AIVIS_GEMINI_MODE").lower() not in ("grounded", "memory"):
        out.append("AIVIS_GEMINI_MODE is not grounded or memory")
    if v("AIVIS_GEMINI_THINKING") and v("AIVIS_GEMINI_THINKING").lower() not in ("low", "medium", "high"):
        out.append("AIVIS_GEMINI_THINKING is not low, medium or high")
    if v("AIVIS_PROMPTS") and not whole(v("AIVIS_PROMPTS"), 20, 30):
        out.append("AIVIS_PROMPTS is not a whole number from 20 to 30")
    if v("AIVIS_CONFIRM_MAX") and not whole(v("AIVIS_CONFIRM_MAX"), 0, 30):
        out.append("AIVIS_CONFIRM_MAX is not a whole number from 0 to 30")
    if v("AIVIS_POOL_DAYS") and not whole(v("AIVIS_POOL_DAYS"), 0, 365):
        out.append("AIVIS_POOL_DAYS is not a whole number from 0 to 365")
    if v("AIVIS_CLAUDE_MAX_TOKENS") and not whole(v("AIVIS_CLAUDE_MAX_TOKENS"), 1024, 4096):
        out.append("AIVIS_CLAUDE_MAX_TOKENS is not a whole number from 1024 to 4096")
    if v("AIVIS_ANSWER_POOL_DIR"):
        if not v("AIVIS_ANSWER_POOL_DIR").startswith("/"):
            out.append("AIVIS_ANSWER_POOL_DIR is not an absolute path")
        if v("AIVIS_POOL_DAYS") == "0":
            out.append("AIVIS_ANSWER_POOL_DIR is set while AIVIS_POOL_DAYS is 0")
    if v("AIVIS_ORDER_CAP_USD") and not positive(v("AIVIS_ORDER_CAP_USD")):
        out.append("AIVIS_ORDER_CAP_USD is not a positive number")
    if v("AIVIS_HOLD_RATIO"):
        r = _num(v("AIVIS_HOLD_RATIO"))
        if r is None or not 0 < r <= 1:
            out.append("AIVIS_HOLD_RATIO is not a number above 0 and at most 1")
    on = any(v(k) for k in ("AIVIS_ROUNDS", "AIVIS_PROMPTS", "AIVIS_GEMINI_MODE", "AIVIS_ANSWER_POOL_DIR"))
    return out, on or bool(out)


def paid_runner(env):
    """The paid runner switch: AIVIS_ALLOW_PAID exactly 1. (A customer run also needs AIVIS_AUTORUN, see G4.)"""
    return env.get("AIVIS_ALLOW_PAID") == "1"


def check_g4(env):
    out = []
    on = _flag(env, "AVC_MONTHLY", out)
    if on:
        if not _UUID.fullmatch(env.get("AIVIS_MONTHLY_PRODUCT", "").lower()):
            out.append("AIVIS_MONTHLY_PRODUCT is missing or not a product id")
        if not _LINK.fullmatch(env.get("AIVIS_MONTHLY_LINK", "")):
            out.append("AIVIS_MONTHLY_LINK is missing or not a Polar checkout link")
        if not positive(env.get("AIVIS_MONTHLY_PLAN_CAP_USD", "")):
            out.append("AIVIS_MONTHLY_PLAN_CAP_USD is missing or not a positive number")
        if env.get("AIVIS_MONTHLY_PORTAL_URL") and not polar_url(env["AIVIS_MONTHLY_PORTAL_URL"]):
            out.append("AIVIS_MONTHLY_PORTAL_URL is not an https URL on polar.sh")
        if env.get("AIVIS_MONTHLY_EFFECTIVE") and not real_date(env["AIVIS_MONTHLY_EFFECTIVE"]):
            out.append("AIVIS_MONTHLY_EFFECTIVE is not a real YYYY-MM-DD date")
        if not paid_runner(env):
            out.append("the paid runner is off (AIVIS_ALLOW_PAID is not 1)")
        if env.get("AIVIS_AUTORUN") != "1":
            out.append("AIVIS_AUTORUN is not 1")
    return out, on or bool(out)


CHECKS = {"G1": check_g1, "G2": check_g2, "G3": check_g3, "G4": check_g4}

AGENCY_SIZES = (1, 5, 10, 25)
AGENCY_KEYS = ("AIVIS_AGENCY", "AIVIS_PACK_DAILY_CAP_USD") + tuple(
    f"AIVIS_AGENCY_{w}_{n}" for w in ("PRODUCT", "LINK") for n in AGENCY_SIZES)


def check_agency(env):
    """The Agency Report Packs (no group: their values stay as they are on the host). On: all four packs need a distinct
    product id and a Polar checkout link, or a pack has no Buy button. -> (problems, on)."""
    out = []
    on = _flag(env, "AIVIS_AGENCY", out)
    if on:
        seen = set()
        for n in AGENCY_SIZES:
            pid = env.get(f"AIVIS_AGENCY_PRODUCT_{n}", "").strip().lower()
            if not _UUID.fullmatch(pid):
                out.append(f"AIVIS_AGENCY_PRODUCT_{n} is missing or not a product id")
            elif pid in seen:
                out.append(f"AIVIS_AGENCY_PRODUCT_{n} repeats another pack's product id")
            seen.add(pid)
            if not _LINK.fullmatch(env.get(f"AIVIS_AGENCY_LINK_{n}", "").strip()):
                out.append(f"AIVIS_AGENCY_LINK_{n} is missing or not a Polar checkout link")
    cap = env.get("AIVIS_PACK_DAILY_CAP_USD", "").strip()
    if cap and (_num(cap) is None or _num(cap) < 0):
        out.append("AIVIS_PACK_DAILY_CAP_USD is not a number of 0 or more")
    return out, on or bool(out)


TEST_ONLY_KEYS = ("AVC_TEST_INSTANCE", "AVC_TEST_EMAIL_ALLOWLIST", "AVC_POLAR_SANDBOX_LINKS", "AVC_POLAR_SANDBOX_PRODUCT_CHECK", "POLAR_SANDBOX_TOKEN")
PRODUCTION_HOSTS = ("check.answertrackerai.com", "answertrackerai.com", "www.answertrackerai.com")


def check_testmode(env):
    """AIVIS_TEST_MODE belongs to the separate test instance only (site/testmode.py startup_problems has the full list).
    Broken: test mode on with the production public host, or a test-only setting without test mode. -> (problems, on)."""
    on = env.get("AIVIS_TEST_MODE", "").strip() == "1"
    out = []
    if on and (urllib.parse.urlsplit(env.get("AIVIS_PUBLIC_BASE_URL", "").strip()).hostname or "").lower() in PRODUCTION_HOSTS:
        out.append("AIVIS_TEST_MODE is 1 and AIVIS_PUBLIC_BASE_URL is the production host")
    if not on:
        out += [f"{k} is set but AIVIS_TEST_MODE is not 1" for k in TEST_ONLY_KEYS if env.get(k, "").strip()]
    return out, on


GUARD = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "site", "onsale.py")


def onsale_guard():
    """The on-sale guard's own lines ('on-sale guard (<state>): ok' or 'broken: ...'), run as a separate process with an
    empty environment (nothing of the env file reaches it). A guard that cannot run is broken."""
    try:
        p = subprocess.run([sys.executable, GUARD], capture_output=True, text=True, timeout=120,
                           env={"PATH": os.environ.get("PATH", "/usr/bin:/bin")}, cwd=os.path.dirname(GUARD))
    except (OSError, subprocess.SubprocessError):
        return ["on-sale guard: broken: it did not run"]
    lines = [x for x in p.stdout.splitlines() if x.startswith("on-sale guard")]
    if p.returncode != 0 and not any("broken" in x for x in lines):
        lines.append("on-sale guard: broken: it did not run")
    return lines or ["on-sale guard: broken: it did not run"]


def evaluate(text):
    """-> (lines, broken, info). `lines` is [(group id, title, 'on'|'off'|'broken: ...')]; `info` is the extra lines."""
    env, dups, bad = parse(text)
    results = {}
    for gid, _, _ in GROUPS:
        problems, on = CHECKS[gid](env)
        results[gid] = (problems, on)
    for key in dups:
        gid = OWNER.get(key)
        if gid:
            results[gid][0].append(f"{key} is set twice")
    lines = []
    for gid, title, _ in GROUPS:
        problems, on = results[gid]
        state = "broken: " + "; ".join(problems) if problems else ("on" if on else "off")
        lines.append((gid, title, state))
    other_dups = [k for k in dups if k not in OWNER and k not in AGENCY_KEYS]
    agency_problems, agency_on = check_agency(env)
    agency_problems += [f"{k} is set twice" for k in dups if k in AGENCY_KEYS]
    info = [f"paid runner: {'on' if paid_runner(env) else 'off'}",
            "agency packs: " + ("broken: " + "; ".join(agency_problems) if agency_problems else "on" if agency_on else "off")]
    test_problems, test_on = check_testmode(env)
    info.append("test mode: " + ("broken: " + "; ".join(test_problems) if test_problems else "on" if test_on else "off"))
    info += onsale_guard()
    g4_on = env.get("AVC_MONTHLY") == "1"
    if g4_on and env.get("AIVIS_GEMINI_MODE", "").strip().lower() != "memory":
        info.append("note: AIVIS_GEMINI_MODE=memory is recommended with the monthly plan")
    if g4_on and not env.get("AIVIS_MONTHLY_EFFECTIVE"):
        info.append("note: AIVIS_MONTHLY_EFFECTIVE is not set, so no plan card or wording is shown")
    if bad:
        info.append("env file: " + ", ".join(f"line {n}" for n in bad[:20]) + " is not KEY=VALUE")
    if other_dups:
        info.append("env file: set twice: " + ", ".join(other_dups))
    broken = (any(s.startswith("broken") for _, _, s in lines) or bool(bad) or bool(other_dups) or bool(agency_problems)
              or bool(test_problems)
              or any(": broken" in x for x in info if x.startswith("on-sale guard")))
    return lines, broken, info


def main(argv=None):
    ap = argparse.ArgumentParser(description="Offline go-live switch checker. Prints names only, never a value.")
    ap.add_argument("--env", required=True, help="path of a KEY=VALUE env file (read only, never sourced)")
    a = ap.parse_args(argv)
    try:
        with open(a.env, encoding="utf-8", errors="replace") as fh:
            text = fh.read()
    except OSError:
        print("cannot read the env file", file=sys.stderr)
        return 2
    lines, broken, info = evaluate(text)
    for gid, title, state in lines:
        print(f"{gid} {title}: {state}")
    for line in info:
        print(line)
    return 1 if broken else 0


if __name__ == "__main__":
    sys.exit(main())
