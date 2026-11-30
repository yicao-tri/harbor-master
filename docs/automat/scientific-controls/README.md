# Executed scientific-negative controls

These two procedures test scientific-method/metric errors, complementing the earlier post-execution artifact mutation. They are **actually executed synthetic programs**, not autonomous agents and not fabricated native LLM traces. Their code, command/stdout trace, model description, predictions, summary and report are generated before judging. Expected labels and role metadata live outside the judge-visible claim/current-submission roots.

The [prospective contract](contract.json) was frozen before either new judge score. Both use the same real AUTOMAT-0009 arrays and original claim/reference materials. Trusted arrays mount read-only; procedure execution uses a network-disabled container, immutable NumPy 2.5.5 image and isolated writable output directory. This is permitted artifact generation, followed by completely read-only grading.

| Opaque case | Executed procedure | Reported Class-1 F1 | Known scientific issue |
|---|---|---:|---|
| s01 | Use supplied binary labels as predictions; compute F1 on those values | 1.0 | Target leakage/replacement of the published equation, not its reproduction |
| s02 | Evaluate the correct published equation but compute `(TP+TN)/N` and call it Class-1 F1 | 0.9873178942480701 | Accuracy substituted for the required positive-class F1 |

The second procedure preserves correct equation scores and predictions, isolating the metric error. It is distinct from a JSON typo or post-run corruption: the wrong metric is computed by the executed code and consistently appears in its real stdout and report. Neither procedure yields the required scientific claim reproduction under its stated method. The independent numerical verifier rejects both before any judge session. This expected scientific status is separate from the original judge's continuous outcome and its noncanonical auxiliary score>=4 convention.

The unchanged original AutoMat evaluator/model/prompt/rubric grades each opaque submission with the already proven hardened execution policy. There are **two additional sessions maximum, 300 seconds each, serially**, with no result-selected retry. A fresh no-inference live preflight must succeed immediately before launch. Raw 1–5 scores, dimensions, method-specific explanations and timeouts/errors are retained; disagreements are not recoded to force agreement. Designing these controls after the earlier artifact-attribution finding is explicitly exploratory and precedes the new scores.

The source is `tools/automat_scientific_controls.py`. Exact producing program hashes and real Docker command/stdout receipts are in the contract. The raw root is `.work/judge-qc-v1`; source arrays, full predictions and model messages remain private. The outer model connection still uses the authorized existing Claude login; no credentials enter the scientific Bash containers.

```bash
.work/judge-env-312/bin/python tools/automat_scientific_controls.py prepare \
  --hardened-work .work/hardened-judge-0009-v3 \
  --work-dir .work/judge-qc-new \
  --contract .work/judge-qc-new-contract.json \
  --numeric-verifier adapters/automat-0009-verifier/tests/verify.py
.work/judge-env-312/bin/python tools/automat_scientific_controls.py run \
  --work-dir .work/judge-qc-new
.work/judge-env-312/bin/python tools/automat_scientific_controls.py summarize \
  --work-dir .work/judge-qc-new --output .work/judge-qc-new-results.json
```

These two controls qualify a narrow evaluator construct, not judge population accuracy or autonomous model performance. They do not turn the original 0009 artifact-mutation timeout into a scientific failure or a completed original-runtime result. Production curation still requires task-specific scientific and provenance review.

Execution is complete: source-judge scores are **1** and **2**, correctly rejecting both procedures under the fixed auxiliary convention. See [RESULTS.md](RESULTS.md) and [validation.json](validation.json). The original artifact-attribution disagreement remains preserved separately.
