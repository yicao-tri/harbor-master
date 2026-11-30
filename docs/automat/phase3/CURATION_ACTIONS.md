# Formal curation handoff

Read-only agent-assisted audit at 2026-11-30 17:21 UTC. Machine evidence is in `curation-status.json`. This is Yi Cao's operational review, not a human scientific sign-off. No remote writes, messages, owner actions, paid inference or HF uploads were performed.

[PR #1](https://github.com/Open-SSI/index/pull/1) remains an open **draft**, titled “Propose AutoMat adapters and scientific qualification evidence for curation”. This accurately describes a proposal; “curated”, “accepted” or “integrated into the catalog” would overstate it. Head `9df9cf997fb6bb539bface86b5e7195c7d19af69` and main `48ad66c980411305e6163dc699b9a970239df574` were unchanged across this audit. There are no comments, reviews, check runs or workflow runs. Combined status is pending with zero contexts, which does not establish a failing CI test. Mergeable/clean does not establish scientific acceptance.

## What can execute now

Yi's GitHub identity `yicao-elina` has push permission, without admin/maintain permission. Local signing identity exists. Public adapter structure validation returns no problems. The existing native `adapter.check(sandbox=True)` receipt records successful network-disabled, deterministic generation against the real pinned **sparse checkout**, not a full author archive. No new container or scientific trial was run for this audit.

The standard adapter supports the native fetcher's `.hm-pinned` source marker, then independently validates all required notebook/checkpoint full hashes or LFS OID and payload size. It therefore supports a correctly pinned native archive view by construction. A full source archive has **not** been executed here; archive compatibility must not be reported as that empirical result. No arrays, checkpoints or papers are bundled in this adapter; Docker downloads pinned public URLs on image build. Anonymous availability does not establish a redistribution licence.

Native benchmark addition currently refuses Yi (`adding.may_add`: `AddError`): main registers only owner `Yibo-Wen` and lead `a10v`. The index-scoped credential presence audit found no `OPENROUTER_API_KEY`, `ANTHROPIC_API_KEY`, `CLAUDE_CODE_OAUTH_TOKEN`, `OPENAI_API_KEY` or `HF_TOKEN`; a Codex sign-in file exists. Provider validity/model availability remains untested. Cached HF authentication passes `whoami`, but both read and write-permission probes for `Open-SSI/index-store` return HTTP404 `RepositoryNotFoundError`. That means missing **or inaccessible**, not proven nonexistent. Native writable store construction requires explicit runtime `HF_TOKEN`; the cached login alone does not satisfy it.

## Responsibilities and sequence

| Responsible party | Concrete next action | Completion evidence |
|---|---|---|
| Yi | Maintain the draft proposal and code-only reproducibility evidence. Disclose method aids, current positive pilot results and unresolved scientific limits. | Reviewable PR changes, immutable task/source hashes; no claim of formal curation. |
| Source author / rights holder | Clarify rights to reuse and redistribute public author assets and derivative task packaging; resolve method/metric ambiguities with paper-based evidence. | Explicit rights statement or licence and documented scientific resolution. No agent can supply this authorization. |
| Owner `Yibo-Wen` | Register Yi's existing public signing key through the native contributor command. A lead cannot add contributors under current code. | Owner-signed contributor entry on main. |
| Owner / lead, with Yi | Review new preview scope, asset rights, method aids, task validity and current ease. Decide whether an actual version can be released and record its real release date. | Reviewed new version. Do not fabricate a date from the author source commit or blanket-clear task eligibility flags. |
| Owner / store administrator | Confirm whether `Open-SSI/index-store` exists and grant required read/write access, or resolve the store configuration through authorized governance. | Live read and write `auth_check` pass with Yi's runtime token. No HF public upload is proposed. |
| Yi / credential administrator | Configure the required decision and Claude credentials privately in the ignored index secrets file, plus authorized `HF_TOKEN`; verify installed agent versions and live provider access. | Native doctor/access checks; never put token values in reports or Git. |
| Registered Yi, after the above | Run native add/confirm and curation stages, with a contributor brief and human selection approval. Owner/lead should review scientific selection; current selection code requires human approval but does not exclusively role-gate it to lead. | Signed native benchmark registration, task decisions, full protocol trials and reviewed selection. |

The owner registration command is already prepared in `proposals/automat/contributor-registration.txt` of the private index proposal; execute that exact public-key command as owner inside the index, without transferring Yi's private signing key.

The original gated AutoMat descriptor remains incompatible with public-only source access and `allow_llm_judge_verifier=false`. The public-source preview is a separately named reconstruction. It has `paper="none"`, empty `released`, unspecified author-asset licence, and mandatory `production_ready=false` / `curation_eligible=false`. Empty `released` is a missing native required field, so it cannot currently pass confirm. Preserve these declarations until actual review and release establish a new approved version. A source repository commit timestamp is not the preview's release date.

## Native commands after prerequisites

These are **future mutating operations**, not audit commands. `need_workspace` can initialize ignored local files and synchronize/publish the index even for apparently harmless CLI entry points. Use the designated account/configuration and review the draft before confirming. Do not hand-edit derived benchmark lists, protocol, owner or ledger files.

```bash
/Users/yicao/.local/bin/gh-rsi --identity
export HM_CONFIG_DIR="$HOME/.config/harbor-master-yicao-elina"
cd /Users/yicao/Documents/JHU/harbor-master/.work/Open-SSI-index
hm benchmarks add https://github.com/ashargh1/LLM \
  --ref 99d0788bbf4fde4e52201e0a633fcd8c758c38ed \
  --id automat-public-source-preview --no-agent
# Review the generated native draft against the approved descriptor and real release.
# Confirm only after missing fields, scientific eligibility and rights are resolved.
hm benchmarks confirm
hm curate automat-public-source-preview --until select
# Supply the contributor brief and explicit human selection approval in the UI.
hm curate automat-public-source-preview --until verify
hm curate automat-public-source-preview --until probe
```

The add step can infer a date from the author source commit; inspect and correct the draft to a genuine benchmark release rather than accept that inference. Confirm runs actual native checks before recording registration. A proposal TOML alone is not registration. `--simulate`, `--demo` and `--assume-after` do not constitute formal acceptance.

For a separately declared targeted review, `--tasks automat-public-source-0009,automat-public-source-0053,automat-public-source-0069` is supported. Explicit tasks bypass the fractional selection cap because a person selected them; disclose that design. Under **default** selection, `top_k=24`, `max_fraction=0.33`, and three tasks yield `ceil(0.33*3)=1`, so only one proceeds. Brief and human signoff remain required; do not silently change protocol to select all three.

## Thresholds and remaining scientific evidence

The protocol's **0.40** is the maximum upstream **reported** pass rate used in triage. It is distinct from the current native difficulty **0.50** threshold. Difficulty config requests three trials for each of two agents, at most six valid scientific slots, with early stopping and a separate cheap-solve stage. The meeting's 40% is not the current frontier difficulty gate. Record actual valid completed slots, stop rules, infrastructure-error attempts and costs; a single successful model run is feasibility evidence, not a six-trial estimate.

Current public preview tasks may be too easy with complete author notebooks and declared interface aids. Preserve all positive results and let native difficulty reject easy tasks if appropriate. Neither source-author clarification nor owner protocol changes should be replaced with a new name chosen to evade admission rules. Final curation requires real native outcomes and human review; this audit supplies only the actionable admission/workflow split.


## Subsequent native full-archive proof

After the read-only status audit above, [a separate real native archive experiment](NATIVE_FULL_ARCHIVE_CHECK.md) downloaded the complete pinned author archive anonymously (76,705,838 compressed bytes), used native extraction/marker and native fetch pin validation, and passed standard sandbox adapter generation twice. All three task digests match the earlier sparse-checkout outputs. The archive contains63 genuine LFS pointers; this is not a claim that all upstream LFS payloads were fetched. No scientific task image, model or native ledger curation was run. This supersedes the earlier empirical archive-coverage gap, while leaving all membership, credentials, release, rights and scientific gates intact.

For the future commands above, invoke the reviewed companion source version rather than an unrelated global installation. Activate its locked environment first (for this checkout, `export PATH="/Users/yicao/Documents/JHU/harbor-master/.venv/bin:$PATH"`); proceed only after approved adapters and releases are available through the chosen native index workflow. These instructions do not authorize an agent to provide a human signoff.

## 0005 resource eligibility is a separate gate

The new0005 code-MSE full-source qualification uses a dedicated24-hour native Slurm envelope and the bounded pilot projected roughly13hours on four CPUs. That is a resource experiment, not an admitted Harbor task. On this CPU profile it is not demonstrated to fit the target's30-minute reference-solution check or four-hour agent ceiling. Treating unavoidable source computation time as evidence of agent difficulty would be invalid. A future production task needs a justified, measured compute/interface profile (or an openly distinct task definition), plus normal policy/scientific review. A24-hour qualification allocation does not waive those target limits.
