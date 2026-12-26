"""Offline tests: which board a line names, what counts as new or closed, and that a stopped or failed read loses nothing."""
import asyncio
import json
from datetime import datetime, timezone
from pathlib import Path

import httpx
import pytest

from src import boards, runner

ROOT = Path(__file__).resolve().parents[1]
FIELDS = json.loads((ROOT / ".actor" / "dataset_schema.json").read_text())["fields"]


def gh(i, title="Engineer", location="Berlin"):
    return {"id": i, "title": title, "company_name": "Acme", "location": {"name": location}, "absolute_url": f"https://job-boards.greenhouse.io/acme/jobs/{i}",
            "first_published": "2026-12-16T04:49:42-05:00", "updated_at": "2026-12-22T11:47:01-05:00"}


def lv(i, title="Engineer"):
    return {"id": i, "text": title, "createdAt": 1788199939703, "hostedUrl": f"https://jobs.lever.co/acme/{i}", "workplaceType": "hybrid",
            "description": "SECRET LONG TEXT", "categories": {"department": "R&D", "location": "Paris", "allLocations": ["Paris", "Rome"], "commitment": "Full time"},
            "salaryRange": {"min": 1, "max": 2.5, "currency": "EUR", "interval": "per-year-salary"}}


class World:
    """Two fake boards, a memory that outlives a run, and a charge limit."""

    def __init__(self):
        self.greenhouse, self.lever, self.memory, self.status, self.calls = {}, {}, {}, 200, []

    def answer(self, req):
        self.calls.append(str(req.url))
        if self.status != 200:
            return httpx.Response(self.status)
        name = req.url.path.split("/")[-2] if "greenhouse" in req.url.host else req.url.path.split("/")[-1]
        board = (self.greenhouse if "greenhouse" in req.url.host else self.lever).get(name)
        if board is None:
            return httpx.Response(404, json={"ok": False})
        if req.url.path.endswith("/departments"):
            return httpx.Response(200, json={"departments": [{"name": "Tech", "jobs": [{"id": j["id"]} for j in board]}, {"name": "No Department", "jobs": []}]})
        return httpx.Response(200, json={"jobs": board, "meta": {"total": len(board)}} if "greenhouse" in req.url.host else board)

    def run(self, companies=("greenhouse:acme",), limit=None, paying=True, **inp):
        rows, invalid, left = [], [], [limit]

        async def push(row, charge):
            assert set(row) == set(FIELDS["properties"])
            if not charge:
                rows.append(row)
                return True, False
            if left[0] == 0:
                return False, True
            rows.append(row)
            if left[0] is not None:
                left[0] -= 1
            return True, left[0] == 0

        async def nothing(*_):
            return None

        async def load(key):
            return json.loads(json.dumps(self.memory.get(key)))

        async def save(key, value):
            self.memory[key] = json.loads(json.dumps(value))

        async def set_invalid(lines):
            invalid.extend(lines)

        async def go():
            async with httpx.AsyncClient(transport=httpx.MockTransport(self.answer)) as client:
                return await runner.run({"companies": list(companies), **inp}, client=client, push=push, set_status=nothing, load=load, save=save,
                                        set_invalid=set_invalid, paying=paying, sleep=nothing, now=lambda: datetime(2026, 12, 27, tzinfo=timezone.utc))
        ok, msg = asyncio.run(go())
        return ok, msg, rows, invalid


def changes(rows):
    return sorted((r["change"], r["jobId"]) for r in rows)


@pytest.fixture
def w():
    world = World()
    world.greenhouse["acme"] = [gh(1), gh(2)]
    return world


@pytest.mark.parametrize("line,want", [
    ("https://job-boards.greenhouse.io/Acme/jobs/5?gh_src=x", ("greenhouse", "acme")), ("boards.greenhouse.io/acme", ("greenhouse", "acme")),
    ("https://jobs.lever.co/Acme/abc/apply", ("lever", "Acme")), ("Lever: acme", ("lever", "acme")), ("acme", (None, "acme")),
    ("https://boards.greenhouse.io/embed/job_board?for=acme", None), ("https://evil.example/acme", None), ("https://jobs.eu.lever.co/acme", None),
    ("a b", None), ("greenhouse:../x", None), ("", None), (None, None)])
def test_which_board_a_line_names(line, want):
    assert boards.parse_company(line) == want


def test_first_run_gives_all_then_only_changes(w):
    assert changes(w.run()[2]) == [("new", "1"), ("new", "2")]
    assert w.run()[2] == []
    w.greenhouse["acme"] = [gh(2), gh(3)]
    ok, msg, rows, _ = w.run()
    assert ok and changes(rows) == [("closed", "1"), ("new", "3")] and "1 new jobs, 1 closed jobs" in msg
    closed = next(r for r in rows if r["change"] == "closed")
    assert closed["title"] == "Engineer" and closed["department"] == "Tech" and closed["url"].endswith("/1") and closed["firstSeenAt"]
    assert w.run()[2] == []


