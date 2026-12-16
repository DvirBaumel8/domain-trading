#!/usr/bin/env python3
"""Weekly attribution report per actor (CR-apify-cold-start-pack-2026-12-16, Part A.4). No token, no Apify account call.

Usage: apify_attribution.py --usage DIR --out DIR [--changes FILE] [--date YYYY-MM-DD] [--no-rank]

Reads the daily files DIR/YYYY-MM-DD.json that apify_usage.py writes (branch apify-usage, folder usage/) and writes
OUT/DATE.json and OUT/DATE.md (DATE in Asia/Jerusalem): one row per actor with proven outside users and runs,
active_30d_outside, runs by others (all time), reviews, Store rank for up to 3 target queries, and the change against
the week before (this week = the newest daily file on or before DATE, last week = the newest one 7 or more days older;
last week's ranks come from the newest earlier weekly file in OUT).
Count rule: an outside user counts only when proven (a listed run with userId != owner). A Store "1" that nothing proves
is shown as "unproven" and is never counted; a daily file from before the A.5 fix that has no proof field is unproven too.
Change log (--changes, filled by Gavriel after each approved push): a Markdown table `| date | actor | change |`; for each
row the report prints "after change X: outside users went from A to B" (A = the newest daily file on or before the change
date, B = this week).
Store rank: GET https://api.apify.com/v2/store?search=<query>&limit=100 (public, no auth, $0). A failed search gives rank
null and a note; it never fails the report. --no-rank skips every network call.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import urllib.parse
import urllib.request
from datetime import date as Date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

TZ = ZoneInfo("Asia/Jerusalem")
STORE_SEARCH = "https://api.apify.com/v2/store"
RANK_DEPTH = 100
UNPROVEN = "unproven"
DATED = re.compile(r"^\d{4}-\d{2}-\d{2}$")
# Up to 3 target queries per Store actor; each is also a keyword of that actor's cold-start pack listing.json (test-checked).
TARGET_QUERIES = {
    "bulk-dns-email-auth-checker": ("dmarc", "email authentication", "spf dkim dmarc"),
    "bulk-domain-availability-checker": ("domain availability", "domain name generator", "rdap"),
    "domain-checkup-report": ("domain due diligence", "domain checker", "domain age"),
    "sitemap-url-extractor": ("sitemap", "sitemap extractor", "url extractor"),
    "broken-link-auditor": ("broken link checker", "redirect checker", "site migration"),
    "bulk-pagespeed-checker": ("pagespeed", "core web vitals", "lighthouse"),
    "ai-brand-mention-check": ("ai brand mention", "ai visibility", "brand monitoring"),
    "podcast-transcriber": ("podcast transcript", "podcast transcriber", "speech to text"),
}


# ---- reading
def dated_files(folder: Path) -> list[Path]:
    return sorted(p for p in folder.glob("*.json") if DATED.match(p.stem)) if folder.is_dir() else []


def newest_on_or_before(folder: Path, day: str) -> tuple[str, dict] | None:
    files = [p for p in dated_files(folder) if p.stem <= day]
    return (files[-1].stem, json.loads(files[-1].read_text())) if files else None


def newest_before(folder: Path, day: str) -> tuple[str, dict] | None:
    files = [p for p in dated_files(folder) if p.stem < day]
    return (files[-1].stem, json.loads(files[-1].read_text())) if files else None


def minus_days(day: str, n: int) -> str:
    return (Date.fromisoformat(day) - timedelta(days=n)).isoformat()


def by_name(daily: dict | None) -> dict:
    return {(a.get("name") or a.get("id")): a for a in (daily or {}).get("actors", [])}


# ---- the count rule
def proven_users(entry: dict | None) -> int | None:
    o = (entry or {}).get("outside") or {}
    return o.get("outside_unique_users") if o.get("status") == "verified" else None


def proven_runs(entry: dict | None) -> int | None:
    o = (entry or {}).get("outside") or {}
    return o.get("outside_runs") if o.get("status") == "verified" else None


def active_30d(entry: dict | None) -> int | str | None:
    """A proven number, "unproven", or None (unverified or unknown). Old files without a proof field: only 0 is proven."""
    o = (entry or {}).get("outside") or {}
    if o.get("status") != "verified":
        return None
    value = o.get("active_30d_outside")
    if value == UNPROVEN:
        return UNPROVEN
    if not isinstance(value, int):
        return None
    if value == 0:
        return 0
    return value if o.get("active_30d_outside_proof") in ("owner_subtracted", "outside_runs_in_window") else UNPROVEN


def _num(entry: dict | None, *path):
    cur = entry
    for k in path:
        cur = (cur or {}).get(k) if isinstance(cur, dict) else None
    return cur if isinstance(cur, int) and not isinstance(cur, bool) else None


def diff(new, old):
    return new - old if isinstance(new, int) and isinstance(old, int) else None


# ---- Store rank (public search, GET, no auth)
def http_get_json(url: str) -> object:
    req = urllib.request.Request(url, method="GET", headers={"Accept": "application/json", "User-Agent": "attribution-report"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode("utf-8"))


def store_rank(query: str, username: str, actor: str, get_json=http_get_json) -> int | None:
    """1-based position of username/actor in the first RANK_DEPTH Store search results, None when not there."""
    body = get_json(f"{STORE_SEARCH}?{urllib.parse.urlencode({'search': query, 'limit': RANK_DEPTH})}")
    items = ((body or {}).get("data") or {}).get("items") or []
    for i, it in enumerate(items[:RANK_DEPTH], 1):
        if it.get("username") == username and it.get("name") == actor:
            return i
    return None


def ranks_for(actor: str, username: str | None, get_json, notes: list) -> dict:
    out = {}
    for q in TARGET_QUERIES.get(actor, ())[:3]:
        if not username or get_json is None:
            out[q] = None
            continue
        try:
            out[q] = store_rank(q, username, actor, get_json)
        except Exception as e:  # a public search that fails gives no rank, never a failed report
            out[q] = None
            notes.append(f"{actor}: Store search for {q!r} failed ({type(e).__name__})")
    return out


# ---- change log
def read_changes(path: Path | None) -> list[dict]:
    """Rows `| YYYY-MM-DD | actor | change |` of a Markdown table; other lines (header, separator, prose) are ignored."""
    if not path or not path.is_file():
        return []
    rows = []
    for line in path.read_text(encoding="utf-8").splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if line.strip().startswith("|") and len(cells) >= 3 and DATED.match(cells[0]) and cells[1] and cells[2]:
            rows.append({"date": cells[0], "actor": cells[1], "change": cells[2]})
    return sorted(rows, key=lambda r: (r["date"], r["actor"]))


def _fmt(v) -> str:
    return "unknown" if v is None else str(v)


def change_lines(changes: list[dict], usage_dir: Path, this_day: str, this: dict, today: str) -> list[dict]:
    out = []
    for c in changes:
        before = newest_on_or_before(usage_dir, c["date"])
        a = proven_users(by_name(before[1]).get(c["actor"])) if before else None
        b = proven_users(by_name(this).get(c["actor"]))
        day = (Date.fromisoformat(today) - Date.fromisoformat(c["date"])).days
        text = (f"after change \"{c['change']}\" on {c['actor']} ({c['date']}): outside users went from {_fmt(a)} to {_fmt(b)} "
                f"(proven only; {before[0] if before else 'no daily file'} -> {this_day}; day {day})")
        out.append({**c, "outside_users_before": a, "outside_users_now": b, "day": day, "line": text})
    return out


# ---- the report
def build(usage_dir: Path, today: str, prev_weekly: dict | None = None, changes: list[dict] | None = None,
          get_json=http_get_json) -> dict:
    cur = newest_on_or_before(usage_dir, today)
    if cur is None:
        raise LookupError("no daily usage file on or before " + today)
    this_day, this = cur
    last = newest_on_or_before(usage_dir, minus_days(this_day, 7))
    last_day, last_data = last if last else (None, None)
    username = (this.get("account") or {}).get("username")
    prev_rows = {r["actor"]: r for r in (prev_weekly or {}).get("rows", [])}
    notes: list = []
    rows = []
    for name, entry in sorted(by_name(this).items()):
        old = by_name(last_data).get(name)
        ranks = ranks_for(name, username, get_json, notes)
        prev_ranks = (prev_rows.get(name) or {}).get("ranks") or {}
        row = {
            "actor": name,
            "proven_outside_users": proven_users(entry),
            "proven_outside_runs": proven_runs(entry),
            "active_30d_outside": active_30d(entry),
            "runs_by_others_all_time": _num(entry, "runs", "others_all_time"),
            "reviews": _num(entry, "reviews", "total"),
            "ranks": ranks,
        }
        a_now, a_old = row["active_30d_outside"], active_30d(old)
        row["change_vs_last_week"] = {
            "proven_outside_users": diff(row["proven_outside_users"], proven_users(old)),
            "proven_outside_runs": diff(row["proven_outside_runs"], proven_runs(old)),
            "active_30d_outside": diff(a_now, a_old),  # None when either week is unproven or unknown
            "runs_by_others_all_time": diff(row["runs_by_others_all_time"], _num(old, "runs", "others_all_time")),
            "reviews": diff(row["reviews"], _num(old, "reviews", "total")),
            "ranks_up": {q: diff(prev_ranks.get(q), r) for q, r in ranks.items()},  # positive = moved up the results
        }
        rows.append(row)
    return {
        "date": today, "this_week_file": this_day, "last_week_file": last_day,
        "count_rule": "Outside users count only when proven (listed run with userId != owner). 'unproven' is never counted.",
        "rows": rows,
        "changes": change_lines(changes or [], usage_dir, this_day, this, today),
        "notes": notes,
    }


def _cell(v, d=None) -> str:
    s = "-" if v is None else str(v)
    if d is not None:
        s += f" ({'+' if d > 0 else ''}{d})"
    return s


def markdown(report: dict) -> str:
    lines = [f"# Weekly attribution {report['date']}", "",
             f"This week: usage/{report['this_week_file']}.json. Last week: "
             f"{'usage/' + report['last_week_file'] + '.json' if report['last_week_file'] else 'none'}.", "",
             report["count_rule"], "",
             "| Actor | Proven outside users | Proven outside runs | Active 30d outside | Runs by others | Reviews | Store rank |",
             "|---|---|---|---|---|---|---|"]
    for r in report["rows"]:
        c = r["change_vs_last_week"]
        ranks = "; ".join(f"{q}: {'-' if v is None else '#' + str(v)}" for q, v in r["ranks"].items()) or "-"
        lines.append(f"| {r['actor']} | {_cell(r['proven_outside_users'], c['proven_outside_users'])} | "
                     f"{_cell(r['proven_outside_runs'], c['proven_outside_runs'])} | {_cell(r['active_30d_outside'], c['active_30d_outside'])} | "
                     f"{_cell(r['runs_by_others_all_time'], c['runs_by_others_all_time'])} | {_cell(r['reviews'], c['reviews'])} | {ranks} |")
    lines += ["", "## Listing changes", ""]
    lines += [f"- {c['line']}" for c in report["changes"]] or ["- none logged"]
    if report["notes"]:
        lines += ["", "## Notes", ""] + [f"- {n}" for n in report["notes"]]
    return "\n".join(lines) + "\n"


def run(usage_dir: Path, out: Path, changes_path: Path | None = None, today: str | None = None, get_json=http_get_json) -> Path:
    today = today or datetime.now(TZ).strftime("%Y-%m-%d")
    prev = newest_before(out, today)
    report = build(usage_dir, today, prev[1] if prev else None, read_changes(changes_path), get_json)
    out.mkdir(parents=True, exist_ok=True)
    (out / f"{today}.json").write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")
    path = out / f"{today}.md"
    path.write_text(markdown(report))
    return path


def main(argv: list[str] | None = None, get_json=http_get_json) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--usage", required=True, type=Path, help="folder with the daily DATE.json files")
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--changes", type=Path, default=None, help="Markdown change log | date | actor | change |")
    ap.add_argument("--date", default=None, help="report date YYYY-MM-DD (default: today, Asia/Jerusalem)")
    ap.add_argument("--no-rank", action="store_true", help="skip the public Store search")
    a = ap.parse_args(argv)
    if a.date and not DATED.match(a.date):
        print("--date must look like 2026-12-21", file=sys.stderr)
        return 2
    try:
        path = run(a.usage, a.out, a.changes, a.date, None if a.no_rank else get_json)
    except LookupError as e:
        print(f"attribution report not written: {e}", file=sys.stderr)
        return 1
    print(f"wrote {path.name}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
