# Public-author-source reconstruction preview

This namespace defines three new preview tasks, `automat-public-source-{0009,0069,0053}`. It is not the original gated AutoMat release and does not claim its exact task difficulty or evaluation setting.

Build/stage with the standard-library tool:

```bash
python tools/automat_public_sources.py stage \
  --manifest docs/automat/public-source/anonymous-audit.json \
  --output-dir .work/public-source-new-tasks
```

The output contains task instructions, our executable numeric reference/grader code, Dockerfiles, public URLs and immutable hashes. It contains **no input arrays, checkpoints or PDFs**. It requires no Hugging Face package, token, canonical source folder or account login. Each Dockerfile fetches the source assets anonymously from pinned author GitHub/LFS URLs and versioned arXiv PDFs during image build, and verifies every byte count and SHA256.

At grading time, `tests/source-manifest.json` is independently injected by Harbor. `verify_sources.py` checks image inputs against that trusted manifest before the numerical verifier uses them, rejecting static source-file tampering. No copy of reference arrays is bundled under tests. The numerical verifiers never execute submitted code or load submitted weights. This is not a claim of adversarial operating-system isolation from arbitrary background processes.

The public full author notebooks are solver-visible, which is explicit method assistance. In particular, the0069 five-percentage-point band around the public paper's approximately90% accuracy is a **new preview operationalization**, not a tolerance attributed to that public paper. The0053 criterion is the paper's relative WERCS/Gaussian ordering, not exact agreement with every table scalar. These boundaries and other metadata aids appear in the task instructions.

Public anonymous access is not a redistribution licence. The author repository has no detected licence file or GitHub licence metadata. Task packs therefore fetch assets directly rather than bundling them, and do not assert a blanket MIT licence or cleared redistribution rights. All tasks remain `production_ready=false` and `curation_eligible=false` pending scientific/index/rights review. No image export, asset mirror or index publication is performed by this recipe.

See `docs/automat/public-source/README.md` for the full anonymous source audit and `variant-entry.json` for a proposed source descriptor. This recipe is code-only task staging, not yet a standard Harbor-Master `Adapter` package or a published curation index entry.
