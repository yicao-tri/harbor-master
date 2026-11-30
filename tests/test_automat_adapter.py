"""AutoMat packaging contracts. Synthetic inputs here are test fixtures, not benchmark tasks."""
from __future__ import annotations

import hashlib
import importlib.util
import json
from pathlib import Path

import pytest
from harbor.models.task.config import TaskConfig

from harbor_master.tasks import adapter as hm_adapter
from harbor_master.tasks.model import digest_dir

ADAPTER_DIR = Path(__file__).resolve().parents[1] / "adapters" / "automat"
_spec = importlib.util.spec_from_file_location("automat_adapter_under_test", ADAPTER_DIR / "src/automat/adapter.py")
_module = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_module)
Adapter = _module.Adapter


def write(root: Path, relative: str, content: str) -> Path:
    path = root / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content)
    return path


@pytest.fixture
def source(tmp_path):
    root = tmp_path / "source"
    for claim_id in ("AUTOMAT-0002", "AUTOMAT-0001"):
        claim = root / "claims" / claim_id
        write(claim, "agent_view/claim.txt", f"Synthetic fixture {claim_id}: generate a result from input.csv.\n")
        write(claim, "agent_view/data/input.csv", "x,y\n1,2\n")
        write(claim, "reference/answer.txt", "HIDDEN_REFERENCE_SENTINEL\n")
        write(claim, "meta/provenance.json", "{}\n")
        write(claim, "meta/private.json", '{"secret":"HIDDEN_META_SENTINEL"}\n')
    return root


def generate(source: Path, tmp_path: Path, **kwargs) -> Path:
    output = tmp_path / "generated"
    Adapter(output, source, **kwargs).run()
    return output


def overlay(root: Path, claim_id="AUTOMAT-0001") -> Path:
    target = root / claim_id
    write(target, "task.toml", 'schema_version = "1.4"\n[task]\nname = "fixtures/diagnostic"\n')
    write(target, "instruction.md", "Synthetic integration diagnostic; no upstream parity claim.\n")
    write(target, "environment/Dockerfile", "FROM python:3.12-slim\nCOPY agent_view /app/agent_view\n")
    write(target, "tests/test.sh", "#!/bin/sh\nexit 2\n")
    write(target, "tests/reference/answer.txt", "HIDDEN_OVERLAY_REFERENCE\n")
    return target


def test_deterministic_generation_and_harbor_task_schema(source, tmp_path):
    first = generate(source, tmp_path / "first")
    second = generate(source, tmp_path / "second")
    assert digest_dir(first) == digest_dir(second)
    assert sorted(p.name for p in first.iterdir() if p.is_dir()) == ["automat-0001", "automat-0002"]
    assert hm_adapter.structure(ADAPTER_DIR) == []
    assert hm_adapter.inspect(first, expected=2)[0] == []
    for task in (p for p in first.iterdir() if p.is_dir()):
        config = TaskConfig.model_validate_toml((task / "task.toml").read_text())
        assert config.metadata["production_ready"] is False
        assert config.metadata["evaluation_status"] == "blocked-evaluator-unavailable"
        manifest = json.loads((task / "adaptation.json").read_text())
        assert manifest["upstream_parity_established"] is False
        assert manifest["evaluation_status"] == "blocked-evaluator-unavailable"
        for relative, expected_hash in manifest["agent_view_sha256"].items():
            assert hashlib.sha256((task / "environment/agent_view" / relative).read_bytes()).hexdigest() == expected_hash


def test_only_original_agent_view_is_exposed(source, tmp_path):
    before = digest_dir(source)
    output = generate(source, tmp_path)
    assert digest_dir(source) == before
    for task in (p for p in output.iterdir() if p.is_dir()):
        context = task / "environment"
        blob = b"\n".join(p.read_bytes() for p in context.rglob("*") if p.is_file())
        assert b"HIDDEN_REFERENCE_SENTINEL" not in blob
        assert b"HIDDEN_META_SENTINEL" not in blob
        assert not (context / "reference").exists()
        assert not (context / "meta").exists()
        assert list((task / "solution").iterdir()) == []
        original = source / "claims" / task.name.upper() / "agent_view/claim.txt"
        assert original.read_text() in (task / "instruction.md").read_text()


