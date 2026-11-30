# Standard Harbor-Master adapter: public-source preview

This is the standard offline adapter package for the newly defined public-author-source reconstruction preview. It is separate from the original gated AutoMat benchmark and retains the public preview's declared method aids and unapproved curation status.

## Interface

```bash
PYTHONPATH=adapters/automat-public-source-preview/src python -m automat_public_source_preview.main \
  --source-dir .work/public-author-git --output-dir .work/public-adapted-new
```

The standard `--source-dir`, `--output-dir`, `--limit`, `--overwrite`, and `--task-ids` flags are supported. IDs are `automat-public-source-0009`, `automat-public-source-0053` and `automat-public-source-0069`. Generation uses Python's standard library only, opens no network connection, validates every selected source artifact before writing, and produces identical content from identical inputs.

The source must identify author commit `99d0788bbf4fde4e52201e0a633fcd8c758c38ed` through the native fetcher's `.hm-pinned` marker or an ordinary `.git` HEAD/ref. No Git subprocess is needed in the sandbox. A worktree-style `.git` pointer outside the mounted source requires a native trusted marker. The marker is not the sole check: each selected author notebook/checkpoint/data file must match its pinned full SHA256+size, or, for an LFS file, the exact pinned SHA256 OID+payload size. A marker/source view is not represented as proof of a complete author archive.

The adapter rejects overlapping source/template/output roots, symlinks in source artifacts or blueprints, unpinned/wrong source content, malformed/wrong LFS pointers, unsafe/unknown task IDs and accidental overwrite. It never resolves LFS or downloads papers during adaptation.

## Code-only output

Versioned, hash-pinned blueprints live under `src/automat_public_source_preview/task-template/variants/`, where task-runtime scientific dependencies are separate from adapter Python. Blueprints contain our source/grading code, own instructions, public URLs, hashes and Dockerfiles; they contain no `.npy`, `.pt` or `.pdf` assets. The adapter copies these byte-for-byte and adds deterministic `adaptation.json` provenance for the validated author source view. Docker retrieves public assets anonymously during image build and the independent verifier rechecks trusted manifest hashes before numerical grading.

`production_ready=false` and `curation_eligible=false` remain mandatory. Scientific acceptance, original-judge parity, actual difficulty, contributor authorization and rights review have not been supplied by successful file conversion. Author-asset licensing remains unspecified; the task pack does not assert a blanket MIT or redistribution licence. No source commit date is relabeled as the release of this still-unpublished task variant.

## Executed validation

- `harbor_master.tasks.adapter.structure`: no problems.
- Twelve synthetic-source fixture tests passed, including actual native `generate/check`, two-run task digest equality, Harbor0.26 schema validation, selection/limits/overwrite, source immutability, wrong pin/hash/LFS, source symlink and overlap rejection, and ordinary Git HEAD without a Git subprocess. These fixtures are plumbing tests, not additional scientific tasks.
- Real native `adapter.check(..., sandbox=True)` passed with no problems/notes against the actual anonymous pinned sparse author checkout at `.work/public-author-git`. Adapter generation ran in a network-disabled container twice. The sparse source is a validated view of folders10/11/26 with actual author notebooks/checkpoints and genuine LFS pointers, not a full archive.
- Every code/instruction/manifest file in the blueprints is byte-identical to the three public task versions already exercised by the parent oracle/no-op runs. The adapter adds provenance only; it does not change those task runtimes.

Native generated task digests (including adapter provenance):

| Task | Digest |
|---|---|
| `automat-public-source-0009` | `bd6738d73dd6753c17bc2a08fb7f1f2cf1e60f36a64b2119e7d00d480dee7170` |
| `automat-public-source-0053` | `ec7d386e2628bcbfe76e4192528854325270aaf39e986203a76f8049e0ce92c3` |
| `automat-public-source-0069` | `63edf9d3f814609a4074f4f89f45b94e326f5a9423d4269ed8e502b6f00df2b7` |

The raw native check and its compact receipt are under ignored `.work/public-standard-adapter-check/`. The standalone public-source audit/staging recipe remains documented in `docs/automat/public-source/`; this package supplies the previously missing standard `Adapter` interface for the same code-only preview tasks. `parity_experiment.json` remains empty because original holistic judge parity is a separate empirical question.
