import inspect
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src import runner  # noqa: E402


def test_run_timeout_at_least_300s_and_memory_unchanged():
    opts = json.loads((ROOT / '.actor' / 'actor.json').read_text())['defaultRunOptions']
    assert opts['timeoutSecs'] >= 300
    assert opts['memoryMbytes'] == 256


def test_per_domain_timeout_at_least_300s():
    assert inspect.signature(runner.run).parameters['per_domain_timeout'].default >= 300
