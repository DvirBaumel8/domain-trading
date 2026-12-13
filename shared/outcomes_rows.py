"""CR-OUTCOMES-P2 Part A: the `outcome/2` row, Python twin of `src/outcomes/schema2.ts` (stdlib only).

Each Python service that emits rows gets byte-equal copies of this file and `outcomes_dims.json` (a test compares them).
`tests/fixtures/outcomes/conformance.json` is the contract: both twins give the same verdict on every row.
Run `python3 shared/outcomes_rows.py FILE.json` to print the verdicts (true = passes) as one JSON list.
"""
import datetime
import json
import math
import os
import re
import sys

SCHEMA2 = "outcome/2"
LINES2 = ("avc", "r1", "ghl_tracker", "ghl_audit", "ghl_domain_health", "apify", "rapidapi", "domains", "x", "chrome")
WINDOWS2 = ("week", "48h", "7d")
SOURCES2 = ("stats", "outcomes_route", "apify_usage", "health_probe", "x_api", "x_manual", "shadow_log", "dom_finals", "own_ledger")
KEYS2 = ("schema", "week", "line", "metric", "window", "value", "source", "ref", "version", "dim")
OPTIONAL2 = ("ref", "version", "dim")
REF2_RE = re.compile(r"^x-[0-9]{5,25}\Z")
VERSION_RE = re.compile(r"^[a-z0-9][a-z0-9._-]{0,39}\Z")

with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "outcomes_dims.json"), encoding="utf-8") as _fh:
    _D = json.load(_fh)  # the dim lists, shared with the TS twin
ENGINES, REFUND_KINDS, HOLD_REASONS, RUN_FAIL = (tuple(_D[k]) for k in ("engine", "refund", "hold", "run_fail"))
TOOLS, DECILES, FINAL_KINDS, X_FORMATS = (tuple(_D[k]) for k in ("tool", "decile", "final_kind", "x_format"))

# A spec is (kind, dims): kind "count" (non-negative integer), "number" (non-negative), "int0to50" or a (lo, hi) range.
C = ("count", None)
S = ("number", None)
GHL = {"installs": C, "uninstalls": C, "active_locations_7d": C, "runs": C, "runs_failed": ("count", RUN_FAIL), "scans": C,
       "scans_uncharged_error": C, "spend_usd_cents": C, "log_errors": C}
TOOL = {m: ("count", TOOLS) for m in ("runs_outside", "runs_failed_outside", "runs_empty_outside", "rows_charged", "rows_not_charged_failed",
                                       "users_new", "users_returning", "store_views", "probe_ms", "probe_results")}
TOOL["probe_ok"] = ((0, 1), TOOLS)
METRICS2 = {
    "avc": {"visits": C, "free_checks": C, "free_checks_partial": C, "free_checks_empty": ("count", ENGINES), "free_to_ready_p50_s": S,
            "free_to_ready_p90_s": S, "checkout_clicks": C, "paid_orders": C, "reports_ready": C, "reports_blank_answers": ("count", ENGINES),
            "qa_holds": ("count", HOLD_REASONS), "refunds": ("count", REFUND_KINDS), "time_to_ready_p50_s": S, "time_to_ready_p90_s": S,
            "cost_usd_cents": C, "log_errors": C, "feedback_yes": C, "feedback_partly": C, "feedback_no": C},
    "r1": {"orders": C, "fields_right": C, "fields_differs": C, "fields_not_stated": C, "fields_could_not_tell": C, "actually_correct_clicks": C,
           "refunds": ("count", REFUND_KINDS), "cost_usd_cents": C, "log_errors": C},
    "ghl_tracker": GHL, "ghl_audit": GHL, "ghl_domain_health": GHL,
    "apify": TOOL, "rapidapi": TOOL,
    "domains": {"score_close_pairs": C, "rank_corr_final": ((-1, 1), None), "top_quartile_median_final_cents": C,
                "bottom_quartile_median_final_cents": C, "top_bucket_hit": ((0, 1), None), "decile_median_final_cents": ("count", DECILES),
                "finals_by_kind": ("count", FINAL_KINDS), "no_close_yet": C},
    "x": {"impressions": C, "likes": C, "reposts": C, "replies": C, "clicks": C, "format_score": ("number", X_FORMATS)},
    "chrome": {"listing_users": C, "listing_rating_x10": ("int0to50", None), "listing_reviews": C, "ref_visits": C},
}
ENUM_WORDS = {SCHEMA2, *LINES2, *WINDOWS2, *SOURCES2}
for _m in METRICS2.values():
    for _name, (_k, _dims) in _m.items():
        ENUM_WORDS.add(_name)
        ENUM_WORDS.update(_dims or ())

