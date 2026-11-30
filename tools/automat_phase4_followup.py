"""One bounded post-terminal independent audit chain; no training or Git writes."""
from __future__ import annotations
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import shlex
import subprocess
import time


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def now():
    return datetime.now(timezone.utc).isoformat()


def save(path, value):
    tmp = path.with_suffix('.tmp')
    tmp.write_text(json.dumps(value, indent=2, sort_keys=True) + '\n')
    tmp.replace(path)


def validate_plan(plan):
    if not (0 < plan['deadline_seconds'] <= 259200 and 1 <= plan['poll_seconds'] <= 3600):
        raise ValueError('Invalid bounded audit watch timing')
    if plan['source_job_id'] != '2392017' or plan['terminal_job_id'] != '2392018':
        raise ValueError('Unexpected source/terminal lineage')
    if plan['original_rmse_claim_status'] != 'HOLD':
        raise ValueError('Original scientific HOLD must be retained')
    required = {plan[key] for key in ('evaluator_script', 'author_notebook', 'submission', 'source_contract', 'checkpoint_contract')}
    if not required <= plan['frozen_local_files'].keys():
        raise ValueError('Incomplete frozen audit input map')
    if plan.get('numpy_version') != '2.4.2' or sha(plan['numpy_python']) != plan['numpy_python_sha256']:
        raise ValueError('Unbound NumPy interpreter/environment')
    if sha(plan['checkpoint_contract']) != plan['checkpoint_contract_sha256']:
        raise ValueError('Local independent checkpoint contract mismatch')
    for field, digest in plan['frozen_local_files'].items():
        if sha(field) != digest:
            raise ValueError('Frozen audit input changed: ' + field)
    if sha(Path(__file__)) != plan['followup_driver_sha256']:
        raise ValueError('Post-terminal driver changed')
    remote = plan['remote_audit_root']
    if not remote.startswith('/home/jhu/ycao73/scratch_pclancy3/yi/automat-harbor/') or '..' in Path(remote).parts:
        raise ValueError('Unrecognized remote audit prefix')


def validate_checkpoint(receipt, plan):
    if receipt.get('audit_contract_sha256') != plan['checkpoint_contract_sha256']:
        raise ValueError('Independent checkpoint contract mismatch')
    if str(receipt.get('audit_job_id')) != str(plan['checkpoint_audit_job_id']):
        raise ValueError('Independent checkpoint job mismatch')
    if receipt.get('original_rmse_claim_status') != 'HOLD' or receipt.get('scientific_acceptance') is not False:
        raise ValueError('Independent checkpoint receipt crosses scientific boundary')
    if receipt.get('state') not in ('independent_checkpoint_recovery_verified', 'unavailable', 'audit_failed'):
        raise ValueError('Unrecognized checkpoint outcome')
    if receipt['state'] == 'independent_checkpoint_recovery_verified':
        if str(receipt['source_job_id']) != plan['source_job_id'] or str(receipt['terminal_job_id']) != plan['terminal_job_id']:
            raise ValueError('Checkpoint source lineage mismatch')
        if receipt.get('checkpoint_recovery_verified') is not True:
            raise ValueError('Checkpoint verdict inconsistent')


