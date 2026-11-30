# Concrete OpenSSI intake handoff

Target: `Open-SSI/index`, authenticated as `yicao-elina`. GitHub read/push access is verified. This does not supply signed Harbor-Master contributor registration or Hugging Face task-store permission.

The local index branch `yicao` contains the source adapter and a proposal under `proposals/automat/`. It does not edit `contributors.toml`, owner protocol/skills, `benchmarks.toml`, `index.toml`, or signed ledger history. The proposal is prepared for review; no task is accepted merely because this package exists.

## Review decisions

1. Register Yi's project-local public signing key using [the exact owner command](contributor-registration.txt). The corresponding private key is ignored local configuration; it is not included in the handoff.
2. Decide between faithful gated-source AutoMat with its holistic LLM judge, and an explicitly different public-source programmatic preview. The former currently fails the public-access gate and conflicts with the target's no-LLM-verifier policy. The latter must retain its new identity, method aids, licence uncertainty and original-judge scope limits; it does not make the entire AutoMat release public.
3. Give Yi's own Hugging Face account the necessary task-store access and privately configure the decision-tier credential in the index clone's ignored `secrets.env`. No credential should be pasted into chat, a proposal or a PR.
4. Review per-task qualification and published/local pilot results before difficulty curation. One successful Codex demonstration is not a difficulty certificate, and apparent hardness from errors or underspecification is inadmissible. The MSE/RMSE-conflicted 0005 scientific claim remains quarantined; its full 24-hour profile is not submitted.

After these prerequisites, use the native signed benchmark add/confirm/curate workflow. The final human accept/reject verdict is separate from entering curation. Current scientific prototypes retain explicit ineligible markers until a reviewed task version is prepared; neither account access nor this handoff silently clears them.

## Scope of this handoff

Completed source audits, numerical comparisons, no-op/forgery tests, actual executions and runtime limitations are in the evidence reports. No request to contact collaborators, change global accounts, alter shared research campaigns, publish gated inputs, merge to main, or impersonate an owner is implied by this document.

Yi's stable local Harbor-Master signing profile is `~/.config/harbor-master-yicao-elina` (private key mode0600, directory0700). Run future project `hm` commands with `HM_CONFIG_DIR="$HOME/.config/harbor-master-yicao-elina"` and GitHub operations through `gh-rsi` / the repository's personal credential route. The registration file contains only the public key and public identity fields. No global GitHub, AWS or collaborator identity is changed.

The public preview's code checks are distinct from native catalog completeness. It is not yet released; `released` is intentionally empty and its own `paper` is `none`. A real reviewed release/publication decision must precede signed registration. The source repository's commit timestamp is not asserted to be the preview's publication date. The standard offline adapter exists and passes real sandbox generation; this does not silently fill governance or provenance fields.
