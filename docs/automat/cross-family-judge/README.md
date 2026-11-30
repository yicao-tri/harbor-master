# Cross-family hardened source-judge replay

This exploratory replay submits the actual successful Codex artifacts for `AUTOMAT-0053` and `AUTOMAT-0069` to the **unchanged AutoMat scientific evaluator**, model `claude-opus-4-6`, scientific system prompt, rubric, structured submission schema and 50-turn limit. Execution hardening is inherited from the separately proven policy in `../judge-parity/hardened_runtime.py`. This is a hardened runtime variant, not an unchanged-runtime replay or a historical provider-model reconstruction.

The prospective `contract.json` freezes two serial sessions, one per task, at 300 seconds each. Both numerical rewards were already known to be 1 before these judge calls; these are purposive positive examples from two additional paper families. No negative-case coverage, population judge accuracy, false-positive rate, source difficulty estimate or model ranking follows. Timeout/error attempts remain in the results without outcome-selected replacements. The auxiliary threshold `overall_score >= 4` is analyzed only when the original grade and all five dimension schemas agree; original `success=True` means structured output was returned, not scientific success.

## Evidence and source identity

Each claim's original metadata/reference and available paper are copied into a private frozen workspace. The copied `agent_view` is required to match the exact workspace shown to the actual solver. All produced output filenames are preserved, and the native Harbor `agent/codex.txt` is copied byte-for-byte to the `trace.log` path expected by AutoMat. This format bridge is disclosed rather than called an original AutoMat solver trace. The known source-pointer problem for 0053 is documented in the multi-family source audit; original metadata bytes are preserved, while the correct source PDF already supplied to the solver remains available. The judge cannot see another case's claim or outputs.

## Execution policy and scientific Bash environment

The scientific evaluator files are imported from pinned AutoMat commit `c16a60b0a65ef065ba4715a4e8146baf95327c92` without editing them. Only SDK-client orchestration is instrumented to record options/messages/hooks and apply the frozen execution policy. The factory checks that model, system prompt, max turns, allowed/disallowed tools and setting sources remain unchanged.

Explicit tools permit only Read, Glob, Grep, Bash, ToolSearch and the original evaluation MCP submission. Strict MCP configuration prevents account connectors being added. A fail-closed `PreToolUse` callback constrains native reads to this claim and submission, permits ToolSearch only for the original submission tool, rejects other actions, and rewrites every Bash command as one safely quoted argument inside a new restricted Docker container. That container has no network, read-only root/evidence mounts, no credentials, nobody user, no elevated capabilities, one CPU, 1 GiB memory and a 64-process cap. Claude's host client still connects to its model provider; the no-network claim applies specifically to scientific Bash execution.

The baseline phase-2 replay image lacked scikit-learn. Before any judge inference, a separate image was built from the frozen parent image with scikit-learn 1.6.1, pandas 2.2.3, matplotlib 3.10.3 and SciPy 1.15.3, retaining Torch 2.6.0+cpu and NumPy 2.2.6. The final immutable image ID is bound in the contract. The SDK interpreter and package environment are independently frozen; no packages are added to the existing judge virtual environment.

## No-query preflight

`preflight.json` was produced before inference and records zero model queries. It verifies actual write/network denial and absence of host credentials in the Bash container; seven denied tool/path controls; the SDK-registered callback's actual rejection of a Write request; live CLI acknowledgement of hooks and block-on-failure; exactly the original connected evaluation MCP with no other account server; both families' correct claim/array reads and decoding of all three actual checkpoints with the pinned scientific dependencies; and native denial of the other family's root. A missing, stale, partial or unsafe preflight cannot authorize `run` or `worker`.

## Reproduction and privacy

Use the existing dedicated judge interpreter, not the editable project's virtual environment:

```bash
.work/judge-env-312/bin/python tools/automat_cross_family_judge.py prepare \
  --work-dir .work/cross-family-judge-new --contract .work/cross-family-contract-new.json \
  --image IMMUTABLE_IMAGE_ID --docker-host unix://$HOME/.colima/automat/docker.sock
.work/judge-env-312/bin/python tools/automat_cross_family_judge.py preflight \
  --work-dir .work/cross-family-judge-new --output .work/cross-family-preflight-new.json
.work/judge-env-312/bin/python .work/cross-family-judge-new/provenance/cross-family-wrapper.py run \
  --work-dir .work/cross-family-judge-new
```

All paths must be fresh. The recorded experiment uses `.work/cross-family-judge-v1`. Complete prompts, claim PDFs/data, native traces, tool inputs, scientific explanations and account-initialization messages remain private. Public results retain scores, resource estimates and hashes. Model cost fields are SDK estimates, not verified subscription charges. No human scientific sign-off, index membership or curation acceptance is implied.
