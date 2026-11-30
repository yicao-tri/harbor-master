"""Evidence controls catch scientific reward/denominator corruption."""
import importlib.util
import json
from pathlib import Path
import shutil

import pytest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('automat_evidence', ROOT / 'tools/automat_validate_evidence.py')
validator = importlib.util.module_from_spec(spec)
spec.loader.exec_module(validator)


@pytest.fixture
def evidence(tmp_path):
    for name in ('pilot-0009-receipt.json', 'pilot-0067-receipt.json',
                 'original-reference-parity.json', 'source-roster.json'):
        shutil.copy2(ROOT / 'docs/automat/evidence' / name, tmp_path / name)
    return tmp_path


def test_compact_receipts_have_the_prespecified_controls(evidence):
    assert all(c['passed'] for c in validator.validate(evidence))


@pytest.mark.parametrize('attack', ['partial_reward', 'inflated_denominator', 'unpaired_predictions'])
def test_corrupt_evidence_cannot_validate(evidence, attack):
    name = {'partial_reward': 'pilot-0009-receipt.json',
            'inflated_denominator': 'source-roster.json',
            'unpaired_predictions': 'original-reference-parity.json'}[attack]
    path = evidence / name
    data = json.loads(path.read_text())
    if attack == 'partial_reward':
        data['trials'][0]['reward'] = .1
    elif attack == 'inflated_denominator':
        data['with_provenance'] = 82
    else:
        data['trials'][0]['all_predictions_equal'] = False
    path.write_text(json.dumps(data))
    with pytest.raises(ValueError):
        validator.validate(evidence)
