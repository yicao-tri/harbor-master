"""Hardening orchestration must fail before inference on missing proofs or drift."""
import importlib.util
import json
from pathlib import Path
import sys
from types import SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('judge_hardened_runner', ROOT/'tools/automat_judge_hardened.py')
runner = importlib.util.module_from_spec(spec)
spec.loader.exec_module(runner)


def test_no_inference_without_successful_preflight(tmp_path, monkeypatch):
    (tmp_path/'contract.json').write_text('{}')
    monkeypatch.setattr(runner,'verify_environment',lambda *_:None)
    monkeypatch.setattr(runner.subprocess,'Popen',lambda *_a,**_k:pytest.fail('Model worker must not start'))
    with pytest.raises(ValueError,match='preflight required'):
        runner.run(SimpleNamespace(work_dir=tmp_path))


def test_attempt_replacement_is_refused(tmp_path, monkeypatch):
    (tmp_path/'contract.json').write_text('{}')
    (tmp_path/'preflight.json').write_text('{}')
    (tmp_path/'run-manifest.json').write_text('{}')
    monkeypatch.setattr(runner,'verify_environment',lambda *_:None)
    monkeypatch.setattr(runner.subprocess,'Popen',lambda *_a,**_k:pytest.fail('No model retry'))
    with pytest.raises(ValueError,match='No attempt replacement'):
        runner.run(SimpleNamespace(work_dir=tmp_path))


def test_package_drift_refuses_before_model(tmp_path, monkeypatch):
    contract={'python':sys.version,'interpreter_sha256':runner.sha(Path(sys.executable)),
              'packages':{'claude-agent-sdk':'frozen-version'}}
    monkeypatch.setattr(runner,'package_snapshot',lambda:{'claude-agent-sdk':'changed-version'})
    with pytest.raises(ValueError,match='package environment drift'):
        runner.verify_environment(tmp_path,contract)


@pytest.fixture
def frozen(tmp_path,monkeypatch):
    monkeypatch.setattr(runner,'package_snapshot',lambda:{'synthetic':'1'})
    contract={'python':sys.version,'interpreter_sha256':runner.sha(Path(sys.executable)),
              'packages':{'synthetic':'1'},'source_sha256':{'scientific.py':'bad-hash'}}
    (tmp_path/'provenance').mkdir();(tmp_path/'upstream').mkdir()
    for file,key in [('hardened-wrapper.py','wrapper_sha256'),('original-wrapper.py','original_wrapper_sha256'),('hardened_runtime.py','policy_sha256')]:
        p=tmp_path/'provenance'/file;p.write_text('frozen producing code')
        contract[key]=runner.sha(p)
    (tmp_path/'upstream/scientific.py').write_text('scientific source')
    return tmp_path,contract


def test_frozen_producing_code_is_checked(frozen):
    root,contract=frozen
    (root/'provenance/hardened_runtime.py').write_text('changed policy')
    with pytest.raises(ValueError,match='producing code changed'):
        runner.verify_environment(root,contract)


def test_scientific_source_is_checked(frozen):
    root,contract=frozen
    with pytest.raises(ValueError,match='scientific evaluator changed'):
        runner.verify_environment(root,contract)


def test_container_cleanup_targets_only_owned_label(tmp_path,monkeypatch):
    calls=[]
    hard=SimpleNamespace(ReadonlyPolicy=lambda *_:SimpleNamespace(container_label='owned-scope'))
    monkeypatch.setattr(runner,'modules',lambda *_:(None,hard))
    def command(args,**kwargs):
        calls.append(args)
        return SimpleNamespace(stdout='owned-container\n' if 'ps' in args else '')
    monkeypatch.setattr(runner.subprocess,'run',command)
    removed=runner.cleanup_containers({'docker_image':'sha256:abc','docker_host':'unix:///tmp/test.sock'},tmp_path,'s01')
    assert removed==1
    assert calls[0][-1]=='label=automat.judge.scope=owned-scope'
    assert calls[1][-3:]==['rm','-f','owned-container']
    assert all('prune' not in c for c in calls)
