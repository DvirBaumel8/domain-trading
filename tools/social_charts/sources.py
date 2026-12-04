"""Read real repo data into value objects. Offline: files and the git binary only."""

import datetime as dt
import json
import re
import subprocess
from pathlib import Path

WEEK0_SINCE = "2026-10-01"
BOT_ORDER = ["Gavriel", "DOM Architect", "Claude", "Buyer", "Other", "Dvir"]
PURCHASE_TYPES = ("purchase", "renewal", "cost")
SHADOW = "origin/shadow-log"
AFTERNIC_PATTERN = "afternic.com/domain/"


def value(vid, label, val, unit, kind, path, locator, note=None):
    src = {"kind": kind, "path": path, "locator": locator}
    if note:
        src["note"] = note
    return {"id": vid, "label": label, "value": val, "unit": unit, "source": src}


def file_value(vid, label, val, unit, path, locator):
    return value(vid, label, val, unit, "file", path, locator)


def week_start(d):
    return d - dt.timedelta(days=d.weekday())


def week_id(d):
    y, w, _ = d.isocalendar()
    return f"{y}-W{w:02d}"


def money(cents):
    return f"${cents / 100:,.2f}"


def read_json(path):
    try:
        return json.loads(Path(path).read_text()), None
    except FileNotFoundError:
        return None, "missing"
    except (ValueError, OSError):
        return None, "unreadable"


def git(repo, *args):
    try:
        r = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, timeout=60)
    except (OSError, subprocess.SubprocessError):
        return None
    return r.stdout if r.returncode == 0 else None


# ---------- state.json ----------

def load_state(repo):
    """Returns (info, status). info: domains, ledger."""
    d, err = read_json(Path(repo) / "data/state.json")
    if d is None:
        return None, "missing"
    domains, ledger = d.get("domains") or [], d.get("ledger") or []
    status = "real" if domains or ledger else "empty"
    return {"domains": domains, "ledger": ledger}, status


def purchases(state):
    """Purchase ledger rows of domains that are in domains[]: [(index, row, domain_row)]."""
    by = {x["domain"]: x for x in state["domains"]}
    out = []
    for i, r in enumerate(state["ledger"]):
        if r.get("type") == "purchase" and r.get("domain") in by:
            out.append((i, r, by[r["domain"]]))
    return out


def weeks_between(first, last):
    w, out = week_start(first), []
    while w <= last:
        out.append(w)
        w += dt.timedelta(days=7)
    return out


def portfolio_series(state, asof):
    """Weekly held and spent values. Returns (weeks, values) or ([], [])."""
    pur = purchases(state)
    if not pur:
        return [], []
    dates = [dt.date.fromisoformat(r["date"]) for _, r, _ in pur]
    weeks = weeks_between(min(dates), asof)
    vals = []
    for w in weeks:
        end = min(w + dt.timedelta(days=6), asof)
        held = [(i, r) for i, r, _ in pur if dt.date.fromisoformat(r["date"]) <= end]
        spent_rows = [(i, r) for i, r in enumerate(state["ledger"])
                      if r.get("type") in PURCHASE_TYPES and dt.date.fromisoformat(r["date"]) <= end]
        spent = -sum(r["amount_cents"] for _, r in spent_rows)
        wid = week_id(w)
        vals.append(file_value(
            f"held_{wid}", f"Domains held, week of {w.isoformat()}", len(held), "domains",
            "data/state.json", f"ledger[*] type=purchase joined to domains[].domain, date <= {end.isoformat()}"))
        vals.append(file_value(
            f"spent_{wid}", f"Spent, week of {w.isoformat()}", spent, "cents",
            "data/state.json", f"sum of -ledger[*].amount_cents, type in purchase/renewal/cost, date <= {end.isoformat()}"))
    return weeks, vals


# ---------- pricing.md ----------

def load_pricing(repo):
    """Parse the 'Today' table. Returns (prices {domain: (dollars, line)}, status)."""
    p = Path(repo) / "docs/internal/pricing.md"
    try:
        lines = p.read_text().splitlines()
    except OSError:
        return {}, "missing"
    prices, in_sec = {}, False
    for n, line in enumerate(lines, 1):
        if line.startswith("## "):
            in_sec = line.startswith("## Today (Afternic")
            continue
        if not in_sec or not line.startswith("|"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) != 2:
            continue
        m = re.fullmatch(r"\$([\d,]+)", cells[1])
        if not m:
            continue
        for name in cells[0].split(","):
            m2 = re.match(r"\s*([a-z0-9-]+(?:\.[a-z0-9-]+)+)", name.strip())
            if m2:
                prices[m2.group(1)] = (int(m.group(1).replace(",", "")), n)
    return prices, ("real" if prices else "empty")


def listed_total(prices, state):
    """Listed value of owned domains that have a price. Returns value dict or None."""
    owned = {d["domain"] for d in state["domains"]} if state else set(prices)
    rows = {d: pl for d, pl in prices.items() if d in owned}
    if not rows:
        return None
    lines = sorted({n for _, n in rows.values()})
    return file_value("listed_value", "Listed value (Afternic, checked 27 Oct 2026)",
                      sum(p for p, _ in rows.values()), "dollars",
                      "docs/internal/pricing.md", "lines " + ", ".join(map(str, lines)) + " (Today table)")


# ---------- afternic views ----------

