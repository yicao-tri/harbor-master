# Automat → Harbor research protocol

Status: prospective protocol draft, not a preregistration or a results report. Prepared on 2026-11-29 (America/Los_Angeles) against Harbor-Master commit `597b56f904cab8531073aed9f69ceec972520258`. The source audit pins AutoMat code `c16a60b0a65ef065ba4715a4e8146baf95327c92`, dataset `58d2fe48b90bde4ba05678881e68681302af959f`, and the 74 complete-claim roster. Source-specific scientific criteria still require explicit task-level contracts before definitive evaluation. No definitive model evaluation is authorized by this document itself.

## Intended contribution and claim boundary

The immediate engineering claim is that a faithful adapter can preserve an existing computational-materials benchmark's scientific task, solver-visible environment, executable grading and resource constraints in Harbor. The research opportunity is to measure where scientific reproduction fails, and whether a specified workflow improves it under matched budgets. A successful Docker build, passing oracle, or single agent demonstration establishes progressively stronger feasibility evidence; none establishes frontier-model capability, scientific validity of every task, benchmark acceptance, or conference publishability. Acceptance at a leading venue cannot be guaranteed.

Yi owns the integration, experiment artifacts and report for Yi's scope. Source-author participation, rights to redistributed artifacts, and Paula Clancy's scientific advice remain separately recorded human contributions. Agent-assisted reviews must be labeled as such; they cannot supply a collaborator's personal scientific sign-off. No collaborator contact or external publication is implied by this protocol.

## Questions, units and estimands

| Question | Primary estimand | Unit and comparison | Supported interpretation |
|---|---|---|---|
| Q1: Does adaptation preserve the original task? | Agreement of original and Harbor verdicts on the same frozen submission artifacts; counts of semantic, visibility and resource mismatches | Original task × fixed submission, paired across harnesses | Artifact and grading portability on the audited scope |
| Q2: Can the intended task be executed reproducibly? | Oracle completion and grade reproducibility; build/verification failure rates and resource use | Task × fresh environment repetition | Environment feasibility and reference-path reproducibility |
| Q3: Does a scientific workflow improve agent performance? | Macro-average per-task difference in scientific success probability: workflow minus base agent | Same task, model, budget profile and repetition schedule | Effect of the complete specified workflow at the chosen budget |
| Q4: Where is scientific agency lost? | Stage attainment and evidence-supported failure proportions among all attempted runs | One complete agent run; stages are correlated observations | Descriptive failure mechanisms, not a causal decomposition |

Q1–Q2 are the initial required experiments. Q3–Q4 become definitive only after feasibility and design freeze. Do not infer the effect of workflow stages from one combined-workflow contrast. If mechanism claims are desired, preregister isolated ablations with matched information and budget before collecting their results.

## Faithfulness contract

For each source task, record the source task identifier and exact original instruction; scientific claim or target; code/data/model hashes; software and simulator versions; units and parameter conventions; solver-visible assets and network access; original judge, thresholds and reference solution; intended compute; and known nondeterminism. Record which source files license code, datasets, model weights and paper material separately. Public availability is not a redistribution license.

The adapter must preserve the authors' evaluated agentic setting. Do not replace simulation with a lookup, reduce system size, tighten/loosen the scientific tolerance, provide an unstated missing parameter, or convert a task into question answering and call it the same benchmark. Environment glue fixes must be enumerated with evidence that they preserve meaning. A reduced smoke task can be a separately named integration diagnostic with a distinct task ID, derivation and non-equivalence statement.

Missing methods require explicit classification: a legitimate literature/documentation discovery requirement, an objectively underspecified task, an inaccessible dependency, or uncertainty awaiting author/domain review. A scientific negative result can be valid if the original task's prespecified success rule allows it and the run includes the required evidence; changing the rule after a model fails is prohibited.

## Dataset inclusion and split

1. Enumerate the complete pinned source roster before looking at new agent success. Classify every task by subdomain, scientific objective, required hardware, expected runtime and available evaluation artifacts. Preserve original task IDs in the mapping.
2. Select one feasibility pilot by a stated rule based on accessibility and compute feasibility, not observed model failure. Its result is a case study. Do not report it as representative of the full benchmark.
3. Assign task families, shared papers/data and near-duplicates to a development or confirmatory partition together. Freeze task IDs and their hashes before workflow tuning. A family held out from tuning should remain held out from adapter-specific prompt optimization.
4. Report all source tasks and exclusions, including tasks unsuitable for a public Harbor index. An excluded task may still be scientifically valuable. If no independent families remain, report a feasibility study and avoid held-out generalization claims.
5. Keep Harbor-Master's curated hard subset separate from the source-complete evaluation roster. Selecting tasks because models fail them changes the target population and introduces selection bias.

