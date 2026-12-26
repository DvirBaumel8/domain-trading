"""The run without the Apify SDK. The memory of a board holds only jobs that were delivered, so a run that stops early never loses a change."""
from __future__ import annotations

import asyncio
import hashlib
import logging
import re
from datetime import datetime, timezone

from . import boards
from .polite import HostLimiter

UA = "CareerSiteJobsMonitor/0.1 (Apify actor; polite)"
INTERVAL, CONCURRENCY = 1.0, 3  # Lever's robots.txt asks for one request a second
MAX_COMPANIES = 500
STORE_PREFIX = "career-jobs-"
PAID_PLAN_MESSAGE = "This Actor needs a paid Apify plan. No job board was read and nothing was charged."
JOB_FIELDS = ("title", "companyName", "department", "location", "workplaceType", "employmentType", "salaryMin", "salaryMax", "salaryCurrency",
              "salaryInterval", "publishedAt", "updatedAt", "url")


def store_name(monitor) -> str:
    """The named store of one monitor. Apify allows a-z, 0-9 and dashes, so a short hash keeps two odd names apart."""
    text = str(monitor or "").strip() or "default"
    slug = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")[:30].strip("-")
    return STORE_PREFIX + (slug if slug == text else f"{slug or 'm'}-{hashlib.sha256(text.encode()).hexdigest()[:8]}")


def words(value) -> list[str]:
    return [w.strip().lower() for w in value or [] if isinstance(w, str) and w.strip()]


def matches(job: dict, titles: list[str], locations: list[str]) -> bool:
    def hit(text, wanted):
        return not wanted or any(w in (text or "").lower() for w in wanted)
    return hit(job["title"], titles) and hit(f"{job['location'] or ''} {job['workplaceType'] or ''}", locations)


def row(change: str, company: str, source: str | None, job: dict | None = None, **extra) -> dict:
    return {"change": change, "company": company, "source": source, "jobId": (job or {}).get("jobId"), **{f: (job or {}).get(f) for f in JOB_FIELDS},
            "firstSeenAt": None, "checkedAt": extra.pop("at"), "errorCode": None, "errorMessage": None, **extra}


class Monitor:
    def __init__(self, inp: dict, *, client, push, load, save, sleep, limiter, now):
        self.client, self.push, self.load, self.save, self.sleep, self.limiter, self.now = client, push, load, save, sleep, limiter, now
        self.titles, self.locations = words(inp.get("titleKeywords")), words(inp.get("locationKeywords"))
        self.everything = inp.get("output") == "all_open_jobs"
        self.stop = False
        self.count = {"new": 0, "closed": 0, "open": 0, "error": 0}

    async def read(self, source, name):
        for s in [source] if source else ["greenhouse", "lever"]:
            try:
                return s, await boards.fetch(self.client, s, name, self.limiter, self.sleep)
            except boards.BoardError as e:
                if source or s == "lever" or e.code != "board_not_found":
                    raise
        raise AssertionError("unreachable")

    async def deliver(self, r: dict) -> bool:
        """True when the row is in the dataset. False = the user's maximum charge was reached before it."""
        if self.stop:
            return False
        delivered, limit = await self.push(r, True)
        self.stop = self.stop or limit
        if delivered:
            self.count[r["change"]] += 1
        return delivered

    async def company(self, source: str | None, name: str) -> None:
        if self.stop:
            return
        at = self.now().isoformat(timespec="seconds")
        try:
            source, jobs = await self.read(source, name)
        except boards.BoardError as e:
            self.count["error"] += 1
            await self.push(row("error", name, source, at=at, errorCode=e.code, errorMessage=e.message), False)
            return
        key = f"{source}-{name}"
        memory = await self.load(key) or {}
        known: dict[str, dict] = dict(memory.get("jobs") or {})
        if not jobs and known and not memory.get("emptyOnce"):
            # an empty answer may be a hiccup of the board: jobs count as closed only when the next run sees it empty too
            self.count["error"] += 1
            await self.push(row("error", name, source, at=at, errorCode="board_empty_once",
                                errorMessage="The board shows no jobs now, but had some before. If the next run sees the same, they are reported as closed."), False)
            await self.save(key, {"jobs": known, "emptyOnce": True})
            return
        on_board = {j["jobId"] for j in jobs}
        wanted = [j for j in jobs if matches(j, self.titles, self.locations)]
        out = [("open" if j["jobId"] in known else "new", j) for j in wanted if self.everything or j["jobId"] not in known]
        if source == "greenhouse" and out:
            departments = await boards.greenhouse_departments(self.client, name, self.limiter, self.sleep)
            for _, j in out:
                j["department"] = departments.get(j["jobId"])
        try:
            for job_id in [i for i in known if i not in on_board]:
                old = known[job_id]
                if not await self.deliver(row("closed", name, source, {**old, "jobId": job_id}, at=at, firstSeenAt=old.get("firstSeenAt"))):
                    return
                del known[job_id]
            for change, j in out:
                seen = known.get(j["jobId"], {}).get("firstSeenAt") or at
                if not await self.deliver(row(change, name, source, j, at=at, firstSeenAt=seen)):
                    return
                known[j["jobId"]] = {**{f: j[f] for f in JOB_FIELDS}, "firstSeenAt": seen}
        finally:
            await self.save(key, {"jobs": known})


