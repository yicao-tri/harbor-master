# AutoMat → Harbor development bridge

This adapter converts an operator-supplied AutoMat dataset snapshot into
Harbor-readable workspaces. It is **not a production benchmark port**: the
upstream dataset is gated, source paper PDFs may need separate acquisition,
the default image does not reproduce AutoMat's GPU/runtime environment, and
the upstream holistic LLM evaluator has no parity-validated programmatic
replacement. Generated default tasks must not enter scientific success-rate
or Harbor-Master difficulty analyses.

Only `agent_view/` is copied into the solver's build context. Neither
`reference/` nor `meta/` is exposed. No dataset contents or source papers are
bundled with this adapter. The source claim text is preserved and hashed input
inventory is saved in each task's `adaptation.json`. Claim IDs and generated
folder names are stable (`AUTOMAT-0067` → `automat-0067`).

```bash
PYTHONPATH=adapters/automat/src uv run python -m automat.main \
  --source-dir /absolute/dataset-snapshot \
  --output-dir /absolute/generated-tasks --task-ids AUTOMAT-0067
```

The source may contain `claims/AUTOMAT-####/agent_view`, a collection of claim
directories, or a single claim directory. A released claim must have a valid
`meta/provenance.json` object. Default conversion skips statement-only directories
and records their IDs and reasons in root `adaptation-inventory.json`; explicitly
selecting an incomplete claim fails with an actionable error. The provenance hash
is recorded without exposing the provenance file to the solver. Python bytecode
and `__pycache__` are excluded from copies and hashes. Standard Harbor-Master flags
`--limit`, `--overwrite`, and `--task-ids` are supported. Unknown IDs, negative
limits, overlapping source/output directories, and symlinks/special files in
copied trees are rejected. Generation uses the standard library only, no
network access, and emits deterministic content. The generator does not modify
source files. Existing selected task directories require `--overwrite`.

## Default behavior fails closed

The template's `solution/solve.sh` is a structural marker removed during
conversion, leaving an empty solution directory. A narrative reproduction is
not an executable oracle. The verifier always emits reward zero, a structured
`evaluation-status.json` with `evaluation_unavailable`, and a nonzero exit.
This is an incomplete-benchmark signal, not an agent scientific failure.
Changing an agent's `results.json` `success` field cannot earn a pass.

The CPU bootstrap image only stages the input files. GPU/DFT/MD software,
licensing, compute resources and paper access require explicit claim-specific
validation. The task's four-hour agent ceiling is an interface setting, not a
measured reproduction budget. Harbor-Master formal intake and accept-verdict handling enforce
`production_ready=false`, `curation_eligible=false`, and blocked/diagnostic
`adaptation.json` status markers. Direct Harbor execution and raw adapter checks
remain available for engineering validation. Structural validity alone does not
establish eligibility.

## Explicit curated diagnostic overlays

An operator may supply `--overrides-dir /absolute/curated-overlays` or place
`harbor-overrides/` inside the source root. An overlay under
`AUTOMAT-0067/` must provide all of:

```text
task.toml
instruction.md
environment/Dockerfile
tests/test.sh
```

It may additionally contain `solution/` and resources beneath `environment/`
and `tests/`. Only those five top-level names are accepted. Files overlay the
generated workspace; the original agent_view is present at
`environment/agent_view` before overlaying. Overlays are trusted operator code,
not source-controlled evaluator decisions by a solver. Review overlay contents
before use, keep reference material under `tests/`, and never put hidden answers
in `environment/`. Paths are checked for links and special files.

An overlay must declare its scientific objective, runtime budget, numerical
acceptance rules and limitations. Use it for an explicitly named diagnostic
operationalization while leaving upstream parity false. It must not claim
full AutoMat equivalence or redefine the claim silently. Its files' hashes are
recorded in `adaptation.json`; that record uses
`evaluation_status=curated-diagnostic-overlay`. An overlay's existence is not
proof its evaluator is scientifically valid.

The companion `adapters/automat-0067-verifier/` contains one such research
prototype. Its reference data must be staged locally into `tests/reference/`
from an authorized snapshot; the adapter does not fetch or redistribute it.

## Integration versus acceptance

Run adapter determinism checks, Harbor schema validation, a real Docker build,
the executable oracle, no-op, malformed-result and scientific-negative controls,
then source/adapter scientific parity checks. Preserve logs and result hashes.
`parity_experiment.json` is intentionally empty until a real matched comparison
exists. A passing diagnostic oracle establishes only that diagnostic's
execution and grading plumbing. Formal curation requires the target index's
protocol, contributor authorization, and human verdict.

See `docs/automat/harbor-contract.md` for the audited Harbor-Master contract and
budget/attribution pitfalls. Generated tasks and local source snapshots should
remain outside the committed adapter package.