def test_all_open_jobs_marks_what_is_new(w):
    w.run()
    w.greenhouse["acme"].append(gh(3))
    assert changes(w.run(output="all_open_jobs")[2]) == [("new", "3"), ("open", "1"), ("open", "2")]


@pytest.mark.parametrize("status,code", [(500, "board_http_error"), (404, "board_not_found"), (301, "board_http_error")])
def test_a_failed_read_never_closes_jobs(w, status, code):
    w.run()
    before = dict(w.memory)
    w.status = status
    ok, _m, rows, _ = w.run()
    assert not ok and [(r["change"], r["errorCode"]) for r in rows] == [("error", code)] and w.memory == before
    w.status = 200
    assert w.run()[2] == []


def test_a_half_answer_is_an_error(w):
    w.run()
    real = w.answer
    w.answer = lambda req: httpx.Response(200, json={"jobs": [gh(1)], "meta": {"total": 2}})
    assert [r["errorCode"] for r in w.run()[2]] == ["bad_answer"]
    w.answer = real
    assert w.run()[2] == []


def test_an_empty_board_closes_jobs_only_the_second_time(w):
    w.run()
    w.greenhouse["acme"] = []
    assert [r["errorCode"] for r in w.run()[2]] == ["board_empty_once"]
    assert changes(w.run()[2]) == [("closed", "1"), ("closed", "2")]
    w.greenhouse["acme"] = [gh(9)]
    w.run()
    w.greenhouse["acme"] = []
    assert [r["errorCode"] for r in w.run()[2]] == ["board_empty_once"]
    w.greenhouse["acme"] = [gh(9)]
    w.run()
    w.greenhouse["acme"] = []
    assert [r["errorCode"] for r in w.run()[2]] == ["board_empty_once"]  # a full board in between starts the count again


def test_the_maximum_charge_loses_nothing(w):
    w.greenhouse["acme"] = [gh(i) for i in range(5)]
    got = []
    for _ in range(3):
        ok, msg, rows, _ = w.run(limit=2)
        got += [r["jobId"] for r in rows]
    assert sorted(got) == list("01234")
    w.greenhouse["acme"] = []
    w.run()
    closed = w.run(limit=3)[2] + w.run(limit=3)[2]
    assert "maximum charge" in w.run(limit=0)[1] or len(closed) == 5


def test_filters_and_monitors_are_separate(w):
    w.greenhouse["acme"] = [gh(1, "Data Engineer", "Remote, Spain"), gh(2, "Cook", "Berlin")]
    assert changes(w.run(titleKeywords=["ENGINEER"], locationKeywords=["remote"])[2]) == [("new", "1")]
    assert changes(w.run()[2]) == [("new", "2")]  # a wider filter brings what was left out before
    names = [runner.store_name(x) for x in (None, "default", "Client A", "client-a", "לקוח", "x" * 90)]
    assert names[0] == names[1] and len(set(names)) == 5 and all(len(n) <= 63 and n.replace("-", "").isalnum() and n.isascii() for n in names)


def test_bare_name_tries_greenhouse_then_lever(w):
    w.lever["beta"] = [lv("a")]
    ok, _m, rows, _ = w.run(["beta", "acme"])
    assert ok and {(r["company"], r["source"]) for r in rows} == {("beta", "lever"), ("acme", "greenhouse")}
    r = next(r for r in rows if r["source"] == "lever")
    assert (r["department"], r["location"], r["workplaceType"], r["salaryMax"], r["publishedAt"][:10]) == ("R&D", "Paris; Rome", "hybrid", 2.5, "2026-08-31")
    assert "SECRET" not in json.dumps(rows) + json.dumps(w.memory)  # no job descriptions are kept or returned


def test_bad_lines_duplicates_and_no_company(w):
    ok, msg, rows, invalid = w.run(["greenhouse:acme", "https://boards.greenhouse.io/acme", "acme", "https://evil.example/x"])
    assert ok and len(rows) == 2 and invalid == ["https://evil.example/x"] and "INVALID_INPUTS" in msg
    assert w.run([])[0] is False and w.run(["a b"])[2] == []


def test_free_plan_reads_nothing(w):
    ok, msg, rows, _ = w.run(paying=False)
    assert ok and msg == runner.PAID_PLAN_MESSAGE and [r["errorCode"] for r in rows] == ["paid_plan_required"] and w.calls == [] and w.memory == {}


def test_rows_fit_the_declared_types(w):
    kinds = {"string": str, "null": type(None), "number": (int, float)}
    w.lever["beta"] = [lv("a")]
    for r in w.run(["greenhouse:acme", "lever:beta", "lever:none"])[2]:
        for k, v in r.items():
            t = FIELDS["properties"][k]["type"]
            assert isinstance(v, tuple(kinds[x] if isinstance(kinds[x], type) else float for x in ([t] if isinstance(t, str) else t)) + ((int,) if "number" in t else ())), (k, v)
