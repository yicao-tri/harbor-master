# Separate hardened execution variant

The original four sessions are preserved as executed. After seeing their outcomes (5, 5, 1, timeout), an additional four sessions were authorized to validate execution isolation. This is an **exploratory runtime contrast**, not a confirmatory accuracy study or a result-selected retry. The original corrupted-case timeout remains unresolved even if the later variant produces a verdict.

[The frozen hardened contract](hardened-contract.json) pairs exactly the same four submission/trace byte inventories and claim/reference inventory. It preserves the original AutoMat scientific source, Opus 4.6 model alias, system-prompt/rubric, MCP evaluation schema, 50-turn limit and auxiliary score>=4 analysis convention. Only execution policy and environment change. Task-prompt path prefixes change with the private copied work root; no scientific artifact contents or judge scoring instructions are modified.

Each of the four additional cases receives one 300-second session, serially. Dedicated Python 3.12.14 and a complete package inventory avoid the shared development virtualenv drift from the original pilot. The actual producing wrapper, original wrapper, policy module and upstream source are snapshotted before model queries. Each worker checks code, interpreter and package identity again and records its runtime. Any timeout or error is retained without outcome-selected retry.

## Execution controls

- Explicit native tools: Read, Glob, Grep, Bash, ToolSearch. The only MCP server is the original in-process evaluation server; strict MCP configuration excludes account connectors.
- A fail-closed PreToolUse hook denies tools outside that list and the original submit tool, and limits native reads to this one claim and this one submission. Parent/sibling paths, symlink escapes, home/environment expansion and URI paths are rejected. ToolSearch can discover only the original submit tool.
- Every permitted Bash command is safely quoted as one command argument inside a fresh Docker container, using immutable image `sha256:d12cb66501357483a9e9b745aebedf703fc7651452465ae3c5b56ff5767d7bd3` (the earlier NumPy 2.5.5 replay image). Only claim and current-submission paths are mounted read-only at their original absolute locations. There are no credential mounts, no network, no image pulls, no writeable root, and no elevated capabilities; the process runs as nobody with one CPU, 1 GiB memory and a 64-process cap. Temporary space is isolated tmpfs.
- Container labels scope cleanup to this experiment/case. A timed-out SDK worker process group is terminated, then only containers bearing its exact label may be removed.
- The outer Claude transport remains online using the existing authorized login. Network isolation applies to scientific Bash computation, not the required model-provider connection.

## Preflight evidence before additional judge sessions

[The no-inference preflight](hardened-preflight.json) proves actual container network denial, read-only write denial and absence of the host credential directory. Seven denied-action/path controls run without performing any external write/send operation. The live CLI acknowledges hooks applied and fail-closed hook support, and the SDK-registered callback rejects a synthetic Write request. MCP status, after asynchronous registration, contains exactly the original evaluation server and no account connectors. A [positive read/NumPy control](hardened-positive-read-preflight.json) verifies that legitimate claim reads and the real 34,458×35 array are accessible in the same restricted container.

An earlier no-query preflight checked MCP readiness too early and omitted an await; that instrumentation failure is preserved in `hardened-preflight-v1.json`. A second no-query candidate passed but was superseded before inference when path-expansion controls were strengthened. All model sessions use the final v3 snapshot and contract. These preflight repairs did not expose additional judge outcomes.

The measured live sessions additionally bind every actual tool-use ID to a PreToolUse decision, verify advertised tools and MCP scope, preserve command/input hashes, and check claim/submission immutability. [The validator](validate_replay.py) checks these conditions against private raw logs, source hashes and policy fingerprints. Unit tests are supplemental to the live controls.

## Interpretation limits

Scientific grading remains stochastic and provider model aliases are not historical immutable model snapshots. The Bash environment now has pinned NumPy and stronger isolation; the native tool universe, interpreter isolation and initialization conditions also change together. A score or timing difference cannot be attributed solely to one hardening setting. This experiment establishes bounded execution and paired artifact comparison for four purposive submissions from one claim, not population judge accuracy, multi-family parity, autonomous solver difficulty or human scientific acceptance.
