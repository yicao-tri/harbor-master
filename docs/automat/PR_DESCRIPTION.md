# Add AutoMat adaptation and validated CPU reproduction pilots

AutoMat supplies scientific claims, solver assets and a holistic LLM evaluator; Harbor-Master expects containerized tasks and an executable reward. Directly treating an unavailable evaluator's zero reward as a model failure would make incomplete ports appear artificially hard. This branch adds an explicit development adapter, two scoped CPU evaluators and a fail-closed curation eligibility guard.

The adapter preserves original solver-visible content, hashes provenance without revealing hidden references, excludes eight incomplete statement-only entries from the 74 released metadata records, and runs deterministically with standard-library-only code in a network-disabled generation container. The local source snapshot is partial; producing 74 workspace folders is not environment/scientific validation of all 74 tasks.

The real 0009 pilot reproduces a published equation's Class-1 F1 on 34,458 supplied rows. Three fresh Harbor oracle containers pass; an empty agent is rejected. All predictions match the unchanged original reference in three numerical replays. The 0067 pilot exercises evidence-consistency grading and exposes an uncalibrated intersection/tolerance rule; its reward is deliberately not a scientific-reproduction verdict.

Formal curation rejects tasks marked unready, evaluator-unavailable or diagnostic-only, including a recheck before accepting a verdict. Ordinary tasks without these development markers retain their existing behavior. Direct Harbor diagnostics remain possible. Regression tests cover task generation, source/reference separation, schema validation, malformed outputs, forged numerical summaries, provenance, eligibility and evidence corruption.

Review order: `docs/automat/RESULTS.md` → source audit and task-family roster → adapter and two evaluator contracts → curation guard and tests → frozen receipts and independent agent-assisted cross-review. The autonomous pilot has its own prospective contract and terminal receipt; it is a feasibility case, not a model ranking or original difficulty estimate.

Limitations: the 0009 prompt adds descriptor mapping and method hints, the numerical criterion is an explicit operationalization, original holistic-judge parity remains unmeasured, submitted code is not semantically certified by numerical output checks, and long MD/DFT/GPU execution is not qualified. No gated input arrays, source paper PDFs, credentials or private raw traces are included. Human scientific acceptance, redistribution review and an initiative-wide confirmatory study remain separate gates. This is a proposed local branch change, not evidence of upstream/index acceptance.

Validation and exact reproducible commands are recorded in `docs/automat/evidence/` and the integration guide. This text is a draft description for a future PR from `yicao`; the remote base must be refreshed and checked before publishing.
