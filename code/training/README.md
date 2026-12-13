# Initial property models

Run python reproduce.py --full from the archive root to include the downstream comparisons. The following commands can also be run separately after installing the numerical requirements.

```sh
python code/training/refit.py --output generated/predictions.json
python code/training/refit_diagnostics.py
python code/training/refit_reference.py
```

The first command rebuilds 94 distinct fits from the inputs/training/ files encoded_inputs.json, training_rows.json, predictors.json and holdouts.json. The split audit identifies outer and inner source exclusions. Some exclusions produce identical training sets. The code checks the signatures of training and target records and compares outputs for all 2,038 fit–condition pairs. The two additional scripts check the original fitting and model-selection sets and the six reference-start series with 41 conditions. The reference fits exclude the target experimental sources and check for duplicate encoded inputs against the recorded exclusion lists. The independent comparison uses the measured values for scoring after the replay.

encoding.py contains the numerical feature transformations. Inputs are the curated pre-test fields, which were extracted from experimental records before model fitting. The software does not recover these fields by reading the published papers. The order of predicted properties is yield strength in MPa followed by elongation in percent when included. Wang uses only strength.
