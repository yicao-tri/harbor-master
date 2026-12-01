# Independent long-run health and checkpoint verification

**Terminal update:** source job2392017 later ended `TIMEOUT`, without `training-state.json`. Full independent audit2395520 completed but returned `unavailable` before checkpoint loading. The separate partial-readability forensic audit is documented in [checkpoint-partial-report.md](checkpoint-partial-report.md); the preparation notes below are a historical snapshot.

At 2026-11-30 20:57 UTC, scientific source job **2392017 remained RUNNING**
(03:14:30 elapsed, csr059), and durable terminal job **2392018 was PENDING**
on its `afterany:2392017` dependency. No terminal, training-state or followup
receipt existed. Results and full-run checkpoint recovery cannot yet be reported
as verified. These are agent-assisted operational checks, not human sign-off.

The stdout log contained 3,662 epoch lines: two complete 1,500-epoch folds and
third-fold epochs 0–661. Source stdout is block buffered, so its latest printed
epoch can lag actual training. Approximately 24% of the schedule is visible.
An elapsed/visible-epoch extrapolation suggests roughly 13.3 hours total and
10 hours remaining, but this is provisional: the first fold performs about
309 GiB of repeated prefix-array writes, unlike later folds. Output plateau
after fold 0 is expected: 1,505 files, 1,780,584,858 logical bytes; source saves
intermediate arrays and the 1,500 checkpoints only for `cv_num == 0`.

The important resource risk is memory. At 20:57–20:58 UTC, `sstat` reported
MaxRSS **8,344,928 KiB (~7.96 GiB)** and AveRSS 8,321,432 KiB against the
8 GiB allocation. No stderr error was present, and cumulative CPU time continued
increasing. The original source stores non-detached final-epoch training
predictions into post-analysis tensors (notebook JSON lines 152–168), detaching
only for NumPy serialization. Autograd graph retention is a plausible explanation
for memory beyond the short pilot's 2.31 GiB peak; causality is unproven. No
source change, cancellation, resource increase or retry has been performed. A
future OOM would be an execution/resource outcome, not evidence that the paper's
scientific claim is false.

Terminal job 2392018 requests `ReqTRES=cpu=1,mem=4G`, while pending scheduler
metadata reports NumCPUs=2 and CPUs/Task=2. Independent cluster configuration
inspection found `SelectTypeParameters=CR_CORE_MEMORY` and med
`MaxMemPerCPU=4000` MiB; a 4 GiB=4096 MiB request is consistent with normalization
to two CPUs. The pending job has no AllocTRES yet. The contract's original
1/6 CPU-hour terminal estimate therefore undercounts a possible two-CPU
allocation; actual accounting must govern the final resource report. No scheduler
setting was changed.

## Prepared independent terminal audit

The new script, contract and Slurm file in this directory are **prepared only**;
no audit job has been submitted. The proposed allocation is explicitly two CPUs,
4 GiB, no GPU, at most 600 seconds (at most 1/3 allocated CPU-hour), no requeue,
dependency `afterany:2392018`, and a separate audit root. The audit checks source,
contract, driver, source/followup job identity and final/accounting bindings.
Only after a successful frozen source artifact gate does it rehash selected metrics, the loss matrix and the three selected
checkpoint files against the retained manifest, then independently load each distinct epoch among 0, 1499 and
the actual author-selected epoch once, using `weights_only=True`. It checks
finiteness throughout model and optimizer states and nonzero learned parameter
change between epochs 0 and 1499. It imports no producer code, runs no training,
and writes only to the isolated audit root. Negative or missing terminal evidence
is reported unavailable, never scientific success.

The existing producer finalizer already promises those three checkpoint
readbacks; this additional run is an independent verification of retained bytes.
Its scope remains first-fold post-update checkpoint recoverability, not recovery
of the all-fold stochastic training trajectory. Original RMSE acceptance remains
**HOLD**, and formal Harbor curation eligibility remains false.

Local verification: six fail-closed tests pass (Slurm admission, live-job
rejection, stale training contract rejection, safe paths, and negative terminal
non-promotion with source bytes unchanged; actual submission-record copy binding). No Torch load or bulk hash ran on
a login node during these health checks.

After parent review, prepare the new audit directory and copy `checkpoint-report-audit.py`, `checkpoint-report-contract.json`,
`checkpoint-report-audit.slurm`, and the unchanged existing
`docs/automat/phase3/full-run-submission.json` as `source-submission.json`.
The launch-record copy SHA is frozen in the audit contract; no missing historical
producer-root launch receipt is synthesized. Submit exactly once using
`sbatch --parsable --dependency=afterany:2392018 checkpoint-report-audit.slurm`.
Record its returned job ID before claiming admission. The source root and pilot
remain retained and unchanged. Preserve any failed audit root; no automatic retry.
