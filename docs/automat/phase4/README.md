# Phase4: full-run terminal outcome and independent audits

## Current result

Source job **2392017 ended `TIMEOUT` at its 24-hour wall limit**. It did not complete the ten-fold schedule. Slurm did not record an OOM, but the peak RSS was 8,386,412 KiB (7.9979 GiB of an 8 GiB request). The [terminal outcome](terminal-outcome.md) and [machine-readable receipt](terminal-outcome.json) bind scheduler, collection, evaluator and log evidence.

Terminal validator **2392018 completed** and rehashed retained outputs. Full checkpoint audit **2395520 completed with `unavailable`** because `training-state.json` was absent; it returned before loading checkpoints. Author evaluator parity is **not evaluated** because the complete matrix is absent, not a disagreement. Separate read-only audit **2419674** verified partial first-fold checkpoint readability for epochs 0 and1499 only.

Original paper RMSE acceptance remains **HOLD**. No full-run scientific result, author/independent parity result, selected epoch or formal curation eligibility is claimed.

## Result detail

- The final stdout has8,745 epoch lines, a strict prefix of the15,000-epoch schedule: five complete folds plus fold6 epochs0–1244. The manifest contains1,500 first-fold checkpoint files, but no full `CNN_Accuracy.npy` or full post-analysis arrays.
- Slurm records `TIMEOUT`, elapsed `1-00:00:18`, batch `CANCELLED/0:9`, total CPU `3-05:47:39` and MaxDiskWrite `317478.36M`. The progress journal contains506 records with a longest3h49m interval. These show a hard wall-time cutoff, extreme memory pressure, high I/O and an observability gap; they do not prove OOM or identify one causal bottleneck.
- The finalizer message “Training state belongs to another contract” arose because the timeout left no `training-state.json`; its missing-state placeholder lacked contract metadata and was rejected by a provenance guard. No actual contract mutation was established.
- Evaluator output: `terminal_not_eligible_for_successful_matrix_replay`; no full matrix or metric receipts existed, so neither author nor independent metrics were computed.
- Full checkpoint audit2395520 remained unavailable. A new isolated audit2419674 matched frozen sizes and hashes before loading only checkpoint epochs0 and1499 with CPU `weights_only=True`; all model/optimizer tensors were finite and all26 learned weight/bias tensors changed. This establishes **partial first-fold checkpoint readability only**, not training-state or trajectory recovery. See the [audit report](checkpoint-partial-report.md), [contract](checkpoint-partial-contract.json), and [collected receipt inventory](checkpoint-partial-collection.json).

The original pre-terminal [completeness snapshot](completeness-audit.md), [resource/checkpoint snapshot](checkpoint-report.md), [evaluator protocol](evaluator-audit.md), and [20 targeted synthetic tests](test-verification.json) are retained with their original scope. Four additional prelaunch tests checked the partial audit's fail-closed behavior; none of these synthetic tests is a scientific result.

## Next decision

Any new full execution needs a separately frozen resource and I/O plan based on this attempt's throughput, with explicit treatment of near-limit RSS. The timed-out attempt and its receipts must remain intact as an incomplete/censored execution outcome. No retry, source change, data cleanup or curation publication was triggered automatically.

Remaining curation gates include source-author clarification of RMSE versus code-reported MSE, rights/release decisions, signed contributor membership, provider/store access, and human scientific/difficulty selection. Agent-assisted review does not replace source-author, Paula Clancy, Harbor-Master owner or human sign-off.
