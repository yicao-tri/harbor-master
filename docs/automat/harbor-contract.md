# Automat integration contract for Harbor-Master

This is a source-code audit, not a completed curation verdict or scientific
acceptance. Audited Harbor-Master base: `597b56f904cab8531073aed9f69ceec972520258`.
The checkout's lockfile and installed environment resolve **Harbor 0.26.0**.
The contracts below were checked against that installed package as well as this
repository. Recheck them if either dependency or protocol changes.

## Two deliverables with different roles

Harbor-Master is the curation application. A **curation index** is a separate Git
repository containing `about.toml`, `protocol.toml`, `contributors.toml`,
`skills/`, `adapters/`, and a signed ledger. Harbor is the execution dependency
that runs individual tasks in containers. Adding an adapter to this development
checkout makes it reviewable; it does not register tasks in an initiative's index.

The pilot must demonstrate both faithful task conversion and a real Harbor
reference-solution/verifier run. A demo or mocked backend does not demonstrate
scientific execution. Formal intake and accept-verdict signing now reject explicit development
restrictions (`production_ready=false`, `curation_eligible=false`) and blocked
or diagnostic status markers in `adaptation.json`. Raw task inspection, adapter
checks, and direct Harbor runs remain available for engineering validation.

Formal index admission additionally requires an authorized
contributor, the index's locked protocol, its curation stages, a human verdict,
and successful task-store publication.

## Adapter API and layout

`src/harbor_master/tasks/adapter.py` implements this contract:

```text
adapters/automat/
  README.md
  adapter_metadata.json
  parity_experiment.json
  pyproject.toml
  src/automat/
    __init__.py
    main.py
    adapter.py
    task-template/
      task.toml
      instruction.md
      environment/Dockerfile
      solution/solve.sh
      tests/test.sh
```

The entrypoint accepts `--source-dir`, `--output-dir`, `--limit`, `--overwrite`,
and `--task-ids` (one or more IDs). It instantiates:

```python
Adapter(output_dir, source_dir=source_dir, limit=limit,
        overwrite=overwrite, task_ids=task_ids).run()
```

Adapter code itself uses only Python's standard library and makes no network
requests. The normal generator executes in `python:3.12-slim` with network
disabled, source and adapter mounted read-only, and only output writable.
Scientific dependencies belong in the generated task image, not adapter Python.
Sort source iteration, preserve stable task IDs, and avoid generation timestamps,
randomness, and machine-specific absolute paths. The checker generates twice and
compares content digests. A template remains required by the structural checker,
even when generation is implemented using other package resources.

The adapter must copy the original agentic setting, inputs, grading, and reference
work. Changing a simulator to a lookup table, dropping scientific stages, or
replacing execution with a fixed answer is a new benchmark, not a faithful port.
Any upstream breakage repaired in conversion needs a documented general rule.
An absent reference solution must remain explicitly absent until a validated
solution is obtained; do not invent scientific ground truth.

## Generated Harbor task

The single-step interface is:

```text
<task-id>/
  task.toml
  instruction.md
  environment/Dockerfile
  solution/solve.sh
  tests/test.sh
```

Additional source/data belongs in the Docker build context under `environment/`.
Harbor stages `solution/` to `/solution` for the oracle and `tests/` to `/tests`
for verification. Use those absolute runtime paths for scripts and resources;
working-directory assumptions are unsafe. Do not copy tests or reference answers
into the solver's image. A Linux pilot configuration can explicitly set:

```toml
schema_version = "1.4"

[task]
name = "automat/REPLACE_WITH_SOURCE_TASK_ID"

[metadata]
field = "materials"

[agent]
timeout_sec = 1800.0

[verifier]
timeout_sec = 300.0

[environment]
build_timeout_sec = 600.0
cpus = 2
memory_mb = 4096
storage_mb = 10240
gpus = 0
```

These resource values are an interface example, not a measured Automat budget.
Determine actual bounds from a pilot. Harbor 0.26.0's `TaskConfig` validates
`[task].name` in `org/name` format. Its network policy defaults to `public`;
set `network_mode` explicitly when offline execution is part of the protocol,
and distinguish task data network access from agent authentication/setup needs.
The adapter generation sandbox being offline does not make task execution offline.

Harbor also supports multi-step tasks, but Harbor-Master's intake assumes the
single root instruction and root `tests/` / `solution/` for its metadata flags.
Use a single scientific task with diagnostic stage artifacts for the first port;
a genuine multi-step port needs its own compatibility validation.

The verifier must leave `/logs/verifier/reward.txt` containing `1` for complete
success or `0` for a scientifically incorrect/missing submission. Emit detailed
criterion outcomes to separate diagnostic JSON. **Harbor-Master currently treats
any reward greater than zero as a pass.** Do not use positive partial credit as
the primary reward. An unexpected verifier crash must remain diagnosable; do not
convert every environment exception into an ordinary scientific failure.

The instruction must state output filenames, required fields, units, accepted
numerical tolerances, and scientific acceptance conditions. A solution should
compute from supplied inputs; tests should reject an empty workspace, malformed
artifacts, non-finite numbers, missing scientific stages, and a plausible but
incorrect answer. Grade scientific behavior without demanding one exact code
implementation or arbitrary formatting beyond the declared output interface.

## Local validation and run commands

From the Harbor-Master repository root:

```bash
uv sync --locked
uv run python - <<'PY'
from importlib.metadata import version
from harbor.models.task.config import TaskConfig
from pathlib import Path
print('harbor', version('harbor'))
for p in Path('build/automat-tasks').glob('*/task.toml'):
    TaskConfig.model_validate_toml(p.read_text())
PY
```

