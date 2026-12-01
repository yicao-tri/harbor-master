"""Read-only forensic first-fold checkpoint audit of a failed full run.

The sole positive state is partial_first_fold_checkpoint_readability_verified.
No scientific evaluator, training, source module import or source write occurs.
"""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys


def sha(path):
    h = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1048576), b''):
            h.update(block)
    return h.hexdigest()


def need(value, message):
    if not value:
        raise ValueError(message)


def load(path):
    return json.loads(path.read_text())


def verify_file(path, expected):
    need(path.is_file() and not path.is_symlink(), 'Not a regular retained artifact: ' + str(path))
    need(path.stat().st_size == expected['bytes'], 'Artifact size differs: ' + str(path))
    actual = sha(path)
    need(actual == expected['sha256'], 'Artifact digest differs: ' + str(path))
    return {'bytes': path.stat().st_size, 'sha256': actual}


def tensor_inventory(value, torch, prefix='checkpoint'):
    records = {}
    if isinstance(value, torch.Tensor):
        need(bool(torch.isfinite(value).all()), 'Nonfinite tensor: ' + prefix)
        records[prefix] = {'shape': list(value.shape), 'dtype': str(value.dtype), 'numel': value.numel()}
    elif isinstance(value, dict):
        for key, child in value.items():
            records.update(tensor_inventory(child, torch, prefix + '/' + str(key)))
    elif isinstance(value, (list, tuple)):
        for index, child in enumerate(value):
            records.update(tensor_inventory(child, torch, prefix + '/' + str(index)))
    return records


def checkpoint_structure(checkpoint, torch):
    need(isinstance(checkpoint, dict) and set(checkpoint) == {'model_h_state_dict', 'optimizer2_state_dict'}, 'Unexpected checkpoint top-level structure')
    model, optimizer = checkpoint['model_h_state_dict'], checkpoint['optimizer2_state_dict']
    need(isinstance(model, dict) and model and all(isinstance(v, torch.Tensor) for v in model.values()), 'Invalid model state')
    need(isinstance(optimizer, dict) and set(optimizer) == {'state', 'param_groups'}, 'Invalid optimizer structure')
    need(isinstance(optimizer['state'], dict) and optimizer['state'], 'Missing optimizer state')
    groups = optimizer['param_groups']
    need(isinstance(groups, list) and groups and all(isinstance(g, dict) and isinstance(g.get('params'), list) for g in groups), 'Invalid optimizer parameter groups')
    parameters = [p for group in groups for p in group['params']]
    need(len(parameters) == len(set(parameters)) and set(parameters) == set(optimizer['state']), 'Optimizer parameter/state identity differs')
    tensors = tensor_inventory(checkpoint, torch)
    need(tensors, 'No checkpoint tensors')
    return model, {'keys': sorted(checkpoint), 'model_keys': sorted(model), 'optimizer_state_parameter_count': len(optimizer['state']),
                   'optimizer_group_count': len(groups), 'finite_tensor_count': len(tensors), 'tensor_inventory': tensors}