## Experiment arms and baselines

| Arm | Construction | Purpose |
|---|---|---|
| Source reference | Authors' reference procedure in the original environment, when available | Establish original execution and grade |
| Harbor oracle | The same reference procedure and scientific inputs in the adapted environment | Test portability; not an autonomous agent baseline |
| No-op / invalid submissions | Missing, empty, malformed, stale or scientifically wrong output; NaN/Inf; wrong units; truncated traces where relevant | Detect permissive grading and require evidence completeness |
| Base agent | Frozen model and agent harness, original solver information, no project-tailored workflow | Autonomous baseline |
| Workflow agent | Same base model/harness plus a frozen, versioned scientific workflow | Main workflow contrast |
| Human reference, optional | A consenting domain expert under a documented information and resource policy | Contextual comparison; not interchangeable with an oracle |

The workflow may require goal interpretation, methods/documentation search, simulator validation, smoke tests, a compute plan and artifact verification. It must not contain hidden answers, reference trajectories, validation thresholds withheld from the base arm, or task-specific guidance learned on confirmatory tasks. If the workflow costs additional planning time or tokens, charge those to its common total budget. A separate extra-budget comparison may be reported explicitly as a sensitivity analysis.

A human comparison must report expertise, prior task exposure, assistance, active work time, waiting time and compute budget. Authors who know the task answers cannot be presented as naive human solvers. No human baseline or sign-off has yet been collected.

## Pilot budgets and long-compute compatibility

Harbor-Master's checked-in protocol is a starting point, not a scientific validity criterion:

| Setting in `src/harbor_master/templates/protocol.toml` | Checked-in value | Consequence |
|---|---:|---|
| `triage.max_build_seconds` | 600 s | A valid but slow build may be rejected by this profile |
| `triage.max_verifier_seconds` | 300 s, CPU only | Grade saved artifacts cheaply; a long independent recalculation may not fit |
| `triage.max_verify_minutes` | 30 min | A long reference simulation may fail the adapter oracle gate |
| `difficulty.max_agent_hours` | 4 h, or shorter task limit | Does not implement the meeting's example one-day science budget |
| `select.top_k` / `select.max_fraction` | 24 / 0.25 | Curated selection is a subset, not a full benchmark estimate |
| `difficulty.trials` | 3 per suite agent | Admission evidence, not sufficient by itself for a broad capability claim |

First run an environment-only pilot and a minimal real reference path, recording wall time, active agent time, CPU core-hours, GPU model/hours, peak RAM, disk and network transfer. Before definitive runs, populate and freeze a per-task resource manifest with CPU count, memory, GPU policy, storage cap, build timeout, solver wall time, verifier time, API/token/currency cap, network policy, simulator seed and concurrency. Do not fill unknown scientific runtime with an arbitrary universal limit.

Use the default profile only for tasks that actually fit it. A proposed long-compute profile can use the meeting's example maximum of 24 elapsed hours per run, but must specify how active agent time, simulation time and scheduler waiting time are charged. This is a proposed extension, not evidence that current Harbor-Master already supports all long-running scheduler semantics. Demonstrate unattended completion, timeout cleanup and artifact recovery before adopting it. On Skipjack submit compute through Slurm; distinguish queue delays from executed computation and record job IDs and allocation limits.

Apply one common budget profile within every paired model/workflow comparison. Publish accuracy-versus-resource curves only at prespecified budgets that are feasible for the source task. Do not select the best budget after seeing confirmatory results.

## Repetitions and pairing

For the initial Q1–Q2 pilot, use three independent fresh-environment reference executions per harness where the reference is executable, matching simulator seeds `[0, 1, 2]` only when the source accepts those seeds. If the source mandates a different schedule, preserve and record it. Include both successful and invalid frozen submissions in grading replay. With one task and three executions, report raw outcomes and resources, not population-level statistical conclusions.

For Q3, the proposed minimum schedule is five repetitions per task per agent arm, with run labels `0..4`. Freeze the final task count, repetitions and power/precision rationale after pilot timing and before definitive outcomes. Task diversity is not replaced by extra seeds on one task. Pair the same source-task hash, data support, initial conditions, simulator seeds, model snapshot, harness version, tool access and resource profile. Randomize execution order within task/repetition blocks and avoid one arm consistently running during different provider or cluster conditions.

