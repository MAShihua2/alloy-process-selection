# Processing conditions, test units and source locations

The [route records](../data/conditions.csv), [processing steps](../data/processing_steps.csv) and [route features](../data/route_features.csv) give the corrected physical values. The [series index](../data/series.csv) locates each group of measurements. The [matched comparisons](../data/literature_matches.csv) separately identify the external evidence. Original extraction notes, language-model requests, responses and identifiers remain as recorded. The corrections below supersede their historical source and unit annotations.

## Shared yield strengths and processing temperatures

Borg/02 and Wang/02 use the same three yield strengths from [Liu et al., Table 3](https://doi.org/10.1016/j.actamat.2016.06.063). Their objectives differ. These are two tasks in a single publication unit for resampling. Wang is called Zenodo in the archive.

The `output` sheet in Wang's `ground_truth.xlsx` lists kelvin values under a Celsius heading. We subtracted 273.15 from the two values below. The operation (`age`), durations and measured properties were unchanged. Both stages of the third route were already in Celsius.

| Wang/02 route | Cell | Source (K) | Temperature (°C) | Duration (h) | Yield strength (MPa) | Encoded `stage2/temp_c` |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| POOL&#124;c771dd22&#124;31 | AA100 | 1123 | 849.85 | 1 | 815.5 | 0.84985 |
| POOL&#124;c771dd22&#124;32 | AA101 | 1173 | 899.85 | 5 | 646.7 | 0.89985 |

We updated the [process histories](../inputs/routes.json), [predictor inputs](../inputs/training/encoded_inputs.json), [feedback descriptors](../inputs/model/physical_descriptors.json) and training and exclusion signatures. We refitted the models and repeated both trial selections with the same settings and scoring references. The first trial for Wang/13 changed from `zenodo:raw:336` (855 MPa) to `zenodo:raw:334` (634 MPa). The comparison of first-trial information changed for Wang/08. The numerical analysis still covers all 43 series, five with matched literature. Run `python reproduce.py --full` to verify the results.

The [archived prompts and responses](../DATA_DICTIONARY.md) retain their original digests and pre-correction Wang inputs. No new calls were made. All four language-model comparisons exclude the 13 Wang series. Across the remaining eight Borg and 22 LPBF series, R11 found 23 optima and the language model with both inputs found 22.

The six additional series use only Borg and LPBF parameters. Their input hashes are unchanged. In the [replay archive](../inputs/records/independent_recipe_replay_2026-11-24_v1/), `frozen.json` preserves the original calibration and `frozen_temperature_corrected.json` contains the revised Wang calibration used in ranking checks. Both snapshots are covered by the checksums.

## Tensile strain rates

Some archived requests labelled a scaled model input as a physical rate. The [unit conversion](../code/condition_units.py) converts a copy of the feature when exporting the tables and matching sources. In the public tables the field `test/strain_rate_s_inv` gives verified physical rates in inverse seconds. For LPBF/21 we could not identify the rate used for the conventional tensile endpoints. We left those four rates blank and omitted that key from the corresponding physical settings.

| Series | Records | Model input | Rate (s⁻¹) | Source and location |
| --- | ---: | ---: | ---: | --- |
| Borg/02 | 3 | 1 | 0.001 | [Liu et al.](https://doi.org/10.1016/j.actamat.2016.06.063), Section 2, tensile test procedure |
| Borg/08 | 4 | 1 | 0.001 | [Sunkari et al.](https://doi.org/10.1038/s41598-020-63038-z), Methods, ambient tensile tests |
| Wang/11 | 4 | 1 | 0.001 | [Dasari et al.](https://doi.org/10.1038/s41598-020-61538-6), Methods, mini-tensile tests |
| Wang/12 | 7 | 0.83 | 0.00083 | [Lozinko et al.](https://doi.org/10.1016/j.msea.2021.142558), Section 2, initial strain rate |
| LPBF/22 | 4 | 0.833 | 0.000833 | [Zhao et al.](https://doi.org/10.3390/met10010021), Section 2, initial strain rate at 1 mm/min |
| LPBF/21 | 4 | 1 | — | [Feng et al.](https://doi.org/10.1007/s40195-025-01887-1), Fig. 4c, conventional tensile tests |

The numerical models retain their original feature convention. Run `python code/analysis/check_rate_scale.py` from the package root with the analysis dependencies to check the effect of multiplying each rate input by 0.001 at fixed folds. Both Borg ridge models standardise their features. Across 11 Borg fits, the 324 predictions agreed within 10⁻⁸. The fixed Wang predictor columns exclude strain rate in all 46 fits. The active LPBF matrices were identical across the 37 fits after removal of invariant columns. This scale test does not establish the missing physical rate for LPBF/21.

Four of the 30 series in the main language-model comparisons contained rate codes in their prompts (Borg/02, Borg/08, LPBF/21 and LPBF/22). Excluding these series left 26. The combined method identified 20 optima and the language model supplied with measurements and literature identified 18. The corresponding mean gains were 39.62 and 34.59 points. The replay uses the original responses and writes `generated/language_model_rate_subset.json` with the series included, exclusions and results.

## Sources and specimen metadata

- **Wang/06.** [Huang et al.](https://doi.org/10.1016/j.msea.2019.138526), Section 3.4, Table 1 and Fig. 7, show tensile results for cold-rolled Al₀.₂CoCrFeNi aged at 550 °C. Fig. 8 concerns hardness after recrystallisation. The transfer uses only the direction of yield-strength change.
- **LPBF/08.** [Mahmud et al.](https://doi.org/10.3390/met11111671), Section 4, report averages across build directions after stress relief and hot isostatic pressing. Yield strengths were 1141 ± 22 and 928 ± 12 MPa. Elongations were 6.9 ± 2.3 and 16.1 ± 0.6%. Adding the reported dispersions gives conservative scales of 34 MPa and 2.9 percentage points. Combining them in quadrature with allowances of 100 MPa and 4 percentage points gives transfer standard deviations of 105.62 MPa and 4.94 percentage points. The analysis uses unrounded values.
- **LPBF/13.** The records come directly from [Rottler et al.](https://doi.org/10.1007/s40964-025-01472-z), Sections 2.2 and 3.2, Fig. 4 and Appendix 1, Table 2. The origin code v5 identifies the compilation batch. The collection URL is blank.
- **LPBF/14, LPBF/15 and LPBF/17.** [Pereira et al., Table 4](https://doi.org/10.3390/cryst11101196) give horizontal Y and vertical Z results for LPBF/14 and LPBF/15, respectively. LPBF/17 uses Z-direction results from [Petroušek et al., Tables 4–5](https://doi.org/10.3390/met15070789). The identifiers distinguish the orientations. These models did not use them as separate input features.
- **AlSi10Mg, SLM500.** We chose the as-built condition as the starting route. [Di Egidio et al.](https://doi.org/10.1007/s11663-021-02365-6), Section 3.5 and Figs. 12–13, took T6B as their benchmark. [Table 2 of the later report](https://doi.org/10.3390/ma16052006) lists the tensile means. The two reports describe the same series.
- **17-4 PH, EOS M280.** [LeBrun et al.](https://doi.org/10.1016/j.matdes.2015.05.026) specify room temperature (approximately 24 °C) at the end of Section 2 of the accepted manuscript. This supersedes the temperature comment in the original extraction log. Table 3 gives the strength and total elongation. The archived feature vectors omit the test temperature.
