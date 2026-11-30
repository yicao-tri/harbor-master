# Agent-assisted independent review

Review date: 2026-11-29 (America/Los_Angeles). Reviewer: a separate Codex subagent assigned to audit the integration and evidence, not the source author, a human domain expert, or a scientific signatory. This review is independent of the adapter/verifier implementation roles, but the reviewer previously drafted the prospective research protocol and generic adapter tests. It is therefore agent-assisted cross-review, not fully independent external validation.

## Verdict and supported scope

The engineering and numerical evidence inspected is internally coherent. The two frozen task packages pass their stated numerical or diagnostic contracts through real Harbor/Docker runs, fail no-op submissions, preserve matching artifact hashes, and remain blocked from formal Harbor-Master curation. The evidence supports a functioning private development bridge and two narrowly scoped computational demonstrations. It does not support a completed faithful port of AutoMat's holistic scientific evaluation, a benchmark difficulty estimate, a model-performance claim, scientific acceptance of claim 0067, or publication readiness.

The single frozen 600-second Codex trial was running at this review's observation point: zero completed, zero errored, one running, zero retries. No autonomous-trial outcome is inferred here. A subsequent result requires its own terminal-status and artifact verification and does not retroactively change the oracle evidence.

## Material inspected and verification

Inspected the generic adapter, both overlay instructions/solvers/verifiers, pilot driver, original-reference comparison wrapper, intake and verdict eligibility guards, targeted tests, current-state documentation, and these compact records:

- [`pilot-0009-receipt.json`](evidence/pilot-0009-receipt.json)
- [`pilot-0067-receipt.json`](evidence/pilot-0067-receipt.json)
- [`original-reference-parity.json`](evidence/original-reference-parity.json)
- [`agent-pilot-contract.json`](evidence/agent-pilot-contract.json)

Read the corresponding private frozen raw output directories named by the receipts without changing their contents. Recomputed content hashes for both frozen adapter snapshots, both overlay snapshots, both copied pilot scripts, both generated tasks, and every recorded job result, trial result, verification report and collected artifact directory across all eight oracle/no-op trials. All matched the compact records. Also verified the original-reference wrapper hash, copied original reference hash, both input array hashes and adapted predictions CSV hash against the numerical parity record; all matched.

Ran:

```bash
.venv/bin/python -m pytest \
  tests/test_automat_adapter.py tests/test_automat_0009.py \
  tests/test_automat_0067.py tests/test_automat_curation.py \
  tests/test_automat_audit.py -q
```

Result: **66 passed**. The existing pytest-asyncio unset-loop-scope deprecation warning is unrelated to these numerical outcomes. This review did not rerun the expensive/active agent job or alter its source. It did not independently reacquire the paper or revalidate the equation visually against its PDF; that source check is reported by the implementation record and remains suitable for human review.

## Numerical conclusions

**0009.** Three fresh Harbor oracle runs report the same 34,458-row result and identical collected artifact digest: TP 553, FP 302, FN 135, TN 33,468; Class-1 F1 `0.7167854828256643`, which rounds to `0.72`. The confusion counts sum to the stated row count and yield the stated F1. The no-op receives reward zero with missing predictions reported. The separate original-reference comparison executes the released reference three times and reports agreement on every binary prediction. Its file hashes connect that comparison to the adapted oracle output. This is strong evidence for numerical portability of the released equation on these supplied arrays.

The original-reference comparison repeats deterministic code in one Python process; it is not three independent scientific experiments or three fresh original-harness environments. It compares predictions, not the upstream LLM judge's full verdict. The adapted solver and verifier use different summation order/algebra, but they share equation knowledge; this reduces coding mistakes without furnishing an independent physical model or independent ground truth.

The descriptor-column mapping disclosed from the released reference and the two-decimal acceptance criterion are documented operationalizations. They improve executability and make the numerical target precise, while changing the information/evaluation interface relative to a fully implicit paper-reproduction task. Report that intervention explicitly. No claim that the augmented prompt measures exactly the original scientific agency follows from matching predictions. The `F>=0` reference convention and paper's reported `F>0` convention agree on this dataset because the reported minimum absolute score margin is positive; no conclusion is established for other inputs near the boundary.

