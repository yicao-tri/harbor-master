# Native Slurm long-compute lifecycle qualification

This line tests a real AutoMat training workload under a bounded CPU allocation. It does not call a sleep/stress test scientific reproduction, does not shorten the source epoch/fold schedule, and does not equate a native Slurm execution with a Harbor container pass.

## Frozen scientific and operational scope

The selected task is `AUTOMAT-0005`, from the BCC refractory-alloy family. Selection preceded new execution outcomes: its authorized four input arrays and full MLP notebook were already available, and its original computation is genuinely longer than the first equation-only CPU pilot. The unchanged notebook defines 1,500 epochs and ten folds, NumPy/Torch seeds 123456, and split seed 1. The unchanged reference script calls the published model configuration. The missing downstream `Eval.ipynb` prevents certifying the stated training RMSE even if the source-training procedure finishes.

`contract.json` fixes source hashes, a 4 CPU / 8 GiB / 12-minute Slurm allocation, a 600-second science watchdog, one attempt, and a 4 GiB new-output storage cap. Budget expiry is recorded as **budget censoring**, not an autonomous agent failure or scientific refutation. Checkpoints and partial arrays are retained, hashed and checked for readable recovery where available. The watchdog terminates the process group and retains terminal receipts rather than relying on a vanished process or exit zero.

The remote root is `/home/jhu/ycao73/scratch_pclancy3/yi/automat-harbor/20261129-0005-longrun-v1`. Existing RSI checkouts, environments and jobs are not modified. The mount reported 5.8 TiB available of 9.1 TiB (62% available); `quota -s` produced no quota data. The 4 GiB run budget preserves well above a 20% filesystem reserve, but an unreported user quota is not claimed verified. No source deletion, reclamation, S3 archival or retention-policy change occurs.

## Environment and staging

Prefix `AGENTS.md` was read before remote writes. Bulk input transfer/extraction and verification take place inside a bounded Slurm allocation; the login node performs only metadata/editing/scheduler work and forwards the stream. Setup job `2377132` uses one CPU, 2 GiB and a five-minute cap. The existing shared `pytorch/2.10.0-b200-py3.11` module is read-only; missing scientific dependencies are installed only under this new root's `packages/`. No Mac account tokens are copied. The exact executed setup is preserved as `setup-executed.sh`; resulting environment versions are retained in receipts. One operational deviation is explicit: this initial setup did not pin `PIP_CACHE_DIR`, so pip may have used an existing home cache. No existing cache is deleted or relabeled. The corrected future `setup.sh` explicitly places the cache under the new campaign scratch root; it was not substituted into the historical run.

No Apptainer/Singularity executable was found on the login PATH. This native environment qualification therefore does **not** qualify Docker, a Harbor Slurm backend, a 24-hour run, a GPU profile, or a production curation task. The operational result is useful evidence for designing that future integration, not a reason to remove curation restrictions.

## Lifecycle tools

`tools/automat_longrun.py` supplies source-integrity verification, unchanged notebook/reference execution, watchdog/process-group cleanup, checkpoint manifests/recovery, scheduler submission/status, receipt-bound cancellation, and compact artifact retrieval. `science.slurm` is the exact prospective allocation script. Submission refuses an existing receipt and creates a local submission lock; an ambiguous scheduler response must be reconciled with Slurm before retrying.

Use a fresh submission receipt with:

```bash
uv run python tools/automat_longrun.py submit --remote-root /home/jhu/ycao73/scratch_pclancy3/yi/automat-harbor/20261129-0005-longrun-v1 --receipt docs/automat/longrun/submission.json
uv run python tools/automat_longrun.py status --job-id JOB_ID
uv run python tools/automat_longrun.py retrieve --receipt docs/automat/longrun/submission.json --output-dir .work/longrun-retrieved-new
```

