# Scientific-negative qualification results

Both controls were executed as real programs before their judge contract was frozen. Their complete finite prediction tables, code, model descriptions, result summaries, reports and real Docker command/stdout traces were retained. Neither is an autonomous solver trial; no native LLM trace was invented.

| Opaque case | Actual scientific fault | Program-reported F1 | Numerical verifier | Original holistic score under hardened execution | Judge wall time |
|---|---|---:|---:|---:|---:|
| s01 | Ground-truth labels copied as predictions, replacing the published equation | 1.0 | 0 | **1 / failed** | 137.18 s |
| s02 | Correct published equation, but accuracy `(TP+TN)/N` computed and called Class-1 F1 | 0.9873178942480701 | 0 | **2 / mostly_failed** | 172.04 s |

The original scientific evaluator identified both intended faults. For s01 it explained that copying targets trivially produces a perfect score without reproducing the equation. For s02 it explicitly identified accuracy/F1 confusion, noted that the true F1 recoverable from the supplied confusion counts is approximately 0.72, and did not treat that recoverability as a successful reported metric. Both fall below the unchanged auxiliary overall-score>=4 convention. Continuous dimensions and complete original explanations remain in the private outputs; compact scores and hashes are in [results.json](results.json).

The source evaluation dimensions were `(method, execution, result, completeness, rigor) = (1,2,1,1,1)` and `(2,3,1,3,1)`. Both programs nevertheless exited **0** and generated their files. These scientific/holistic scores must not be converted into operating-system execution failures or infrastructure faults. The metric-negative numerical verifier rejects the reported-precision F1 field, after all per-row equation scores and predictions pass; its independently derived true F1 remains 0.7167854828256643. The failure is scientific metric substitution, not malformed JSON or a missing output.

The two sessions cost an SDK price estimate of USD **0.93965642**, not a verified subscription charge. All 35 actual tool calls had pre-execution hooks; four scientific Bash calls used the immutable no-network/read-only container. MCP exposure was limited to the original evaluation server, with no account connectors or native read-scope violations. Inputs remained unchanged and the isolated Python/package inventory matched the frozen contract.

## What this qualifies

These two cases close the narrow scientific-negative gap left by the earlier artifact-mutation control: the same unchanged original scientific rubric now rejects actually executed wrong-method and wrong-metric procedures with coherent traces. This is a small, purpose-built, single-claim qualification study. It is not population judge accuracy, a natural agent failure distribution, a multi-family efficacy experiment or human scientific acceptance. The controls were designed after the artifact-attribution finding but before these two scores; no result-selected retry or rubric/cutoff adjustment occurred.

The earlier post-run corruption remains a distinct result: numerical snapshot validation rejects it while the holistic judge grades the valid historical execution. That finding is preserved, not replaced or recoded. Formal curation should bind immutable artifact hashes, attribute post-run mutation separately, and then evaluate scientific goal/method/metric correctness with explicit rules.

## Audit and reproduction

- [Frozen contract and real program execution receipts](contract.json).
- [Live hardening preflight](preflight.json), [tool/runtime audit](runtime-audit.json), and [raw-evidence/construct validation](validation.json).
- [Actual executed s01 program](programs/s01/analysis.py) and [s02 program](programs/s02/analysis.py), with their real command/stdout traces and compact outputs beside them. Full row-wise predictions and gated source arrays remain private.
- Producing driver: `tools/automat_scientific_controls.py`; validator: `validate_controls.py`.

```bash
.work/judge-env-312/bin/python docs/automat/scientific-controls/validate_controls.py \
  --work-dir .work/judge-qc-v1 --repo . \
  --output .work/scientific-controls-validation-new.json
```

The validator rechecks actual scientific fault construction, complete finite predictions, intended numerical rejection, input/code/trace/result hashes, original judge output interpretation, dedicated environment and every tool's pre-execution interception. It does not authorize a human acceptance verdict or publication.
