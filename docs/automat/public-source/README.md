# Anonymous public-source audit and executable preview

This audit asks whether the selected paper tasks can be reconstructed using genuinely public author artifacts, without describing the gated AutoMat dataset as public. It establishes source availability for a **new preview variant**, not original AutoMat admission or permission to redistribute assets.

## Frozen source and anonymous proof

The source was frozen before task content was fetched: author repository [ashargh1/LLM](https://github.com/ashargh1/LLM/tree/99d0788bbf4fde4e52201e0a633fcd8c758c38ed), commit `99d0788bbf4fde4e52201e0a633fcd8c758c38ed` (source commit timestamp2026-03-23). An unauthenticated GitHub REST request resolved the commit first, then its complete untruncated tree. No Authorization header, cookie jar, account credential helper or Hugging Face client was used for these downloads.

[anonymous-audit.json](anonymous-audit.json) records every required public URL, revision, byte count, SHA256, anonymous HTTP200 observation, Git-LFS pointer/OID check and optional comparison to already authorized local canonical assets. The audit downloaded40,845,139 bytes including metadata, notebooks, arrays, checkpoints and papers. All **nine binary input/checkpoint assets** match their canonical dataset counterparts byte-for-byte. That comparison did not fetch from or publish the gated dataset.

| Preview suffix | Pinned author source folder | Required public artifacts | Versioned OA paper |
|---|---|---|---|
| 0009 | `10/` | `Eval10.ipynb`, `xlo_test.npy`, `ylo_test1.npy` | [2410.14614v2](https://arxiv.org/abs/2410.14614v2) |
| 0069 | `26/` | `Eval26.ipynb`, `checkpoint/model-211.pt`, `xlo_test.npy`, `ylo_test.npy` | [2408.06237v1](https://arxiv.org/abs/2408.06237v1) |
| 0053 | `11/` | `Eval11.ipynb`, `checkpoint/model-87.pt`, `checkpoint/model-298.pt`, `xlo_test.npy`, `ylo_test.npy` | [2604.18322v1](https://arxiv.org/abs/2604.18322v1) |

The raw GitHub `.npy` files are LFS pointers. Actual data were successfully downloaded through `media.githubusercontent.com/media/.../<commit>/...`; their SHA256 and sizes match the pinned LFS OIDs. Non-LFS source blobs were checked against the pinned Git tree's blob identities. The MDN public author paper has the corrected scientific identity; it is not declared byte-identical to the older bundled dataset draft. Full author notebooks0053/0069 match the canonical reference notebook bytes;0009's canonical reference is a `.py` rather than notebook serialization, so its byte comparison is explicitly not required.

## Rights and readiness

The complete author repository tree contains no `LICENSE`, `LICENCE` or `COPYING` file, and GitHub licence metadata is null. **Rights remain unspecified.** Public reachability is not treated as a code/data redistribution grant, and the canonical dataset card's licence is not silently applied to independently hosted author assets. The source commit timestamp is not relabeled as the release date of our still-unpublished preview (`released` remains unspecified).

[variant-entry.json](variant-entry.json) proposes `automat-public-source-preview`, with `access=public` limited to this independently verified public-author-source reconstruction. It is not an edit to the original gated AutoMat descriptor. Numerical grading is programmatic, but the preview remains unready for formal curation. Contributor authorization, target-index policy, review of rights and scientific criteria, and eventual publication of the task definition/adapter still have to be satisfied. The current staging recipe is not yet a full standard Harbor-Master `Adapter` package.

## New task semantics

The preview uses newly written paper-derived instructions and new namespaces, not copied gated claim text. It intentionally gives solvers the **full public author notebook**. It also discloses array-schema/checkpoint-attribution aids. Thus future model outcomes are preview feasibility results and cannot be relabeled as original AutoMat difficulty.

- **0009** evaluates the public paper's developed BCC equation on supplied arrays, requiring per-row scores/predictions, confusion counts and Class1 F1 rounding to0.72. The rounding criterion and schema mapping are disclosed operationalizations/aids.
- **0069** evaluates the public eight-phase trained MLP using complete-set match. The public paper reports approximately90%; this preview explicitly chooses0.85–0.95 as its own acceptance band. It does not claim that ±0.05 appeared as a public-paper tolerance.
- **0053** evaluates the two public MDNs on identical test rows and checks WERCS R²<Gaussian R². It does not certify every published scalar; the canonical Gaussian checkpoint's0.987... rounds differently from the paper table's0.98.

All source hashes are checked before scientific grading. The trusted verifier manifest is injected under `/tests`, and source assets are read from the image only after the manifest check. A source modification causes rejection. Numeric graders retain their earlier independent implementation checks and explicit numerical tolerances. They do not infer methodological correctness merely from a nonempty submitted script.

## Local benchmark-level checks

The actual Harbor-Master cheap check code was run on the proposed public-source descriptor; [public-code-checks.json](public-code-checks.json) records `access=pass`, `grading=pass`, `kind=pass`, `solutions=pass`, licence warning, and unknown recency/previous success. No benchmark-level check failed. This is a local descriptor/source-availability check with image-registry probing skipped, not a signed curation, published task definition, contributor authorization or scientific acceptance.

## Reproduce without HF credentials or source folders

The audit uses Python's standard library:

```bash
python tools/automat_public_sources.py audit \
  --commit 99d0788bbf4fde4e52201e0a633fcd8c758c38ed \
  --output-dir .work/public-audit-new
```

Optional `--canonical-dir` adds a local SHA comparison only; it is not needed for anonymous download or staging. To stage the recorded public manifest:

```bash
python tools/automat_public_sources.py stage \
  --manifest docs/automat/public-source/anonymous-audit.json \
  --output-dir .work/public-tasks-new
harbor run --path .work/public-tasks-new/automat-public-source-0069 \
  --agent oracle --jobs-dir .work/public-jobs-new --job-name public0069-oracle
```

Choose fresh paths: existing audit/task roots are refused. The staged pack contains no `.npy`, `.pt` or `.pdf` files; Docker fetches source bytes directly during build. No asset archive, gated-data mirror, image publication or task-store upload occurs. Parent-run public Docker/oracle/no-op receipts are separate from this source-only audit.

Fourteen offline tests passed for LFS/OID validation, blob identity, download budgets, absent auth headers despite account environment variables, refusal of incomplete/unpinned/unsafe manifests, no bundled assets, source tampering and gated-host rejection by the build fetcher.
