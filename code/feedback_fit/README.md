# Refit the measurement-feedback models

Run from the archive root with the numerical dependencies installed.

```sh
python code/feedback_fit/refit_feedback.py
```

This fits one residual-change regression and one residual covariance model for each of the 37 dataset-by-source holdouts. The eight Borg, 13 Wang and 16 LPBF folds cover 36 publication sources. One publication contributes to two datasets. The independent reference-start series are outside this fit.

## Rebuild the initial predictions as well

To replace the saved historical predictions with newly fitted values, run the following commands from the archive root. Choose a fresh output name for the first command. Both the inner and outer fits are required.

```sh
python code/training/refit.py --output generated/predictions.json
python code/feedback_fit/refit_feedback.py --predictions generated/predictions.json
(cd code && python -m model.replay_main --predictions ../generated/predictions.json --models ../generated/response_models.json)
```

The last command uses the newly fitted predictors and feedback models with the archived literature matches to recompute the main trial choices.

## Input records

- The `response_folds` section of `inputs/records/recipe_selection_shortfalls_2026-11-24_v1/fit_audit.json` lists the outer test source, historical series, inner exclusions, route order and baseline fit IDs. Historical predictions for a given series exclude both its source and the outer test source. Each historical series has at least two eligible routes. The script checks source and route membership against the stored fit lists. The initial predictor code in `code/training/` additionally checks equivalent process inputs.
- `inputs/feedback_fit/cross_predictions.json` records the additional historical predictions as **baseline fit ID → route ID → vector**. The vector contains yield strength in MPa followed by fracture elongation in percent when scored. Wang, labelled `Zenodo`, uses strength alone. Multiple exclusions can leave the same fitting set. We therefore store each fit–route prediction once. The 1,784 additional entries combine with the 254 outer predictions already stored in `choices_before_scoring.json` in the same directory as the audit. This yields 2,038 distinct fit–route combinations for 94 distinct baseline fits.
- `inputs/model/physical_descriptors.json` provides fixed descriptors for the 254 routes. The coordinate transformation is in `code/model/decision_process_features.py`. Outcomes are read from `inputs/records/process_recipe_groups_2026-11-24_v1/roster.json`. Each fit receives only its eligible historical series.
- Every route pair in a historical series enters the regression in both directions, with equal total weight per source. The covariance fit uses the out-of-source residuals. The implementations are in `code/model/selection.py`, `code/model/whole_recipe_shortfalls.py`, `code/model/recipe_shortfall_selection.py` and `code/model/process_response.py`.

## Checks and output

The script compares all refitted coefficients, maximum training distances, kernel lengths, covariance components, measurement covariances, training-source counts and directed-pair counts against the archived `response_models.json`. It exits with an error on discrepancies. Counts and feature names must match exactly. Numerical comparisons allow relative error of 10⁻⁸ and absolute error of 10⁻⁸, except for sparse least-squares coefficients, for which the absolute tolerance is 10⁻⁶ to accommodate differences between numerical backends.

The files `generated/feedback_fit.csv` and `generated/response_models.json` contain per-fold sample counts, maximum absolute discrepancies and the newly fitted models. Repeating the fit replaces these two generated files. The frozen inputs remain unchanged.
