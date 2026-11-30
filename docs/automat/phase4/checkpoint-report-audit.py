"""Independent read-only terminal artifact/checkpoint audit; run only in Slurm.

No training, source imports, source writes, evaluation replay or scientific reward.
The JSON receipt distinguishes unavailable negative runs from verified recovery.
"""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys


def digest(path):
    result = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            result.update(block)
    return result.hexdigest()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read(path):
    return json.loads(path.read_text())


def safe_path(root, relative):
    name = Path(relative)
    require(not name.is_absolute() and '..' not in name.parts, 'Unsafe manifest path')
    path = root / name
    require(not path.is_symlink(), 'Artifact symlink not accepted')
    require(path.resolve().is_relative_to(root.resolve()), 'Artifact escapes source root')
    return path


def finite_tensors(value, prefix='checkpoint'):
    import torch
    count = 0
    if isinstance(value, torch.Tensor):
        require(bool(torch.isfinite(value).all()), 'Nonfinite tensor: ' + prefix)
        return 1
    if isinstance(value, dict):
        for key, child in value.items():
            count += finite_tensors(child, prefix + '/' + str(key))
    elif isinstance(value, (list, tuple)):
        for index, child in enumerate(value):
            count += finite_tensors(child, prefix + '/' + str(index))
    return count


