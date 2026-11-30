# Review package and verification

This milestone contains implementations, executed feasibility evidence and an editable internal research brief. It is not a completed conference submission or a signed index admission. The private `Open-SSI/index` proposal uses head `yicao` → base `main`, with GitHub operations authenticated as `yicao-elina`. The companion Harbor-Master source stays on local branch `yicao`; an exact Git source archive is included in the private proposal so private-index details need not be pushed to a public source repository.

## Review order

1. [Results and limitations](RESULTS.md), then [evaluation semantics](EVALUATION_SEMANTICS.md).
2. [Internal PDF brief](../paper-review/phase2-review.pdf), editable TeX and its generator `tools/automat_review_brief.py`.
3. [Machine-readable qualification](validation.json), [trial table](trials.csv), [test receipt](final-verification.json) and [visual QA](../paper-review/visual-qa.json).
4. Original/hardened [judge report](../judge-parity/RESULTS.md), [coherent scientific controls](../scientific-controls/RESULTS.md), [cross-family inspection](../cross-family-judge/RESULTS.md) and [Slurm audit](../longrun/README.md).
5. [Public-source evidence](../public-source/README.md), native adapter receipt and [owner handoff](OWNER_HANDOFF.md).

The manifest records source/evidence hashes; contracts preserve producer hashes where files were frozen before execution. A final manifest is a delivery snapshot, not a retrospective launch attestation. Existing phase1 receipts and exclusions remain historical evidence.

## Recheck without source-data redistribution

In a fresh extracted source checkout, create the locked Python3.12 environment, then run:

```bash
uv sync --locked --python 3.12
uv run --with numpy==2.2.6 pytest -q --basetemp=/tmp/hm-review-tests
uv run python tools/automat_phase2_validate.py --output /tmp/hm-review-validation.json
```

The final local suite passed **265 tests**, with zero failures/errors. A pytest-asyncio unset-loop-scope deprecation warning is retained in the ignored log. The standalone validation above checks receipts and declared source/data relationships; it does not claim access to absent private raw files. All five deeper validators were additionally executed locally against the authorized ignored raw roots; their exact invocations are documented with the relevant reports. Source assets can be fetched at pinned URLs/revisions subject to their actual access/rights conditions; raw checkpoints, arrays, native agent/judge traces and upstream paper PDFs are excluded from Git.

No further model calls or Slurm jobs are active for this phase. The dedicated `automat` Colima profile has been stopped after its containers terminated; cached images and private evidence are retained. Existing research campaigns were not modified.

## Next acceptance gates

The owner must register Yi's public signing key; decision-service credentials and task-store write access must be provisioned privately. Reviewers must choose the original gated/LLM route or the distinctly named public-source preview, resolve rights and a genuine preview release, review scientific definitions and run native difficulty curation. The 0005 full-run profile remains HOLD because the original author evaluation calls last-minibatch MSE “RMSE.” A family-aware matched multi-model/workflow study and independent scientific adjudication remain necessary for submission-level claims. Agent-assisted review is not a collaborator's personal signature.
