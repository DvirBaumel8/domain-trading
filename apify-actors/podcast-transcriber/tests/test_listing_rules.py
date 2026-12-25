"""U-28 to U-30 for this Actor (the repo-wide tests in apify-actors/tests cover the shared listing rules too)."""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FREE_LINE = ("- Runs on the Apify free plan are capped to **15 audio minutes** per run in total. This limit is set by the Actor "
             "developer, not by Apify, because the speech-to-text step has a real cost to the author. The cap and the reason are "
             "shown in the run status message.")


def load(rel):
    return json.loads((ROOT / ".actor" / rel).read_text())


def test_u28_listing_text_lengths_and_first_screen():
    a = load("actor.json")
    assert (len(a["title"]), len(a["seoTitle"]), len(a["seoDescription"])) == (53, 57, 141)
    text = (ROOT / "README.md").read_text()
    first = text.split("\n## ", 1)[0]
    assert len(first.strip().splitlines()) == 16


def test_u28_listing_leads_with_files_and_hides_the_deploy_notes():
    text, a = (ROOT / "README.md").read_text(), load("actor.json")
    assert text.count(FREE_LINE) == 1 and "Deploying from the repo" not in text and "@assemblyaiApiKey" not in text
    assert "summary" not in a["description"].lower()  # not in the headline until a live run proves the summary key is set
    assert load("input_schema.json")["properties"]["addOns"]["prefill"] == []


def test_u28_schemas():
    i = load("input_schema.json")
    assert set(i["required"]) == {"sources", "confirmRights"}
    rights = i["properties"]["confirmRights"]
    assert "prefill" not in rights and rights.get("default") is not True  # never pre-ticked
    assert "15 audio minutes" in i["description"]
    assert i["properties"]["sources"]["editor"] == "stringList"
    d = load("dataset_schema.json")["fields"]
    assert set(d["required"]) == {"source", "status"}
    assert load("output_schema.json")["properties"]["results"]
    a = load("actor.json")
    assert a["minMemoryMbytes"] == 512 and a["defaultRunOptions"] == {"memoryMbytes": 1024, "timeoutSecs": 7200}
    assert a["maxMemoryMbytes"] == 4096


def test_u30_dockerfile():
    d = (ROOT / "Dockerfile").read_text()
    assert d.startswith("FROM apify/actor-python:3.13")
    assert re.search(r"apt-get install[^\n]*\bffmpeg\b", d) and "ffprobe -version" in d
    assert d.index("USER root") < d.index("ffmpeg") < d.index("USER myuser")
    assert "compileall -q src/" in d
    assert "pillow" not in (ROOT / "requirements.txt").read_text().lower()


def test_version_and_changelog():
    assert load("actor.json")["version"] == "0.1"
    assert "## 0.1.0" in (ROOT / "CHANGELOG.md").read_text()


def test_actor_json_declares_env_names_without_values_or_secrets():
    a = load("actor.json")
    env = a["environmentVariables"]
    assert env == {
        "ASSEMBLYAI_API_KEY": "@assemblyaiApiKey",
        "STT_ENGINE_ORDER": "",
        "OPERATOR_USER_IDS": "",
    }
    raw = (ROOT / ".actor" / "actor.json").read_text()
    assert not re.search(r"AIza|sk-[A-Za-z0-9]|gsk_|[0-9a-f]{32}|[A-Za-z0-9_-]{40,}", raw)
    assert raw.count("@") == 1
