# AutoMat phase2 checkpoint-inference overlays

`AUTOMAT-0069` evaluates an eight-phase MLP; `AUTOMAT-0053` compares two FCC mixture density networks. Their source selection, fixed original scientific criteria, exact input hashes, source-paper repairs and locally executed numerical evidence are documented under `docs/automat/multifamily/`.

`runtime.py` is canonical runtime code; exact copies live in each overlay's `solution/` and `tests/` because Harbor stages those folders separately. A regression test guards against copy drift. Solver execution uses Torch functional inference; verification independently uses NumPy forward operations from trusted checkpoint weights. The verification routine never executes submitted Python or loads submitted weights.

Use `tools/automat_multifamily.py stage` to copy authorized private source data into a fresh work root and inject evaluator copies under `tests/reference`. This source-controlled directory contains no gated input arrays, checkpoint weights or paper PDF. Curation remains disabled until scientific/evaluator fidelity and target-index policy gates are satisfied; a local numerical pass is not an index verdict.