def test_selection_limit_and_preservation_of_unselected_outputs(source, tmp_path):
    output = generate(source, tmp_path, task_ids=["automat-0002"])
    assert [p.name for p in output.iterdir() if p.is_dir()] == ["automat-0002"]
    saved = digest_dir(output / "automat-0002")
    Adapter(output, source, limit=1).run()
    assert digest_dir(output / "automat-0002") == saved
    assert (output / "automat-0001").is_dir()
    with pytest.raises(FileExistsError):
        Adapter(output, source, task_ids=["AUTOMAT-0001"]).run()
    Adapter(output, source, overwrite=True).run()
    assert digest_dir(output / "automat-0002") == saved


@pytest.mark.parametrize("task_id", ["AUTOMAT-9999", "../AUTOMAT-0001", "/tmp/escape", "AUTOMAT-0001/../../escape"])
def test_unknown_and_unsafe_selected_ids_are_rejected_before_writes(source, tmp_path, task_id):
    output = tmp_path / "generated"
    with pytest.raises(ValueError, match="Unknown task IDs"):
        Adapter(output, source, task_ids=["AUTOMAT-0001", task_id]).run()
    assert not output.exists()


@pytest.mark.parametrize("layout", ["collection", "single"])
def test_supported_source_layouts(source, tmp_path, layout):
    chosen = source / "claims"
    if layout == "single":
        chosen /= "AUTOMAT-0001"
    output = generate(chosen, tmp_path)
    assert len([p for p in output.iterdir() if p.is_dir()]) == (1 if layout == "single" else 2)


@pytest.mark.parametrize("destination", ["inside", "same", "ancestor"])
def test_overlapping_paths_are_rejected(source, tmp_path, destination):
    output = {"inside": source / "out", "same": source, "ancestor": source.parent}[destination]
    original = digest_dir(source)
    with pytest.raises(ValueError, match="overlap"):
        Adapter(output, source, overwrite=True).run()
    assert digest_dir(source) == original


@pytest.mark.parametrize("location", ["claim", "agent_view", "agent_file", "agent_nested_dir", "output_task"])
def test_source_and_output_symlinks_are_rejected(source, tmp_path, location):
    claim = source / "claims/AUTOMAT-0001"
    external = tmp_path / "external"
    external.mkdir()
    write(external, "claim.txt", "External data must not be copied.\n")
    output = tmp_path / "generated"
    if location == "claim":
        moved = source / "claims/hidden-claim"
        claim.rename(moved)
        claim.symlink_to(moved, target_is_directory=True)
    elif location == "agent_view":
        original = claim / "agent_view"
        original.rename(claim / "hidden-view")
        original.symlink_to(external, target_is_directory=True)
    elif location == "agent_file":
        (claim / "agent_view/escape.txt").symlink_to(external / "claim.txt")
    elif location == "agent_nested_dir":
        (claim / "agent_view/escape").symlink_to(external, target_is_directory=True)
    else:
        output.mkdir()
        (output / "automat-0001").symlink_to(external, target_is_directory=True)
    with pytest.raises(ValueError, match="[Ss]ymlink|[Ll]inks"):
        Adapter(output, source, task_ids=["AUTOMAT-0001"], overwrite=True).run()
    assert (external / "claim.txt").read_text() == "External data must not be copied.\n"


