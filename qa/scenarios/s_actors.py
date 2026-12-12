"""All 12 Apify actors, run locally (python -m src, local storage in $QA_STATE/actors/<name>) against the fake server."""
import os, sys
import pytest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from actor_inputs import ACTORS
from run_actor import run_actor
from conftest import fake_count, fake_calls


@pytest.mark.parametrize("name", sorted(ACTORS))
def test_actor_run(name, request):
    spec = ACTORS[name]
    n0 = fake_count()
    r = run_actor(name, spec["input"], timeout=180)
    request.node.user_properties.append(("note", "%ss, %d rows" % (r["seconds"], len(r["items"]))))
    tail = r["out"][-600:].replace("\n", " ")
    assert r["returncode"] == 0, "exit %s: %s" % (r["returncode"], tail)
    assert len(r["items"]) >= spec["min_items"], "only %d rows (want %d): %s" % (len(r["items"]), spec["min_items"], tail)
    assert "Traceback" not in r["out"], tail
    assert fake_count() >= n0       # (fake calls are recorded for the would-have-cost report)
