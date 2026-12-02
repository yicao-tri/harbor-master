# AutoMat → Harbor integration

Yi's integration branch: `yicao`, based on Harbor-Master `597b56f904cab8531073aed9f69ceec972520258`.

This work targets a reproducible adaptation and an evidence-backed research contribution. A container integration diagnostic, scientific claim reproduction, curation admission, and publication readiness have separate acceptance gates.

**Current milestone:** [phase2 results](phase2/RESULTS.md), [current state](CURRENT_STATE.md), and [the concrete target-index handoff](phase2/OWNER_HANDOFF.md). The target is private `Open-SSI/index`, using JHU project account **yicao-elina**. Completed execution/qualification does not supply signed membership, release/rights decisions or index acceptance. The [first integration report](RESULTS.md) is retained as phase1 history.

## Read in this order

Start with the reusable [benchmark adaptation SOP](../benchmark-adaptation-sop.md); this AutoMat branch is a case study, not a template for its task-specific scientific criteria.

1. [Source audit](source-audit.md): canonical source, task inventory, assets and feasibility.
2. [Harbor contract](harbor-contract.md): concrete task and adapter interface, budgets and failure semantics.
3. [Research protocol](research-protocol.md): questions, comparison arms, leakage controls and experiment gates.
4. [Source roster](evidence/source-roster.json): pinned remote file inventory. There are 82 claim folders, of which 74 contain provenance; placeholder-only folders must not inflate the task denominator.
5. [Phase1 results](RESULTS.md): the original container/numerical feasibility milestone, preserved historically.
6. [Phase2 results](phase2/RESULTS.md) and [current state](CURRENT_STATE.md): multi-family execution, source judging and scientific controls, native Slurm qualification, public-source preview and remaining owner/release/rights gates.

## Frozen upstream references

- [AutoMat code](https://github.com/JHU-CLSP/AutoMat/tree/c16a60b0a65ef065ba4715a4e8146baf95327c92), MIT code license.
- [AutoMat dataset](https://huggingface.co/datasets/jhu-clsp/AutoMat/tree/58d2fe48b90bde4ba05678881e68681302af959f), access controlled. Access is available in the current local environment; downloads stay under ignored `.work/`.
- [AutoMat paper](https://arxiv.org/abs/2605.00803).

Dataset access, code licensing and permission to redistribute papers/data are separate. The generic adapter copies authorized local assets into a private build context; it does not publish those assets. Keep generated tasks private until their distribution rights and paper identities are checked.

## Local provisioning audit

Run from the repository root after obtaining an authorized snapshot:

```bash
uv sync --locked
uv run python tools/automat_audit.py \
  --source-dir .work/AutoMat-data \
  --output .work/provisioning-inventory.json
```

This produces a deterministic file-hash inventory, missing-paper/provenance warnings, and an explicit `not_evaluated` scientific status. It does not treat a partial local download as a complete benchmark, and it does not assert that a PDF is the correct paper merely because it exists.

## Execution policy for this branch

The initial CPU diagnostic uses an isolated Colima profile (`automat`, 2 CPUs, 4 GiB memory, 20 GiB maximum disk). Commands select its Docker context explicitly; no login service is installed. Definitive long science runs require a frozen task-specific resource profile; JHU compute belongs in Slurm jobs, not the login node. Model trials and scientific acceptance are recorded separately from no-key oracle/no-op infrastructure checks.

## Reproduce the frozen CPU checks

Download authorized source claims at the pinned HF revision into `.work/AutoMat-data`. For 0009 also place the verified author PDF (`https://arxiv.org/pdf/2410.14614v2`, SHA256 `324a7d835f78ebb066ae5a8fad55966e8769797d9a8f147651d9a02432c2a4b7`) under `claims/AUTOMAT-0009/agent_view/paper/2410.14614v2.pdf`.

```bash
uv run hf download jhu-clsp/AutoMat --repo-type dataset \
  --revision 58d2fe48b90bde4ba05678881e68681302af959f \
  --include 'claims/AUTOMAT-0009/*' 'claims/AUTOMAT-0067/*' \
  --local-dir .work/AutoMat-data

colima start --profile automat --cpu 2 --memory 4 --disk 20 --activate=false
# With Docker CLI + Compose installed (on macOS: brew install colima docker docker-compose).
mkdir -p .work/docker-config
uv run python -c 'import json,pathlib; pathlib.Path(".work/docker-config/config.json").write_text(json.dumps({"cliPluginsExtraDirs":["/opt/homebrew/lib/docker/cli-plugins"]}))'
export DOCKER_HOST="unix://$HOME/.colima/automat/docker.sock"
export DOCKER_CONFIG="$PWD/.work/docker-config"
uv run python tools/automat_pilot.py --claim-id 0009 \
  --source-dir .work/AutoMat-data --work-dir .work/reproduction-0009-new \
  --receipt .work/reproduction-0009-new-receipt.json
```

Use `--claim-id 0067` and fresh work/receipt paths for the diagnostic. Existing evidence paths are refused. The driver freezes the adapter, overlay and producing script before execution, verifies pinned input/PDF hashes, runs the adapter twice in network-disabled containers, validates Harbor's schema, then requires three oracle passes and one no-op rejection without trial exceptions. Generated source data and outputs remain private. [Results and limitations](RESULTS.md) distinguish numerical reproduction, diagnostic consistency and original-judge parity.

The original reference comparison uses `tools/automat_original_reference.py` under `uv run --no-project --python 3.12 --with numpy==2.2.6 --with scikit-learn==1.6.1 python ...`; pass the authorized claim directory, one adapted `predictions.csv`, a fresh work directory and a receipt path. Full commands and hashes are retained in the execution receipts.

The verified autonomous submission is available as [analysis.py](evidence/agent-0009/analysis.py) and [report.md](evidence/agent-0009/report.md). Its 238-second execution and isolated replay are documented in the result and replay receipts; the full row-wise predictions remain private.
