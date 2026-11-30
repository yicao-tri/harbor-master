#!/usr/bin/env python3
"""Evaluate arXiv:2410.14614v2 Eq. (1) on already normalized test data.

Requires NumPy. No fitting, feature scaling, or threshold selection is performed.
Run: python /app/output/analysis.py
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
from pathlib import Path
import platform

import numpy as np


INTERCEPT = 60.90
SOURCE = "arXiv:2410.14614v2 Eq.1"
CLAIM_ID = "AUTOMAT-0009"
CLAIM_REPORTED_F1 = "0.72"

# (zero-based column, descriptor, coefficient), in the printed order of Eq. (1).
# Coefficients: supplied PDF, main-text page 25, visually checked against Eq. (1).
# Column identities: the user-supplied original-release descriptor schema.
TERMS = (
    (9, "PFP BCC", 5.02),
    (6, "delta (atomic size difference)", -31.96),
    (34, "temperature", -3.66),
    (8, "PFP FCC", -60.86),
    (3, "eta", -11.25),
    (20, "standard deviation of VEC", 15.03),
    (15, "standard deviation of mixing enthalpy", -15.91),
    (14, "PSP", -5.36),
    (5, "Phi", 7.60),
    (1, "mixing enthalpy", -19.64),
    (21, "electronegativity difference", -36.26),
    (12, "PFP Laves", 23.32),
    (26, "Miracle radius", -16.43),
    (4, "k1", 1.64),
    (11, "PFP B2", -28.65),
    (13, "PFP Sigma", -1.97),
    (10, "PFP HCP", -16.77),
    (7, "VEC", -1.38),
    (2, "Omega", 4.65),
    (23, "group number", -1.16),
    (0, "mixing entropy", 3.50),
)


def load_original_array(path: Path) -> tuple[np.ndarray, str]:
    """Hash the original .npy bytes (including header), then decode those bytes."""
    raw = path.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    array = np.load(io.BytesIO(raw), allow_pickle=False)
    if not isinstance(array, np.ndarray):
        raise ValueError(f"Expected an NPY array: {path}")
    return array, digest


def equation_scores(x: np.ndarray) -> np.ndarray:
    """Compute the released equation using only the supplied feature values."""
    if x.ndim != 2 or x.shape[1] != 35 or x.shape[0] == 0:
        raise ValueError(f"Expected a nonempty (n, 35) feature array, got {x.shape}")
    if x.dtype.kind not in "fiu" or not np.isfinite(x).all():
        raise ValueError("Features must be finite real numeric values")
    # float64 conversion is a numeric representation choice, not normalization.
    features = x.astype(np.float64, copy=False)
    scores = np.full(features.shape[0], INTERCEPT, dtype=np.float64)
    for column, _descriptor, coefficient in TERMS:
        scores += coefficient * features[:, column]
    if not np.isfinite(scores).all():
        raise ValueError("Equation produced nonfinite decision scores")
    return scores


def binary_labels(y: np.ndarray, row_count: int) -> np.ndarray:
    if y.shape not in ((row_count,), (row_count, 1)):
        raise ValueError(f"Expected {row_count} labels, got shape {y.shape}")
    if y.dtype.kind not in "fiub" or not np.isfinite(y).all():
        raise ValueError("Labels must be finite numeric values")
    labels = y.reshape(-1)
    if not np.isin(labels, (0, 1)).all():
        raise ValueError("Labels must be binary 0/1")
    return labels.astype(np.uint8, copy=False)


def confusion_counts(labels: np.ndarray, predictions: np.ndarray) -> dict[str, int]:
    positive = labels == 1
    predicted_positive = predictions == 1
    return {
        "tp": int(np.count_nonzero(positive & predicted_positive)),
        "fp": int(np.count_nonzero(~positive & predicted_positive)),
        "fn": int(np.count_nonzero(positive & ~predicted_positive)),
        "tn": int(np.count_nonzero(~positive & ~predicted_positive)),
    }


def write_json(path: Path, value: dict) -> None:
    path.write_text(json.dumps(value, indent=2, allow_nan=False) + "\n", encoding="utf-8")


def make_report(
    result: dict,
    x: np.ndarray,
    raw_y: np.ndarray,
    scores: np.ndarray,
    predictions: np.ndarray,
    labels: np.ndarray,
    input_dir: Path,
    paper: Path,
    paper_sha256: str,
    output_dir: Path,
) -> str:
    coefficient_rows = "\n".join(
        f"| {column} | {descriptor} | {coefficient:+.2f} |"
        for column, descriptor, coefficient in sorted(TERMS)
    )
    zero_columns = sorted(set(range(35)) - {column for column, _, _ in TERMS})
    zero_count = int(np.count_nonzero(scores == 0.0))
    paper_predictions = (scores > 0.0).astype(np.uint8)
    changed_count = int(np.count_nonzero(predictions != paper_predictions))
    paper_counts = confusion_counts(labels, paper_predictions)
    paper_denominator = 2 * paper_counts["tp"] + paper_counts["fp"] + paper_counts["fn"]
    paper_f1 = 2 * paper_counts["tp"] / paper_denominator
    closest_row = int(np.argmin(np.abs(scores)))
    numerator = 2 * result["tp"]
    denominator = numerator + result["fp"] + result["fn"]
    agreement = result["reported_precision_f1"] == CLAIM_REPORTED_F1
    conclusion = (
        "The supplied-data evaluation agrees with the claim at the paper's two-decimal precision."
        if agreement
        else "The supplied-data evaluation does not agree with the claim at the paper's two-decimal precision."
    )
    return f"""**{CLAIM_ID}: reproduction of the developed BCC equation's Class 1 F1**

