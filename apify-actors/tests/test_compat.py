"""Compatibility guard: baselines match the folders; breaking edits fail, additive and text edits pass. Offline."""
import importlib.util
import json
import shutil
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("apify_compat", ROOT / "tools" / "apify_compat.py")
compat = importlib.util.module_from_spec(spec)
spec.loader.exec_module(compat)
ACTORS = compat.actors()
A = "broken-link-auditor"


@pytest.mark.parametrize("name", ACTORS)
def test_baseline_exists_and_check_passes(name):
    assert (ROOT / "compat" / f"{name}.json").is_file()
    assert compat.check([name]) == []


def test_baseline_file_is_stable():
    for name in ACTORS:
        text = (ROOT / "compat" / f"{name}.json").read_text()
        assert text == json.dumps(compat.snapshot_data(name), indent=2, sort_keys=True) + "\n"


def test_no_network_imports():
    src = (ROOT / "tools" / "apify_compat.py").read_text()
    for mod in ("urllib", "http.client", "requests", "socket"):
        assert f"import {mod}" not in src and f"from {mod}" not in src


@pytest.fixture
def tmp(tmp_path, monkeypatch):
    (tmp_path / A).mkdir()
    shutil.copytree(ROOT / A / ".actor", tmp_path / A / ".actor")
    shutil.copytree(ROOT / A / "src", tmp_path / A / "src")
    shutil.copy(ROOT / A / "README.md", tmp_path / A / "README.md")
    (tmp_path / "compat").mkdir()
    shutil.copy(ROOT / "compat" / f"{A}.json", tmp_path / "compat")
    monkeypatch.setattr(compat, "ROOT", tmp_path)
    monkeypatch.setattr(compat, "COMPAT", tmp_path / "compat")
    return tmp_path / A


def _edit(path, fn):
    d = json.loads(path.read_text())
    fn(d)
    path.write_text(json.dumps(d, indent=2))


def _first_input(folder):
    d = json.loads((folder / ".actor" / "input_schema.json").read_text())
    k = next(k for k, v in d["properties"].items() if "default" in v)
    return k


def test_baseline_check_clean_in_copy(tmp):
    assert compat.check([A]) == []


def test_removed_input_fails(tmp):
    k = _first_input(tmp)
    _edit(tmp / ".actor" / "input_schema.json", lambda d: d["properties"].pop(k))
    assert any(f"{A}: input '{k}' removed" in e for e in compat.check([A]))


def test_retyped_input_fails(tmp):
    k = _first_input(tmp)
    _edit(tmp / ".actor" / "input_schema.json", lambda d: d["properties"][k].update(type="object"))
    assert any(f"input '{k}' type changed" in e for e in compat.check([A]))


def test_changed_default_fails(tmp):
    k = _first_input(tmp)
    _edit(tmp / ".actor" / "input_schema.json", lambda d: d["properties"][k].update(default="__changed__"))
    assert any(f"input '{k}' default changed" in e for e in compat.check([A]))


def test_new_required_without_default_fails(tmp):
    def f(d):
        d["properties"]["newThing"] = {"type": "string", "title": "x"}
        d.setdefault("required", []).append("newThing")
    _edit(tmp / ".actor" / "input_schema.json", f)
    assert any("input 'newThing' added to required" in e for e in compat.check([A]))


def test_removed_dataset_field_fails(tmp):
    _edit(tmp / ".actor" / "dataset_schema.json", lambda d: d["fields"]["properties"].pop("url"))
    assert any("dataset field 'url' removed" in e for e in compat.check([A]))


def test_renamed_charge_event_fails(tmp):
    f = tmp / "src" / "main.py"
    f.write_text(f.read_text().replace("charged_event_name='result'", "charged_event_name='row'"))
    assert any("charge event 'result' removed or renamed" in e for e in compat.check([A]))


def test_enum_losing_value_fails(tmp):
    d = json.loads((tmp / ".actor" / "input_schema.json").read_text())
    k = next((k for k, v in d["properties"].items() if v.get("enum")), None)
    if k is None:
        pytest.skip("no enum")
    _edit(tmp / ".actor" / "input_schema.json", lambda d: d["properties"][k]["enum"].pop())
    assert any(f"input '{k}' enum lost a value" in e for e in compat.check([A]))


def test_additive_and_text_changes_pass(tmp):
    def f(d):
        d["properties"]["extraOpt"] = {"type": "boolean", "default": False, "title": "x"}
        for v in d["properties"].values():
            v["title"] = "New text"
    _edit(tmp / ".actor" / "input_schema.json", f)
    _edit(tmp / ".actor" / "dataset_schema.json", lambda d: d["fields"]["properties"].update(newField={"type": "string"}))
    (tmp / "README.md").write_text("# edited\n")
    assert compat.check([A]) == []


def test_check_never_rewrites_baseline(tmp):
    before = (tmp.parent / "compat" / f"{A}.json").read_text()
    k = _first_input(tmp)
    _edit(tmp / ".actor" / "input_schema.json", lambda d: d["properties"].pop(k))
    compat.check([A])
    assert (tmp.parent / "compat" / f"{A}.json").read_text() == before


def test_cli_exit_codes(tmp):
    assert compat.main(["check", A]) == 0
    k = _first_input(tmp)
    _edit(tmp / ".actor" / "input_schema.json", lambda d: d["properties"].pop(k))
    assert compat.main(["check", A]) == 1
