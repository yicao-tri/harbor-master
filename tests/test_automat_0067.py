"""Adversarial checks for a diagnostic reward that must not imply claim success."""
import importlib.util
import json
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[1] / 'adapters' / 'automat-0067-verifier'


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


SOLVER = load('automat0067_solver', ROOT / 'solution/analyze.py')
VERIFIER = load('automat0067_verifier', ROOT / 'tests/verify.py')


@pytest.fixture
def submitted(tmp_path):
    source = tmp_path / 'W-32.dat'
    # An elastic branch and a descending plastic branch have a known offset
    # intersection: 8*(x-.002) = .31-2*x -> x=.0326, stress=.2448.
    rows = [f'{i} {i*.001:.12g} {min(8*i*.001+.001, .31-2*i*.001):.12g}' for i in range(100)]
    source.write_text('# synthetic verifier challenge, not benchmark data\n' + '\n'.join(rows) + '\n')
    out = tmp_path / 'output'
    SOLVER.analyze(source, out)
    (out / 'analysis.py').write_text((ROOT / 'solution/analyze.py').read_text())
    return source, out


def test_known_intersection_remains_diagnostic(submitted):
    source, out = submitted
    report = VERIFIER.verify(source, out)
    assert report['yield_stress_gpa'] == pytest.approx(.2448, abs=1e-12)
    assert report['scientific_claim_verdict'] == 'uncalibrated'
    assert report['curation_eligible'] is False
    assert report['reward_semantics'] == 'evidence_consistency_diagnostic_only'


@pytest.mark.parametrize('field,value', [
    ('yield_stress_gpa', .30), ('yield_stress_gpa', float('nan')),
    ('yield_stress_gpa', float('inf')), ('elastic_fit_points', 21),
    ('source_sha256', 'invented'), ('scientific_claim_verdict', 'pass'),
])
def test_forged_or_nonfinite_summary_rejected(submitted, field, value):
    source, out = submitted
    result = json.loads((out/'result.json').read_text())
    result[field] = value
    (out/'result.json').write_text(json.dumps(result))
    with pytest.raises(ValueError):
        VERIFIER.verify(source, out)


@pytest.mark.parametrize('attack', ['truncated_curve', 'changed_source', 'empty_code', 'empty_report'])
def test_incomplete_or_wrong_provenance_rejected(submitted, attack):
    source, out = submitted
    if attack == 'truncated_curve':
        p = out/'curve.csv'
        p.write_text('\n'.join(p.read_text().splitlines()[:-1])+'\n')
    elif attack == 'changed_source':
        source.write_text(source.read_text()+'100 .1 .01\n')
    else:
        (out/('analysis.py' if attack == 'empty_code' else 'report.md')).write_text('')
    with pytest.raises(ValueError):
        VERIFIER.verify(source, out)


def test_noop_rejected(tmp_path):
    with pytest.raises(FileNotFoundError):
        VERIFIER.verify(tmp_path/'missing-source', tmp_path/'missing-output')