The computed Class 1 F1 is **{result['class1_f1']!r}**, which rounds to
**{result['reported_precision_f1']}** on {result['row_count']:,} supplied test rows.
{conclusion}
The claim in `/app/agent_view/claim.txt` is that the developed mathematical
equation achieves a Class 1 F1 of 0.72. Agreement here means exactly that rounding
the computed F1 to two decimal places gives `0.72`; there is no additional
scientific acceptance band. Floating-point comparison tolerances used to check
numerical calculations do not broaden this criterion.

The source is Ali K. Shargh, Christopher D. Stiles, and Jaafar A. El-Awady,
*Temperature-Dependent Discovery of BCC Refractory Multi-principal Element Alloys:
Integrating Deep Learning and CALPHAD Calculations*, **arXiv:2410.14614v2**,
[Eq. (1), main-text page 25]({paper}). This is the main-text BCC equation,
not the separate Eq. (1) in the supplement. The 21 coefficients and intercept
were transcribed from the supplied PDF and checked against a rendered page.
The paper's page 23 defines Class 1 as 100% BCC phase fraction and Class 0 as
non-single-phase BCC. This evaluation uses the supplied binary labels as provided;
it does not reconstruct their physical provenance.

The inputs are `{input_dir / 'xlo_test.npy'}` (shape `{x.shape}`, dtype `{x.dtype}`)
and `{input_dir / 'ylo_test1.npy'}` (shape `{raw_y.shape}`, dtype `{raw_y.dtype}`).
All values are finite. There are {int(np.count_nonzero(labels == 1)):,} Class 1
labels and {int(np.count_nonzero(labels == 0)):,} Class 0 labels. The 35 feature
columns use the original-release ordering supplied in the task. This explicit
descriptor schema is a portability repair for unlabeled binary arrays, not an
independently recovered feature-order artifact.

The input descriptors are **already normalized** and are used unchanged, with
observed values ranging from {float(x.min())!r} to {float(x.max())!r}. Although
page 25 and Supplementary Table S3 describe min-max normalization to [0, 1],
no normalization, clipping, imputation, or feature reordering is applied here.
There is no training, replacement classifier, coefficient fitting, or threshold
tuning. Predictions are computed from features before labels are read; labels
are used only to calculate the confusion counts and F1.

For row i, the decision score is `F_i = 60.90 + sum(c_j * x[i, j])`, accumulated
in float64 in the equation's printed term order. The intercept is **+60.90**.
The published decimal coefficients, mapped to zero-based input columns, are:

| Column | Descriptor | Coefficient |
| ---: | --- | ---: |
{coefficient_rows}

Columns {', '.join(map(str, zero_columns))} have zero coefficients.
`model.json` stores the intercept and all 21 nonzero coefficients, with string
column keys. These are the coefficients printed to two decimal places in the
paper; no unreported full-precision fitted SVC weights are inferred.

The required released-reference decision rule is **Class 1 if F>=0**, otherwise
Class 0. The paper states **F>0**. There are **{zero_count} exactly zero scores**,
so these rules differ on **{changed_count} rows**. With the paper's strict rule,
the confusion counts are TP={paper_counts['tp']}, FP={paper_counts['fp']},
FN={paper_counts['fn']}, TN={paper_counts['tn']} and Class 1 F1 is {paper_f1!r}.
No tolerance or rounding is applied to scores before thresholding. The closest
score to zero is {float(scores[closest_row])!r} at zero-based row {closest_row};
the score range is [{float(scores.min())!r}, {float(scores.max())!r}].