After the source-specific adapter exists, generate using its actual package:

```bash
PYTHONPATH=adapters/automat/src uv run python -m automat.main \
  --source-dir /absolute/path/to/pinned-automat-source \
  --output-dir build/automat-tasks
uv run harbor run -p build/automat-tasks/SOURCE_TASK_ID -a oracle \
  -o build/automat-jobs --job-name automat-oracle --yes
uv run harbor run -p build/automat-tasks/SOURCE_TASK_ID -a nop \
  -o build/automat-jobs --job-name automat-nop --yes
```

`SOURCE_TASK_ID` and the source path are intentional placeholders until the
canonical upstream task is selected. The package path must match the implemented
adapter. The normal adapter checker is callable as
`harbor_master.tasks.adapter.check(adapter_dir, source_dir, work_dir,
expected=task_count, sandbox=True)`. This checks layout, generation, count,
TOML syntax, and deterministic contents; **it does not validate the full Harbor
schema or run the scientific reference solution**. The stronger
`harbor_master.engine.prepare.check(...)` adds sampled oracle runs and, when
configured with a real backend, source-fidelity review.

For an existing authorized index, the CLI entry is
`hm benchmarks add REPOSITORY_URL --ref COMMIT --id automat --no-agent`, followed
by draft review and `hm benchmarks confirm`, then `hm curate automat`. This can
pull/push the index and eventually publish accepted tasks; run it only against
the intended index. No external index mutation was performed by this audit.

## Budget and curation compatibility

Defaults in `src/harbor_master/templates/protocol.toml` are substantive filters:

| Gate | Default | Implication for a materials pilot |
| --- | --- | --- |
| Release date | after 2025-06-01 | Record actual release; do not relabel old work |
| Build | 600 s | Measure cold public-image build |
| Verifier | 300 s, CPU, no paid API | Check saved outputs cheaply; avoid rerunning long science in grading |
| Adapter oracle | 30 min; sample 3 tasks | A longer original reference requires an explicit protocol decision |
| Worker | two tries, at most 1 h each | Both passes make a task too easy |
| Frontier | two configured agents × three tries, at most 4 h each | A proposed 24 h reproduction is incompatible with defaults |
| Reported success screen | >40% filtered | Based on reported results; distinct from final trial rule |
| Final difficulty | at most 3/6 pass; early stopping | A screening decision, not a confidence interval |
| Selection | at most 24 tasks and 25% | Selected tasks are not the full benchmark distribution |

Do not shorten a scientific task solely to fit default limits and call it an
unchanged reproduction. Record either a faithful supported pilot, an explicitly
new bounded task variant, or the need for an index protocol change. Protocol
changes alter the signed checksum and require the index owner's process.

## Failure attribution and publication safeguards

The backend preserves trial `result.json`, task checksum, agent version, cost,
tokens, execution time, verifier time, and `exception_info`. A missing trial
result is returned with `error` set. A positive verifier reward sets `passed`.
Record actual exits and artifacts, not just CLI exit zero.

Use at least these analysis categories:

- **Infrastructure:** image/build/start failure, permissions, unavailable data,
  agent/API setup failure, host OOM, or orchestration bug. The agent did not
  receive a valid opportunity to solve the scientific task.
- **Benchmark defect:** oracle fails; correct answers rejected; no-op accepted;
  unstable grading; unspecified essential acceptance criterion.
- **Agent scientific failure:** a valid environment and verifier, but wrong
  method/parameters, missing calibration/smoke test, invalid result, or failure
  to find available documentation within the declared budget.
- **Budget censoring:** execution exceeds a prespecified bound; retain phase,
  progress and resource data, and separate this from ordinary incorrect output.

Current `stage_difficulty` explicitly removes recognized no-environment errors
(image refusal/start timeout/oversized command-line instruction). Other unresolved
errors can still enter its failure count after retry handling. Therefore publish
error-stratified trial tables and exclude invalid opportunities from scientific
success-rate denominators under a frozen rule; report attempted and valid counts
separately. Do not infer scientific difficulty merely from an accepted curation
decision. Early-stopped curation trials also do not supply a complete fixed-size
model comparison. Definitive model comparisons need separately frozen repeated
trials and a declared statistical analysis.

## Required verification before claiming integration success

1. Pin canonical Automat source commit, task IDs, data/model hashes, license,
   upstream harness command, and expected oracle outcome.
2. Check selected/all-task generation, stable IDs, deterministic contents,
   `--task-ids`, `--limit`, and safe overwrite/error behavior.
3. Validate every generated task through installed Harbor `TaskConfig` and
   Harbor-Master intake. Ensure source files are unchanged.
4. Build the actual image, run upstream and adapted oracles, and compare
   scientific outputs/tolerances with identical inputs and seeds.
5. Run no-op and scientifically wrong/malformed-output controls. All must fail
   without masquerading as infrastructure exceptions. Confirm no solver-visible
   reference/test leakage.
6. Preserve actual trial results/logs/checksums, software versions, hardware,
   walltime, resource bounds, and parity differences. A host-only check remains
   labeled host-only until the real Harbor container trial passes.
7. Run relevant repository regression tests after code changes. Formal index
   acceptance, collaborator authorization, and human scientific sign-off remain
   separately recorded milestones.

Source anchors: `tasks/adapter.py`, `tasks/intake.py`, `tasks/model.py`,
`engine/prepare.py`, `engine/stages.py`, `backends/harbor.py`,
`curation/difficulty.py`, and `templates/protocol.toml` under
`src/harbor_master/`; installed Harbor `models/task/config.py`,
`models/task/paths.py`, `agents/oracle.py`, and `verifier/verifier.py`.
