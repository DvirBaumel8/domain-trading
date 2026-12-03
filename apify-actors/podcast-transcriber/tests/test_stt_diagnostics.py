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