async def run(inp: dict, *, client, push, set_status, load, save, set_invalid, paying=True, sleep=asyncio.sleep, limiter=None,
              now=lambda: datetime.now(timezone.utc)) -> tuple[bool, str]:
    """`push(row, charge)` answers (delivered, limit reached); `load(key)` and `save(key, value)` are the monitor's memory."""
    for noisy in ("httpx", "httpcore"):
        logging.getLogger(noisy).setLevel(logging.WARNING)
    companies, invalid = [], []
    for line in inp.get("companies") or []:
        parsed = boards.parse_company(line)
        if parsed:
            companies.append(parsed)
        elif str(line or "").strip():
            invalid.append(str(line)[:200])
    named = {n.lower() for s, n in companies if s}
    companies = [c for c in dict.fromkeys(companies) if c[0] or c[1].lower() not in named]  # a bare name next to its own link is one company
    if invalid:
        await set_invalid(invalid)
    if not companies:
        return False, "Add at least one company: a Greenhouse or Lever job board link, or the company's board name."
    if not paying:
        await push(row("error", companies[0][1], companies[0][0], at=now().isoformat(timespec="seconds"), errorCode="paid_plan_required",
                       errorMessage=PAID_PLAN_MESSAGE), False)
        return True, PAID_PLAN_MESSAGE
    left_out, companies = len(companies) - MAX_COMPANIES, companies[:MAX_COMPANIES]
    await set_status(f"Reading {len(companies)} job boards, one request a second.")
    m = Monitor(inp, client=client, push=push, load=load, save=save, sleep=sleep, limiter=limiter or HostLimiter(INTERVAL), now=now)
    sem = asyncio.Semaphore(CONCURRENCY)

    async def one(source, name):
        async with sem:
            await m.company(source, name)
    await asyncio.gather(*(one(*c) for c in companies))
    c = m.count
    msg = f"Done: {c['new']} new jobs, {c['closed']} closed jobs" + (f", {c['open']} still open" if m.everything else "") + f" at {len(companies)} companies."
    if c["error"]:
        msg += f" {c['error']} boards gave no usable answer (not charged)."
    if invalid:
        msg += f" {len(invalid)} lines were not a Greenhouse or Lever board (see INVALID_INPUTS)."
    if left_out > 0:
        msg += f" {left_out} companies over the limit of {MAX_COMPANIES} were not read."
    if m.stop:
        msg += " Stopped at your maximum charge; the next run delivers the rest."
    return c["error"] < len(companies), msg