Provider sampling may not expose reproducible random streams. Save all exposed seeds and decoding settings; otherwise label runs as matched by task and repetition schedule rather than claiming identical stochastic streams. Reusing a simulator seed is not proof of matched agent randomness. Do not rerun failed science until a desirable answer appears.

Disable outcome-based early stopping for confirmatory model-performance runs and retain the full frozen repetition schedule. Harbor-Master's sequential difficulty filter may remain enabled for curation, but its retained subset and variably observed trials form a separate admission dataset.

## Outcomes and failure attribution

The primary success rule is the original scientific grade plus complete mandatory evidence, including provenance and required files. Preserve continuous scientific scores when the source provides them. Report both strict end-to-end success over all scheduled attempts and scientific success conditional on a demonstrably operational environment, with denominators and unresolved cases visible. Neither denominator replaces the other.

| Category | Required evidence / examples | Reporting rule |
|---|---|---|
| Infrastructure | Image registry denial, missing permissions, runtime unavailable, provider outage, scheduler/transport failure | Preserve logs and terminal state; distinguish external service failure from agent-induced failure |
| Task/environment defect | Broken pinned dependency, inaccessible required data, incorrect reference, grader bug, incompatible resource profile | Quarantine affected version; repair, version and rerun both arms consistently |
| Goal/method error | Optimized proxy instead of stated goal, wrong method, units or physical target | Agent failure only with trace evidence linking decision to outcome |
| Parameter / information retrieval | Missing cited method, ignored documentation, unsupported parameter inference | Distinguish discoverable omission from genuinely unavailable information |
| Simulator / calibration | Invalid configuration, absent validation, unstable integration, unverified numerical settings | Record whether smoke evidence existed and whether the agent acted on it |
| Execution / resource decision | No smoke test, unproductive branches, excessive parallelism, task-induced OOM, budget exhausted | Charge agent decisions to the run; a long legitimate computation is not automatically a reasoning failure |
| Evidence / reporting | Missing files, inconsistent units, unverifiable claims, stale results, claimed success without supporting computation | Fail evidence completeness without inventing the missing scientific result |
| Legitimate negative / inconclusive | Correctly executed analysis does not support the source claim or cannot distinguish alternatives | Apply the frozen scientific rule and record uncertainty; do not relabel post hoc |
| Unresolved | Logs or scientific expertise insufficient for reliable attribution | Retain as unresolved; do not force into agent or infrastructure buckets |

Record one primary cause and any secondary contributors, stage reached, citations to logs/artifacts, reviewer identity and confidence. At minimum, independently review all disputed classifications and a prespecified stratified sample of the remainder. Blind reviewers to arm/model when practicable and record agreement before adjudication. Agent-generated labels are provisional, not human domain validation.

Stages for descriptive diagnostics are: goal/evidence plan; method and parameter selection; documentation discovery; simulator validation/calibration; smoke test; main computation; scientific analysis; artifact verification/reporting. Reaching a stage requires concrete evidence defined before evaluation, not a self-reported statement. Do not expose stage checklists to only one evaluation arm unless that is the explicitly studied workflow intervention.

External transient failure policy: allow at most one replacement attempt under identical settings once the environment/provider is healthy; preserve the original attempt and link the replacement. Agent-caused resource exhaustion does not qualify. A reproducible task defect invalidates affected comparisons for that version, rather than counting as model failure. If the task changes after definitive runs begin, increment its version and rerun all affected arms; report the original defect and wasted resources.

## Analysis plan

For Q1 report the full paired verdict table, disagreement rate, oracle outcome parity, output/score differences with source tolerances and every mismatch's resolution. Passing references alone cannot establish grader fidelity; require invalid and boundary-case checks. Bitwise equality is appropriate only for deterministic outputs; scientific equivalence uses prespecified physical/numerical tolerances.

For Q3 report per-task/per-arm successes and denominators, macro-average task success, and the paired macro-average difference (workflow minus base) with a task-clustered bootstrap interval when enough independent task families exist. Resample task families first and repetitions within task; freeze bootstrap count and seed in the analysis config. For very small task counts report paired raw data and descriptive uncertainty without population claims. Do not count correlated stage labels, simulator frames or tool calls as independent scientific replicates.

Treat Q3 as the primary efficacy contrast; stage, subdomain, budget and model-specific contrasts are secondary and explicitly exploratory unless separately preregistered. If multiple confirmatory contrasts are introduced, declare the family and a multiplicity procedure before results. Show absolute outcomes as well as paired differences. Report wall time, tokens, cost and compute for successes and failures, not only successful-run averages. Include budget-censored runs and missing usage measurements explicitly. Plot efficiency frontiers only from frozen comparisons and include uncertainty.

