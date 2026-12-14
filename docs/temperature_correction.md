# Wang/02 temperature correction

The [original article](https://doi.org/10.1016/j.actamat.2016.06.063) reports the heat treatments in kelvin in Table 3. The Wang compilation, ground_truth.xlsx, sheet output, repeats these numerical values under a Celsius column heading. The Celsius values used here equal the kelvin values minus 273.15.

| Condition (Zenodo/02) | Cell | Original treatment | Temperature in this release | Yield strength (MPa) |
| --- | --- | --- | ---: | ---: |
| POOL&#124;c771dd22&#124;31 | AA100 | 1123 K for 1 h | 849.85 °C | 815.5 |
| POOL&#124;c771dd22&#124;32 | AA101 | 1173 K for 5 h | 899.85 °C | 646.7 |

Only these two temperatures were changed at the measurement level. The operation code remains age, and durations and measured properties are unchanged. The two stages of the third route were already in Celsius. The comparison of Borg/02 and Wang/02 still uses two different endpoints and a shared source for resampling.

## Recalculation

The analysis uses inputs/routes.json for process histories, inputs/training/encoded_inputs.json for initial predictors and inputs/model/physical_descriptors.json for feedback descriptors. The two encoded stage2/temp_c features are 0.84985 and 0.89985. Training and exclusion signatures were updated together. The Wang first and second trials were reselected after model fitting, with the original hyperparameters, scoring references and evaluation design. The first trial changed in Wang/13. The first-trial information comparison changed in Wang/08. The matched evidence still covers five main series. Running python reproduce.py --full verifies the refits, selections, series comparisons, intervals and parameter grid.

## Historical records and comparisons

The original prompts and responses in the recipe_selection_agent directories retain their original digests. They are historical evidence only for Wang and still contain the earlier temperatures or predictions. They do not feed the corrected analyses. New language-model calls were not made. We therefore excluded all 13 Wang series from all four language-model comparisons. The applicable records cover eight Borg and 22 LPBF main series and six separate additional series. Within their common 30 main series, measurement feedback with literature identified 23 optima and the language model with both inputs identified 22. Use the same subset for paired comparisons.

The six additional series retain their original input hashes. Their frozen.json preserves the original calibration snapshot. For the updated ranking verification, frozen_temperature_corrected.json contains the revised Wang calibration and the same Borg and LPBF parameters. No additional series uses the Wang model. Release-level checksums cover both snapshots.
