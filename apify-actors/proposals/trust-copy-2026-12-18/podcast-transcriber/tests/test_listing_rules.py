"""U-28 to U-30 for this Actor (the repo-wide tests in apify-actors/tests cover the shared listing rules too)."""
import json
import os
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DRAFT = Path(os.environ.get("REPO_ROOT") or ROOT.parents[1]) / "docs" / "requests" / "podcast-transcriber" / "listing"
# CR-apify-trust-clarity-copy-pack-2026-12-18: the one addition to the bot draft is a sample output table on the first screen,
# with its label at the end of the first paragraph.
SAMPLE_LABEL = " Example rows (the first from a real run on a public-domain recording, the second illustrative):"
SAMPLE_TABLE_RE = r"\n\n\| episodeTitle \|[^\n]*\n(?:\|[^\n]*\n)+(?=\n\*\*Returns\*\*)"


def without_sample(readme):
    """The README as the bot draft wrote it: the sample label and table taken out (each must be there once)."""
    assert readme.count(SAMPLE_LABEL) == 1 and len(re.findall(SAMPLE_TABLE_RE, readme)) == 1
    return re.sub(SAMPLE_TABLE_RE, "\n", readme.replace(SAMPLE_LABEL, ""))


def load(rel):
    return json.loads((ROOT / ".actor" / rel).read_text())


def test_u28_listing_text_lengths_and_first_screen():
    a = load("actor.json")
    assert (len(a["title"]), len(a["seoTitle"]), len(a["seoDescription"])) == (55, 53, 140)
    text = (ROOT / "README.md").read_text()
    first = text.split("\n## ", 1)[0]
    assert len(first.strip().splitlines()) == 16  # 11 lines of the bot draft + the 5-line sample table
    assert len(without_sample(text).split("\n## ", 1)[0].strip().splitlines()) == 11


def test_u28_bot_drafts_copied_unchanged():
    if not DRAFT.exists():
        return
    draft = (DRAFT / "README.draft.md").read_text()
    readme = without_sample((ROOT / "README.md").read_text())
    # the draft ends with the Permissions section: the whole draft is required, in order, and the only
    # addition allowed is the "Deploying from the repo" section immediately above Permissions
    head, sep, perms = draft.rpartition("## Permissions")
    assert sep and readme.startswith(head) and readme.endswith(sep + perms)
    extra = readme[len(head) : len(readme) - len(sep + perms)]
    assert extra == "" or extra.startswith("## Deploying from the repo\n")
    assert extra.count("\n## ") == 0
    a = load("actor.json")
    for k, v in json.loads((DRAFT / "actor-text.json").read_text()).items():
        if k == "description":  # the draft is 414 characters; Apify takes at most 300, so DOM shortened it (told Gavriel)
            assert len(a[k]) <= 300
            continue
        assert a[k] == v, k
    prefill = {k: p["prefill"] for k, p in load("input_schema.json")["properties"].items() if "prefill" in p}
    assert prefill == json.loads((DRAFT / "example-input.json").read_text())


def test_u28_schemas():
    i = load("input_schema.json")
    assert set(i["required"]) == {"sources", "confirmRights"}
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