**0067.** Three oracle runs produce identical collected artifact digests and a yield stress of approximately `0.3555877519 GPa` under the specified 20-point slope fit and first-crossing interpolation. The diagnostic difference from `0.30 GPa` is approximately `0.0555877519 GPa`. The no-op fails. Both the verifier and receipt correctly retain `scientific_claim_verdict=uncalibrated`; reward one denotes consistency of the serialized numerical evidence. It must not be described as reproducing the approximate 300 MPa claim. The original reference's plot-based output, multiple crossings and absent scientific tolerance require domain review before a scientific acceptance rule is defensible.

Both verifiers require nonempty code/report artifacts but do not execute or semantically validate the submitted analysis code. A solver capable of imitating a valid full numerical trace can satisfy that interface without demonstrating the claimed production process. This limitation is accurately disclosed. Claims should remain about numerical evidence consistency rather than verified methodological provenance.

## Curation and privacy controls

The code checks explicit `production_ready=false`, `curation_eligible=false` and blocked adaptation status at formal benchmark intake, stops shared curation before model stages, and rechecks disk state before signing an accept verdict. Tests exercise these paths, including cached metadata and malformed adaptation markers. I additionally called the current eligibility guard on both actual frozen generated tasks: both were rejected as ineligible. Direct Harbor diagnostic execution remains intentionally available. These controls prevent accidental promotion through the normal tested Harbor-Master paths; they are not an authorization/security barrier against a trusted operator deleting or rewriting task metadata.

The generic adapter copies `agent_view` into the build context, excludes upstream `reference` and `meta`, rejects copied-tree symlinks, hashes input files, and labels diagnostic overlays without claiming upstream parity. No hidden `reference`, `meta`, `tests` or `solution` path was present in either frozen `environment` tree inspected. The Dockerfiles copy that solver context only; trusted grading data remains in verifier resources. I did not perform an independent forensic inspection of the live agent container's filesystem, effective mounts or network exposure during this review, so static isolation and test evidence should not be overstated as a full live-container security audit.

The repository ignores `.work/`, where gated arrays, generated tasks, the privately staged PDF and raw agent/provider logs reside. No `.pdf`, `.npy`, `.dat`, `.env` or `.pem` file appeared in the tracked-file extension check. Compact receipts expose local paths, file hashes and numerical outcomes, not raw gated inputs. File hashes and derived outputs do not themselves establish redistribution permission: verify the dataset/paper terms and collaborator expectations before external publication of any package or trace. Review future agent traces for credentials or protected source content before exporting them.

## Concrete gaps and next gates

| Priority | Gap | Required evidence before stronger claims |
|---|---|---|
| Required now | Autonomous trial is pending in this review | Preserve its one terminal outcome, effective configuration, trace, submitted files, verifier result and failures; do not silently retry for success |
| Required for a complete execution receipt | Prospective agent contract names task/revision/settings but does not itself embed generated-task digest, full effective config hash or runtime image digest | Bind the terminal receipt to the existing frozen task digest and archived effective configuration; record actual image identity and exposed model/version settings |
| Required for resource comparisons | Compact oracle receipts record wall time but not actual CPU/RAM/storage use, resolved image/base digest, token/cost usage or queue/setup split | Capture available usage and disclose missing measurements; do not claim compute-efficiency gains from wall time alone |
| Required for faithful AutoMat evaluation | Numerical reference parity is measured; holistic original-judge parity and scientific-method judgement remain unmeasured | Replay a frozen diverse submission panel through both evaluators, document disagreement and domain adjudication, and preserve the original scientific scope |
| Required for scientific 0067 acceptance | Extraction rule and scientific tolerance are not source-calibrated | Human/domain source review of crossing choice, fit convention and physically justified acceptance band; version any changed task |
| Required for agent-method claims | Verifiers check evidence rather than executing/validating its producing code | Isolated replay or appropriate methodological audit under a frozen policy; report limitations of any residual proxy |
| Required for generalization | One selected CPU numerical task and one evidence diagnostic | Frozen multi-family task roster, held-out workflow development, paired budgets/repetitions and all-attempt reporting |
| Required for public contribution | Gated source artifacts and separate paper rights | Confirm access/distribution scope and human responsibilities; publish code/evidence only within those terms |

