# AutoMat source and feasibility audit

Audit date: 2026-11-29 (America/Los_Angeles). This is an agent-assisted source audit, not collaborator permission or human scientific sign-off.

## Canonical identity and frozen inputs

- Harness: [JHU-CLSP/AutoMat](https://github.com/JHU-CLSP/AutoMat), inspected commit `c16a60b0a65ef065ba4715a4e8146baf95327c92`.
- Paper: [Can Coding Agents Reproduce Findings in Computational Materials Science?](https://arxiv.org/abs/2605.00803), first author Ziyang Huang, with Yi Cao among authors; [project page](https://jhu-clsp.github.io/AutoMat/).
- Dataset: [jhu-clsp/AutoMat](https://huggingface.co/datasets/jhu-clsp/AutoMat), pinned revision `58d2fe48b90bde4ba05678881e68681302af959f`. The live API resolves this alias to `sheepy928/AutoMat`. The dataset is manually gated; existing local Hugging Face credentials successfully download authorized claim files. Anonymous HTTP 401 is not a blocker for this session.
- The paper describes 85 claims. This frozen release has 74 complete claim metadata/provenance entries and its manifest denominator is 74. The repository tree also contains eight statement-only directories `AUTOMAT-0074`–`0081`, totaling 82 claim statements. Counting folders alone would silently include withheld/incomplete tasks.

The MIT harness license is distinct from dataset and paper rights. The dataset card declares CC BY 4.0 and an access form with a noncommercial-research acknowledgement. Preserve actual card terms and upstream attribution. Harness README explicitly excludes paywalled source PDFs and requires institutional/open-access provisioning. Do not infer permission to publish paper PDFs from the code license or existing data access.

## Original task and evaluation semantics

AutoMat's task is claim-level reproduction, with `agent_view/claim.txt`, optional `agent_view/assets/{custom_code,input_data}`, and `agent_view/paper/`. Evaluator-only materials live in `reference/reproduction.txt`, `reference/impl/src`, and `meta/`. `agents/common.py:setup_tmp_sandbox` copies only `agent_view` into the agent sandbox. Preserve this separation when constructing Docker contexts.

`automat.py` resolves identity from `meta/provenance.json`, runs a general coding agent or AutoMat's PLAN/SETUP/EXECUTE/ANALYZE workflow, then invokes `harness/evaluators/llm_repro_evaluator.py`. That evaluator uses a read-only agent to inspect traces, artifacts, and hidden references, producing a holistic 1–5 score plus methodological fidelity, execution competence, result accuracy, completeness, and scientific rigor. It is not a per-claim executable unit-test suite. Its `success=True` means an evaluation was returned, not that the scientific claim passed. A new deterministic Harbor grader therefore requires a documented operationalization and parity study; mapping process exit zero to scientific reward is invalid.

The [paper runtime appendix](https://arxiv.org/html/2605.00803v1) describes long HPC reproduction workflows. Short CPU analysis pilots are useful integration diagnostics but cannot establish support for long MD/DFT calculations.

## Existing Yi material

The local `ARC/ARC-lean/related-work/automat` is an older harness clone. `ARC/ARC-Formal-Verification/archive/automat_external_validation_20261116` contains a separate 74-claim package/routing audit at the same dataset revision. It reports no independent reproduction runs, and all claims remain UNKNOWN under its receipt gate. That audit must not be reused as successful scientific execution or Harbor parity evidence.

The historical audit records 64 source-paper placeholders and ten same-hash copies whose reference pointers resolve to a different source paper. Live primary verification confirms [arXiv:2510.04892](https://arxiv.org/abs/2510.04892) is the ice paper; the `paper_references.tsv` RMPEA mapping to that arXiv ID is the mismatch requiring repair. Do not relabel the ice claims as wrong solely because the same arXiv URL appears elsewhere.

## Pilot candidates

| Claim | Actual artifacts | Feasibility and limitation |
|---|---|---|
| AUTOMAT-0067 | `W-32.dat`, 103,736 bytes; hidden `Eval24.ipynb`, 1,697 bytes | Smallest real CPU post-processing pilot. Reference plots an offset-line intersection without an extraction/tolerance rule. Added diagnostic obtains 0.35559 GPa rather than claimed approximately 0.30 GPa. Scientific acceptance remains uncalibrated. |
| AUTOMAT-0068 | Three creep traces, about 1.87 MB; hidden `Eval25.ipynb` | CPU analysis with explicit downsampling and tuned difference window. Scientific steady-state selection still needs a policy. |
| AUTOMAT-0009 | `xlo_test.npy`, 9,648,368 bytes; `ylo_test1.npy`, 275,792 bytes; hidden `ref.py` | Promising next scientifically gradeable pilot: explicit mathematical equation, threshold at zero, Class-1 F1. Actual canonical result 0.7167854828256643 rounds to the stated 0.72. Must recover coefficients from source paper; do not expose hidden reference as solver input. |
| AUTOMAT-0063 | `xlo_all.npy`, 140,589,992 bytes and notebook | Correlation computation is inexpensive after data staging; exact feature identities and paper context matter. |
| AUTOMAT-0005 | Four arrays totaling about 118.5 MB; MLP notebook | Poor initial CPU pilot: 1,500 epochs, 10 folds and deep MLP; hidden `ref.py` calls a function defined elsewhere; reproduction instructions mention an Eval notebook absent from this claim's solver assets. |

The full authorized 0067 pack is staged only under ignored `.work/AutoMat-data`; the override source and verifier under `adapters/automat-0067-verifier` contain no gated input. A valid project-level result still requires a calibrated scientific oracle, original-vs-adapted parity, frontier trials, failure attribution, and human acceptance.

## Follow-on 0009 computation

The full 0009 pack was downloaded with the same pinned HF revision. The canonical input has 34,458 rows and 35 descriptor columns, and the binary labels have 34,458 entries. Evaluating the hidden reference equation yields TP=553, FP=302, FN=135 and Class-1 F1=0.7167854828256643 (0.72 at the claim's displayed precision). The minimum absolute decision margin is 0.00041529152405672676, so this observed run has no exactly-zero decisions. This is a source/reference feasibility check, not an autonomous agent trial.

The corresponding source has an open-access author version: [arXiv:2410.14614v2](https://arxiv.org/abs/2410.14614v2), whose title and authors match the [published paper](https://doi.org/10.1016/j.commatsci.2025.114186). Verify the actual downloaded PDF's identity and version before staging. A faithful solver must have access to the scientific equation and feature meaning from that paper; a new task that simply hands over hidden reference coefficients would change the original setting. A future deterministic verifier should check per-row predictions and recomputed confusion counts as well as the reported F1, and reserve a separate pass criterion for scientific agreement at the stated precision.
