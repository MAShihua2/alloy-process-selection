# Recreating the literature matches in Fig. 5 and Supplementary Table S8

Run from the root of the extracted archive with Python 3.10 or later. The scripts use the standard library and run offline.

```sh
python code/matching/replay.py --csv generated/literature_matches.csv --json generated/literature_matches.json
python code/matching/test_matching.py
```

Omit both output options to run the checks without writing files. The JSON file maps all 43 series identifiers to their lists of contrasts, including empty lists. Its endpoint codes are 0 for yield strength and 1 for elongation. The four tests cover agreement with the saved records, a deliberately reversed sign, source exclusion, a change to the observed strength trend and removal of the tensile orientation.

## Inputs and scope

The script applies the final R11 rules to all 254 conditions in the 43 main series. It starts from the curated literature observations and the source exclusions in `inputs/records/recipe_selection_knowledge_2026-11-24_v2/protocol.json`. Each source entry gives its DOI, locator and interpretation. The literature search, transcription and identification of related publications are upstream curation steps. The rules were developed retrospectively on these series.

The two directed entries in `inputs/matching/strict_sources.json` are the source identifiers exported from the original strict comparison index after excluding the evaluation papers. Both directions refer to one comparison from a publication used in model training. The replay checks this exclusion before matching. It stops if either direction is eligible because this archive only covers the original source set. All eligible matches in this cohort come from the analogy rules.

The candidate descriptions in `inputs/records/recipe_selection_agent_2026-11-30_v1/agent_inputs.json` preserve material, ordered operations and test settings. The script resolves the anonymous candidate IDs using `replay_mapping.json` in the same folder. It uses the recorded condition order, starting route and first trial from `inputs/records/recipe_selection_shortfalls_2026-11-24_v1/choices_before_scoring.json`. Only the two revealed measurements are available to the rules. Predictions, language-model selections and untested outcomes play no role in matching. The reference R11 records in the knowledge folder are read after recomputing all matches.

## Reading the results

Eight pairs of conditions yield ten property contrasts in five series across five external publications. The other 38 series have no match. One member of each pair is a measured condition and the other is an untested candidate. Every source, pair, property, sign, numerical difference, transfer standard deviation and locator is checked against the saved R11 evidence. The numerical tolerance is 10⁻¹⁰ in the property's units.

| Series | Yield strength | Elongation at fracture |
| --- | --- | --- |
| Borg/08 | — | Two increases |
| Zenodo/06 (Wang/06) | Two increases | — |
| Zenodo/07 (Wang/07) | +35.7 and −104 MPa | — |
| LPBF/08 | −213 MPa | +9.2 percentage points |
| LPBF/09 | Decrease | Increase |

In the CSV, `sign` and `delta` refer to the property at `right` minus the property at `left`. That order need not start with the measured route. Blank `delta` and `transfer_sd` fields indicate directional evidence. Numerical values and transfer standard deviations use MPa or percentage points. The 35.7 MPa difference in Wang/07 is the strength at 700 °C minus that at 800 °C in the external comparison. These differences describe the published comparisons used in the update. The score change and final choice depend on the target series and are assessed separately.
