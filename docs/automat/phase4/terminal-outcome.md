# 0005 full-run terminal outcome

**Current result:** source job **2392017 timed out** at its 24-hour wall limit. The source did not complete the ten-fold schedule. The scheduler records `TIMEOUT`; this is **not a recorded Slurm OOM**. The 8 GiB allocation was almost fully used, so memory pressure was severe and remains a risk, but neither the terminal state nor the available logs prove an OOM event or identify a unique performance bottleneck.

## Bound scheduler and artifact evidence

- Source job 2392017: `TIMEOUT`, elapsed `1-00:00:18`, four CPUs, requested 8 GiB. Batch row: `CANCELLED`, exit `0:9`; cluster stderr records the scheduler's `SIGTERM` near the wall limit. No `OUT_OF_MEMORY` state is present.
- Peak RSS: `8,386,412 KiB` = about `7.9979 GiB`, only `2,196 KiB` (about `2.14 MiB`) below 8 GiB. This establishes near-limit memory use, not an OOM kill.
- Accounting reports `TotalCPU=3-05:47:39`, `MaxDiskRead=425.08M`, `MaxDiskWrite=317478.36M`. The original implementation's first-fold output policy produces unusually large repeated writes. The available evidence cannot attribute the timeout to I/O, memory pressure, or a single long-running operation.
- The preserved `science.stdout` has **8,745** epoch records and is an exact prefix of the frozen 15,000-record schedule: five complete folds and fold 6 epochs 0–1244 (58.3% visible). The terminal inventory contains 1,500 first-fold checkpoints and first-fold-only arrays. It has no full `CNN_Accuracy.npy`, `Post_analysis_train.npy`, or `Post_analysis_test.npy`.
- The progress journal has 506 records; its longest interval between records is 13,768 seconds (3 h 49 min). This is an observability gap, not proof that the process was deadlocked. The stdout is buffered, so its visible epoch prefix is a lower bound on computation reached.
- The finalizer's `Training state belongs to another contract` text is a misleading error for this terminal case. No `training-state.json` existed after the timeout; the finalizer constructed a `missing_training_state` placeholder without contract metadata, then a provenance guard rejected that placeholder. This does **not** establish that an actual training state or frozen contract was altered.

The raw compact logs were copied into the private ignored workspace at `.work/phase4-terminal-forensics-2392017/`. SHA256 values are in [terminal-outcome.json](terminal-outcome.json); the source run and its outputs remain on Skipjack. The immutable collection/finalizer receipts and local hash bindings are retained under `.work/phase3-fullrun-watch-v1/collected/`.

## Independent evaluations

- Terminal validator **2392018** completed successfully (2 CPUs, 9 seconds). It rehashed the retained source outputs and bound the final receipt and accounting. Its success means the terminal evidence was recorded and integrity-checked; it does not mean the science run succeeded.
- Independent full-run checkpoint audit **2395520** completed successfully as a process (2 CPUs, 2 seconds), but returned `unavailable` before loading checkpoints because `training-state.json` was absent. `checkpoint_recovery_verified=false`.
- The author evaluator and the independent NumPy evaluator did not run on a complete matrix. The final receipt has `analysis={}`, both metrics paths `null`, and `author_numpy_parity_verified=false`; the guarded evaluator correctly returned `terminal_not_eligible_for_successful_matrix_replay`. This is **not a parity disagreement**.
- The frozen final manifest binds all 1,500 first-fold checkpoint files. Earlier pilot recovery receipts loaded epochs 0, 186, 187, and 188; those four files are byte-identical to the corresponding final-manifest entries. That is limited prior readback evidence only. It does not show epoch 1499, an author-selected checkpoint, a training-state restore, or resumed-trajectory recovery.
- Original paper RMSE acceptance remains **HOLD**. The code-reported-MSE schedule is **incomplete / censored by the wall limit**. There is no full-run scientific pass, selected epoch, author-parity result, formal curation eligibility, or benchmark admission.

## Follow-up boundary

Failure evidence is retained and the reason is classified as **wall-time timeout with extreme memory pressure**, with no confirmed OOM. Separate bounded read-only audit **2419674** completed under a new contract. It verified epoch 0 and1499 checkpoint readability, tensor finiteness and parameter changes; the permitted conclusion is `partial_first_fold_checkpoint_readability_verified`. It cannot repair the missing training state or turn this attempt into a full recovery. Any new full run needs a separately frozen execution/resource contract based on measured throughput and I/O, plus explicit treatment of the near-limit RSS; it must preserve this timed-out attempt as a negative/censored execution outcome. See [the isolated partial checkpoint report](checkpoint-partial-report.md) and its [collection receipt](checkpoint-partial-collection.json).

These checks were agent-assisted and independent of the original producer path. They are not source-author, Paula Clancy, Harbor-Master owner, or human scientific sign-off.
