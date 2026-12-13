"""Referral tags (?ref=): one sanitizer, the page-hit log, and the helpers the weekly count uses.
Stdlib only. A ref is never a file name, path, header or unescaped HTML."""
import datetime, re, urllib.parse
import _libpath  # noqa: F401
import opslog

_OK = re.compile(r"[A-Za-z0-9._-]{1,32}")
MAX_PATH = 80
HITS_FILE = "ref-hits.jsonl"


def clean_ref(value):
    """Normalized ref, or "" if invalid. Invalid input is dropped, never repaired."""
    if not isinstance(value, str):
        return ""
    v = value.strip()
    # validate the ASCII form first, then lowercase (so e.g. the Kelvin sign cannot become "k")
    return v.lower() if _OK.fullmatch(v) else ""


def ref_from_target(target):
    """First ref= value of a request target's query string, sanitized ("" if none/invalid)."""
    q = urllib.parse.urlsplit(target).query
    vals = urllib.parse.parse_qs(q, keep_blank_values=True, max_num_fields=50).get("ref")
    return clean_ref(vals[0]) if vals else ""


def hit_path(file_path, root):
    """Public path of a served HTML file: /index.html -> /, else /name.html. "" if not usable."""
    rel = file_path[len(root):].replace("\\", "/").lstrip("/") if file_path.startswith(root) else ""
    if not rel.endswith(".html") or len(rel) + 1 > MAX_PATH:
        return ""
    return "/" if rel == "index.html" else "/" + rel


def record_page(target, path, data_dir, save_line):
    """Log one page hit for a PUBLIC path (already validated by the route) when the target carries a valid ref.
    Never raises. Stores {at, ref, path} only: no IP, user agent or headers."""
    try:
        ref = ref_from_target(target)
        if not ref or not path or len(path) > MAX_PATH or not path.startswith("/"):
            return False
        at = datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")
        import sys
        # durable copy: Render's free disk is wiped on sleep/redeploy, its log stream is not. Nothing but ref and path.
        print(f"ref_hit ref={ref} path={path}", file=sys.stderr, flush=True)
        save_line(data_dir.rstrip("/\\") + "/" + HITS_FILE, {"at": at, "ref": ref, "path": path})
        return True
    except Exception as e:
        import sys
        opslog.log("ref_hit_not_logged", "warning", error=type(e).__name__, message="ref hit not logged: " + type(e).__name__)
        return False


def record_hit(target, file_path, root, data_dir, save_line):
    """Static HTML file served from `root`: log a hit for its public path. Never raises."""
    return record_page(target, hit_path(file_path, root), data_dir, save_line)


# Campaign tags the page-view line (PV) accepts. e01..e99 plus the named tags below.
PV_TAGS = frozenset(("email-agency", "agency-x", "producthunt", "x", "x-agency", "x-pin", "yt-short", "video",
                     "reddit", "reddit-smb", "dir-taaft"))
_PV_E = re.compile(r"e(0[1-9]|[1-9][0-9])")
_PV_PATH = re.compile(r"/[A-Za-z0-9/._~%-]{0,79}")


def pv_ref(target):
    """First ?ref= of a request target if it is on the PV allowlist (lowercase), else "-". No stripping or repair."""
    try:
        vals = urllib.parse.parse_qs(urllib.parse.urlsplit(target).query, keep_blank_values=True,
                                     max_num_fields=50).get("ref")
        v = vals[0].lower() if vals and vals[0].isascii() else ""
        return v if (v in PV_TAGS or _PV_E.fullmatch(v)) else "-"
    except Exception:
        return "-"


def pv_line(target, now=None):
    """'PV <UTC time> <path> ref=<tag|->' for a request target, or "" if the path is not safe to print."""
    path = urllib.parse.urlsplit(target).path
    if not _PV_PATH.fullmatch(path):
        return ""
    at = (now or datetime.datetime.now(datetime.timezone.utc)).strftime("%Y-%m-%dT%H:%M:%SZ")
    return f"PV {at} {path} ref={pv_ref(target)}"
