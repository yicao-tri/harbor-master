"""Scientific-control driver cannot infer on changed code or failed proofs."""
import importlib.util
import json
from pathlib import Path
import subprocess
from types import SimpleNamespace

import pytest

ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('scientific_controls_driver',ROOT/'tools/automat_scientific_controls.py')
controls=importlib.util.module_from_spec(spec);spec.loader.exec_module(controls)


def contract(tmp_path, **extra):
    data={'program_builder_sha256':controls.sha(ROOT/'tools/automat_scientific_controls.py'),
          'policy_sha256':'frozen-policy',**extra}
    (tmp_path/'contract.json').write_text(json.dumps(data))
    return data


def test_changed_builder_stops_before_preflight(tmp_path,monkeypatch):
    contract(tmp_path,program_builder_sha256='changed')
    monkeypatch.setattr(controls.subprocess,'run',lambda *_a,**_k:pytest.fail('No process allowed'))
    with pytest.raises(ValueError,match='changed after freeze'):
        controls.run(SimpleNamespace(work_dir=tmp_path))


def test_failed_live_preflight_never_launches_judge(tmp_path,monkeypatch):
    contract(tmp_path);calls=[]
    def command(args,**kwargs):
        calls.append(args);raise subprocess.CalledProcessError(1,args)
    monkeypatch.setattr(controls.subprocess,'run',command)
    with pytest.raises(subprocess.CalledProcessError):controls.run(SimpleNamespace(work_dir=tmp_path))
    assert len(calls)==1 and calls[0][2]=='preflight'


@pytest.mark.parametrize('proof', [{}, {'real_container_controls_passed':True}])
def test_incomplete_proof_never_launches_judge(tmp_path,monkeypatch,proof):
    contract(tmp_path);calls=[]
    (tmp_path/'preflight.json').write_text(json.dumps(proof))
    monkeypatch.setattr(controls.subprocess,'run',lambda args,**kwargs:calls.append(args))
    with pytest.raises(ValueError,match='proof missing'):controls.run(SimpleNamespace(work_dir=tmp_path))
    assert len(calls)==1 and calls[0][2]=='preflight'


def test_stale_other_policy_proof_rejected(tmp_path,monkeypatch):
    contract(tmp_path);calls=[]
    proof={k:True for k in ['real_container_controls_passed','strict_mcp_only_original_evaluation',
                           'cli_hooks_applied','cli_hook_on_failure_supported','sdk_registered_callback_negative_control']}
    proof['policy_sha256']='other-policy'
    (tmp_path/'preflight.json').write_text(json.dumps(proof))
    monkeypatch.setattr(controls.subprocess,'run',lambda args,**kwargs:calls.append(args))
    with pytest.raises(ValueError,match='policy differ'):controls.run(SimpleNamespace(work_dir=tmp_path))
    assert len(calls)==1


def test_source_claim_mutation_refused_before_docker(tmp_path,monkeypatch):
    parent=tmp_path/'parent';(parent/'provenance').mkdir(parents=True)
    for name in ['hardened-wrapper.py','hardened_runtime.py']:(parent/'provenance'/name).write_text('frozen')
    data={'wrapper_sha256':controls.sha(parent/'provenance/hardened-wrapper.py'),
          'policy_sha256':controls.sha(parent/'provenance/hardened_runtime.py'),'claim_hashes':{}}
    (parent/'claim').mkdir();(parent/'claim/claim.txt').write_text('changed scientific target')
    (parent/'contract.json').write_text(json.dumps(data))
    monkeypatch.setattr(controls.subprocess,'run',lambda *_a,**_k:pytest.fail('No Docker/model call allowed'))
    with pytest.raises(ValueError,match='Claim changed'):
        controls.prepare(SimpleNamespace(hardened_work=parent,work_dir=tmp_path/'new',contract=tmp_path/'new-contract.json'))
