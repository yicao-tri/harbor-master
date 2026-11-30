# 0005 measurement decision before full execution

Status: **the author-code MSE quantity is defined; the original scientific RMSE claim remains HOLD**. This is an agent-assisted experiment-design decision under Yi's instruction to investigate and validate. It is not an author clarification, personal domain sign-off, change to original AutoMat metadata, or native curation acceptance.

## What will be run

One fresh, unchanged source schedule: 1,500 epochs × ten folds, source NumPy/Torch seeds123456 and split seed1, original AdamW optimizer, same supplied arrays and hyperparameters. No pilot checkpoint is resumed, no fold/epoch is shortened, and no optimizer, data split or hidden square root is substituted. The new scope is explicitly `explicit_code_reported_mse_variant`; the original 0005 target remains quarantined. The final audit documents any additional paper/code differences.

For the complete source loss matrix B with three columns per fold, choose **the first global epoch minimizing the mean of all ten validation MSE entries**. At that one epoch, report the mean and population SD (`ddof=0`) of the ten training entries, exactly the statistic the recovered author evaluator reports. Those training entries are the final minibatch, training-mode/dropout, pre-final-update losses. They are not whole-training-set eval-mode MSE or RMSE. Source checkpoint weights are post-update and cannot retrospectively reconstruct that training-mode prediction; checkpoints for folds2–10 are not saved at every epoch.

The validation losses cover each full validation fold and test losses cover the same full held-out test array, in eval mode after the final step. For each split at the same selected epoch, separately report mean/std of per-fold square roots and square root of the mean MSE. These nonlinear aggregation orders differ. For training, both are only transformations of the stored minibatch quantity; neither is called full-training RMSE. No test-set criterion selects the epoch.

## Separate completion, numerical diagnostics and scientific judgment

1. **Executable full-run validation:** zero source exit, complete finite/nonnegative `(1500,30)` loss matrix, correctly shaped/populated post-analysis arrays, source/input hashes unchanged, retained first-fold checkpoints and verified terminal receipts. Failure or censoring remains a terminal result, not a scientific pass.
2. **Author-evaluation parity:** run the recovered author evaluator directly on the resulting matrix with its NumPy mean/std/argmin operations; compare its selected epoch and all six Avg/SD values to the independently implemented metric summary. Disagreement is reported and closes that parity gate; no alternative epoch is chosen for a nicer number.
3. **New secondary displayed-precision comparisons:** display training MSE mean to five decimal places against canonical `0.00044`; display population SD to six places against canonical `0.000054`. Separately compare SD to the paper's seven-place `0.0000536`. These are newly declared strict display diagnostics, **not** the source's unspecified “approximately” tolerance, a model benchmark reward, or grounds to assign original-claim failure. Raw values and deviations remain available regardless of a match. These choices precede the new full-run outcomes.
4. **Original RMSE scientific claim:** remains unresolved. An author/domain reviewer must clarify quantity, training population/mode, epoch selection, aggregation and acceptable discrepancy before the original claim can receive a scientific verdict. A numerical match to an MSE-labelled-as-RMSE target cannot establish true RMSE reproduction.

The actual author's NumPy computation is the reference for code parity; independent `math.fsum` aggregation is a cross-check, not an unannounced replacement. The comparison admits only machine-precision numerical differences (recorded explicitly in the full-run contract), not a post-hoc scientific tolerance. There is one full attempt and no result-selected retry. Infrastructure problems retain their own classification and do not count as scientific difficulty.

## Resource and delivery boundary

The full attempt uses an isolated Yi AutoMat scratch root and Slurm, one training process with four CPUs and8GiB, at most24hours/96allocated CPU-core-hours, and a bounded output/storage watchdog. A frozen contract gives exact allocation/watchdog seconds, bytes, source/producer hashes and stopping rules. A separate after-any-state terminal validator is bounded to one CPU/4GiB for600seconds (at most1/6additional CPU-core-hour). Source/pilot data and existing research campaigns are not changed or reclaimed. Full source execution is native Slurm qualification; it is not a Harbor-on-Slurm or MD/DFT qualification.

Postprocessing writes completion, metric, provenance and failure/censoring receipts automatically. Compact evidence can enter the private curation proposal after validation; source arrays, checkpoints and upstream papers remain outside Git. Curation eligibility remains false pending the independent admission gates.
