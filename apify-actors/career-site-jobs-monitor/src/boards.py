"""The two public job boards this Actor reads: which board a line names, and one plain job shape for both. No network here except `fetch`."""
from __future__ import annotations

import re
from datetime import datetime, timezone
from urllib.parse import quote, urlsplit

from .polite import FetchError, request

GREENHOUSE = "https://boards-api.greenhouse.io/v1/boards/{}/jobs"
GREENHOUSE_DEPARTMENTS = "https://boards-api.greenhouse.io/v1/boards/{}/departments"
LEVER = "https://api.lever.co/v0/postings/{}?mode=json"
HOSTS = {"boards.greenhouse.io": "greenhouse", "job-boards.greenhouse.io": "greenhouse", "jobs.lever.co": "lever"}
TOKEN = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,99}")


class BoardError(Exception):
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code, self.message = code, message


def parse_company(line) -> tuple[str | None, str] | None:
    """(source or None when it must be found out, board name), or None when the line names no supported board."""
    text = str(line or "").strip()
    m = re.fullmatch(r"(greenhouse|lever)\s*:\s*(\S+)", text, re.I)
    if m:
        source, name = m.group(1).lower(), m.group(2)
    elif "/" in text or "://" in text:
        parts = urlsplit(text if "://" in text else "https://" + text)
        source = HOSTS.get((parts.hostname or "").lower())
        path = [p for p in parts.path.split("/") if p]
        if not source or not path or path[0] == "embed":
            return None
        name = path[0]
    else:
        source, name = None, text
    if not TOKEN.fullmatch(name):
        return None
    return source, name.lower() if source != "lever" else name


def _iso(value) -> str | None:
    """Any time the boards send (ISO text with an offset, or milliseconds) as UTC ISO 8601."""
    try:
        d = datetime.fromtimestamp(value / 1000, timezone.utc) if isinstance(value, (int, float)) else datetime.fromisoformat(value)
        return d.astimezone(timezone.utc).isoformat(timespec="seconds")
    except (TypeError, ValueError, OverflowError, OSError):
        return None


def _text(value) -> str | None:
    return value.strip() or None if isinstance(value, str) else None


def greenhouse_job(j: dict) -> dict:
    location = _text((j.get("location") or {}).get("name"))
    return {"jobId": str(j["id"]), "title": _text(j.get("title")), "companyName": _text(j.get("company_name")), "department": None,
            "location": location, "workplaceType": "remote" if location and re.search(r"\bremote\b", location, re.I) else None,
            "employmentType": None, "salaryMin": None, "salaryMax": None, "salaryCurrency": None, "salaryInterval": None,
            "publishedAt": _iso(j.get("first_published")), "updatedAt": _iso(j.get("updated_at")), "url": _text(j.get("absolute_url"))}


def lever_job(j: dict) -> dict:
    c, pay = j.get("categories") or {}, j.get("salaryRange") or {}
    workplace = _text(j.get("workplaceType"))
    return {"jobId": str(j["id"]), "title": _text(j.get("text")), "companyName": None, "department": _text(c.get("department")) or _text(c.get("team")),
            "location": "; ".join(x for x in c.get("allLocations") or [] if isinstance(x, str)) or _text(c.get("location")),
            "workplaceType": None if workplace == "unspecified" else workplace, "employmentType": _text(c.get("commitment")),
            "salaryMin": pay.get("min"), "salaryMax": pay.get("max"), "salaryCurrency": _text(pay.get("currency")), "salaryInterval": _text(pay.get("interval")),
            "publishedAt": _iso(j.get("createdAt")), "updatedAt": None, "url": _text(j.get("hostedUrl"))}


async def _json(client, url, limiter, sleep):
    try:
        r = await request(client, "GET", url, limiter=limiter, sleep=sleep, timeout=60)
    except FetchError as e:
        raise BoardError("network_error", f"The job board could not be reached ({e}).") from None
    if r.status_code == 404:
        raise BoardError("board_not_found", "No public job board with this name.")
    if r.status_code != 200:
        raise BoardError("board_http_error", f"The job board answered HTTP {r.status_code}.")
    try:
        return r.json()
    except ValueError:
        raise BoardError("bad_answer", "The job board sent an answer that could not be read.") from None


async def fetch(client, source: str, name: str, limiter, sleep) -> list[dict]:
    """Every open job of one board. Anything unclear raises: a half-read board must never look like closed jobs."""
    template = GREENHOUSE if source == "greenhouse" else LEVER
    data = await _json(client, template.format(quote(name, safe="")), limiter, sleep)
    raw = data.get("jobs") if source == "greenhouse" and isinstance(data, dict) else data
    try:
        if not isinstance(raw, list):
            raise ValueError
        if source == "greenhouse" and (data.get("meta") or {}).get("total", len(raw)) != len(raw):
            raise ValueError
        jobs = [(greenhouse_job if source == "greenhouse" else lever_job)(j) for j in raw]
    except (KeyError, TypeError, AttributeError, ValueError):
        raise BoardError("bad_answer", "The job board sent an answer that could not be read.") from None
    return list({j["jobId"]: j for j in jobs}.values())


async def greenhouse_departments(client, name: str, limiter, sleep) -> dict[str, str]:
    """Job id to department name; empty when the board does not answer (the department is then null)."""
    try:
        data = await _json(client, GREENHOUSE_DEPARTMENTS.format(quote(name, safe="")), limiter, sleep)
        return {str(j["id"]): d["name"] for d in data["departments"] for j in d.get("jobs") or [] if d.get("name") != "No Department"}
    except (BoardError, KeyError, TypeError, AttributeError):
        return {}
