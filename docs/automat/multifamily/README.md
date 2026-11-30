# Two additional paper-family feasibility tasks

The prospective [selection contract](selection-contract.json) chose `AUTOMAT-0069` and `AUTOMAT-0053` before new numerical outcomes. They add two paper families beyond the earlier equation/F1 and ice examples. Both are pretrained checkpoint evaluation, not fresh training or new CALPHAD calculations. These are additional papers from a related research group and materials/ML lineage; they do not establish independent domains, laboratories, or data-lineage holdouts.

## Source and criteria

| Task | Source objective and unchanged criterion | Source identity/provisioning |
|---|---|---|
| 0069 | Eight-phase exact-match/subset accuracy from the released trained MLP; original hidden reference explicitly accepts 0.90±0.05 | [arXiv:2408.06237v1](https://arxiv.org/abs/2408.06237v1), title/authors visually verified. Correct OA PDF added to otherwise placeholder paper folder, privately. |
| 0053 | FCC-phase MDN trained with WERCS has lower R² than Gaussian-Noise, evaluated on identical supplied test rows | Bundled PDF already is the correct MDN paper; its metadata arXiv pointer points to the ice paper. Correct primary identity is [arXiv:2604.18322v1](https://arxiv.org/abs/2604.18322v1), with a newer title. Original bundled PDF was retained. |

Exact PDF hashes, differing draft/version hashes and repairs are in [source-identities.json](source-identities.json). Neither PDF nor any input array/checkpoint is committed. Do not assume byte-identical paper versions because their scientific identity matches.

0053's solver-visible notebook omits checkpoint attribution. The overlay explicitly supplies the original reference's mapping (`87`=Gaussian Noise, `298`=WERCS) as a portability repair; no target R² is supplied. That makes this an assisted adaptation, not evidence of original procedural-recovery difficulty. 0069 has one checkpoint and needs no attribution repair. Both tasks preserve all source test rows and checkpoint weights.

## Numerical evidence executed locally

| Task | Canonical result | Original/adapted Torch predictions | Independent NumPy grading |
|---|---|---|---|
| 0069 | 4,468/4,933 complete phase sets correct; accuracy **0.9057368741131158** | All probabilities and bits exactly equal | Pass; maximum probability difference 5.5432e-6 |
| 0053 | Gaussian R² **0.987042074404278**; WERCS **0.9507638931001579**; lower-WERCS relation holds on 48,406 rows | All Gaussian and WERCS predictions exactly equal | Pass; maximum mean-prediction difference 2.6822e-6 |

Source notebook cells were concatenated without changing their scientific code, run with CPU-only checkpoint loading (`map_location='cpu'`, `weights_only=True`) and one CPU thread, and compared with separate Torch functional inference. Original stdout and hashes are in `original-reference-0069.json` and `original-reference-0053.json`. The original sklearn R² printing uses float32 reductions (`0.9870420694351196` / `0.9507638812065125`); the table above recomputes from identical raw predictions in float64. This tiny reduction difference is numerical, not a changed scientific threshold.

The primary MDN paper's supplementary Table I (physical PDF page37) lists Gaussian Noise 0.98 and WERCS0.95. The canonical checkpoint's Gaussian R² rounds to0.99 under ordinary two-decimal rounding. **The chosen claim is the relative ordering only**; the current result does not certify every scalar in the paper's table. The criterion was not loosened after observing that discrepancy.

The independent grader uses NumPy affine/tanh/sigmoid/softmax operations on trusted source weights, separately from Torch inference. It checks every per-row output, finite values, input hashes, scientific metrics and method-artifact presence. Predetermined `rtol=1e-5,atol=1e-5` cover independent float32 inference; summary consistency uses `rtol=1e-6,atol=1e-7`. Positive reward requires the original selected scientific criterion; summaries cannot pass by merely asserting success. No submitted executable or submitted checkpoint is executed/deserialized by the grader. Trusted source weights are loaded with Torch `weights_only=True`.

Fifteen synthetic unit tests passed under Python3.12/NumPy2.2.6, covering known exact metrics and no-op, malformed/forged summary, wrong predictions, NaN, modified provenance and absent method reports. The test arrays are synthetic fixtures, not extra benchmark claims. Docker/Harbor and autonomous-agent trials are run by the parent campaign and have separate receipts; the local evidence here alone is not a completed curation.

## Reproduce

Stage private task workspaces from an authorized pinned source snapshot:

```bash
uv run python tools/automat_multifamily.py stage \
  --source-dir .work/AutoMat-data --output-dir .work/phase2-staged-new
```

The resulting `tasks/automat-{0069,0053}` folders accept ordinary Harbor oracle/nop/codex commands. Source assets go only in `environment/agent_view`; trusted grading copies go under `tests/reference`. Generation uses the existing generic adapter and standard library. The frozen parent-run workspaces are `.work/phase2-staged-v2/tasks`; source build timeout was aligned to the target600s protocol before those runs.

For unchanged reference replay use an isolated environment (do not replace the project's shared interpreter):

```bash
uv run --no-project --python 3.12 --with torch==2.6.0 --with numpy==2.2.6 \
  --with scikit-learn==1.6.1 --with pandas==2.2.3 --with matplotlib==3.10.0 \
  python tools/automat_multifamily.py original-reference \
  --source-dir .work/AutoMat-data --output-dir .work/original-0069-new --task-ids 0069
```

Repeat with0053 and a fresh output root. The tool refuses existing destinations. Raw arrays, checkpoints, extracted original code and original prediction arrays remain private. Its compact JSON receipt contains source/code/input hashes, original stdout and full prediction comparisons.

## Latent-operator follow-up, not a reduced proxy

The initial2GB provisioning cap excluded0083–0093: each pack depends on the same3,174,894,480-byte `shearFailure_merged.mat`. Parent later authorized up to4GB for future qualification; no3GB data download was needed for this bounded task selection. Notebook-only inspection shows a real AE+LatentDeepONet training workload, not checkpoint inference: 26,244 spatial points,59 times, latent dimensions9/25/49/64,1,000 AE plus5,000 DeepONet epochs per dimension atseed2. The claim asks seeds2/12/22/32/42 but the pinned HF pack contains only seed2's reference notebook. The supplied source GitHub URL returned404 through git and primary web lookup. This is a source/provisioning gap to resolve, not permission to invent missing seed notebooks or call subsampled/truncated training an unchanged reproduction.

All current overlays retain `production_ready=false` and `curation_eligible=false`. Original holistic judge parity, broader methodological validity, data-distribution review and official index/contributor acceptance remain separate gates.
