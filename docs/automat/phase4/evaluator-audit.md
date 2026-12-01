# Independent evaluator audit: protocol and terminal result

**Terminal update:** source job2392017 has no full `CNN_Accuracy.npy`, no selected metric paths, and `analysis={}`. The guarded evaluator returned `terminal_not_eligible_for_successful_matrix_replay`; it did not replay author metrics. Author/independent parity is **not evaluated**, not a parity failure. See [terminal outcome](terminal-outcome.md) and the bound private receipt `.work/phase4-postterminal-results-v1/evaluator-state.json`.

The readiness description below records the protocol prepared before the scheduler reached a terminal state.

No final matrix was available in the atomic local collection when this readiness audit was prepared. Source job **2392017** and dependent terminal job **2392018** describe one training attempt and its finalizer, not two scientific replicates. No original scientific result, numerical parity or printed-number agreement is inferred. The original RMSE claim remains **HOLD**, and formal curation eligibility remains false.

The standalone [validator](../../../tools/automat_phase4_evaluator_audit.py) accepts a complete collector directory and a fresh output directory. It verifies collection file hashes, the submission/contract binding, source and followup job identities, terminal/followup/accounting receipts, matrix inventory and both selected metric receipts. A missing atomic collection yields `PENDING`; an unsuccessful terminal state is retained without imputing scientific failure. It refuses to replace existing evidence. Only a frozen successful terminal collection can enter numerical replay. This audit checks metric artifacts; it does not independently re-execute or verify every training update or checkpoint.

The evaluator notebook must have SHA256 `ab8d54118f3cbff7845dfabcd516ac9187b0556d0ec05e55b0087929edaec02a`, matching the frozen contract. The method executes the exact recovered notebook's scientific AST prefix (NumPy import, matrix load, allocations, and mean/std loop). Plotting and printing are explicitly excluded. This is **not** a claim of full notebook execution. An isolated Python3.12.14 / NumPy2.4.2 environment is prepared at `.work/phase4-evaluator-env`; no shared environment was modified.

For an eligible float64, finite, nonnegative `(1500,30)` matrix, the validator recomputes the author's first argmin of mean validation MSE and all six Avg/SD values. It checks an independent `math.fsum` implementation with exact index equality and numeric-only `rtol=1e-12`, `atol=1e-15`. It also compares both stored metric receipts, every mean/SD of foldwise square roots, square root of mean MSE, and secondary displayed-precision diagnostics computed from primary author values. These transformations remain distinct. Training is the last training-mode minibatch quantity; no transformation is labelled full-training RMSE. Neither unweighted validation aggregation is labelled pooled validation RMSE. Display agreement is not original scientific acceptance.

Nine **synthetic** tests pass, including nonlinear aggregation, first-minimum ties, invalid matrices, hash/receipt mismatches, missing collection, complete receipt-chain verification and rejection of a wrong finalizer job. Synthetic values are test fixtures only. JSON evidence records helper/test hashes and the current PENDING boundary. Parent automation may run the following once, after the existing collector terminates:

```sh
.work/phase4-evaluator-env/bin/python tools/automat_phase4_evaluator_audit.py \
  --collection-dir .work/phase3-fullrun-watch-v1/collected \
  --author-notebook .work/phase3-fullrun-launch/code/Eval.ipynb \
  --submission docs/automat/phase3/full-run-submission.json \
  --output-dir .work/phase4-evaluator-terminal-v1
```

The output is `evaluator-audit.json` under that new private directory. It can be incorporated into this report only after inspecting its actual status. No training, model inference, publication, or collaborator communication was performed by this audit.
