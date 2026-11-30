"""Development diagnostics may run directly, but never become accepted tasks."""
import json
from pathlib import Path

import pytest

from harbor_master.tasks.intake import CurationIneligible, load_benchmark, load_task


def task_at(root, metadata=''):
    task = root / 'task'
    task.mkdir()
    (task / 'task.toml').write_text('[task]\nname="test/task"\n[metadata]\n' + metadata)
    (task / 'instruction.md').write_text('A diagnostic task.\n')
    return task


@pytest.mark.parametrize('metadata', [
    'production_ready=false\n', 'curation_eligible=false\n',
    'evaluation_status="blocked-evaluator-unavailable"\n',
    'evaluation_status="curated-diagnostic-overlay"\n',
])
def test_explicit_development_restrictions_block_formal_intake_only(tmp_path, metadata):
    path = task_at(tmp_path, metadata)
    assert load_task(path, 'test').name == 'task'  # inspection remains possible
    with pytest.raises(CurationIneligible, match='not eligible for formal curation'):
        load_benchmark(tmp_path, 'test')


@pytest.mark.parametrize('status', ['blocked-evaluator-unavailable', 'curated-diagnostic-overlay'])
def test_adaptation_marker_blocks_even_if_metadata_claims_eligibility(tmp_path, status):
    path = task_at(tmp_path, 'production_ready=true\ncuration_eligible=true\n')
    (path / 'adaptation.json').write_text(json.dumps({'evaluation_status': status}))
    with pytest.raises(CurationIneligible, match='adaptation.evaluation_status'):
        load_benchmark(tmp_path, 'test')


@pytest.mark.parametrize('marker', ['{broken', '[]', '{"curation_eligible": false}'])
def test_invalid_or_explicitly_ineligible_adaptation_fails_closed(tmp_path, marker):
    path = task_at(tmp_path)
    (path / 'adaptation.json').write_text(marker)
    with pytest.raises(CurationIneligible):
        load_benchmark(tmp_path, 'test')


def test_existing_tasks_without_restrictions_unchanged(tmp_path):
    path = task_at(tmp_path, 'field="materials"\n')
    (path / 'adaptation.json').write_text('{"source": "unrelated valid metadata"}')
    assert len(load_benchmark(tmp_path, 'test')) == 1


async def test_engine_refuses_before_published_result_or_model_calls(session, monkeypatch):
    from harbor_master.engine import shared
    bench = session.benches['demo-bench']
    task = sorted(bench.path.iterdir())[0]
    with (task / 'task.toml').open('a') as f:
        f.write('production_ready=false\n')
    async def unexpected(*args, **kwargs):
        raise AssertionError('Blocked diagnostic must not reach model-backed stages')
    monkeypatch.setattr(shared, 'reported_results', unexpected)
    await shared._run_shared(session, bench)
    assert bench.skip == 'curation_ineligible'
    assert bench.tasks == []
    assert not any(e['type'] == 'submission' for e in session.ledger.events)


def test_accept_verdict_rechecks_disk_before_writing_ledger(session):
    path = sorted(session.benches['demo-bench'].path.iterdir())[0]
    task = load_task(path, 'demo-bench')
    session.ready.append(task)
    before = len(session.ledger.events)
    # Eligibility may change after the report or be missing from cached Task.meta.
    (path / 'adaptation.json').write_text('{"evaluation_status":"curated-diagnostic-overlay"}')
    with pytest.raises(CurationIneligible):
        session.sign_verdict(task, 'accept', 'checked')
    assert len(session.ledger.events) == before
    assert task in session.ready


def test_diagnostic_overlay_declares_ineligibility():
    import tomllib
    path = Path(__file__).resolve().parents[1] / 'adapters/automat-0067-verifier/task.toml'
    metadata = tomllib.loads(path.read_text())['metadata']
    assert metadata['production_ready'] is False
    assert metadata['curation_eligible'] is False
