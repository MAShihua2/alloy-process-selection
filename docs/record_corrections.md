# Processing conditions, test units and source locations

Use the physical fields in [conditions.csv](../data/conditions.csv), [processing_steps.csv](../data/processing_steps.csv) and [route_features.csv](../data/route_features.csv). The archive preserves the original language-model requests, responses and identifiers. The requests contain historical encodings and selections. The numerical replay obtains the applicable first trial and measurements from the corrected plans. [condition_units.py](../code/condition_units.py) converts copies of the archived descriptions for physical export and literature matching.

## Wang/02 temperature

The two single-stage temperatures recorded in cells AA100 and AA101 of the Wang workbook (sheet `output`) are in kelvin. [Liu et al., Table 3](https://doi.org/10.1016/j.actamat.2016.06.063) gives the original conditions. Subtracting 273.15 from each temperature gives the values below. The treatment labels, durations, two-stage condition and all measured endpoints are unchanged.

| Condition | Original temperature (K) | Temperature (°C) | Duration (h) |
| --- | ---: | ---: | ---: |
| POOL&#124;c771dd22&#124;31 | 1123 | 849.85 | 1 |
| POOL&#124;c771dd22&#124;32 | 1173 | 899.85 | 5 |

The correction changes the numerical predictors, including the first trial of Wang/13. The public role field follows the corrected numerical run. For Wang/13 the first trial is `zenodo:raw:334` (634 MPa). The older prompt used `zenodo:raw:336` (855 MPa). All 13 Wang series are excluded from language-model comparisons. The numerical comparisons use all 43 main series.

## Tensile strain rates

The original prompt field `test/strain_rate_s_inv` contained a scaled model feature. The exported field of this name in [route_features.csv](../data/route_features.csv) and the JSON object `other_settings` in [conditions.csv](../data/conditions.csv) now give verified rates in inverse seconds. For five series the factor is 0.001. The protocol for LPBF/21 includes conventional and quasi-in-situ experiments. We could not verify the rate for the conventional tensile endpoints and left the physical field blank for those four conditions. A blank cell means unavailable.

| Series | Records | Archived feature | Physical rate (s⁻¹) | Source and location |
| --- | ---: | ---: | ---: | --- |
| Borg/02 | 3 | 1 | 0.001 | [Liu et al.](https://doi.org/10.1016/j.actamat.2016.06.063), Section 2, tensile test procedure |
| Borg/08 | 4 | 1 | 0.001 | [Sunkari et al.](https://doi.org/10.1038/s41598-020-63038-z), Methods, ambient tensile tests |
| Wang/11 | 4 | 1 | 0.001 | [Dasari et al.](https://doi.org/10.1038/s41598-020-61538-6), Methods, mini-tensile tests |
| Wang/12 | 7 | 0.83 | 0.00083 | [Lozinko et al.](https://doi.org/10.1016/j.msea.2021.142558), Section 2, initial strain rate |
| LPBF/22 | 4 | 0.833 | 0.000833 | [Zhao et al.](https://doi.org/10.3390/met10010021), Section 2, initial strain rate at 1 mm/min |
| LPBF/21 | 4 | 1 | — | [Feng et al.](https://doi.org/10.1007/s40195-025-01887-1), Fig. 4c, conventional tensile tests |

The numerical fits use the original feature convention. From the archive root, `python code/training/check_rate_scale.py` checks what happens if every recorded rate feature is multiplied by 0.001, keeping the folds and all other columns fixed. This tests sensitivity to units only. Both Borg ridge models standardise features. Across 11 Borg fits the 324 predictions agree within 10⁻⁸. The 25 Wang input columns exclude strain rate in all 46 fits. The LPBF design matrices exclude the rate after filtering invariant fields in all 37 fits. The scale check does not establish the physical rate for LPBF/21.

Among the 30 Borg and LPBF series, four had rate encodings in the prompts (Borg/02, Borg/08, LPBF/21 and LPBF/22). Omitting these four series, R11 identified 20 optima in 26 series and the language model with both inputs identified 18. Their mean cumulative gains were 39.62 and 34.59 points, respectively. The check uses recorded responses only. Running `python reproduce.py` writes the included series, exclusions and summary to `generated/language_model_rate_subset.json`.

## Literature evidence and trial sources

- **Wang/06.** [Huang et al.](https://doi.org/10.1016/j.msea.2019.138526), Section 3.4, Table 1 and Fig. 7, provide the tensile data for cold-rolled Al₀.₂CoCrFeNi aged at 550 °C. Fig. 8 concerns hardness after recrystallisation. The transfer uses only the direction of the tensile strength change. The historical prompts retain the earlier locator.
- **LPBF/08.** [The original study](https://doi.org/10.3390/met11111671), Section 4, gives averages across build directions after stress relief and hot isostatic pressing. Yield strengths were 1141 ± 22 and 928 ± 12 MPa. Elongations were 6.9 ± 2.3 and 16.1 ± 0.6%. We added the two reported dispersions for each property to define conservative scales of 34 MPa and 2.9 percentage points. Combining these constructed scales in quadrature with allowances of 100 MPa and 4 percentage points gives transfer standard deviations of 105.62 MPa and 4.94 percentage points. The update uses the unrounded values.
- **LPBF/13.** The three treatments come directly from [Rottler et al.](https://doi.org/10.1007/s40964-025-01472-z), Sections 2.2 and 3.2, Fig. 4 and Appendix 1, Table 2. In [series.csv](../data/series.csv), `v5` identifies the compilation batch. The collection URL is blank because these records came from the original article.
- **SLM500.** We selected the as-built route as the starting condition for this additional series. [Di Egidio et al.](https://doi.org/10.1007/s11663-021-02365-6), Section 3.5 and Figs. 12–13, compared the treatments using T6B as their benchmark. [Table 2 of the later report](https://doi.org/10.3390/ma16052006) lists the tensile means. The two reports describe the same series.
