# AutoMat → Harbor integration

Yi's integration branch: `yicao`, based on Harbor-Master `597b56f904cab8531073aed9f69ceec972520258`.

This work targets a reproducible adaptation and an evidence-backed research contribution. A container integration diagnostic, scientific claim reproduction, curation admission, and publication readiness have separate acceptance gates.

## Read in this order

1. [Source audit](source-audit.md): canonical source, task inventory, assets and feasibility.
2. [Harbor contract](harbor-contract.md): concrete task and adapter interface, budgets and failure semantics.
3. [Research protocol](research-protocol.md): questions, comparison arms, leakage controls and experiment gates.
4. [Source roster](evidence/source-roster.json): pinned remote file inventory. There are 82 claim folders, of which 74 contain provenance; placeholder-only folders must not inflate the task denominator.
5. [Current state](CURRENT_STATE.md): executed checks and remaining work.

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
