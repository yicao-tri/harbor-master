# Partial first-fold checkpoint forensic audit

**Result: `partial_first_fold_checkpoint_readability_verified`.** One isolated,
read-only Slurm audit, job **2419674**, completed successfully (`COMPLETED`, exit
`0:0`) in five seconds on csr056. It allocated two CPUs and 4 GiB, with no GPU,
600-second limit and no requeue. Maximum RSS was 1,982,364 KiB (about 1.89 GiB);
recorded TotalCPU was 2.612 seconds. Allocation occupancy was ten CPU-seconds.
These are agent-assisted checks, not a human scientific sign-off.

The new frozen contract and script target only the failed source run's first-fold
post-update epochs **0 and1499**. Inside the compute allocation, both files first
had their sizes and SHA-256 verified against the unchanged final receipt and the
new frozen manifest. Only after both matched did the audit load each checkpoint
once with `torch.load(map_location='cpu', weights_only=True)` using qualified
Torch `2.10.0+cu128`; no CUDA device was used.

| Epoch | Bytes | SHA-256 |
|---|---:|---|
|0|975529|`5ea6fc8a485c4251bf97108c27a22c44e3e725c966a80eb3eac689bcd411f994`|
|1499|975868|`5e41563bdd3892d3414f16759eeb36d79234a46b81d943d100d68faab31610c3`|

Each checkpoint has exactly `model_h_state_dict` and `optimizer2_state_dict`.
All **107 model/optimizer tensors** per checkpoint are finite. Each optimizer has
one parameter group and 26 state entries, with coherent group/state parameter IDs.
Across the two epochs, model keys, tensor shapes and dtypes match; the full model
and optimizer tensor inventories also match structurally. All **26 learned
weight/bias tensors changed**, with maximum absolute parameter change
**8.179651007056236**. The JSON receipt contains the complete structural inventory
and each parameter's change; no checkpoint weights were downloaded or committed.

The prior full-schedule source job **2392017 remains TIMEOUT**. The original
complete audit **2395520 remains unavailable** because `training-state.json` is
missing. This new partial audit does not establish resumed-training equivalence,
all-fold completion, author-evaluator parity, a scientific score or original RMSE
acceptance. Original RMSE is still **HOLD**, and formal curation eligibility is
false. No source file, checkpoint, prior result or prior contract was edited;
there was no training, resume, retry, cleanup, archive operation or Git mutation.

The isolated audit root is
`/home/jhu/ycao73/scratch_pclancy3/yi/automat-harbor/20261201-0005-partial-checkpoint-v1`.
Its new result is `result/receipt.json`. The retained producer root is
`/home/jhu/ycao73/scratch_pclancy3/yi/automat-harbor/20261130-0005-code-mse-v1`.
Scratch metadata before admission showed 5.5 TiB available of 9.1 TiB, above the
20% reserve; the new evidence has a 10 MiB budget and copies no checkpoints.

Provenance:

- Receipt SHA-256: `8ac61c18ea1f81556182d54e2b85e8680a9a97e0aafe85ca8ff61ec76334bf9b`.
- Contract SHA-256: `89509aa011b7241d125e3a51bac3bfb4e8a27045785e2567ad1d0bc425a5ab62`.
- Audit script SHA-256: `c8f8b1efb567c0224f63d25456ed78281758b3d4674d959a78aee2a8bc71ce78`.
- Parent failed-run final-receipt SHA-256: `38cfc25cd6e5e49c05585ac6f6d3af9129d4a3c97882516e1564323e76ef9f34`.

Remote and collected local receipt/contract/script/Slurm hashes were matched.
`checkpoint-partial-accounting.txt` preserves native Slurm timestamps (the cluster
reports UTC−5; receipt timestamps are explicit UTC). Stderr is empty. Four
prelaunch tests passed, including rejection of a tampered second checkpoint before
*any* deserialization and rejection of running-source or non-Slurm execution.
The existing incomplete-run/full-audit statements are deliberately retained.
