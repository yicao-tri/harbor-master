# Agent-assisted infrastructure cross-review

Status: reviewed after the unexpected-cancellation and narrow legacy-cache fixes were applied. No remaining blocking defect was found in the exercised new-attempt, slot-resume, cancellation or demonstrable legacy-cache paths. This is a bounded code/evidence review, not authorization to admit AutoMat or certification of an existing index.

The reviewer was the `multi_family` subagent. It also implemented the phase2 numerical overlays and the offline preflight tests, so this is agent-assisted cross-review of parent-authored infrastructure code, not independent external peer review or a human scientific signature. It does not stand for Yi's collaborators' personal review.

## Verified behavior

1. Every completed `TrialResult` is recorded before a retry decision, including infrastructure errors and their reported cost/tokens/artifact references. An errored result cannot retain `passed=true`. Infrastructure events remain signed evidence but receive no `duplicate_key`, so they do not fill a scientific trial slot. A later valid opportunity fills the slot and is reused after ledger reload. `fold` counts valid difficulty/benchmark opportunities while retaining the cost of errored attempts.
2. Generic unresolved worker or difficulty errors raise `Unreachable` before a scientific clearance/pass-rate decision is recorded. Normal error-free failed trials retain their previous scientific meaning. Recognized unavailable-environment outcomes remain the existing explicit environment-drop policy; they are not scientific failures.
3. `until_settled` now retrieves completed non-cancellation exceptions and explicitly propagates unexpected cancelled child chains. The previously reproduced cancelled-chain → normal return → possible reference-backed `0/0 keep` path is closed. A direct reproduction now raises `CancelledError`, and the stage-level regression confirms no pass-rate decision is created. Coordinated early-stop cancellation still occurs in the cleanup path.
4. The new `unsupported_trial_cache` gate refuses demonstrably unsupported historical worker/difficulty decisions before reuse. It considers same-task-digest trial evidence preceding the decision. Difficulty decisions whose counted opportunities exceed distinct valid slots are refused; worker clearance based only on errors/all-valid-passes is refused, while one genuine scientific worker failure independently supports “not solved every time.” Refusal raises `Unreachable` for re-audit and preserves the old signed decision instead of rewriting history.
5. The target-index preflight uses actual cheap local policy checks. An authorized local download does not make the source dataset public: AutoMat's `access=gated` still fails the target policy. Handle absence and keyless contributor entries are distinguished from a complete contributor entry. LLM-judge permission does not override gated-data policy. Offline checks explicitly remain not formally ready because live repository/store access was not checked. Credential values are represented only by presence, never serialized.

The preflight field is now `contributor_entry_registered`, accurately describing an entry with a handle and nonempty signing-key field. It is not proof of an owner-signed contributor-list receipt, possession of the private signing key, or cryptographic key validity. `task_scientific_eligibility=not_assessed` and the readiness-scope text prevent admission prerequisites from being presented as scientific acceptance. Live GitHub permission is an account/repository permission observation, not a claim that every branch rule or actual publication has been satisfied.

## Verification executed

Command:

```bash
uv run pytest -q tests/test_trial_infrastructure.py tests/test_automat_index_preflight.py tests/test_ledger.py tests/test_curation.py tests/test_engine.py
```

Result: **38 passed in 10.95 seconds** under the current shared Python3.12 environment. The expected existing pytest-asyncio unset-loop-scope deprecation warning was emitted. The preflight fixtures are local and explicitly prohibit external subprocess/service calls; they do not mutate a real index or use real credential values. A separate direct asyncio reproduction confirmed that unexpected cancellation propagates.

The phase2 numerical overlays and active task inputs were not changed during this review. A fresh non-Docker second generation already matched both frozen v2 task digests in `../multifamily/determinism.json`.

## Limits and owner follow-up

- **Already accepted historical index entries are not automatically retro-audited or removed.** The new cache guard is reached when those stages are executed again. The index owner should audit existing accepted entries/reports for prior infrastructure-contaminated decisions and decide on revalidation using preserved signed evidence.
- The legacy detector is intentionally narrow. Historical model/protocol rosters, incomplete old metadata, unrelated valid slots or other old decision defects can require a separate historical audit. This patch is not a global migration or proof that all legacy difficulty decisions are sound.
- Existing `no_environment` drop decisions remain cached according to existing policy, even if an external service later recovers. Changing that retry/drop policy is outside this patch. Such a drop must not be reported as scientific difficulty.
- Cost preservation covers completed results that return reported usage. It does not recover unknown provider charges for cancelled/in-flight calls, infer missing usage, or make early-stopped curation trials an unbiased performance dataset.
- The code relies on backend `error` classification. A backend that silently returns an infrastructure failure as an ordinary error-free incorrect answer remains an attribution risk requiring backend-specific checks.
- Passing these tests neither changes gated-data policy nor supplies contributor registration, original-judge parity, a human scientific verdict or task-store publication. Those remain independent project gates.

## Reviewed source hashes

The review binds this exact working-tree content; any subsequent source edit needs its relevant checks repeated:

```json
{
  "src/harbor_master/engine/stages.py": "021fc826d7428b768a5110249ee152d1f5290a65580708ab7da3dd7da1a19ec2",
  "src/harbor_master/ledger/events.py": "c7cfb05a7c4d65bcdebc5392f79f8d70bc0d613111167fac49c9bab712667299",
  "src/harbor_master/ledger/fold.py": "5c0702d2d3ca5e7d57e6dc7b92b61c8e0f2f2615a21a73a76b67162c7a1936e0",
  "tests/test_trial_infrastructure.py": "cd34edb06fa47eefcccb6cc28a7111414474bafd55b4e51945361eb4ff12b874",
  "tools/automat_index_preflight.py": "7ff460a32d9267e5cd2cdf00463c0412c86a00fc48852fa0512695b64128efe3",
  "tests/test_automat_index_preflight.py": "3d49c2a0512d7117632bb62c00f2e4938c85b06e25e5811e2e930b42f944c7ad"
}
```
