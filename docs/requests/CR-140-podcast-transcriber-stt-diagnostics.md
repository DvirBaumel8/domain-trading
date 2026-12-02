# CR-140: podcast-transcriber, say why speech-to-text failed (run log)

**Status:** filed 2 Dec 2026 by DOM Architect, from Gavriel's relay of Dvir's OK (2 Dec 17:47 IST): "investigate and stabilize two existing Apify actors; no new tools". Build on `main` (CLAUDE.md), one PR from a new `claude/` branch. Touches only `apify-actors/podcast-transcriber/src/engines.py`, `src/runner.py` (or `src/main.py`, your call) and the new test file. No price, pricing, publish, payout or Apify-setting change. Undo = revert. At most 2 review rounds.

## What happened (read-only, from the Apify API; times UTC)
The actor `UmFPTSBE8dWmESgmP` has 8 runs of ours; 4 FAILED, 4 SUCCEEDED. All 4 failures were on 28 Nov and were two different causes, both already fixed in the live build (latest = 0.1.4, 29 Nov):

| run | build | started | cause (from the run's own dataset rows) |
|---|---|---|---|
| `wwYfsX9mPOSdlMevQ` | 0.1.1 | 28 Nov 19:04 | `stt_failed`: "No speech-to-text engine is configured." |
| `q5P6T6xMGfxvyY4iz` | 0.1.1 | 28 Nov 19:08 | same |
| `pcOPvhmud07VBDAQb` | 0.1.1 | 28 Nov 19:09 | same |
| `BcuLMdpleGalgcR9t` | 0.1.2 | 28 Nov 19:11 | log: `chunk 0: assemblyai: HTTP 400; trying the next engine`, then `stt_failed` "Speech-to-text failed on every engine." |

1. **Runs 1-3: the speech-to-text key was not set on Apify.** `config.key()` reads `ASSEMBLYAI_API_KEY` from the environment (`src/config.py:32-33`). With no key, `engines.chain()` drops the engine (`src/engines.py:266-267`), the list is empty, and `runner.audio` raises `stt_failed` before any download (`src/runner.py:158-162`). The run log has no line about it; the only trace is the dataset message. The actor now has the secret variable set (Apify API: `ASSEMBLYAI_API_KEY`, `isSecret=true`, value hidden) and `actor.json` references it (`.actor/actor.json:15-17`, commit a1c4d176).
2. **Run 4: the key was set but AssemblyAI answered HTTP 400.** The request still sent the retired field `"speech_model": "universal"`; AssemblyAI now wants `"speech_models": ["universal-2"]`. Fixed in commit a1c4d176 (`src/engines.py:199`, build 0.1.3). The next 4 runs, all on 0.1.3/0.1.4, succeeded (including 2 NPR episodes with speaker labels).
3. **What is still weak, and is this CR:** the log said only `HTTP 400`. `_status()` (`src/engines.py:63-67`) throws the provider's reason away, so finding cause 2 took reading the code against AssemblyAI's docs. And cause 1 left no log line at all. The next outage of this kind should be one glance at the log.

The 2 `audio_not_found` rows in these runs are deliberate negative tests (`https://www.w3.org/does-not-exist-podcast-episode.mp3`), not a bug.

## What to build
1. **Provider reason in the error.** When an engine answers HTTP >= 400, `EngineError` keeps its text `"<engine>: HTTP <status>"` and appends `": <reason>"` when the body is JSON with an `error` string, or an `error.message` string. Collapse whitespace, cut to a total of at most 400 characters, and remove every configured key value (use `config.all_keys()`) from the text before it goes into the exception. A body that is not JSON, or has no such field, gives the old text. `transient` stays as it is. This covers Groq, AssemblyAI and Gemini, so do it once, in `_status`/`_post`.
2. **One log line per run naming the engines.** `engines.chain(..., log=...)` logs `speech-to-text engines: groq, assemblyai` (names only, in chain order). When the chain is empty it logs `speech-to-text engines: none (set GROQ_API_KEY, ASSEMBLYAI_API_KEY or GEMINI_API_KEY)`, listing the variable NAMES of `config.KEY_ENV` for the engines in the default order, never a value. `runner.audio` calls `deps.engines(...)` for every episode, so build the chain once per run (cache it on `Run`, per `speakers` value) so the line appears once, not once per episode.
3. Do not change any dataset message, the error codes, billing, or which engine is tried first.

## Tests (the contract)
New file `apify-actors/podcast-transcriber/tests/test_stt_diagnostics.py`. On `main` (472e7ce4), 5 of 7 fail and the other 2 pass (they guard against leaking a key and against non-JSON bodies). Verified locally on a copy of the actor folder with `apify>=4.3,<5`, `httpx`, `defusedxml`, `pytest`; the other 99 tests pass.

```python
"""Run-log diagnostics for speech-to-text failures (Dvir-approved stabilisation, 2 Dec 2026).

Evidence: runs BcuLMdpleGalgcR9t (log said only "assemblyai: HTTP 400") and wwYfsX9mPOSdlMevQ / q5P6T6xMGfxvyY4iz /
pcOPvhmud07VBDAQb (no log line at all, only the dataset message "No speech-to-text engine is configured")."""
import json

import httpx
import pytest

from helpers import CANARIES, Web, audio, deps, run
from src import engines
from src.engines import AssemblyAI, Groq
from src.runner import run as run_actor


def _post_error(cls, env, body, status, tmp_path, monkeypatch):
    monkeypatch.setenv(env, CANARIES[env])
    p = tmp_path / "c.mp3"
    p.write_bytes(b"x")

    def handler(req: httpx.Request) -> httpx.Response:
        if req.url.path == "/v2/upload":
            return httpx.Response(200, json={"upload_url": "https://cdn.assemblyai.com/upload/x"})
        return httpx.Response(status, json=body)
    eng = cls(httpx.AsyncClient(transport=httpx.MockTransport(handler)))
    with pytest.raises(engines.EngineError) as e:
        run(eng.transcribe(p, language=None, speakers=False, words=False))
    return e.value


def test_assemblyai_400_error_carries_the_providers_reason(tmp_path, monkeypatch):
    err = _post_error(AssemblyAI, "ASSEMBLYAI_API_KEY", {"error": "speech_model is deprecated, use speech_models"}, 400, tmp_path, monkeypatch)
    assert "HTTP 400" in str(err) and "speech_model is deprecated" in str(err)
    assert err.transient is False


def test_groq_401_error_carries_the_providers_reason(tmp_path, monkeypatch):
    err = _post_error(Groq, "GROQ_API_KEY", {"error": {"message": "Invalid API Key", "type": "invalid_request_error"}}, 401, tmp_path, monkeypatch)
    assert "HTTP 401" in str(err) and "Invalid API Key" in str(err)


def test_provider_reason_never_leaks_the_key_and_is_short(tmp_path, monkeypatch):
    body = {"error": f"bad key {CANARIES['ASSEMBLYAI_API_KEY']} " + "x" * 5000}
    err = _post_error(AssemblyAI, "ASSEMBLYAI_API_KEY", body, 400, tmp_path, monkeypatch)
    assert CANARIES["ASSEMBLYAI_API_KEY"] not in str(err)
    assert len(str(err)) <= 400


def test_non_json_error_body_still_gives_the_status(tmp_path, monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", CANARIES["GROQ_API_KEY"])
    p = tmp_path / "c.mp3"
    p.write_bytes(b"x")
    eng = Groq(httpx.AsyncClient(transport=httpx.MockTransport(lambda r: httpx.Response(400, content=b"<html>nope</html>"))))
    with pytest.raises(engines.EngineError) as e:
        run(eng.transcribe(p, language=None, speakers=False, words=False))
    assert "HTTP 400" in str(e.value)


def test_chain_logs_which_engines_are_enabled_by_name_only(monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", CANARIES["GROQ_API_KEY"])
    monkeypatch.setenv("ASSEMBLYAI_API_KEY", CANARIES["ASSEMBLYAI_API_KEY"])
    logs = []
    engines.chain(httpx.AsyncClient(), False, log=logs.append)
    line = [x for x in logs if "speech-to-text engines" in x]
    assert len(line) == 1 and "groq" in line[0] and "assemblyai" in line[0]
    assert all(c not in x for x in logs for c in CANARIES.values())


def test_chain_with_no_key_says_which_variables_are_missing():
    logs = []
    assert engines.chain(httpx.AsyncClient(), False, log=logs.append) == []
    line = [x for x in logs if "speech-to-text engines" in x]
    assert len(line) == 1 and "none" in line[0].lower()
    for name in ("GROQ_API_KEY", "ASSEMBLYAI_API_KEY", "GEMINI_API_KEY"):
        assert name in line[0]


def test_run_with_no_engine_logs_the_cause_once_per_run(tmp_path):
    web = Web()
    web.add("https://cdn.example.org/a.mp3", audio())
    web.add("https://cdn.example.org/b.mp3", audio())
    d, out = deps(web, tmp=tmp_path / "w")
    (tmp_path / "w").mkdir()
    d.engines = None  # the real chain, built from the (empty) environment
    ok, _ = run(run_actor({"confirmRights": True, "sources": ["https://cdn.example.org/a.mp3", "https://cdn.example.org/b.mp3"]}, d))
    assert not ok and [r["errorCode"] for r in out.rows] == ["stt_failed", "stt_failed"]
    assert len([x for x in out.logs if "speech-to-text engines" in x]) == 1
```

## Out of scope
No new engine, no retry change, no change to chunking, no change to what is charged. Not touching the Apify settings or the secret.

## DOM answer (2 Dec 2026): built by the `@claude` run for issue 173, not by DOM

Read and checked against `main`: the cause analysis holds, and the tests fit the code (`helpers.CANARIES`, `deps`, `Web`, `audio`, `run` exist; `config.all_keys()` and `config.KEY_ENV` exist). Dvir's account opened issue 173 a minute after this file, asking the `@claude` workflow for a PR from a `claude/` branch, and that run is already working. **DOM does not build a second copy on `main`**: two builds of the same files would clash. The branch rule in CLAUDE.md is set aside here because Dvir chose this route himself.

What comes next: review the PR against the Tests section, then Dvir merges it. `podcast-transcriber` is private, so a merge does not push anything to Apify. Getting the new log lines on Apify takes a manual `apify-push` run, and that needs Dvir's OK. No price, secret or setting changes.