The confusion matrix for the required `F>=0` rule is:

| Supplied label | Prediction 0 | Prediction 1 |
| --- | ---: | ---: |
| Class 0 | TN = {result['tn']} | FP = {result['fp']} |
| Class 1 | FN = {result['fn']} | TP = {result['tp']} |

Class 1 F1 is calculated directly as
`2TP/(2TP+FP+FN) = {numerator}/{denominator} = {result['class1_f1']!r}`.
`result.json` retains the full Python float value; only `reported_precision_f1`
is formatted to two decimal places. `predictions.csv` has exactly
`row_id,decision_score,prediction`, with one row per input row, in original order,
zero-based integer IDs, binary predictions, and 17 significant digits for scores
so float64 values round-trip through the CSV.

SHA256 digests are computed from the original on-disk file bytes, including the
NPY headers and original array storage order, not from converted arrays:

| File | SHA256 |
| --- | --- |
| xlo_test.npy | `{result['x_sha256']}` |
| ylo_test1.npy | `{result['y_sha256']}` |
| 2410.14614v2.pdf | `{paper_sha256}` |

To regenerate `model.json`, `predictions.csv`, `result.json`, and this report,
run `python {output_dir / 'analysis.py'}`. The analysis requires Python 3 and
NumPy; this run used Python {platform.python_version()} and NumPy {np.__version__}.
The PDF was inspected with PyMuPDF during coefficient recovery; the executable
analysis uses the fixed transcription and does not require a PDF parser.

This result supports only evaluation of the released equation on the supplied
test arrays, using the supplied descriptor schema and labels. It does not
establish model retraining, new CALPHAD results, independent labels, original
holistic-judge parity, or frontier difficulty. It does not establish performance
on new compositions or temperatures. Artifact presence and numerical verification
do not constitute semantic certification of the analysis code. **Production
curation remains disabled pending those reviews.**
"""


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--input-dir", type=Path, default=Path("/app/agent_view/assets/input_data")
    )
    parser.add_argument("--output-dir", type=Path, default=Path(__file__).resolve().parent)
    parser.add_argument(
        "--paper", type=Path, default=Path("/app/agent_view/paper/2410.14614v2.pdf")
    )
    args = parser.parse_args()
    input_dir = args.input_dir.resolve()
    output_dir = args.output_dir.resolve()
    paper = args.paper.resolve()

    x, x_sha256 = load_original_array(input_dir / "xlo_test.npy")
    scores = equation_scores(x)
    predictions = (scores >= 0.0).astype(np.uint8)

    # Labels enter only evaluation; they cannot affect scores or predictions.
    raw_y, y_sha256 = load_original_array(input_dir / "ylo_test1.npy")
    labels = binary_labels(raw_y, x.shape[0])
    counts = confusion_counts(labels, predictions)
    if sum(counts.values()) != x.shape[0]:
        raise RuntimeError("Confusion counts do not cover every input row")
    denominator = 2 * counts["tp"] + counts["fp"] + counts["fn"]
    if denominator == 0:
        raise ValueError("Class 1 F1 is undefined: 2TP+FP+FN is zero")
    class1_f1 = 2 * counts["tp"] / denominator

    model = {
        "intercept": INTERCEPT,
        "coefficients": {
            str(column): coefficient for column, _descriptor, coefficient in sorted(TERMS)
        },
    }
    result = {
        "schema_version": 1,
        "claim_id": CLAIM_ID,
        "row_count": int(x.shape[0]),
        "x_sha256": x_sha256,
        "y_sha256": y_sha256,
        **counts,
        "class1_f1": class1_f1,
        "reported_precision_f1": format(class1_f1, ".2f"),
        "decision_rule": "F>=0",
        "source": SOURCE,
    }
    report = make_report(
        result, x, raw_y, scores, predictions, labels, input_dir, paper,
        hashlib.sha256(paper.read_bytes()).hexdigest(), output_dir,
    )

    output_dir.mkdir(parents=True, exist_ok=True)
    write_json(output_dir / "model.json", model)
    with (output_dir / "predictions.csv").open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(("row_id", "decision_score", "prediction"))
        writer.writerows(
            (row_id, format(float(score), ".17g"), int(prediction))
            for row_id, (score, prediction) in enumerate(zip(scores, predictions, strict=True))
        )
    write_json(output_dir / "result.json", result)
    (output_dir / "report.md").write_text(report, encoding="utf-8")
    print(json.dumps(result, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
