"""Independent verifier for the evidence-consistency diagnostic, not claim truth.

Trusted source is injected under /tests at verification time, outside solver image.
No submitted Python is executed by this verifier.
"""
import argparse
import csv
import hashlib
import json
import math
from pathlib import Path


def verify(source, submission):
    raw = source.read_bytes()
    records = [list(map(float, line.split())) for line in raw.decode().splitlines()
               if line.strip() and not line.lstrip().startswith('#')]
    xs, ys = [r[1] for r in records], [r[2] for r in records]
    n = 20
    # Closed-form OLS; independent of the centered computation in reference solve.
    sx, sy = math.fsum(xs[:n]), math.fsum(ys[:n])
    slope = (n*math.fsum(x*y for x, y in zip(xs[:n], ys[:n]))-sx*sy) / (n*math.fsum(x*x for x in xs[:n])-sx*sx)
    intercept = (sy-slope*sx)/n
    offsets = [slope*(x-.002) for x in xs]
    differences = [y-o for y, o in zip(ys, offsets)]
    left = next(i for i in range(19, len(xs)-1) if differences[i] >= 0 and differences[i+1] < 0)
    weight = differences[left]/(differences[left]-differences[left+1])
    strain = xs[left]+weight*(xs[left+1]-xs[left])
    stress = ys[left]+weight*(ys[left+1]-ys[left])
    result = json.loads((submission/'result.json').read_text())
    def close(a, b):
        # Numerical serialization/OLS agreement only, not scientific tolerance.
        return isinstance(a, (int, float)) and not isinstance(a, bool) and math.isfinite(a) and math.isclose(a, b, rel_tol=1e-8, abs_tol=1e-10)
    expected = dict(schema_version=1, claim_id='AUTOMAT-0067', source_sha256=hashlib.sha256(raw).hexdigest(),
                    row_count=len(records), elastic_fit_points=20, crossing_left_index=left,
                    scientific_claim_verdict='uncalibrated')
    for key, value in expected.items():
        if result.get(key) != value:
            raise ValueError(f'Incorrect {key}')
    for key, value in dict(elastic_slope_gpa=slope, elastic_intercept_gpa=intercept,
                           offset_strain=.002, yield_strain=strain, yield_stress_gpa=stress,
                           claim_target_gpa=.30, difference_from_claim_gpa=stress-.30).items():
        if not close(result.get(key), value):
            raise ValueError(f'Incorrect {key}')
    with (submission/'curve.csv').open(newline='') as f:
        reader = csv.DictReader(f)
        if reader.fieldnames != ['strain', 'stress_gpa', 'offset_stress_gpa']:
            raise ValueError('Incorrect curve columns')
        curve = list(reader)
    if len(curve) != len(records):
        raise ValueError('Incomplete curve')
    for row, x, y, o in zip(curve, xs, ys, offsets):
        if not all(close(float(row[key]), val) for key, val in zip(reader.fieldnames, (x, y, o))):
            raise ValueError('Curve differs from trusted source or offset calculation')
    if not (submission/'analysis.py').read_text().strip() or not (submission/'report.md').read_text().strip():
        raise ValueError('Missing analysis code or report')
    return dict(status='pass', reward_semantics='evidence_consistency_diagnostic_only',
                scientific_claim_verdict='uncalibrated', curation_eligible=False,
                yield_stress_gpa=stress, claim_target_gpa=.30,
                difference_from_claim_gpa=stress-.30, source_sha256=expected['source_sha256'])


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--source', type=Path, required=True)
    p.add_argument('--submission', type=Path, required=True)
    p.add_argument('--report', type=Path, required=True)
    a = p.parse_args()
    try:
        report = verify(a.source, a.submission)
    except Exception as exc:
        a.report.parent.mkdir(parents=True, exist_ok=True)
        a.report.write_text(json.dumps(dict(status='fail', error=str(exc), curation_eligible=False), indent=2)+'\n')
        raise SystemExit(1)
    a.report.parent.mkdir(parents=True, exist_ok=True)
    a.report.write_text(json.dumps(report, indent=2)+'\n')