The current-state prose still describes the frozen oracle runs and agent trial as future work at the time of review, although the receipts establish completed oracle/no-op execution and the live job is running. Update that prose after the agent job terminates, preserving the original receipts rather than editing them to imply broader results. Receipt `source_commit` is the integration checkout's commit; the upstream source-code commit and dataset revision are distinct identifiers and should remain separately named in the final evidence report.

A suitable immediate claim is: “A deterministic private AutoMat-to-Harbor bridge was implemented; two explicitly scoped overlays completed three oracle executions and rejected no-op submissions, and one released-equation task matched the original reference's predictions on all supplied test rows.” Add any autonomous outcome only after its terminal record has been audited. Formal curation, scientific sign-off and publication claims remain separate gates.

## Terminal addendum: agent result and post-hoc executable replay

This addendum supersedes the earlier pending-status observation for the single agent trial. Inspected [`agent-result-receipt.json`](evidence/agent-result-receipt.json), [`agent-code-replay-receipt.json`](evidence/agent-code-replay-receipt.json), [`agent-launch-receipt.json`](evidence/agent-launch-receipt.json), [`test-receipt.json`](evidence/test-receipt.json), their private raw artifacts, and the published [`analysis.py`](evidence/agent-0009/analysis.py), [`report.md`](evidence/agent-0009/report.md), [`model.json`](evidence/agent-0009/model.json) and [`result.json`](evidence/agent-0009/result.json). The per-row predictions remain private; I verified their recorded hash and replay equality locally.

The prespecified Codex `0.170.0` / `gpt-6-astra` attempt finished with reward **1.0**, no recorded exception, and **238.484799 seconds** of agent execution, within its 600-second agent budget. The independent numerical verification reports the same F1 `0.7167854828256643` and counts as the oracle. It remains a single selected-task, single-attempt feasibility result, not a success-rate or difficulty estimate. Harbor reports 319,648 input tokens, 276,608 cached tokens and 10,150 output tokens; its USD 1.214508 estimate is not a verified subscription charge, and cached tokens should not simply be added to input tokens as an extra independent usage category.

Recomputed and matched the terminal job, trial, effective configuration, prospective contract and launch-receipt hashes; every recorded submitted artifact and trace-file hash also matched. The four public artifacts listed above are byte-identical to their recorded submitted versions. This closes the earlier missing effective-configuration binding for the terminal agent evidence; recording complete actual resource use and image identity for each execution remains distinct work.

I read the actual submitted program. It loads the original arrays with `allow_pickle=False`, evaluates fixed equation coefficients from features before reading labels, derives labels only for confusion/F1 evaluation, and writes complete scores, predictions and summaries. The inspected path does not use labels as predictions, fit a replacement model, or hardcode the final confusion counts. Its report documents the supplied descriptor mapping, equation transcription, normalization and threshold conventions, and restricted interpretation.

After the agent had terminated, the parent executed that actual submitted program in a fresh Docker container with `network=none`, no credential mounts and NumPy `2.5.5`; the replay receipt records a digest-pinned Python base. I independently compared the replayed files against the original submission: `model.json`, `predictions.csv`, `result.json` and `report.md` are byte-identical; the same `analysis.py` was supplied to replay and its hash also matches. The replay verification-file hash matches its receipt and reports the numerical criterion met. This is **post-hoc validation of the submitted executable**, not a second agent attempt or a prospective change to the scoring rule. It materially strengthens the evidence that this particular program regenerates its reported artifacts on the supplied inputs. It does not establish correctness on counterfactual inputs, independent label validity, full methodological certification or original holistic-judge parity; the generic grader still does not execute arbitrary submitted code.

The final JUnit artifact hash matches the test receipt. Its suite records **137 tests, zero failures, zero errors and zero skipped**, with a 63.151-second suite time. The receipt discloses use of a fresh short temporary path to avoid two existing long-path failures; the clean result therefore applies to that reported configuration. I inspected the JUnit record rather than rerunning the full suite during finalization.

The stronger immediate claim now supported is: “One prespecified autonomous Codex attempt completed the released-equation numerical reproduction within its ten-minute agent budget; its actual submitted analysis subsequently regenerated the recorded outputs in an isolated post-hoc replay.” The original scientific, rights, curation and generalization boundaries above remain in force. This remains agent-assisted review, not human scientific sign-off.
