# Current integration state

Date: 2026-11-29 (America/Los_Angeles). Branch: `yicao`. Owner: Yi Cao. Local commits only; no upstream PR or human scientific sign-off. Frozen implementation used for runs: `5784c60`.

## Executed and verified

- Canonical source pins and 74 released metadata entries across seven paper families; eight statement-only entries excluded. Local source download is partial beyond the selected pilots.
- Deterministic offline adapter, Harbor 0.26 schema validation, source/reference isolation and formal-curation eligibility guards.
- Two real CPU tasks: each passed three fresh-container oracle runs and rejected one no-op with zero trial exceptions.
- 0009: published-equation F1 **0.7167854828256643**, rounding to **0.72**; all 34,458 predictions match the unchanged upstream reference in three numerical replays.
- One prespecified Codex 0.170.0 / `gpt-6-astra` / max trial passed in **238.484799 seconds** without exception. Its actual executable regenerated the four output files byte-for-byte in a fresh network-disabled container; the supplied executable itself retained the same hash.
- 0067: evidence-consistency diagnostic passes; its **0.35559 GPa** result does not establish the approximately 0.30 GPa scientific claim. The scientific criterion remains uncalibrated.
- **137 tests passed** with a short macOS temporary path. Compact receipts and all referenced private raw hashes validate. Long temporary paths still expose two upstream relay/formatting test limitations.

Read [RESULTS.md](RESULTS.md), [the integration guide](README.md), [the prospective protocol](research-protocol.md) and [agent-assisted cross-review](independent-review.md). Receipts are under `evidence/`; authorized data, raw traces and full predictions remain in ignored `.work/`. The submitted agent code and compact outputs are retained under `evidence/agent-0009/`.

## Outstanding toward the initiative/publication goal

The other 72 workspace records do not yet have validated environments/scientific evaluators. Both current overlays remain blocked from formal curation. The original holistic LLM judge has not been parity-tested; 0009 includes disclosed descriptor/method aids, and one CPU success does not establish difficulty, capability improvement or representativeness. Long MD/DFT/GPU/Slurm execution, a paper-family-separated multi-task/multi-model study, source-author/Paula scientific review, distribution/maintenance arrangements and initiative acceptance remain to be completed. See `PR_DESCRIPTION.md` for the concrete local change proposed for eventual upstream review.