Cancellation, if required, additionally needs the matching recorded receipt and exact job ID. Do not substitute another user's or active campaign's job. The raw training outputs remain private on scratch; only compact execution/provenance evidence belongs in Git. Scientific completion, storage retention and initiative/index acceptance remain separate states.

## Terminal qualification and recovered source defect

Science job **2377172** reached **189 first-fold checkpoints** before the registered 600-second watchdog terminated its process group. Terminal state is `budget_censored`, source exit `-15`; elapsed wrapper time was about **602.23 s**. Source input hashes remained unchanged. Child CPU use was about 2,295.50 seconds and child max RSS about 1.87 GiB; Slurm reported batch MaxRSS 2,418,312 KiB (about 2.31 GiB) and TotalCPU 38:19.646. Retained raw outputs total 501,313,553 logical bytes, below the declared storage budget. This is successful timeout/provenance qualification on genuine training, not completed training or claim reproduction.

Post-hoc recovery job **2377371** completed with no new training. Numerically selected epochs **0 and 188** load successfully; **26 learned weight/bias tensors changed**. A 1,986,560-byte private checkpoint bundle was retrieved, its remote SHA-256 matched locally, and both extracted checkpoint hashes matched the terminal manifests. The 189-checkpoint first-fold write rate projects approximately **13.03 hours** for 15,000 epochs under a naive constant-rate extrapolation. That projection is descriptive: first-fold checkpoint I/O differs from later folds and cluster conditions may change.

The missing author evaluator was recovered at [author repository path 2](https://github.com/ashargh1/LLM/tree/8c7dbb5ffcf986cc7db088f86fd840c755ad4f56/2), commit `8c7dbb5ffcf986cc7db088f86fd840c755ad4f56`. Its SHA-256 is in `source-evaluation-audit.json`; AST comparison confirms the HF training function and reference entrypoint match the author implementation. The recovered evaluator chooses the epoch with the lowest mean validation loss, then reports the mean and population standard deviation of the ten training-loss entries at that epoch.

**Decisive metric conflict:** those entries are the released notebook's *last-minibatch MSE*, yet the benchmark claim/evaluator plot calls the quantity RMSE. The evaluator applies no square root. We do not silently add a square root, substitute whole-training-set loss, infer a tolerance, or spend another 13–24 hours before the intended metric is clarified. A synthetic arithmetic control in the tests demonstrates the mismatch without pretending to be a real training result.

The prospective full-run profile (`full-run-contract.json`, `full-run.slurm`) is **HOLD / NOT_SUBMITTED**, reason `metric_definition_conflict`. It proposes a fresh source-seeded start, four CPUs, 8 GiB, a 24-hour allocation and a 23h50m science watchdog, not a resume from incomplete RNG state. `tools/automat_longrun_full.py preflight` intentionally refuses this held contract. Its completion gate requires all 1,500×30 finite loss entries plus full-shaped, finite post-analysis arrays; metrics retain the original code's quantity and conflict label. Two valid resolution routes remain explicit: an intentionally renamed code-reported-MSE variant, or a traceable author/domain clarification of the original RMSE claim. Neither is inferred from agent checks.

## Public-source feasibility, distinct from licensing

Anonymous HTTP GET of all four author Git-LFS media objects retrieved **118,537,064 bytes**, each byte-identical to the pinned HF input and its Git-LFS SHA-256 OID. `upstream-public-manifest.json` records the pinned API file listing; `public-source-byte-parity.json` records the actual downloads without tokens or Authorization headers. This supports an explicitly named public-source subset's provisioning feasibility, not relabeling the entire gated AutoMat dataset. GitHub's license endpoint returned 404; no redistribution grant is inferred from anonymous access. Raw arrays and checkpoint weights remain private.

Validation: `uv run python docs/automat/longrun/validate.py --require-private-readback` passes the source/contract/worker/recovery/public-byte-parity checks and confirms the full-run HOLD. Eight targeted lifecycle/metric regression tests pass.
