# Recreating the literature matches in Fig. 5 and Supplementary Table S8

Run from the root of the extracted archive with Python 3.10 or later. The scripts use the standard library and run offline.

```sh
python code/matching/replay.py --csv generated/literature_matches.csv --json generated/literature_matches.json
python code/matching/test_matching.py
```

Omit both output options to run the checks without writing files. The JSON file maps all 43 series identifiers to their lists of contrasts, including empty lists. Its endpoint codes are 0 for yield strength and 1 for elongation. The five tests cover source corrections, agreement with the saved records, a deliberately reversed sign, source exclusion, a change to the observed strength trend and removal of the tensile orientation.

## Inputs and scope

The script applies the final R11 rules to all 254 conditions in the 43 main series. It starts from the curated literature observations and the source exclusions in `inputs/records/recipe_selection_knowledge_2026-11-24_v2/protocol.json`. Each source entry gives its DOI, historical locator and interpretation. The replay applies the citation corrections in `inputs/matching/source_corrections.json` to the two affected entries. It checks the original DOI and archived wording before applying each correction. The archival protocol, decisions and model prompts remain unchanged. The literature search, transcription and identification of related publications are upstream curation steps. The rules were developed retrospectively on these series.

The two directed entries in `inputs/matching/strict_sources.json` are the source identifiers exported from the original strict comparison index after excluding the evaluation papers. Both directions refer to one comparison from a publication used in model training. The replay checks this exclusion before matching. It stops if either direction is eligible because this archive only covers the original source set. All eligible matches in this cohort come from the analogy rules.

The candidate descriptions in `inputs/routes.json` retain ordered operations and encoded test settings. The [unit conversion](../condition_units.py) restores 22 verified physical strain rates and omits four unverified values before matching. See [source corrections](../../docs/record_corrections.md). The replay uses the recorded condition order, starting route and first trial from `inputs/records/recipe_selection_shortfalls_2026-11-24_v1/choices_before_scoring.json`. Only the two revealed measurements are available to the rules. Predictions, language-model selections and untested outcomes play no role in matching. The reference R11 records in the knowledge folder are read after recomputing all matches.

## Source checks

For Wang/06, [Huang et al.](https://doi.org/10.1016/j.msea.2019.138526) reported the tensile curves in Figure 7 and the yield strengths in Table 1 (Section 3.4). The comparison uses the direction of the change after ageing the cold-rolled alloy. Figure 8 concerns the hardness of a separate recrystallized series.

For LPBF/08, [Mahmud et al.](https://doi.org/10.3390/met11111671) reported the following means and spreads across build directions in Section 4.

| Property | Stress-relieved (ASR) | Hot isostatically pressed (HIP) | HIP minus ASR | Sum of spreads |
| --- | --- | --- | --- | --- |
| Yield strength | 1141 ± 22 MPa | 928 ± 12 MPa | −213 MPa | 34 MPa |
| Elongation at fracture | 6.9 ± 2.3% | 16.1 ± 0.6% | +9.2 percentage points | 2.9 percentage points |

We used the sums of the two reported spreads as conservative scales for the contrast. Combining these in quadrature with transfer allowances of 100 MPa and 4 percentage points gave √(34² + 100²) = 105.62 MPa and √(2.9² + 4²) = 4.94 percentage points. The replay checks the mean differences and the sums against the archived numeric inputs.

## Reading the results

Eight pairs of conditions yield ten property contrasts in five series across five external publications. The other 38 series have no match. One member of each pair is a measured condition and the other is an untested candidate. We check each source, pair, property, sign, numerical difference and transfer standard deviation against the saved R11 evidence. We also check the locators after applying the documented corrections. The numerical tolerance is 10⁻¹⁰ in the property's units.

| Series | Yield strength | Elongation at fracture |
| --- | --- | --- |
| Borg/08 | — | Two increases |
| Zenodo/06 (Wang/06) | Two increases | — |
| Zenodo/07 (Wang/07) | +35.7 and −104 MPa | — |
| LPBF/08 | −213 MPa | +9.2 percentage points |
| LPBF/09 | Decrease | Increase |

In the CSV, `sign` and `delta` refer to the property at `right` minus the property at `left`. That order need not start with the measured route. Blank `delta` and `transfer_sd` fields indicate directional evidence. Numerical values and transfer standard deviations use MPa or percentage points. The 35.7 MPa difference in Wang/07 is the strength at 700 °C minus that at 800 °C in the external comparison. These differences describe the published comparisons used in the update. The score change and final choice depend on the target series and are assessed separately.
