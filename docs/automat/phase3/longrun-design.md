# Phase3 full source-code MSE run: launch and terminal design

The producer is `tools/automat_phase3_longrun.py`; the exact proposed contract and two Slurm scripts are `longrun-design-contract.json`, `longrun-design-science.slurm`, and `longrun-design-finalize.slurm`. The original `AUTOMAT-0005` RMSE claim remains HOLD. This is one fresh `explicit_code_reported_mse_variant`, not a scientific acceptance, resume, original-task relabeling, or Harbor-on-Slurm qualification.

## Feasibility and source fidelity

Read-only checks on 2026-11-30 found med's three-day partition limit, no additional MaxWall value reported for QOS `jhu`, and 5.7 TiB free of 9.1 TiB on project scratch. `quota -s` did not report a quota. The prior source run used about 95.3% of its four CPUs; its first-fold checkpoint rate projects 13.03 hours for 15,000 epochs, without a completion guarantee. Keep the qualified four-thread CPU profile: no performance probe or changed mathematical source is introduced. The source's repeated first-fold array writes total about 308.58 GiB logical I/O, while projected final retained output is about 2 GiB; peak storage and cumulative I/O are different budgets. Slurm reported `billing=24,cpu=4` for the pilot: the 96-core-hour cap is a CPU resource cap, not a dollar/billing-unit estimate.

The new main allocation is four CPUs, 8 GiB, 86,400 seconds, with an 85,800-second source watchdog and 4 GiB output watchdog. One `afterany` finalizer is capped at one CPU, 4 GiB and 600 seconds: maximum combined allocation is 96 + 1/6 CPU-core-hours. Both scripts use `--no-requeue`. No source/pilot output is deleted or archived, and no S3 operation occurs. Existing source and package paths are reused without modifying permissions or contents; this is read-only **use**, not an OS-enforced read-only mount.

The HF notebook contains definitions/seeding but no top-level training invocation; the separate HF reference invokes training once. The controller checks the 0+1 AST invocation counts, hashes the unchanged sources/data, and delegates to the exact historical executor. Do not execute the author notebook's appended invocation as well. Scientific settings remain 1,500 epochs × ten folds, original seeds, hyperparameters, data split and optimizer. The new controller's metadata scan runs every 60 seconds rather than repeatedly scanning 1,500 files every two seconds.

## Parent launch preparation (no submission performed by this design task)

1. Commit the verified producer snapshot. Bind its full commit ID in `source_commit`; after the parent's final review set `launch_authorization` to `authorized_by_parent`. Freeze the resulting contract **before** submission; do not change any input/code/hash after release. The pending design file deliberately fails launch admission until this occurs.
2. Create a fresh private local staging folder, containing only the following allowlisted small files. Rename the remote contract/scripts as shown. No credentials, SDK environments, source arrays or pilot checkpoints belong in this payload:

| Remote path | Local source |
|---|---|
| `contract.json` | finalized `longrun-design-contract.json` |
| `science.slurm` | `longrun-design-science.slurm` |
| `finalize.slurm` | `longrun-design-finalize.slurm` |
| `code/automat_phase3_longrun.py` | `tools/automat_phase3_longrun.py` |
| `code/automat_longrun.py` | unchanged `tools/automat_longrun.py` |
| `code/automat_phase3_metrics.py` | `tools/automat_phase3_metrics.py` |
| `code/automat_longrun_full.py` | unchanged historical metric loader |
| `code/Eval.ipynb` | `.work/automat-0005-upstream/Eval.ipynb` (verified SHA in contract) |
| `code/METRIC_DECISION.md` | `docs/automat/phase3/METRIC_DECISION.md` |
| `code/metric-audit.json` | `docs/automat/phase3/metric-audit.json` |

3. On Skipjack create exactly this fresh root, then point its `source` link at the retained pilot source. Transfer only the allowlisted small code/metadata payload; this is editing/staging, not bulk scientific-data movement:

```bash
ssh skipjack 'test ! -e /home/jhu/ycao73/scratch_pclancy3/yi/automat-harbor/20261130-0005-code-mse-v1 && mkdir -p /home/jhu/ycao73/scratch_pclancy3/yi/automat-harbor/20261130-0005-code-mse-v1/code && ln -s /home/jhu/ycao73/scratch_pclancy3/yi/automat-harbor/20261129-0005-longrun-v1/source /home/jhu/ycao73/scratch_pclancy3/yi/automat-harbor/20261130-0005-code-mse-v1/source'
```