def run(plan, output, plan_hash=None):
    plan_hash = plan_hash or hashlib.sha256(json.dumps(plan, sort_keys=True, separators=(',', ':')).encode()).hexdigest()
    validate_plan(plan)
    output.mkdir(parents=True, exist_ok=False)
    save(output/'started.json', {'pid': os.getpid(), 'at': now(), 'deadline_seconds': plan['deadline_seconds'],
                               'no_training_retries': True, 'automatic_publication': False, 'plan_sha256': plan_hash})
    begin = time.monotonic()
    evaluator = None
    checkpoint = None
    errors = 0
    while time.monotonic() - begin < plan['deadline_seconds']:
        try:
            validate_plan(plan)
            collection = Path(plan['collection_dir'])
            if evaluator is None and collection.exists():
                command = [plan['numpy_python'], plan['evaluator_script'], '--collection-dir', str(collection),
                           '--author-notebook', plan['author_notebook'], '--submission', plan['submission'],
                           '--output-dir', str(output/'evaluator')]
                result = subprocess.run(command, text=True, capture_output=True, timeout=min(300, max(.001, plan['deadline_seconds']-(time.monotonic()-begin))))
                (output/'evaluator.stdout').write_text(result.stdout)
                (output/'evaluator.stderr').write_text(result.stderr)
                if result.returncode:
                    evaluator = {'status': 'independent_evaluator_audit_failed', 'exit_code': result.returncode}
                else:
                    evaluator = json.loads((output/'evaluator/evaluator-audit.json').read_text())
                    if evaluator['status'] == 'PENDING':
                        raise ValueError('Atomic collection vanished during audit')
                save(output/'evaluator-state.json', evaluator)
            if evaluator is None and Path(plan['collection_watch_terminal']).exists():
                watch = json.loads(Path(plan['collection_watch_terminal']).read_text())
                if watch['state'] != 'collected':
                    evaluator = {'status': 'collection_unavailable', 'collector_terminal': watch,
                                 'scientific_failure_imputed': False}
                    save(output/'evaluator-state.json', evaluator)
            if plan['deadline_seconds']-(time.monotonic()-begin) <= 0:
                break
            if checkpoint is None:
                remote_file = plan['remote_audit_root'] + '/result/receipt.json'
                result = subprocess.run(['ssh', '-o', 'BatchMode=yes', '-o', 'ConnectTimeout=15', 'skipjack',
                                         'if test -f '+shlex.quote(remote_file)+'; then cat '+shlex.quote(remote_file)+'; fi'],
                                        text=True, capture_output=True, timeout=min(45, max(.001, plan['deadline_seconds']-(time.monotonic()-begin))))
                if result.returncode:
                    raise OSError('Remote audit receipt temporarily unavailable')
                if result.stdout.strip():
                    checkpoint = json.loads(result.stdout)
                    # Failed audit may have no job ID if failure preceded source inspection;
                    # preserve such outcomes for diagnosis instead of promoting success.
                    if checkpoint.get('state') == 'audit_failed' and 'audit_job_id' not in checkpoint:
                        if checkpoint.get('audit_contract_sha256') != plan['checkpoint_contract_sha256']:
                            raise ValueError('Failed audit contract mismatch')
                    else:
                        validate_checkpoint(checkpoint, plan)
                    save(output/'checkpoint-audit.json', checkpoint)
            if evaluator is not None and checkpoint is not None:
                status = 'independent_audits_verified' if (
                    evaluator.get('status') == 'evaluated_frozen_complete_matrix' and
                    checkpoint.get('state') == 'independent_checkpoint_recovery_verified') else 'terminal_requires_review'
                summary = {'status': status, 'at': now(), 'source_job_id': plan['source_job_id'],
                           'terminal_job_id': plan['terminal_job_id'], 'checkpoint_audit_job_id': plan['checkpoint_audit_job_id'],
                           'evaluator_status': evaluator['status'], 'checkpoint_status': checkpoint['state'],
                           'original_rmse_claim_status': 'HOLD', 'formal_curation_eligible': False,
                           'automatic_publication': False, 'transport_errors': errors}
                summary['plan_sha256'] = plan_hash
                save(output/'summary.json', summary)
                return summary
        except (OSError, subprocess.TimeoutExpired) as exc:
            errors += 1
            with (output/'transport-errors.jsonl').open('a') as stream:
                stream.write(json.dumps({'at': now(), 'error': type(exc).__name__, 'count': errors})+'\n')
        except Exception as exc:
            summary = {'status': 'independent_followup_failed', 'at': now(),
                       'error_type': type(exc).__name__, 'message': str(exc),
                       'original_rmse_claim_status': 'HOLD', 'scientific_failure_imputed': False}
            summary['plan_sha256'] = plan_hash
            save(output/'summary.json', summary)
            return summary
        time.sleep(min(plan['poll_seconds'], max(0, plan['deadline_seconds']-(time.monotonic()-begin))))
    summary = {'status': 'bounded_watch_timeout', 'at': now(), 'original_rmse_claim_status': 'HOLD',
               'scientific_failure_imputed': False, 'remote_receipts_retained': True}
    summary['plan_sha256'] = plan_hash
    save(output/'summary.json', summary)
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--plan', type=Path, required=True)
    parser.add_argument('--output-dir', type=Path, required=True)
    args = parser.parse_args()
    blob = args.plan.read_bytes()
    print(json.dumps(run(json.loads(blob), args.output_dir, hashlib.sha256(blob).hexdigest())))


if __name__ == '__main__':
    main()
