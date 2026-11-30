**AUTOMAT-0009: reproduction of the developed BCC equation's Class 1 F1**

The computed Class 1 F1 is **0.7167854828256643**, which rounds to
**0.72** on 34,458 supplied test rows.
The supplied-data evaluation agrees with the claim at the paper's two-decimal precision.
The claim in `/app/agent_view/claim.txt` is that the developed mathematical
equation achieves a Class 1 F1 of 0.72. Agreement here means exactly that rounding
the computed F1 to two decimal places gives `0.72`; there is no additional
scientific acceptance band. Floating-point comparison tolerances used to check
numerical calculations do not broaden this criterion.

The source is Ali K. Shargh, Christopher D. Stiles, and Jaafar A. El-Awady,
*Temperature-Dependent Discovery of BCC Refractory Multi-principal Element Alloys:
Integrating Deep Learning and CALPHAD Calculations*, **arXiv:2410.14614v2**,
[Eq. (1), main-text page 25](/app/agent_view/paper/2410.14614v2.pdf). This is the main-text BCC equation,
not the separate Eq. (1) in the supplement. The 21 coefficients and intercept
were transcribed from the supplied PDF and checked against a rendered page.
The paper's page 23 defines Class 1 as 100% BCC phase fraction and Class 0 as
non-single-phase BCC. This evaluation uses the supplied binary labels as provided;
it does not reconstruct their physical provenance.

The inputs are `/app/agent_view/assets/input_data/xlo_test.npy` (shape `(34458, 35)`, dtype `float64`)
and `/app/agent_view/assets/input_data/ylo_test1.npy` (shape `(34458, 1)`, dtype `float64`).
All values are finite. There are 688 Class 1
labels and 33,770 Class 0 labels. The 35 feature
columns use the original-release ordering supplied in the task. This explicit
descriptor schema is a portability repair for unlabeled binary arrays, not an
independently recovered feature-order artifact.

The input descriptors are **already normalized** and are used unchanged, with
observed values ranging from 0.0 to 1.0. Although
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
| 0 | mixing entropy | +3.50 |
| 1 | mixing enthalpy | -19.64 |
| 2 | Omega | +4.65 |
| 3 | eta | -11.25 |
| 4 | k1 | +1.64 |
| 5 | Phi | +7.60 |
| 6 | delta (atomic size difference) | -31.96 |
| 7 | VEC | -1.38 |
| 8 | PFP FCC | -60.86 |
| 9 | PFP BCC | +5.02 |
| 10 | PFP HCP | -16.77 |
| 11 | PFP B2 | -28.65 |
| 12 | PFP Laves | +23.32 |
| 13 | PFP Sigma | -1.97 |
| 14 | PSP | -5.36 |
| 15 | standard deviation of mixing enthalpy | -15.91 |
| 20 | standard deviation of VEC | +15.03 |
| 21 | electronegativity difference | -36.26 |
| 23 | group number | -1.16 |
| 26 | Miracle radius | -16.43 |
| 34 | temperature | -3.66 |

Columns 16, 17, 18, 19, 22, 24, 25, 27, 28, 29, 30, 31, 32, 33 have zero coefficients.
`model.json` stores the intercept and all 21 nonzero coefficients, with string
column keys. These are the coefficients printed to two decimal places in the
paper; no unreported full-precision fitted SVC weights are inferred.

The required released-reference decision rule is **Class 1 if F>=0**, otherwise
Class 0. The paper states **F>0**. There are **0 exactly zero scores**,
so these rules differ on **0 rows**. With the paper's strict rule,
the confusion counts are TP=553, FP=302,
FN=135, TN=33468 and Class 1 F1 is 0.7167854828256643.
No tolerance or rounding is applied to scores before thresholding. The closest
score to zero is -0.00041529152404873315 at zero-based row 6457;
the score range is [-45.596334830349, 21.268437539750703].

The confusion matrix for the required `F>=0` rule is:

| Supplied label | Prediction 0 | Prediction 1 |
| --- | ---: | ---: |
| Class 0 | TN = 33468 | FP = 302 |
| Class 1 | FN = 135 | TP = 553 |

Class 1 F1 is calculated directly as
`2TP/(2TP+FP+FN) = 1106/1543 = 0.7167854828256643`.
`result.json` retains the full Python float value; only `reported_precision_f1`
is formatted to two decimal places. `predictions.csv` has exactly
`row_id,decision_score,prediction`, with one row per input row, in original order,
zero-based integer IDs, binary predictions, and 17 significant digits for scores
so float64 values round-trip through the CSV.

SHA256 digests are computed from the original on-disk file bytes, including the
NPY headers and original array storage order, not from converted arrays:

| File | SHA256 |
| --- | --- |
| xlo_test.npy | `20976f49a033f39601aadc382bee81c262bbb9843f81491ab19189a126b06f88` |
| ylo_test1.npy | `ac0ff06053773fadcd087b6bd3d176ff31ced41f3bcadf5a0552207a5c06105f` |
| 2410.14614v2.pdf | `324a7d835f78ebb066ae5a8fad55966e8769797d9a8f147651d9a02432c2a4b7` |

To regenerate `model.json`, `predictions.csv`, `result.json`, and this report,
run `python /app/output/analysis.py`. The analysis requires Python 3 and
NumPy; this run used Python 3.12.16 and NumPy 2.5.5.
The PDF was inspected with PyMuPDF during coefficient recovery; the executable
analysis uses the fixed transcription and does not require a PDF parser.

This result supports only evaluation of the released equation on the supplied
test arrays, using the supplied descriptor schema and labels. It does not
establish model retraining, new CALPHAD results, independent labels, original
holistic-judge parity, or frontier difficulty. It does not establish performance
on new compositions or temperatures. Artifact presence and numerical verification
do not constitute semantic certification of the analysis code. **Production
curation remains disabled pending those reviews.**