A 40% gate in source-result screening and the current final difficulty rule of at most three passes in six trials are curation policy, not significance thresholds. An accepted hard task is not evidence that adaptation improves agent science or that its scientific claim is correct.

## Leakage and integrity controls

- Keep `solution/`, judge internals, gold outputs, successful trajectories and experiment reports outside the agent image/mounts and tool-accessible context. Check the built image and effective mounts, not merely repository layout. The grader must evaluate agent-produced files, not a copy of the reference output.
- Solver-visible source repositories and documentation may legitimately contain examples or known results. Inventory that exposure and preserve the original information setting. Do not claim contamination-free evaluation of public tasks or public papers.
- Freeze retrieval policy, URLs/local document snapshots and access timing. If open web access is allowed, record reachable sources and answer exposure; an offline variant is a distinct setting requiring parity justification.
- Test empty/missing/NaN outputs, wrong units, fabricated logs, cached outputs, timestamp-only checks and grader exceptions. Protect reward and result locations from writes by the solving agent; verify artifacts after the solver exits.
- Do not tune workflows or graders on confirmatory failures and reuse those trials as held-out evaluation. Preserve every adapter repair and task version. A patched instance has a new digest and separate evaluation history.

## Gates and durable outputs

| Gate | Evidence required to advance | Artifact |
|---|---|---|
| G0: Source and scope | Canonical pinned Automat paper/repo/tasks; artifact licenses/access; collaborator responsibilities | Source audit and complete source-to-adapted mapping |
| G1: Scientific specification | Original scientific goal, output schema, grader, reference, tolerance and allowed information | Per-task fidelity manifest and unresolved-gap list |
| G2: Engineering feasibility | Deterministic adapter generation; schema checks; real image build; reference completion; no-op fails; isolation and timeout checks | Commands, stdout/stderr, exit status, task/image digests, resource measurements |
| G3: Parity | Same frozen submissions graded by both harnesses; three reference executions per side; discrepancies resolved or bounded | `parity_experiment.json`, paired table and source-linked explanation |
| G4: Design freeze | Final roster/splits, arms, model versions, budgets, repetitions, exclusions, seeds and analysis fixed before definitive outcomes | Timestamped version-controlled run contract and checksums |
| G5: Execution complete | Every scheduled run has terminal status and expected non-empty artifacts; pairing verified | Run manifest, raw traces, failure labels, resource ledger and verification table |
| G6: Research evidence | Reproducible tables/figures; limitations and claim-to-artifact mapping; independent review recorded | Self-contained evidence report and analysis code |
| G7: Contribution | Initiative-specific curation and human verdict; source rights addressed; reviewable changes | Adapter/evidence PR and named human verdict; paper review copy only when appropriate |

Store compact immutable records in versioned evidence directories; large raw traces can remain in an archived object/cluster store with checksums and retrieval instructions. Each run record must contain run/task/arm IDs, source and adapter commits, task digest, image identity, protocol hash, model/agent versions, all seed/settings, start/end and queue times, resource limits and usage, exit code, scientific score, grade, evidence-completeness state, failure category and artifact hashes. Do not commit credentials or private collaborator communications.

The intended publishable package is an auditable adapter plus faithful parity evidence, a controlled multi-task study of scientific agency, validated failure analysis, resource-aware results and a reusable contribution workflow. The present draft and any first pilot do not claim that this package is already complete.

## Local source references

- [`README.md`](../../README.md): pipeline, admission stages and manual acceptance.
- [`DESIGN.md`](../../DESIGN.md): implementation status, signed records, adapter fidelity and currently unbuilt parity runs.
- [`src/harbor_master/templates/protocol.toml`](../../src/harbor_master/templates/protocol.toml): checked-in time limits, curation rules and model suite; these are template values, not evidence of a real run's configuration.
- [`src/harbor_master/curation/difficulty.py`](../../src/harbor_master/curation/difficulty.py): sequential stopping rule.
- [`src/harbor_master/tasks/adapter.py`](../../src/harbor_master/tasks/adapter.py): deterministic standard-library adapter and structural checks.
- [`src/harbor_master/skills/adapt/write-adapter.md`](../../src/harbor_master/skills/adapt/write-adapter.md): preserve the original evaluated agentic setting and enumerate glue fixes.
- Meeting notes supplied by Yi in this chat: scientific stages, runtime, failure attribution and the proposed one-day budget. These notes are planning context, not a substitute for the canonical Automat paper or initiative policy.
