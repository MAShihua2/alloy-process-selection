# Processing conditions, test units and source locations

The [route records](../data/conditions.csv), [processing steps](../data/processing_steps.csv) and [route features](../data/route_features.csv) give the physical values used here. The [series index](../data/series.csv) locates each group of measurements. The [matched comparisons](../data/literature_matches.csv) separately identify the external evidence. Use the study units and source locations below when interpreting the collection fields.

The Wang locators use `ground_truth.xlsx` for the [deposited workbook](https://doi.org/10.5281/zenodo.18021833) `ground truth.xlsx`. Both names refer to the same output sheet and row numbering.

## Shared yield strengths and processing temperatures

Borg/02 and Wang/02 use the same three yield strengths from [Liu et al., Table 3](https://doi.org/10.1016/j.actamat.2016.06.063). Their objectives differ. These are two tasks in a single publication unit for resampling. Wang is called Zenodo in the archive. After 60% cold rolling, the heat treatments for Borg records 689, 690 and 691 correspond to those of Wang records ending in 31, 32 and 33, respectively. The collections label the heat treatments as annealing and ageing, respectively. Both sets preserve these operation names. The tensile procedure in Section 2 of Liu et al. applies to the same three measurements (815.5, 646.7 and 683.7 MPa).

Cells AA100 and AA101 in the output sheet of the Wang workbook give temperatures in kelvin under a Celsius heading. Subtracting 273.15 gives the temperatures used for fitting and prediction. Durations, measured values and the two-stage route are unchanged.

| Wang/02 route | Temperature (K) | Temperature (°C) | Duration (h) |
| --- | ---: | ---: | ---: |
| POOL&#124;c771dd22&#124;31 | 1123 | 849.85 | 1 |
| POOL&#124;c771dd22&#124;32 | 1173 | 899.85 | 5 |

For Wang/01, the final anneal in row 24 was 50 h at 750 °C, as specified in [the original procedure](https://doi.org/10.1016/j.jallcom.2020.154707). The numeric temperature inputs for Wang/02 are expressed in units of 1,000 °C. Values of 0.84985 and 0.89985 therefore represent 849.85 °C and 899.85 °C.

## Composition of Wang/04

The alloy designation in [the original publication](https://doi.org/10.1016/j.ijplas.2017.10.005) and the material label in the Wang workbook are Al0.2Co1.5CrFeNi1.5Ti0.3. In rows 242, 243, 245 and 247 of the output sheet, three element columns conflict with that designation. The physical exports in conditions.csv and route_features.csv assign 18.2 at.% to Cr, 3.6 at.% to Al and 5.5 at.% to Ti. The workbook labels these columns Al, Ti and Cu, respectively. Co, Fe and Ni keep their reported 27.3, 18.2 and 27.3 at.%. The fractions retain the original normalisation by the rounded total of 100.1 at.%. Copper is absent from the nominal composition.

The model inputs, the route descriptors and the physical records share the same assignment. Wang/08 has the same nominal formula but comes from a separate study with different processing conditions.

## Tensile strain rates

The archived strain-rate feature uses a scaled encoding. The [unit conversion](../code/condition_units.py) converts a copy of the feature when exporting the tables and matching sources. This conversion applies to 22 records. For 19 additional records the studies specify a rate that the archived feature vectors omit. These values are supplied in the physical tables only. Model fitting and literature matching retain their original information. The exports also record the rolling direction for the 13 Borg/05 and CrCoNi–AlTi specimens as test/direction/rd. The resulting 41 rate entries count records, including the three measurements shared by Borg/02 and Wang/02. In the physical tables the field `test/strain_rate_s_inv` gives verified physical rates in inverse seconds. For LPBF/21 we could not identify the rate used for the conventional tensile endpoints. We left those four rates blank and omitted that key from the corresponding physical settings.

| Series | Records | Model input | Rate (s⁻¹) | Source and location |
| --- | ---: | ---: | ---: | --- |
| Borg/02 | 3 | 1 | 0.001 | [Liu et al.](https://doi.org/10.1016/j.actamat.2016.06.063), Section 2, tensile test procedure |
| Borg/05 | 6 | absent | 0.001 | [Li et al.](https://doi.org/10.3390/e21090833), Section 2, tensile specimens along the rolling direction |
| Borg/08 | 4 | 1 | 0.001 | [Sunkari et al.](https://doi.org/10.1038/s41598-020-63038-z), Methods, ambient tensile tests |
| Wang/02 | 3 | absent | 0.001 | [Liu et al.](https://doi.org/10.1016/j.actamat.2016.06.063), Section 2 and Table 3, same measurements as Borg/02 |
| Wang/05 | 3 | absent | 0.0001 | [Huang et al.](https://doi.org/10.1016/j.intermet.2018.12.003), tensile testing method and Fig. 6 |
| Wang/11 | 4 | 1 | 0.001 | [Dasari et al.](https://doi.org/10.1038/s41598-020-61538-6), Methods, mini-tensile tests |
| Wang/12 | 7 | 0.83 | 0.00083 | [Lozinko et al.](https://doi.org/10.1016/j.msea.2021.142558), Section 2, initial strain rate |
| LPBF/22 | 4 | 0.833 | 0.000833 | [Zhao et al.](https://doi.org/10.3390/met10010021), Section 2, initial strain rate at 1 mm/min |
| CrCoNi–AlTi | 7 | absent | 0.001 | [Yuan, Section 3.2.2](https://theses.lib.polyu.edu.hk/bitstream/200/12740/3/7191.pdf#page=122), printed p. 95, rolling direction, three tensile tests per condition. Table 3.1 gives the reported ± values without specifying the dispersion measure. |
| LPBF/21 | 4 | 1 | — | [Feng et al.](https://doi.org/10.1007/s40195-025-01887-1), Fig. 4c, conventional tensile tests |

The numerical models retain their original feature convention. Run `python code/analysis/check_rate_scale.py` from the package root with the analysis dependencies to check the effect of multiplying each rate input by 0.001 at fixed folds. Both Borg ridge models standardise their features. Across 11 Borg fits, the 324 predictions agreed within 10⁻⁸. The fixed Wang predictor columns exclude strain rate in all 46 fits. The active LPBF matrices were identical across the 37 fits after removal of invariant columns. This scale test does not establish the missing physical rate for LPBF/21.

## Sources and specimen metadata

- **Wang/05.** [Huang et al., Table 3 and Fig. 6](https://doi.org/10.1016/j.intermet.2018.12.003) report 0.2% proof stresses of 372.4, 468.3 and 489.9 MPa for specimens cold-rolled by 85% and aged at 500 °C for 0, 1 and 5 h, respectively. These match rows 315–317 of the Wang workbook.
- **Wang/06.** The two second-trial alternatives in Fig. S4 share an anneal at 750 °C for 96 h before ageing for 48 h. Records ending in 115 and 113 gave 722 MPa at 600 °C and 759 MPa at 500 °C, respectively. The 500 °C route ending in 110 had an earlier anneal at 1100 °C for 5 min and gave 352 MPa. [Huang et al.](https://doi.org/10.1016/j.msea.2019.138526), Section 3.4, Table 1 and Fig. 7, show tensile results for cold-rolled Al₀.₂CoCrFeNi aged at 550 °C. Fig. 8 concerns hardness after recrystallisation. The transfer uses only the direction of yield-strength change.
- **Wang/07.** [Wang et al.](https://doi.org/10.1016/j.mtcomm.2025.112481), Experiments and the text accompanying Fig. 1a, identify 87% cold rolling and subsequent 1 h vacuum anneals. The cold-rolled state and the states annealed at 700, 800 and 1000 °C yielded 1326.8, 1026.9, 993.7 and 970.3 MPa, respectively. These match the four conditions in rows 372–375.
- **LPBF/08.** [Mahmud et al.](https://doi.org/10.3390/met11111671), Section 4, report averages across build directions after stress relief and hot isostatic pressing. Yield strengths were 1141 ± 22 and 928 ± 12 MPa. Elongations were 6.9 ± 2.3 and 16.1 ± 0.6%. Adding the reported dispersions gives conservative scales of 34 MPa and 2.9 percentage points. Combining them in quadrature with allowances of 100 MPa and 4 percentage points gives transfer standard deviations of 105.62 MPa and 4.94 percentage points. The analysis uses unrounded values.
- **LPBF/13.** The records come directly from [Rottler et al.](https://doi.org/10.1007/s40964-025-01472-z), Sections 2.2 and 3.2, Fig. 4 and Appendix 1, Table 2. The origin code v5 identifies the compilation batch. The collection URL is blank.
- **LPBF/14, LPBF/15 and LPBF/17.** [Pereira et al., Table 4](https://doi.org/10.3390/cryst11101196) give horizontal Y and vertical Z results for LPBF/14 and LPBF/15, respectively. LPBF/17 uses Z-direction results from [Petroušek et al., Tables 4–5](https://doi.org/10.3390/met15070789). The identifiers distinguish the orientations. These models did not use them as separate input features.
- **AlSi10Mg, SLM500.** We chose the as-built condition as the starting route. [Di Egidio et al.](https://doi.org/10.1007/s11663-021-02365-6), Section 3.5 and Figs. 12–13, took T6B as their benchmark. [Table 2 of the later report](https://doi.org/10.3390/ma16052006) lists the tensile means. The two reports describe the same series.
- **17-4 PH, AM250.** The starting condition 1040-NA in [Brown et al.](https://doi.org/10.3390/met15101141) was solution-treated at 1040 °C for 1 h, gas-cooled and left unaged. Their Table 5 gives the tensile data. Table 6 uses Condition A for the treatment at 1040 °C.
- **17-4 PH, EOS M280.** The starting condition was as-built. The second-trial candidate CA (Condition A) was solution-treated at 1040 °C for 0.5 h and water-quenched. [LeBrun et al.](https://doi.org/10.1016/j.matdes.2015.05.026) specify room temperature (approximately 24 °C) at the end of Section 2 of the accepted manuscript. Table 3 gives the strength and total elongation. The archived feature vectors omit the test temperature.


## Evaluation inputs and overlap

The analysis uses the feature vectors in [encoded_inputs.json](../data/training/encoded_inputs.json), including the composition and temperature assignments above, for the training records and the main evaluation. [Early fitting features](../data/training/early_features.json) and [model-selection records](../data/training/validation_rows.json) allow the condition-level overlap check in `generated/robustness_overlap.csv` to distinguish matching identifiers and measurements from identical model inputs.

| Stage | Matched identifiers and measurements | Identical feature vectors | Fields differing between matched records |
| --- | ---: | ---: | --- |
| Early fitting | 124 of 254 main records | 119 | Wang/02 heat-treatment temperatures (2) and Wang/04 elemental fractions (3) |
| Model selection | 39 of 48 validation records | 37 | Wang/01 annealing time (1) and Wang/04 elemental fractions (1) |

Table S1 and Fig. S1 use the study predictors fitted on the original training split and evaluated on those training records and the stored validation vectors. The source-held-out predictions use a separate refit for each publication group. The six additional series use the Borg and LPBF models only. The code checks their calibration against the corresponding models used in the main analysis.