_F = re.ASCII
SHAPES = (
    ("email", re.compile(r'[^\s"@]+@[^\s"@]+\.[a-z]{2,}', _F | re.I)),
    ("ip", re.compile(r"(?<![\d.])\d{1,3}(?:\.\d{1,3}){3}(?![\d.])", _F)),
    ("ipv6", re.compile(r"\b[0-9a-f]{1,4}(?::[0-9a-f]{0,4}){3,}\b", _F | re.I)),
    ("phone", re.compile(r"\+?\d(?:[\s().-]?\d){9,}", _F)),
    ("order id", re.compile(r"\b(?:ord|order)[_-]?[a-z0-9]{6,}", _F | re.I)),
    ("ghl id", re.compile(r"\bghl[_-]?[a-z0-9]{4,}", _F | re.I)),
    ("token", re.compile(r"\b(?:sk|pk|ghp|gho|xox[a-z])[_-][A-Za-z0-9_-]{8,}|\b[A-Za-z0-9_-]{32,}\b|\bbearer\b", _F | re.I)),
)


def forbidden_shapes(text):
    """Names of the forbidden shapes found in a text (never the text itself)."""
    return [name for name, rx in SHAPES if rx.search(text)]


def _is_num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def _is_monday(s):
    if not isinstance(s, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", s, _F):
        return None
    try:
        return datetime.date.fromisoformat(s).weekday() == 0
    except ValueError:
        return None


def _value_problem(kind, v):
    if kind == "count":
        return None if float(v).is_integer() and v >= 0 else "a count must be a non-negative integer"
    if kind == "number":
        return None if v >= 0 else "value must not be negative"
    if kind == "int0to50":
        return None if float(v).is_integer() and 0 <= v <= 50 else "value is outside 0..50"
    lo, hi = kind
    return None if lo <= v <= hi else f"value is outside {lo}..{hi}"


def _js(v):
    """JSON text the way JavaScript's JSON.stringify writes this row's values."""
    return json.dumps(v, separators=(",", ":"), ensure_ascii=False)


def problems(r):
    """The problems of one `outcome/2` row, as short messages that never repeat a value. Empty = the row passes."""
    if not isinstance(r, dict):
        return ["row is not an object"]
    out = [f"field outside the schema: {re.sub(r'[^a-z_]', '?', k[:20], flags=re.I)}" for k in r if k not in KEYS2]
    out += [f"missing field: {k}" for k in KEYS2 if k not in OPTIONAL2 and k not in r]
    if out:
        return out
    if r["schema"] != SCHEMA2:
        out.append("schema is not outcome/2")
    monday = _is_monday(r["week"])
    if monday is None:
        out.append("week is not an ISO date")
    elif not monday:
        out.append("week is not a Monday")
    if not (isinstance(r["window"], str) and r["window"] in WINDOWS2):
        out.append("window is not allowed")
    if not (isinstance(r["source"], str) and r["source"] in SOURCES2):
        out.append("source is not allowed")
    ref, version, dim = r.get("ref"), r.get("version"), r.get("dim")
    if ref is not None and not (isinstance(ref, str) and REF2_RE.match(ref)):
        out.append("ref is not null or x-<id>")
    if version is not None and not (isinstance(version, str) and VERSION_RE.match(version)):
        out.append("version does not match the pattern")
    line = r["line"]
    metrics = METRICS2.get(line) if isinstance(line, str) else None
    if metrics is None:
        out.append("line is not allowed")
    metric = r["metric"]
    spec = metrics.get(metric) if metrics is not None and isinstance(metric, str) else None
    if metrics is not None and spec is None:
        out.append("metric is not allowed on this line")
    v = r["value"]
    finite = _is_num(v) and math.isfinite(v)
    if not finite:
        out.append("value is not a finite number")
    if spec is not None:
        kind, dims = spec
        if dim is not None and not (dims and isinstance(dim, str) and dim in dims):
            out.append("dim is not on this metric's list")
        if finite:
            p = _value_problem(kind, v)
            if p:
                out.append(p)
    blank = {k: ("" if isinstance(x, str) and x in ENUM_WORDS else x) for k, x in r.items()}
    blank.update(ref=None, value=0, version=None)
    out += [f"forbidden shape: {s}" for s in forbidden_shapes(_js(blank))]
    if isinstance(version, str):
        out += [f"forbidden shape in version: {s}" for s in forbidden_shapes(version) if s != "phone"]
    return out


if __name__ == "__main__":
    with open(sys.argv[1], encoding="utf-8") as fh:
        rows = [case["row"] for case in json.load(fh)["cases"]]
    print(json.dumps([not problems(row) for row in rows]))