def run(c):
    need(os.environ.get('SLURM_JOB_ID'), 'Checkpoint I/O/Torch loads require Slurm')
    source = Path(c['source_root'])
    need(sha(source / 'contract.json') == c['source_contract_sha256'], 'Source contract changed')
    need(sha(source / 'final-receipt.json') == c['source_final_receipt_sha256'], 'Source final receipt changed')
    final = load(source / 'final-receipt.json')
    need(final['contract_sha256'] == c['source_contract_sha256'], 'Final contract binding differs')
    need(final['state'] == 'scheduler_terminal_without_source_state' and final['author_numpy_parity_verified'] is False, 'Unexpected source result; do not reinterpret')
    need(final['original_rmse_claim_status'] == 'HOLD' and final['formal_curation_eligible'] is False, 'Scientific boundary changed')
    account = subprocess.run(['sacct', '-j', c['source_job_id'], '-nP', '--format=JobIDRaw,State,ExitCode,Elapsed,AllocCPUS,ReqMem,MaxRSS'], capture_output=True, text=True, timeout=30, check=True)
    states = {line.split('|')[0]: line.split('|')[1] for line in account.stdout.splitlines() if '|' in line}
    need(states.get(c['source_job_id']) == 'TIMEOUT', 'Expected source TIMEOUT not present')
    records, paths = {}, {}
    # Hash BOTH files before any torch.load, not one file at a time.
    for epoch in (0, 1499):
        name = 'checkpoint/model-' + str(epoch) + '.pt'
        expected = final['outputs'][name]
        need(expected == c['checkpoint_manifest'][name], 'Frozen final/checkpoint manifest differs')
        path = source / 'outputs' / name
        need(path.resolve().is_relative_to((source / 'outputs').resolve()), 'Checkpoint escapes source outputs')
        records[str(epoch)] = verify_file(path, expected)
        paths[epoch] = path
    import torch
    need(torch.__version__.split('+')[0] == c['torch_version'], 'Unexpected Torch runtime')
    models = {}
    for epoch in (0, 1499):
        checkpoint = torch.load(paths[epoch], map_location='cpu', weights_only=True)
        models[epoch], structure = checkpoint_structure(checkpoint, torch)
        records[str(epoch)].update(structure, weights_only_readable=True, map_location='cpu')
    need(models[0].keys() == models[1499].keys(), 'Cross-epoch model keys differ')
    for key in models[0]:
        need(models[0][key].shape == models[1499][key].shape and models[0][key].dtype == models[1499][key].dtype, 'Cross-epoch model shape/dtype differs: ' + key)
    need(records['0']['tensor_inventory'] == records['1499']['tensor_inventory'], 'Cross-epoch model/optimizer tensor structure differs')
    delta = {key: float((models[1499][key].double() - models[0][key].double()).abs().max()) for key in models[0] if key.endswith(('.weight', '.bias'))}
    need(delta and any(v > 0 for v in delta.values()), 'No learned parameter changed')
    return {'state': 'partial_first_fold_checkpoint_readability_verified', 'checkpoints': records,
            'changed_parameter_tensors': sum(v > 0 for v in delta.values()), 'parameter_max_absolute_changes': delta,
            'maximum_absolute_parameter_change': max(delta.values()), 'torch_version': torch.__version__,
            'source_accounting': account.stdout, 'source_final_state': final['state'],
            'interpretation': 'Retained first-fold post-update epoch0/1499 bytes are readable with finite model/optimizer tensors and changed learned parameters. No training/resume, trajectory recovery, all-fold completion, metric parity or scientific acceptance is established.'}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--contract', type=Path, required=True)
    parser.add_argument('--output-root', type=Path, required=True)
    args = parser.parse_args()
    c = load(args.contract)
    source, output = Path(c['source_root']).resolve(), args.output_root.resolve()
    need(not output.is_relative_to(source) and not source.is_relative_to(output), 'Output must be isolated from source')
    output.mkdir(parents=True, exist_ok=False)
    try:
        need(sha(Path(__file__)) == c['audit_script_sha256'], 'Audit code changed')
        result = run(c)
    except Exception as error:
        result = {'state': 'partial_checkpoint_audit_failed', 'error': {'type': type(error).__name__, 'message': str(error)}}
    result.update(schema_version=1, at=datetime.now(timezone.utc).isoformat(), audit_job_id=os.environ.get('SLURM_JOB_ID'),
                  audit_contract_sha256=sha(args.contract), audit_script_sha256=sha(Path(__file__)),
                  source_contract_sha256=c['source_contract_sha256'], source_final_receipt_sha256=c['source_final_receipt_sha256'],
                  source_root=c['source_root'], source_job_id=c['source_job_id'], original_full_audit_job_id='2395520',
                  original_full_audit_result='unavailable; unchanged', original_rmse_claim_status='HOLD', formal_curation_eligible=False,
                  scientific_acceptance=False, full_schedule_completed=False, source_writes=False, training_or_resume=False)
    (output / 'receipt.json').write_text(json.dumps(result, indent=2, sort_keys=True) + '\n')
    print(json.dumps({'state': result['state'], 'receipt': str(output / 'receipt.json')}))
    return 0 if result['state'] == 'partial_first_fold_checkpoint_readability_verified' else 1


if __name__ == '__main__':
    sys.exit(main())
