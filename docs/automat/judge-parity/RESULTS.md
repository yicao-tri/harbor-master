# Original judge replay: four fixed submissions

This is an exploratory, single-claim replay of the unchanged released AutoMat evaluator, not a historical reconstruction of the provider snapshot and not full AutoMat grader parity. The source commit, model alias, scientific prompt and evaluator options remained unchanged. The prospective [contract](contract.json) was frozen before all four sessions. [Compact results](results.json) bind private messages and complete original evaluation outputs; [runtime audit](runtime-audit.json) records actual tools and tool-advertisement hashes without exposing account connector names.

| Fixed submission | Numerical reward | Original overall score | Grade | Judge wall seconds | Interpretation |
|---|---:|---:|---|---:|---|
| Actual autonomous 0009 submission | 1 | 5 | fully_reproduced | 168.85 | Auxiliary score>=4 agrees |
| Executable oracle submission | 1 | 5 | fully_reproduced | 186.82 | Auxiliary score>=4 agrees |
| No-op | 0 | 1 | failed | 135.51 | Structured evaluator success is not scientific success |
| Corrupted decision score and F1 summary | 0 | **unresolved** | No structured result before timeout | 300.52 | Preserve the timeout; no score or pass/fail imputed |

There were **four scheduled judge sessions and three valid structured evaluations**. The auxiliary threshold agrees for the three completed pairs; the corruption negative control did not produce a judge verdict within the prespecified budget. This must not be reported as four-case agreement or evidence that the original judge rejects the corruption. No outcome-selected rerun was launched. The corrupted case's trace includes read-only inspection of its incorrect summary, but that is not a completed scientific verdict.

The original code's `success=true` means a schema-valid evaluation was returned. It is true even for the no-op's score 1. The original code has no scientific binary-success cutoff; our score>=4 analysis convention is separately declared in the contract. Preserve the continuous scores and dimensions. The oracle received an overall 5 with Execution Competence and Completeness at 4, illustrating that the original overall grade is holistic rather than the arithmetic average of dimensions.

Completed-session SDK price estimates sum to USD **2.118672845**. The timed-out session has no terminal cost/usage total, so the full four-session expenditure is unknown. These fields are SDK estimates, not verified subscription charges. Configured Opus 4.6 usage was recorded together with an automatic CLI Haiku 5.5 helper; no manual judge-model replacement occurred.

## Runtime findings

The installed SDK is 0.2.185 and every session advertised Claude Code 2.1.328. Its initialization exposed additional native tools despite the upstream `allowed_tools` list, and account MCP entries appeared in three sessions (35 entries each) but not one. `allowed_tools` plus `setting_sources=[]` did **not** establish a hermetic tool universe under this runtime. Public audit retains connector-name hashes/counts rather than account details.

Actual calls across all four sessions stayed within Read, Glob, Grep, Bash, ToolSearch and the original evaluation submission. Native read paths stayed within the case-specific submission and claim roots. Ten Bash commands were manually inspected: they read/count files or recompute/compare values without network/install/send/write actions. The runtime watcher observed no unapproved action attempt. Submission and claim hashes remained unchanged for all four sessions. This is observational evidence, not proof that arbitrary Bash or available account tools were technically unable to act.

The shared development virtualenv changed during this experiment. A live mapped-binary observation establishes Python 3.14.7 for the driver and second worker; per-session Python identity was not fully instrumented. The SDK/CLI versions were retained, but runtime uniformity is not proven. Definitive evaluation must use an isolated environment and record it before each session. The exact producing wrapper snapshot is retained privately at `.work/original-judge-0009-v1/wrapper-snapshot.py` and matches the frozen contract hash.

A separate [execution-hardening candidate](hardened_runtime.py) and [draft contract](hardened-contract-draft.json) preserve the scientific prompt/model/rubric while changing tool availability, path permissions and Bash execution. This is a distinct runtime variant, not a retroactive change to the original sessions. It requires explicit tools, strict MCP configuration, fail-closed PreToolUse interception and network-disabled read-only Bash containers. Runtime hardening and source-judge agreement remain separate acceptance gates. No human domain sign-off or production curation acceptance is implied.

## Additional hardened execution results

After the original results were known, the separately frozen [hardened protocol](HARDENED_PROTOCOL.md) ran four additional sessions with identical claim and submission byte inventories. All four returned structured evaluations within 300 seconds. This is an exploratory runtime contrast, not a result-selected replacement of the original timeout.

| Submission | Original runtime score | Hardened score | Hardened wall seconds | Numerical snapshot reward |
|---|---:|---:|---:|---:|
| Actual agent | 5 | 5 | 165.80 | 1 |
| Oracle | 5 | 4 | 158.74 | 1 |
| No-op | 1 | 1 | 97.02 | 0 |
| Post-execution artifact mutation | unresolved / timeout | 5 | 271.08 | 0 |

The last row is a **construct/attribution disagreement, not blind corruption acceptance**. The hardened judge explicitly noticed the 0.99 summary and inferred post-execution modification from a file-size discrepancy against the native execution trace. It graded the historical reproduction as successful using the valid code, correct report and confusion counts. The controlled mutation had left that valid code, report and native trace intact, and changed one continuous decision score plus the summary scalar; the binary predictions and underlying equation reproduction remained correct. The strict numerical verifier grades the current artifact snapshot and rejects the inconsistencies. Neither score should be silently recoded to force agreement. This control does not demonstrate a scientifically wrong method being accepted, and a scientifically aligned negative control is needed to qualify that aspect.

Ordinal scores differ for the oracle (5 versus 4). With one stochastic evaluation per case, changed execution environment and original outcomes already observed, this does not identify a causal effect of hardening. The original corrupted-case timeout remains unresolved.

The actual hardened runtime advertised exactly six tools (five native plus the original submit tool) and only one MCP server (evaluation), with no account MCP entries. All **60 actual tool calls** had matching fail-closed PreToolUse hook records. Eight Bash calls were routed through the immutable no-network/read-only container. Frozen inputs remained unchanged and per-session Python/package records matched the dedicated environment. [The full validator receipt](validation.json) checks these facts and all private raw-result hashes. [Hardened scores and usage](hardened-results.json) and [runtime audit](hardened-runtime-audit.json) remain separate from the original-runtime results.

For curation, preserve at least two statuses: integrity/compliance of the immutable submitted snapshot, and scientific reproduction quality attributed to the actual run. A post-run mutation should be quarantined and attributed rather than converted into agent scientific failure or task difficulty. The default production guard is not removed by this small pilot.
