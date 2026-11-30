"""Metric semantics: epoch selection and nonlinear aggregation cannot be conflated."""
import importlib.util
import math
from pathlib import Path
import sys

import pytest

TOOLS = Path(__file__).resolve().parents[1] / 'tools'
sys.path.insert(0, str(TOOLS))
spec = importlib.util.spec_from_file_location('phase3_metrics_under_test', TOOLS / 'automat_phase3_metrics.py')
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


def test_validation_selection_first_tie_and_same_epoch_diagnostics():
    # Train/test prefer epoch2, validation ties at0/1: choose the first validation minimum.
    rows = [[1., 1., 100., 9., 3., 400.], [4., 2., 9., 4., 2., 16.], [0., 5., 0., 0., 5., 0.]]
    result = module.summarize(rows, folds=2)
    assert result['best_epoch_zero_based'] == 0
    train = result['metrics']['training_last_minibatch']
    assert train['mse_mean'] == 5.
    assert train['mse_population_sd'] == 4.
    assert train['mean_fold_sqrt_mse'] == 2.
    assert train['sqrt_mean_mse'] == math.sqrt(5.)
    assert train['population_sd_fold_sqrt_mse'] == 1.
    assert result['metrics']['test_full_fixed_set']['fold_mse'] == [100., 400.]
    assert result['original_rmse_claim_verdict'].startswith('HOLD:')
    assert result['formal_curation_eligible'] is False


@pytest.mark.parametrize('rows', [[], [[1., 2.]], [[float('nan'), 1., 1.]], [[-1., 1., 1.]]])
def test_invalid_or_incomplete_loss_matrix_rejected(rows):
    with pytest.raises(ValueError):
        module.summarize(rows, folds=1)


def test_printed_precision_is_explicit_diagnostic_not_rmse_reward():
    result = module.summarize([[.000386, 1., 1., .000494, 1., 1.]], folds=2)
    checks = result['new_display_precision_diagnostics']
    assert checks['canonical_mean']['display_matches']
    assert checks['canonical_sd']['display_matches']
    assert not checks['paper_sd']['display_matches']
    assert 'not a binary benchmark reward' in result['diagnostic_boundary']
    assert 'neither full-training-set' in result['metrics']['training_last_minibatch']['sqrt_interpretation']


def test_frozen_contract_binds_both_producer_and_loader():
    import hashlib
    contract = {'scope': module.SCOPE, 'original_rmse_claim_status': 'HOLD',
                'metric_producer_sha256': hashlib.sha256(Path(module.__file__).read_bytes()).hexdigest(),
                'metric_loader_sha256': hashlib.sha256(Path(module.full_metrics.__file__).read_bytes()).hexdigest()}
    module.check_contract(contract)
    for field in contract:
        changed = dict(contract)
        changed[field] = 'tampered'
        with pytest.raises(ValueError):
            module.check_contract(changed)


def test_cli_never_overwrites_finalized_result(tmp_path):
    import subprocess
    output = tmp_path / 'result.json'
    output.write_text('retained evidence')
    result = subprocess.run([sys.executable, str(TOOLS / 'automat_phase3_metrics.py'),
                             '--accuracy', str(tmp_path / 'absent.npy'),
                             '--contract', str(tmp_path / 'absent.json'), '--output', str(output)],
                            text=True, capture_output=True)
    assert result.returncode != 0
    assert 'Refusing to replace' in result.stderr
    assert output.read_text() == 'retained evidence'
