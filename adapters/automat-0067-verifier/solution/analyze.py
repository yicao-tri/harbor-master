"""Executable operationalization of AutoMat 0067's plot-only reference.

The extraction convention is a Harbor pilot extension, not an original oracle.
"""
import argparse
import csv
import hashlib
import json
from pathlib import Path


def analyze(source, output):
    raw = source.read_bytes()
    rows = [[float(v) for v in line.split()] for line in raw.decode().splitlines()
            if line.strip() and not line.lstrip().startswith('#')]
    x, y = [r[1] for r in rows], [r[2] for r in rows]
    mean_x, mean_y = sum(x[:20]) / 20, sum(y[:20]) / 20
    slope = sum((a-mean_x)*(b-mean_y) for a, b in zip(x[:20], y[:20])) / sum((a-mean_x)**2 for a in x[:20])
    offset = [slope * (a - .002) for a in x]
    delta = [b - c for b, c in zip(y, offset)]
    crossings = [i for i in range(19, len(rows)-1) if delta[i] >= 0 and delta[i+1] < 0]
    if not crossings:
        raise ValueError('No positive-to-negative offset intersection after elastic fit')
    i = crossings[0]
    fraction = delta[i] / (delta[i] - delta[i+1])
    strain = x[i] + fraction * (x[i+1] - x[i])
    stress = y[i] + fraction * (y[i+1] - y[i])
    result = dict(schema_version=1, claim_id='AUTOMAT-0067', source_sha256=hashlib.sha256(raw).hexdigest(),
                  row_count=len(rows), elastic_fit_points=20, elastic_slope_gpa=slope,
                  elastic_intercept_gpa=mean_y-slope*mean_x, offset_strain=.002,
                  crossing_left_index=i, yield_strain=strain, yield_stress_gpa=stress,
                  claim_target_gpa=.30, difference_from_claim_gpa=stress-.30,
                  scientific_claim_verdict='uncalibrated')
    output.mkdir(parents=True, exist_ok=True)
    (output / 'result.json').write_text(json.dumps(result, indent=2, allow_nan=False) + '\n')
    with (output / 'curve.csv').open('w', newline='') as f:
        w = csv.writer(f)
        w.writerow(['strain', 'stress_gpa', 'offset_stress_gpa'])
        w.writerows(zip(x, y, offset))
    (output / 'report.md').write_text(
        '# AutoMat 0067 evidence\n\n'
        'Fit the first 20 points (the reference code uses slice(0,20), despite its 21-point comment). '
        'Use slope*(strain-0.002), without the fitted intercept, as in the reference. '
        'Linearly interpolate the first positive-to-negative crossing after the fitting region.\n\n'
        f'Yield stress: {stress:.12g} GPa. Claim: approximately 0.30 GPa. '
        f'Difference: {stress-.30:.12g} GPa. No scientific acceptance tolerance has been calibrated; '
        'this evidence does not establish a full scientific reproduction or a fresh MD simulation.\n')
    return result


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--source', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    a = p.parse_args()
    analyze(a.source, a.output)
