"""Separate author-code MSE reproduction from the unresolved original RMSE claim.

No epoch, tolerance or statistic is selected after seeing the full-run result.
The displayed-precision comparisons are newly declared diagnostics only.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path

import automat_longrun_full as full_metrics
from automat_longrun_full import load_accuracy

SCOPE = 'explicit_code_reported_mse_variant'


def summarize(rows: list[list[float]], folds: int = 10) -> dict:
    if not rows or folds < 1 or any(len(row) != 3 * folds for row in rows):
        raise ValueError('Expected epochs by three losses per fold')
    if any(not math.isfinite(v) or v < 0 for row in rows for v in row):
        raise ValueError('Losses must be finite and nonnegative')
    means = [[math.fsum(row[split::3]) / folds for split in range(3)] for row in rows]
    epoch = min(range(len(rows)), key=lambda i: means[i][1])
    stats = {}
    for split, label in enumerate(('training_last_minibatch', 'validation_full_fold', 'test_full_fixed_set')):
        values = rows[epoch][split::3]
        mean = means[epoch][split]
        sd = math.sqrt(math.fsum((v - mean) ** 2 for v in values) / folds)
        roots = [math.sqrt(v) for v in values]
        mean_root = math.fsum(roots) / folds
        stats[label] = {
            'fold_mse': values,
            'mse_mean': mean,
            'mse_population_sd': sd,
            'fold_sqrt_mse': roots,
            'mean_fold_sqrt_mse': mean_root,
            'population_sd_fold_sqrt_mse': math.sqrt(math.fsum((v - mean_root) ** 2 for v in roots) / folds),
            'sqrt_mean_mse': math.sqrt(mean),
            'sqrt_interpretation': ('Last training-mode minibatch with dropout, pre-final optimizer step; '
                                    'neither full-training-set nor eval-mode RMSE' if split == 0 else
                                    'Full eval-mode fold/fixed-test RMSE per fold at the same selected epoch'),
        }
    train = stats['training_last_minibatch']
    checks = {
        'canonical_mean': {'target': '0.00044', 'observed': format(train['mse_mean'], '.5f')},
        'canonical_sd': {'target': '0.000054', 'observed': format(train['mse_population_sd'], '.6f')},
        'paper_sd': {'target': '0.0000536', 'observed': format(train['mse_population_sd'], '.7f')},
    }
    for check in checks.values():
        check['display_matches'] = check['observed'] == check['target']
    return {
        'schema_version': 1,
        'scope': SCOPE,
        'epochs': len(rows), 'folds': folds,
        'epoch_selection': 'first global argmin of mean validation MSE across ten folds; no test optimization',
        'best_epoch_zero_based': epoch,
        'metrics': stats,
        'new_display_precision_diagnostics': checks,
        'diagnostic_boundary': 'Prespecified new display comparisons, not the original unspecified approximately tolerance, '
                               'not an author-confirmed scientific criterion, and not a binary benchmark reward',
        'original_rmse_claim_verdict': 'HOLD: metric and training-population definition unresolved by authors',
        'formal_curation_eligible': False,
    }


def check_contract(contract: dict) -> None:
    if contract.get('scope') != SCOPE or contract.get('original_rmse_claim_status') != 'HOLD':
        raise ValueError('Explicit new scope and preserved original HOLD are required')
    expected = contract.get('metric_producer_sha256')
    if not expected or hashlib.sha256(Path(__file__).read_bytes()).hexdigest() != expected:
        raise ValueError('Metric producer differs from frozen contract')
    loader = contract.get('metric_loader_sha256')
    if not loader or hashlib.sha256(Path(full_metrics.__file__).read_bytes()).hexdigest() != loader:
        raise ValueError('Metric loader differs from frozen contract')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--accuracy', type=Path, required=True)
    parser.add_argument('--contract', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        raise ValueError('Refusing to replace a previous result')
    contract = json.loads(args.contract.read_text())
    check_contract(contract)
    result = summarize(load_accuracy(args.accuracy))
    result['accuracy_sha256'] = hashlib.sha256(args.accuracy.read_bytes()).hexdigest()
    result['contract_sha256'] = hashlib.sha256(args.contract.read_bytes()).hexdigest()
    args.output.write_text(json.dumps(result, indent=2, sort_keys=True) + '\n')
    print(json.dumps({'output': str(args.output), 'selected_epoch': result['best_epoch_zero_based'],
                      'original_rmse_claim_verdict': result['original_rmse_claim_verdict']}))


if __name__ == '__main__':
    main()