Retain the pilot source and `packages` dependency throughout the full run. The main script loads `gcc/9.3.0` and `pytorch/2.10.0-b200-py3.11`, uses the existing run-specific packages, fixes OMP/MKL/OpenBLAS to four threads, and redirects Matplotlib's cache to the new scratch root. The controller checks exact scientific package versions before source execution. **Do not run the full input-hashing preflight on a login node**; input hashing and source compute occur in the allocation.

4. Submit the science job **held**, register its terminal dependency, record job IDs and contract hash, then release it. Parse exactly one numeric job ID from each `sbatch --parsable` output (billing banners can appear). The following are command shapes, executed from the new remote root after final approval:

```bash
sbatch --parsable --hold science.slurm
# Record its numeric SOURCE_JOB_ID, then:
sbatch --parsable --dependency=afterany:SOURCE_JOB_ID finalize.slurm SOURCE_JOB_ID
```

Before release, write `launch-receipt.json` atomically with `source_job_id`, `followup_job_id`, and `contract_sha256`. The controller cross-checks a present launch receipt against actual `SLURM_JOB_ID`. Once both jobs are registered and the frozen payload is verified, use `scontrol release SOURCE_JOB_ID`. Holding the main job until its terminal dependency exists avoids a scheduling gap. Do not release if terminal submission fails; reconcile scheduler state rather than submitting an unregistered second training attempt.

## Automatic terminal evidence and collection

The main job's EXIT handler invokes the finalizer. A separate `afterany` job handles hard OOM, node failure or scheduler termination even if no Python terminal state could be written. Missing state cannot become success. Training-state contract/driver/job identity, current source hashes, exact 15,000 logged epoch sequence, complete finite loss matrix and source-shaped/nonzero post arrays are checked. Per-fold padding/population is not independently verified; zeros and integer-cast labels are not reinterpreted as true RMSE data.

Successful postprocessing runs a **fresh frozen independent producer in an immutable attempt directory**, then executes the unchanged author NumPy evaluator directly. Author NumPy epoch/Avg/SD values are primary. The selected epoch must match exactly and all six Avg/SD scalars must agree within relative 1e-12 / absolute 1e-15; disagreements close the parity gate without selecting a nicer epoch. Display-boundary differences show both labelled values. Same-epoch sqrt diagnostics remain separate from original RMSE acceptance. New first-fold checkpoints 0, 1499 and the selected epoch are loaded with `weights_only=True`; state keys and nonzero learned-parameter change are recorded.

The afterany job rehashes output/analysis artifacts and emits accounting plus `terminal-followup-receipt.json`. No training retry, cron task, recurring Codex automation or automatic PR push occurs. The optional parent-launched bounded local collector is:

```bash
nohup .venv/bin/python tools/automat_phase3_longrun.py watch \
  --host skipjack \
  --remote-root /home/jhu/ycao73/scratch_pclancy3/yi/automat-harbor/20261130-0005-code-mse-v1 \
  --output-dir .work/phase3-0005-watch-v1 --seconds 90000 --poll-seconds 60 \
  > .work/phase3-0005-watch-v1.console.log 2>&1 < /dev/null &
```

The output directory must be new. The watcher retries transient SSH/SCP failures within 25 hours, retains failed transfer attempts, and atomically publishes only a verified collection. The complete 360 KiB loss matrix and compact contracts/receipts/selected metrics suffice for local summary; large post arrays and weights remain private on scratch. Missing required success artifacts or an integrity mismatch never becomes a verified successful collection. Mac sleep or watcher termination cannot remove remote Slurm terminal receipts; a later one-shot `collect` can read them without retraining.

## Verified checks

Fifteen new controller regression tests and eight metric tests pass (23 total): original HOLD/launch gating, single invocation, selected-epoch/six-scalar parity, old contract/driver/job state rejection, cached-final provenance, fresh metric recomputation despite poisoned cached diagnostics, unique partial transfer retries, required collection artifacts, SSH255/timeouts, and fatal integrity mismatch. Historical producer files remain unchanged. The parent performs final full-suite and committed-source admission before submission.
