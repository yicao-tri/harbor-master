import hashlib
import importlib.util
from pathlib import Path
import pytest

PATH = Path(__file__).resolve().parents[1]/'tools/automat_phase4_followup.py'
spec = importlib.util.spec_from_file_location('phase4_followup_tested', PATH)
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)


def test_plan_preserves_lineage_source_and_frozen_validator(tmp_path):
    source = tmp_path/'source.py'
    source.write_text('frozen')
    plan = {'deadline_seconds': 259200, 'poll_seconds': 60, 'source_job_id': '2392017', 'terminal_job_id': '2392018', 'original_rmse_claim_status': 'HOLD',
            'frozen_local_files': {str(source): m.sha(source)}, 'followup_driver_sha256': m.sha(PATH),
            'remote_audit_root': '/home/jhu/ycao73/scratch_pclancy3/yi/automat-harbor/test'}
    for role in ('evaluator_script', 'author_notebook', 'submission', 'source_contract', 'checkpoint_contract'):
        plan[role] = str(source)
    plan.update(numpy_version='2.4.2', numpy_python=str(source), numpy_python_sha256=m.sha(source), checkpoint_contract_sha256=m.sha(source))
    m.validate_plan(plan)
    source.write_text('changed')
    with pytest.raises(ValueError): m.validate_plan(plan)


def test_unavailable_never_becomes_verified_checkpoint():
    plan = {'checkpoint_contract_sha256': 'frozen', 'checkpoint_audit_job_id': '42',
            'source_job_id': '2392017', 'terminal_job_id': '2392018'}
    result = {'audit_contract_sha256': 'frozen', 'audit_job_id': '42', 'state': 'unavailable',
              'original_rmse_claim_status': 'HOLD', 'scientific_acceptance': False}
    m.validate_checkpoint(result, plan)
    result['state'] = 'independent_checkpoint_recovery_verified'
    result.update(source_job_id='2392017', terminal_job_id='2392018', checkpoint_recovery_verified=False)
    with pytest.raises(ValueError): m.validate_checkpoint(result, plan)
    result['checkpoint_recovery_verified'] = True
    m.validate_checkpoint(result, plan)
    result['audit_job_id'] = 'wrong'
    with pytest.raises(ValueError): m.validate_checkpoint(result, plan)


@pytest.mark.parametrize('evaluator_exit, expected', [(0, 'independent_audits_verified'), (1, 'terminal_requires_review')])
def test_postterminal_chain_success_and_failed_evaluator(tmp_path, monkeypatch, evaluator_exit, expected):
    from types import SimpleNamespace
    collection = tmp_path/'collection'
    collection.mkdir()
    plan = {'deadline_seconds': 30, 'poll_seconds': 1, 'collection_dir': str(collection),
            'collection_watch_terminal': str(tmp_path/'absent.json'), 'numpy_python': 'python',
            'evaluator_script': 'validator', 'author_notebook': 'author', 'submission': 'submission',
            'remote_audit_root': '/safe', 'checkpoint_contract_sha256': 'frozen',
            'checkpoint_audit_job_id': '42', 'source_job_id': '2392017', 'terminal_job_id': '2392018'}
    checkpoint = {'audit_contract_sha256': 'frozen', 'audit_job_id': '42',
                  'state': 'independent_checkpoint_recovery_verified', 'checkpoint_recovery_verified': True,
                  'source_job_id': '2392017', 'terminal_job_id': '2392018',
                  'original_rmse_claim_status': 'HOLD', 'scientific_acceptance': False}
    monkeypatch.setattr(m, 'validate_plan', lambda p: None)
    def fake_run(args, **kwargs):
        assert 0 < kwargs['timeout'] <= 30
        if args[0] == 'ssh':
            return SimpleNamespace(returncode=0, stdout=m.json.dumps(checkpoint), stderr='')
        if not evaluator_exit:
            directory = Path(args[args.index('--output-dir')+1])
            directory.mkdir()
            (directory/'evaluator-audit.json').write_text(m.json.dumps({'status': 'evaluated_frozen_complete_matrix'}))
        return SimpleNamespace(returncode=evaluator_exit, stdout='', stderr='synthetic')
    monkeypatch.setattr(m.subprocess, 'run', fake_run)
    result = m.run(plan, tmp_path/'output', 'test-plan-sha')
    assert result['status'] == expected
    assert result['original_rmse_claim_status'] == 'HOLD'
    assert result['plan_sha256'] == 'test-plan-sha'


def test_bounded_chain_timeout_has_no_scientific_verdict(tmp_path, monkeypatch):
    monkeypatch.setattr(m, 'validate_plan', lambda p: None)
    times = iter([0., 2.])
    monkeypatch.setattr(m.time, 'monotonic', lambda: next(times))
    result = m.run({'deadline_seconds': 1}, tmp_path/'output')
    assert result['status'] == 'bounded_watch_timeout'
    assert result['scientific_failure_imputed'] is False