def test_diagnostic_overlay_is_detected_hashed_and_not_called_parity(source, tmp_path):
    overlays = tmp_path / "overrides"
    curated = overlay(overlays)
    output = generate(source, tmp_path, task_ids=["AUTOMAT-0001"], overrides_dir=overlays)
    task = output / "automat-0001"
    TaskConfig.model_validate_toml((task / "task.toml").read_text())
    manifest = json.loads((task / "adaptation.json").read_text())
    assert manifest["evaluation_status"] == "curated-diagnostic-overlay"
    assert manifest["upstream_parity_established"] is False
    assert manifest["overlay_sha256"] == {
        p.relative_to(curated).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
        for p in curated.rglob("*") if p.is_file()
    }
    assert (task / "tests/reference/answer.txt").read_text() == "HIDDEN_OVERLAY_REFERENCE\n"
    assert b"HIDDEN_OVERLAY_REFERENCE" not in b"".join(
        p.read_bytes() for p in (task / "environment").rglob("*") if p.is_file()
    )


@pytest.mark.parametrize("defect", ["missing_verifier", "unexpected_root", "file_link", "root_link"])
def test_invalid_overlays_fail_before_writes(source, tmp_path, defect):
    overlays = tmp_path / "overrides"
    curated = overlay(overlays)
    if defect == "missing_verifier":
        (curated / "tests/test.sh").unlink()
    elif defect == "unexpected_root":
        write(curated, "outside.txt", "not an accepted overlay path")
    elif defect == "file_link":
        (curated / "tests/reference/link").symlink_to(source / "claims/AUTOMAT-0001/reference/answer.txt")
    else:
        moved = overlays / "hidden"
        curated.rename(moved)
        curated.symlink_to(moved, target_is_directory=True)
    output = tmp_path / "generated"
    with pytest.raises(ValueError):
        Adapter(output, source, overrides_dir=overlays).run()
    assert not output.exists()


def test_zero_and_negative_limits(source, tmp_path):
    output = generate(source, tmp_path, limit=0)
    assert not output.exists() or not any(p.is_dir() for p in output.iterdir())
    with pytest.raises(ValueError, match="nonnegative"):
        Adapter(tmp_path / "bad", source, limit=-1).run()


def test_python_cache_files_are_not_packaged_or_hashed(source, tmp_path):
    visible = source / "claims/AUTOMAT-0001/agent_view"
    write(visible, "__pycache__/module.cpython-314.pyc", "local bytecode cache")
    write(visible, "script.pyc", "local bytecode cache")
    write(visible, "script.pyo", "local bytecode cache")
    output = generate(source, tmp_path, task_ids=["AUTOMAT-0001"])
    task = output / "automat-0001"
    actual = {p.relative_to(task / "environment/agent_view").as_posix()
              for p in (task / "environment/agent_view").rglob("*") if p.is_file()}
    assert actual == {"claim.txt", "data/input.csv"}
    manifest = json.loads((task / "adaptation.json").read_text())
    assert set(manifest["agent_view_sha256"]) == actual


def test_incomplete_claims_are_inventory_exclusions_not_fake_tasks(source, tmp_path):
    (source / "claims/AUTOMAT-0002/meta/provenance.json").unlink()
    output = generate(source, tmp_path)
    assert sorted(p.name for p in output.iterdir() if p.is_dir()) == ["automat-0001"]
    inventory = json.loads((output / "adaptation-inventory.json").read_text())
    assert inventory["selected_claim_ids"] == ["AUTOMAT-0001"]
    assert inventory["complete_claim_count_before_limit"] == 1
    assert inventory["excluded_incomplete_claims"] == [
        {"claim_id": "AUTOMAT-0002", "reason": "missing meta/provenance.json"}
    ]
    with pytest.raises(ValueError, match="Incomplete task AUTOMAT-0002.*provenance"):
        Adapter(tmp_path / "explicit", source, task_ids=["AUTOMAT-0002"]).run()
    assert not (tmp_path / "explicit").exists()


def test_contradictory_provenance_identity_is_not_adapted(source, tmp_path):
    write(source / "claims/AUTOMAT-0001", "meta/provenance.json", '{"problem_id":"AUTOMAT-9999"}\n')
    with pytest.raises(ValueError, match="[Ii]ncomplete|[Pp]rovenance|[Ii]dentity|problem_id"):
        Adapter(tmp_path / "generated", source, task_ids=["AUTOMAT-0001"]).run()
