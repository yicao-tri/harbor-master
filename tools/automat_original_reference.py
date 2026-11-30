"""Execute AutoMat 0009's unchanged released reference and compare predictions.

Run with NumPy 2.2.6 and scikit-learn 1.6.1 under Python 3.12. This verifies
numerical reference portability, not parity with AutoMat's holistic LLM judge.
All supplied reference code is trusted operator input; never use agent code here.
"""
import argparse
from contextlib import redirect_stdout
import hashlib
import importlib.metadata
import io
import json
import os
from pathlib import Path
import runpy
import shutil
import sys
import csv


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--claim-dir', type=Path, required=True)
    p.add_argument('--adapted-predictions', type=Path, required=True)
    p.add_argument('--work-dir', type=Path, required=True)
    p.add_argument('--receipt', type=Path, required=True)
    a = p.parse_args()
    claim = a.claim_dir.resolve()
    if a.work_dir.exists() or a.receipt.exists():
        p.error('Use new work and receipt paths; historical evidence is immutable')
    original = claim / 'reference/impl/src/ref.py'
    a.work_dir.mkdir(parents=True)
    ref = a.work_dir.resolve() / 'ref.py'
    shutil.copy2(original, ref)
    hashes = {}
    for name in ('xlo_test.npy', 'ylo_test1.npy'):
        source = claim / 'agent_view/assets/input_data' / name
        shutil.copy2(source, a.work_dir / name)
        hashes[name] = sha(source)
    with a.adapted_predictions.open(newline='') as stream:
        rows = list(csv.DictReader(stream))
    original_cwd = Path.cwd()
    trials = []
    try:
        os.chdir(a.work_dir)
        for i in range(3):
            output = io.StringIO()
            with redirect_stdout(output):
                result = runpy.run_path(str(ref))
            predictions = [int(v) for v in result['C'].reshape(-1)]
            if len(predictions) != len(rows) or any(str(i) != row['row_id'] or int(row['prediction']) != pred
                                                    for i, (row, pred) in enumerate(zip(rows, predictions))):
                raise RuntimeError('Original and adapted per-row predictions differ')
            trials.append({'repetition': i+1, 'class1_f1': float(result['f1'][1]),
                           'prediction_count': len(predictions), 'all_predictions_equal': True,
                           'original_stdout': output.getvalue()})
    finally:
        os.chdir(original_cwd)
    receipt = {'schema_version': 1, 'scope': 'original_vs_adapted_numerical_reference',
               'original_judge_parity': 'unmeasured', 'curation_eligible': False,
               'original_reference_sha256': sha(original), 'input_sha256': hashes,
               'adapted_predictions_sha256': sha(a.adapted_predictions),
               'python': sys.version, 'numpy': importlib.metadata.version('numpy'),
               'scikit_learn': importlib.metadata.version('scikit-learn'),
               'wrapper_sha256': sha(Path(__file__)), 'trials': trials,
               'limitations': ['Same supplied data and reference equation', 'No independent labels',
                               'No holistic methodological or scientific-rigor judgement']}
    a.receipt.parent.mkdir(parents=True, exist_ok=True)
    a.receipt.write_text(json.dumps(receipt, sort_keys=True, indent=2)+'\n')
    print(json.dumps({'replays': len(trials), 'all_predictions_equal': True, 'receipt': str(a.receipt)}))


if __name__ == '__main__':
    main()
