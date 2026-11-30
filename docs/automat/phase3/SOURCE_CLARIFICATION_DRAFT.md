# Source-author clarification request — draft for Yi to review/send

No message has been sent. These questions concern the original scientific claim and asset rights; the separately named code-MSE diagnostic can run without pretending to resolve author intent.

Subject: AutoMat0005 / Figure2(a): metric definition and reuse clarification

We are qualifying the computational claim in “Temperature-dependent discovery of BCC refractory multi-principal element alloys” for a scientific-reproduction benchmark. The supplied claim reports training RMSE≈0.00044±0.000054. The pinned training code stores `nn.MSELoss` and the recovered `2/Eval.ipynb` averages those values without taking a square root. Its training entry is the last training-mode minibatch, while validation/test entries use the complete arrays in eval mode.

Could you clarify:

1. Should the quoted numerical target be described as MSE rather than RMSE? If RMSE is intended, what exact computation and numerical target should be reproduced?
2. Does “training set” mean the last minibatch with dropout enabled, the full fold-training population in eval mode, or another population/mode? Which weights/optimizer-step boundary apply?
3. Is the chosen epoch the first minimum of the ten-fold mean validation loss, with one common epoch for all train/validation/test statistics? Is the reported uncertainty population SD across folds rather than uncertainty of the mean?
4. Which source revision, package/device environment and optimizer should be authoritative? The paper describes Adam, while the provided code uses AdamW. Can the original `CNN_Accuracy.npy` or equivalent numerical outputs be supplied with provenance?
5. What scientific discrepancy/rounding tolerance is appropriate for reproduction? We will not treat the source's unspecified “approximately” as a newly invented tolerance.
6. May the public author code/data/checkpoints be reused and redistributed through the benchmark's private/public task store? What licence, paper-access restrictions, attribution and maintenance conditions apply?

We retain the original scientific claim as unresolved. Our separate code-faithful experiment preserves the training procedure, labels its quantity MSE, and reports square-root diagnostics under distinct names. Execution completion or matching an MSE number will not be presented as proof of the original RMSE claim.
