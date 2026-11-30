# AutoMat → Harbor: first integration evidence

**Historical phase1 report.** The observations and “unmeasured/outstanding” statements below describe the first milestone and are preserved unchanged. Later source-judge comparisons, scientific controls, additional paper families, long-compute qualification and actual target-index preflight are in [phase2 results](phase2/RESULTS.md) and [current state](CURRENT_STATE.md). They do not retroactively change this phase's experiments or establish formal curation acceptance.

Status: local feasibility evidence, 2026-11-29 (America/Los_Angeles). Branch `yicao`. Implementation source commit: `5784c60`. Yi owns this integration; agent-assisted implementation and cross-review are not personal scientific sign-off by the source authors or Paula Clancy.

## What the evidence establishes

The standard-library adapter deterministically maps the 74 released AutoMat metadata entries into Harbor workspaces, preserves available original claim text and solver-visible assets, and excludes eight statement-only entries with recorded reasons. The current local source snapshot is partial: all metadata are present, while full asset provisioning and paper verification have only been performed for the selected pilots. This is a workspace-conversion result, not certification of all 74 task environments. Two explicitly scoped CPU overlays execute through real Harbor 0.26 Docker trials. One reproduces a published numerical equation/test-set claim; the other exposes an unresolved scientific acceptance convention. The other 72 workspaces have not acquired validated scientific graders or runtime environments merely by being generated.

| Executed check | AUTOMAT-0009 | AUTOMAT-0067 |
|---|---|---|
| Sandbox adapter generation repeated | Identical task digest | Identical task digest |
| Harbor schema and Docker execution | Passed | Passed |
| Fresh-container oracle runs | 3/3 reward 1, zero exceptions | 3/3 reward 1, zero exceptions |
| No-op negative control | Reward 0, zero exceptions | Reward 0, zero exceptions |
| Numerical result | Class-1 F1 = 0.7167854828256643 → 0.72 | Yield stress = 0.355587751907476 GPa |
| Scientific interpretation | Released-equation/test-set numerical criterion met | Approximately 0.30 GPa claim has no calibrated acceptance rule |
| Original holistic LLM-judge parity | Unmeasured | Unmeasured |
| Formal curation | Blocked pending review | Blocked; diagnostic only |

These oracle repetitions test deterministic execution; they are not autonomous model trials or independent scientific replications. There is no model pass-rate estimate in this table.

## Numerical reference portability

For 0009, the unchanged upstream `reference/impl/src/ref.py` was executed with NumPy 2.2.6 and scikit-learn 1.6.1. Three replays in one Python process gave the same F1. All **34,458** binary predictions matched the adapted reference, with TP=553, FP=302, FN=135 and TN=33,468. The Harbor verifier separately recomputes every decision score, prediction and confusion count using the published equation. This establishes numerical reference agreement on the supplied arrays; it does not compare the two holistic judges, retrain a model, validate independent labels, or establish autonomous scientific-method fidelity.

The correct author PDF is arXiv `2410.14614v2`, whose Eq.(1) was visually checked on PDF page 25. The adapter supplies the otherwise absent array-column mapping and points to the equation and existing normalization. Those are declared portability aids. Performance on this task must not be described as the original unassisted procedural-recovery difficulty. The acceptance criterion uses the claim's displayed two-decimal precision; it is an explicit operationalization rather than an upstream executable tolerance.

For 0067, the released notebook fits the first 20 points despite a comment saying 21 and plots an offset line without specifying intersection extraction. The overlay adds a documented first-crossing interpolation convention. The resulting 355.59 MPa differs from the approximate 300 MPa claim. Reward 1 certifies internally consistent evidence only; `scientific_claim_verdict=uncalibrated` remains mandatory. The verifier does not establish a fresh MD reproduction.

Both graders reject missing/malformed evidence, altered predictions/curves, forged summaries, non-finite outputs and no-op submissions in targeted tests. They check submitted analysis/report presence but do not execute or semantically certify the submitted analysis. An agent could still construct consistent evidence without running the submitted script; that limit prevents a broad methodological-fidelity claim.

