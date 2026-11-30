# Original AutoMat judge replay

This experiment calls the unchanged `LLMReproEvaluator` from AutoMat commit `c16a60b0a65ef065ba4715a4e8146baf95327c92`, using its original `claude-opus-4-6` model, system prompt, MCP submission schema, tool permissions and 50-turn ceiling. It does not replace the original evaluator with a Codex judge. Its purpose is to compare holistic scores with the numerical verifier on four fixed submissions from one claim; it cannot establish parity across AutoMat.

[The prospective contract](contract.json) freezes four cases before execution: the actual 0009 autonomous submission, the executable oracle submission, a no-op, and a copy with a corrupted decision score and F1 summary. Each receives one 300-second judge session, serially, with no outcome-selected retries. A judge session may contain multiple model/tool turns; four sessions are not four individual inference requests. Existing official Claude login is used without copying or publishing credential contents.

The primary outcome remains the original 1–5 holistic score, grade and five dimensions. `success=true` in upstream code means a structured evaluation returned, including when the scientific score is 1. An auxiliary comparison uses score>=4 only after score/grade and dimension validation; that threshold is an explicitly added analysis convention, not the upstream program's binary success criterion. Missing/timeout/auth/schema outcomes stay unresolved and do not become scientific failures.

The wrapper copies raw native Harbor traces verbatim to `trace.log` and leaves original output filenames unchanged. Paths shown to the judge use anonymous submission IDs; role mappings and expected numerical grades are not placed in its prompt. This is path/prompt blinding, not an operating-system sandbox. The source evaluator permits Bash and states read-only/no-network constraints in its system prompt; denylisting WebFetch/WebSearch does not technically prohibit Bash network or filesystem access. The wrapper rehashes submission and claim files after each evaluation and records message/tool traces privately. This limitation is retained rather than silently changing the original evaluator's permissions.

Run from the repository root (requires an authorized source claim, the earlier frozen pilots and a Claude login):

```bash
uv run python tools/automat_judge_replay.py prepare \
  --upstream .work/AutoMat \
  --claim-dir .work/AutoMat-data/claims/AUTOMAT-0009 \
  --work-dir .work/original-judge-0009-new \
  --contract .work/original-judge-0009-new-contract.json
uv run python tools/automat_judge_replay.py run \
  --work-dir .work/original-judge-0009-new
uv run python tools/automat_judge_replay.py summarize \
  --work-dir .work/original-judge-0009-new \
  --output .work/original-judge-0009-new-summary.json
```

The source evaluator code is imported from the frozen upstream copy. SDK instrumentation records messages and cost/usage fields but passes through every message and leaves evaluator options unchanged. Wrapper/source hashes, each input tree and the resulting raw-result hashes support audit. Full prompts, reference/data contents, generated explanations and native messages stay private under `.work/`; compact public receipts retain scores and hashes. Model cost fields are SDK price estimates, not verified subscription charges.

This is a small, purposive, single-family judge-validity pilot. Original holistic judgement may legitimately differ from a strict numerical output check. Agreement cannot by itself remove the production curation guard, and disagreement must be investigated before choosing an evaluator for the index. No source-author or human scientific acceptance is inferred.

The additional hardened four-session experiment is now complete; see [the protocol](HARDENED_PROTOCOL.md) and [results](RESULTS.md). It used separate authorization and did not overwrite the original sessions. Its scores (5,4,1,5) include a deliberate artifact-integrity versus historical-execution attribution disagreement. Every actual tool call was prechecked and all scientific Bash ran in bounded no-network/read-only containers. Original source/prompt/model hashes, exact paired artifacts and the isolated environment validate through `validate_replay.py`.