def audit(contract):
    require(os.environ.get('SLURM_JOB_ID'), 'Bulk audit requires a Slurm allocation')
    root = Path(contract['source_root'])
    result = {'state': 'unavailable', 'checkpoint_recovery_verified': False,
              'original_rmse_claim_status': 'HOLD', 'formal_curation_eligible': False,
              'scientific_acceptance': False, 'source_root': str(root),
              'source_job_id': contract['source_job_id'], 'terminal_job_id': contract['terminal_job_id'],
              'audit_job_id': os.environ['SLURM_JOB_ID'], 'at': datetime.now(timezone.utc).isoformat()}
    # Require scheduler terminal before any large-file I/O or torch import.
    accounting = subprocess.run(['sacct', '-j', contract['source_job_id'] + ',' + contract['terminal_job_id'],
                                 '-nP', '--format=JobIDRaw,State,ExitCode,AllocCPUS,ReqMem,MaxRSS,Elapsed,NodeList'],
                                capture_output=True, text=True, timeout=30, check=True)
    result['scheduler_accounting'] = accounting.stdout
    states = {line.split('|')[0]: line.split('|')[1] for line in accounting.stdout.splitlines() if '|' in line}
    terminal_states = {'COMPLETED', 'FAILED', 'CANCELLED', 'TIMEOUT', 'OUT_OF_MEMORY', 'NODE_FAIL', 'PREEMPTED', 'BOOT_FAIL', 'DEADLINE', 'REVOKED'}
    for job in (contract['source_job_id'], contract['terminal_job_id']):
        require(states.get(job, '').split()[0].split('+')[0] in terminal_states, 'Scheduler job is not terminal: ' + job)
    result['compact_sha256'] = {}
    for name in ('contract.json', 'training-state.json', 'final-receipt.json',
                 'terminal-followup-receipt.json', 'terminal-accounting.txt'):
        if not (root / name).is_file():
            result['reason'] = 'Missing terminal artifact: ' + name
            return result
        result['compact_sha256'][name] = digest(root / name)
    require(result['compact_sha256']['contract.json'] == contract['source_contract_sha256'], 'Source contract changed')
    # The actual launch has a pre-release local submission record, not a
    # producer-root launch receipt. Bind its unchanged copy in this audit root.
    submission = Path(contract['submission_record_path'])
    require(digest(submission) == contract['submission_record_sha256'], 'Frozen actual submission record changed')
    result['compact_sha256']['source-submission.json'] = digest(submission)
    launch = read(submission)
    source, state, final, followup = [read(root / name) for name in
        ('contract.json', 'training-state.json', 'final-receipt.json', 'terminal-followup-receipt.json')]
    expected_hash = contract['source_contract_sha256']
    for label, item in [('launch', launch), ('training', state), ('final', final)]:
        require(item.get('contract_sha256') == expected_hash, label + ' contract binding differs')
    require(state.get('driver_sha256') == source['driver_sha256'] == final.get('driver_sha256'), 'Driver binding differs')
    require(digest(root / 'code/automat_phase3_longrun.py') == source['driver_sha256'], 'Retained driver bytes changed')
    require(str(launch.get('source_job_id')) == str(state.get('slurm_job_id')) == contract['source_job_id'], 'Source job binding differs')
    require(str(launch.get('terminal_job_id')) == contract['terminal_job_id'] and launch.get('remote_root') == str(root), 'Submission terminal job/root binding differs')
    require(final['training_state'] == state, 'Final/training state differs')
    require(str(followup.get('source_job_id')) == contract['source_job_id'] and str(followup.get('followup_job_id')) == contract['terminal_job_id'], 'Followup job binding differs')
    require(followup.get('final_receipt_sha256') == result['compact_sha256']['final-receipt.json'], 'Final receipt followup binding differs')
    require(followup.get('accounting_sha256') == result['compact_sha256']['terminal-accounting.txt'], 'Accounting followup binding differs')
    result['source_state'] = state['state']
    result['producer_final_state'] = final['state']
    if final['state'] != 'source_complete_author_parity_verified':
        result['reason'] = 'Source did not complete the frozen code-MSE artifact gate; no checkpoint success imputed'
        return result
    require(state['state'] == 'source_completed' and state['source_exit_code'] == 0, 'Successful final has non-success source')
    require(followup.get('artifact_rehash_passed') is True, 'Producer terminal rehash did not pass')
    require(source.get('original_rmse_claim_status') == final.get('original_rmse_claim_status') == 'HOLD', 'Original scientific HOLD changed')
    require(source.get('scope') == final.get('scope') == 'explicit_code_reported_mse_variant', 'Unexpected scientific scope')
    require(source.get('formal_curation_eligible') is False and final.get('formal_curation_eligible') is False, 'Curation boundary changed')
    result['rehash'] = {}
    def rehash(relative):
        base, name = relative.split('/', 1)
        require(base in ('outputs', 'analysis'), 'Unexpected artifact base')
        expected = final[base][name]
        path = safe_path(root, relative)
        require(path.stat().st_size == expected['bytes'], 'Artifact size differs: ' + relative)
        actual = digest(path)
        require(actual == expected['sha256'], 'Artifact digest differs: ' + relative)
        result['rehash'][relative] = actual
    for relative in (final['primary_metrics_path'], final['independent_metrics_path'], 'outputs/CNN_Accuracy.npy'):
        rehash(relative)
    selected_path = safe_path(root, final['primary_metrics_path'])
    primary = read(selected_path)
    require(primary['contract_sha256'] == expected_hash and primary['author_parity']['passed'] is True, 'Primary metrics binding/parity differs')
    selected = primary['primary_author_numpy']['best_epoch_zero_based']
    require(type(selected) is int and 0 <= selected < 1500, 'Invalid selected epoch')
    import torch
    require(torch.__version__.split('+')[0] == contract['torch_version'], 'Unqualified Torch runtime')
    result['torch_version'] = torch.__version__
    result['checkpoints'] = []
    models = {}
    for epoch in dict.fromkeys([0, 1499, selected]):
        rehash('outputs/checkpoint/model-' + str(epoch) + '.pt')
        path = root / 'outputs' / 'checkpoint' / ('model-' + str(epoch) + '.pt')
        checkpoint = torch.load(path, map_location='cpu', weights_only=True)
        require(isinstance(checkpoint, dict) and {'model_h_state_dict', 'optimizer2_state_dict'} <= checkpoint.keys(), 'Incomplete checkpoint')
        tensors = finite_tensors(checkpoint)
        models[epoch] = checkpoint['model_h_state_dict']
        require(isinstance(models[epoch], dict) and models[epoch], 'Missing model state')
        result['checkpoints'].append({'epoch': epoch, 'sha256': result['rehash']['outputs/checkpoint/model-' + str(epoch) + '.pt'],
                                      'keys': sorted(checkpoint), 'finite_tensor_count': tensors, 'weights_only_readable': True})
    require(models[0].keys() == models[1499].keys(), 'Epoch0/1499 state keys differ')
    delta = {key: float((models[1499][key].double() - models[0][key].double()).abs().max())
             for key in models[0] if key.endswith(('.weight', '.bias'))}
    require(delta and any(value > 0 for value in delta.values()), 'No learned parameter changed')
    result.update(state='independent_checkpoint_recovery_verified', checkpoint_recovery_verified=True,
                  selected_epoch_zero_based=selected, changed_parameter_tensors=sum(value > 0 for value in delta.values()),
                  maximum_absolute_parameter_change=max(delta.values()),
                  interpretation='First-fold post-update checkpoint recoverability and manifest integrity only; no resumed training, trajectory equivalence or original RMSE acceptance')
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--contract', type=Path, required=True)
    parser.add_argument('--output-root', type=Path, required=True)
    args = parser.parse_args()
    contract = read(args.contract)
    root = args.output_root.resolve()
    source = Path(contract['source_root']).resolve()
    require(not root.is_relative_to(source) and not source.is_relative_to(root), 'Audit writes must be isolated from source')
    root.mkdir(parents=True, exist_ok=False)
    try:
        require(digest(Path(__file__)) == contract['audit_script_sha256'], 'Audit script differs from frozen contract')
        result = audit(contract)
    except Exception as error:
        result = {'state': 'audit_failed', 'checkpoint_recovery_verified': False,
                  'error': {'type': type(error).__name__, 'message': str(error)},
                  'original_rmse_claim_status': 'HOLD', 'formal_curation_eligible': False, 'scientific_acceptance': False}
    result['audit_contract_sha256'] = digest(args.contract)
    (root / 'receipt.json').write_text(json.dumps(result, indent=2, sort_keys=True) + '\n')
    print(json.dumps({'state': result['state'], 'receipt': str(root / 'receipt.json')}))
    return 1 if result['state'] == 'audit_failed' else 0


if __name__ == '__main__':
    sys.exit(main())