## Autonomous feasibility pilot

A single 600-second Codex trial on 0009 was specified before execution in [the pilot contract](evidence/agent-pilot-contract.json). Its purpose is a feasibility demonstration. Exact launch provenance is in [the launch receipt](evidence/agent-launch-receipt.json). The terminal result is **reward 1, no exception, 238.484799 seconds of agent execution**, with the same Class-1 F1 0.7167854828256643. This is one successful feasibility attempt, not a success-rate estimate or a frontier difficulty qualification. See [the terminal receipt](evidence/agent-result-receipt.json) and [the submitted executable/report](evidence/agent-0009/report.md).

A post-hoc replay ran the actual submitted `analysis.py` in a fresh Docker container, with network disabled and no credentials, using NumPy 2.5.5. The executable regenerated `model.json`, every prediction, `result.json` and `report.md` byte-for-byte. The [replay receipt](evidence/agent-code-replay-receipt.json) strengthens reproducibility for this one submitted program; it is not a second agent attempt or a general semantic certification of the verifier.

Harbor reports cumulative input tokens 319,648 (276,608 cache tokens), output tokens 10,150, and a price estimate of USD 1.214508. These are harness-reported usage/price fields, not a verified subscription charge. The trial used one CPU, a 1 GiB container memory ceiling and a 600-second agent budget on Linux arm64. Total job time also includes environment and agent setup; the 238-second figure is agent execution only. A point memory observation was 581.4 MiB, not a measured peak.

## Evidence and reproduction

- [0009 frozen-container receipt](evidence/pilot-0009-receipt.json) and [0067 receipt](evidence/pilot-0067-receipt.json): commands, source/task/script hashes, four trials each and raw-result/artifact hashes.
- [Original-reference comparison](evidence/original-reference-parity.json): source code/input hashes, package versions and three complete prediction comparisons.
- [Artifact-integrity checks](evidence/validation.json), [cross-review](independent-review.md), [task-family roster](task-families.json) and [research protocol](research-protocol.md).
- Private raw runs and authorized source data remain under ignored `.work/`; each receipt records the exact raw root. Public files contain code, method descriptions, metadata, compact numerical results and hashes rather than gated arrays or paper PDFs.

Run `uv run pytest -q --basetemp=/tmp/hm-new` (choose a fresh short path on macOS) and `uv run python tools/automat_validate_evidence.py --require-private-raw` from the checkout. The final full test run passed **137 tests**; [the test receipt](evidence/test-receipt.json) binds the private JUnit XML and captured output. The two known macOS long-path/terminal-formatting failures recur with long temporary paths; the short-path suite passed. The integrity validator rehashes frozen task/code snapshots, job results, trial results, verifier reports and downloaded artifacts; it does not perform scientific acceptance.

## Publication scope and next gates

This is a useful engineering milestone and a source of testable research questions, not a submission-ready top-conference result. The paper contribution should concern validated scientific evaluation and failure attribution under realistic budgets, with the adapter as infrastructure. The present cases motivate that question without establishing its prevalence.

Next gates are: review and calibrate task-level scientific criteria; replay frozen submissions through the original holistic judge and the adapted verifier; expand beyond the two selected CPU cases with paper-family separation; qualify long-runtime/GPU/Slurm execution; then freeze a balanced multi-model/multi-task paired study with compute/token/time accounting. Preserve infrastructure errors as errors, record exclusions, and keep Harbor-Master's selected hard subset separate from an unbiased evaluation roster. Formal contributor/index acceptance and human scientific review remain distinct from local execution success.

## Cross-review follow-ups

The cross-review's pending-agent observation was made before the terminal trial above. Later launch/result receipts bind the frozen contract, task checksum, job configuration, image ID/architecture, traces and artifacts; the replay receipt tests the submitted executable. Peak CPU/memory, total energy, independent labels and original holistic-judge parity remain unmeasured. No human scientific acceptance is inferred from agent-assisted checks.