def load_views(repo):
    d, err = read_json(Path(repo) / "data/afternic-views.json")
    if d is None:
        return None, "missing"
    ls = d.get("listings") or []
    if not ls:
        return None, "empty"
    total = sum(int(x["views"]) for x in ls)
    return file_value("views_total", f"Afternic views (checked {d.get('checked_at', '?')})", total, "views",
                      "data/afternic-views.json", "sum of listings[*].views"), "real"


# ---------- git: commits per bot, requests ----------

def bot_group(author):
    a = author.lower()
    if "gavriel" in a:
        return "Gavriel"
    if "claude" in a:
        return "Claude"
    if a.startswith("dom"):
        return "DOM Architect"
    if a.startswith("buyer"):
        return "Buyer"
    if "dvir" in a:
        return "Dvir"
    return "Other"


def commits_by_week(repo, asof, nweeks=8):
    """Returns (weeks, values, status). weeks: last nweeks ISO week starts."""
    cmd = f"git log --since={WEEK0_SINCE} --format=%H|%ad|%an --date=short"
    out = git(repo, "log", f"--since={WEEK0_SINCE}", "--format=%H|%ad|%an", "--date=short")
    if out is None:
        return [], [], "missing"
    rows = [x.split("|", 2) for x in out.splitlines() if x.count("|") >= 2]
    if not rows:
        return [], [], "empty"
    weeks = [week_start(asof) - dt.timedelta(days=7 * k) for k in range(nweeks - 1, -1, -1)]
    shas = [r[0] for r in rows]
    rng = f"{shas[-1][:10]}..{shas[0][:10]}"
    counts = {}
    for _, d, a in rows:
        try:
            w = week_start(dt.date.fromisoformat(d))
        except ValueError:
            continue
        if w in weeks and w <= asof:
            counts[(w, bot_group(a))] = counts.get((w, bot_group(a)), 0) + 1
    vals = []
    for w in weeks:
        wid = week_id(w)
        tot = 0
        for g in BOT_ORDER:
            c = counts.get((w, g), 0)
            tot += c
            if c:
                vals.append(value(f"commits_{wid}_{g}", f"Commits, {g}, week of {w.isoformat()}", c, "commits",
                                  "git", "git log", f"{cmd}; author group {g}; commits {rng}"))
        vals.append(value(f"commits_{wid}_total", f"Commits, all authors, week of {w.isoformat()}", tot, "commits",
                          "git", "git log", f"{cmd}; commits {rng}"))
    for g in BOT_ORDER:
        c = sum(v for (w, gg), v in counts.items() if gg == g)
        if c:
            vals.append(value(f"commits_8w_{g}", f"Commits, {g}, last {nweeks} weeks", c, "commits",
                              "git", "git log", f"{cmd}; author group {g}; commits {rng}"))
    vals.append(value("commits_8w_total", f"Commits, last {nweeks} weeks", sum(counts.values()), "commits",
                      "git", "git log", f"{cmd}; commits {rng}"))
    return weeks, vals, "real"


def requests_filed(repo):
    d = Path(repo) / "docs/requests"
    if not d.is_dir():
        return None, "missing"
    n = sum(1 for p in d.iterdir() if p.is_file())
    v = value("requests_filed", "Requests filed", n, "files", "git", "docs/requests/",
              "count of top-level files in docs/requests (added by commit; git log --diff-filter=A)")
    return v, ("real" if n else "empty")


def load_shadow(repo, asof, ndays=11):
    """Returns (days, values, status). days: [(date, read, checked)]."""
    out = git(repo, "ls-tree", "--name-only", SHADOW, "runs/")
    if out is None:
        return [], [], "missing"
    names = sorted(x for x in out.splitlines() if re.fullmatch(r"runs/\d{4}-\d\d-\d\d\.json", x))
    names = [x for x in names if x[5:15] <= asof.isoformat()][-ndays:]
    days, vals = [], []
    for nm in names:
        raw = git(repo, "show", f"{SHADOW}:{nm}")
        try:
            d = json.loads(raw)
            files = d["files"]
            read = sum(f["counts"]["read"] for f in files.values())
            chk = sum(f["checked"] for f in files.values())
        except (TypeError, ValueError, KeyError):
            continue
        day = nm[5:15]
        days.append((day, read, chk))
        kinds = "+".join(sorted(files))
        vals.append(value(f"read_{day}", f"Names read, {day}", read, "names", "shadow-log",
                          f"shadow-log:{nm}", f"sum of files.<{kinds}>.counts.read"))
        vals.append(value(f"checked_{day}", f"Names checked, {day}", chk, "names", "shadow-log",
                          f"shadow-log:{nm}", f"sum of files.<{kinds}>.checked"))
    return days, vals, ("real" if days else "empty")


def load_avc(repo):
    rel = "docs/requests/assets/avc-sample-2026-12-04/raleigh-run-anon.json"
    d, err = read_json(Path(repo) / rel)
    if d is None:
        return [], "missing"
    ans = d.get("answers") or []
    if not ans:
        return [], "empty"
    engines = {a.get("provider") for a in ans}
    return [file_value("avc_answers", "AVC sample run: answers", len(ans), "answers", rel, "len(answers)"),
            file_value("avc_engines", "AVC sample run: AI engines", len(engines), "engines", rel,
                       "distinct answers[].provider")], "real"
