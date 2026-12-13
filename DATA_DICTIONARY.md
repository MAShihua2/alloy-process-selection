# Data dictionary

The CSV tables in data/ use commas and UTF-8. Some original tables include a UTF-8 byte order mark. Read them with encoding utf-8-sig. Missing or inapplicable quantities are blank. Never replace them with zero. Some identifiers and labels in original exports use Chinese. The corresponding English analysis labels appear in data/selection_summary.csv.

## Linking tables

Use the tuple **series + condition** as a route identifier. For rule outcomes, use **series + code**. The original `group` and `group_id` fields also identify series. Keep the slash, the leading zero and the complete condition string. For example, LPBF/09 and lpbf:xlsx:1310 identify HIP in the transverse Ti–6Al–4V series. The state IDs A400 and AB are meaningful only within their series.

`Zenodo/06` in an archived record and `Wang/06` in the paper identify the same series. The paired tables for Figs. 2 and 3, the figure audit and the scoring-reference comparison use the paper names. The original identifiers remain unchanged in the model inputs. The columns `series` and `paper_series` in route_features.csv provide the mapping. Preserve the additional series names as written. The archive uses `independent` as the cohort label for these six series.

Borg/02 and Wang/02 use measurements from the same publication (10.1016/j.actamat.2016.06.063). Their three strength observations coincide. Borg uses both endpoints and Wang uses strength alone. They remain two evaluation tasks, sharing one publication identifier for resampling. The 295 rows count route records under the study design. They do not represent 295 independent experiments.

## Identifiers and measurements

| File | Unit of observation and important fields |
| --- | --- |
| data/datasets.csv | One row for each collection, including title, authors, publisher, DOI and attribution terms. |
| data/series.csv | One row per experimental series. cohort = main or independent. development in original files denotes the main cohort. series or group identifies a series. The prefix Zenodo refers to Wang. resampling_source joins groups from the same paper, including a paper represented in two collections. collection_url refers to a dataset and publication_url to the underlying study. locator identifies workbook rows, table, figure or text. |
| data/conditions.csv | One row per condition. Use series **and** condition as the key. role identifies the start, common first trial or a remaining candidate. The material, process_steps and other_settings columns are JSON fields describing physical conditions. Numeric indicator keys encode operation and category membership. The steps preserve the processing order. The locator belongs to the whole series. |
| data/condition_scores.csv | The same 295 conditions with measured yield strength or proof stress in MPa, elongation in percent where reported, score in points and optimum = 1 for conditions tied at the highest measured score. |
| data/main_comparison.csv | One row per main series with the initial, feedback and literature choices. literature_effect_points is the final retained score under R11 minus that under R5. |
| data/selection_by_series.csv | There are 536 rows. Eight numerical rules cover 43 main series. Four language-model settings cover 30 main series. All 12 rules cover six additional series. first and second are the two trials. retained is the best measured condition among the start and trials. A first_hit or hit of 1 indicates recovery of a series optimum at that stage. The random rule integrates over all second choices, so identifiers can be blank and hit can be fractional. |
| data/selection_summary.csv | Means and hit counts by cohort, rule and dataset. For the main cohort, All covers 43 series for numerical rules and 30 for language-model settings. Use the same subset for paired comparisons. Each series has equal weight. mean_retained is the final score and mean_gain is the change from the start. One cannot infer the mean gain from the hit count alone. |
| data/main_model_predictions.csv | One row per untested candidate after trial 1, with predicted properties and ranking criteria. R3 is an intermediate control outside the eight numerical rules. R4 scores expected improvement. R5 and R11 score the expected composite score. |
| data/paired_intervals.csv | Difference is the first rule minus the second. Intervals use 2,000 publication-level resamples. Hit differences are percentage points. Changes in retained score and cumulative gain have the same paired difference when the starting score is shared. |
| data/literature_matches.csv | One row per property contrast. sign and delta refer to right minus left in the source comparison. Empty delta denotes directional evidence. Transfer standard deviations use MPa for strength or percentage points for elongation. |
| data/prediction_metrics.csv | Cohort split, property, model, count, pooled and within-series R² and mean absolute error in the property's units. offset_share_pct is populated for reported tasks only. |
| data/sensitivity_checks.csv | One row per checked summary. Changing hit rates uses percentage points. Changes in mean gains use score points. The reference field identifies the comparison baseline. |

## Overlap with early model development and robustness checks

The two record-level tables supporting Supplementary Table S9 use the original series identifiers, including `Zenodo/` for Wang. The labels `early_fit` and `early_selection` refer to the original training data and the validation data used for model selection, respectively. The evaluation refits excluded target sources, related publications and equivalent inputs. The four subsets use the same predictions and choices within each series.

| File | How to read it |
| --- | --- |
| data/robustness_overlap.csv | One row per main condition (254). Flags ending in `_source` describe publication overlap. Flags ending in `_id` identify the same condition. Outcome and input comparisons are blank where the identifier did not match. Of 39 matching validation identifiers, 39 had the same outcomes and 38 had the same inputs. The corrected Wang/01 duration accounts for the difference. |
| data/robustness_series.csv | One row per main series (43). `no_early_overlap` marks 18 series whose sources were absent from both stages. `largest_contributor` identifies Borg/05. `score_difference` and `hit_difference_pp` compare R11 with R0. `net_score_share_pct` divides each signed score difference by their sum across all 43 series, expressed as a percentage. |
| data/robustness_summary.csv | One row per subset and rule (24). The six rules are R0, R5, R11, pure, R4 and random. The subsets are `all` (43 series), `no_early_overlap` (18), `omit_largest` (42 after removing Borg/05) and `both` (17 after both exclusions). |
| data/robustness_paired.csv | Six comparisons per subset (24 rows). Differences are method minus comparator. `hit_pp` is in percentage points and `score` in score points. The `_lo` and `_hi` bounds are the 2.5th and 97.5th percentiles of 2,000 paired bootstrap resamples of publication sources, retaining equal weight per series. |

## Route features, conditions and ordered operations

The numerical trial roles use the corrected plans. The public tables store verified strain rates in s⁻¹ for 22 conditions. Four LPBF/21 rates remain blank. Original language-model requests retain their historical feature encoding. See [record corrections](docs/record_corrections.md) for the temperature conversion, rate coverage, literature locations and strain-rate sensitivity analysis.

| File | How to read it |
| --- | --- |
| data/route_features.csv | One row per route. Element values are the fractions encoded in the inputs. A grade, if supplied, is a material identifier. Blank composition values are unspecified. Build and test columns retain the model input names. Binary flags record reported categories. |
| data/processing_steps.csv | One row per encoded operation, in the order given by `step`, starting at 1 within a route. The 525 operations belong to 195 records. Another 100 records have an empty operation sequence. Use a left join from conditions.csv to retain them. Build parameters may distinguish these routes. |
| data/series_audit.csv | Main-series figure audit. `matched` counts matched candidates here. In selection_by_series.csv and main_comparison.csv it is a series-level indicator. The retained codes 0, 1 and 2 denote the start, first and second trial. |
| data/Fig2_paired.csv | All 43 paired outcomes, in bootstrap source order. `changed` compares the second choices of R11 and R0. `gain` and `hit_pp` compare their retained scores and hits. `feedback_vs_ranking` compares R5 with pure. |
| data/Fig2_intervals.csv | Three additional source-resampled comparisons in the main text. These use the 36-source draw file. The other five intervals are in paired_intervals.csv. |
| data/Fig3_choices.csv | R5 compared with R0 for the 32 series with at least two candidates left. `lower_for_all` means the MAE fell for every endpoint evaluated in that series. The last three rows of Table S7 use these records. |
| data/second_trial_scope.csv | Post hoc subsets defined by whether the first trial achieved an optimum, then by how many candidates remained. Includes one total row. |
| data/main_model_choices.csv | Model choices by series and source holdout. R3 is a historical intermediate control. `start_only` withholds the first-trial measurement from the update. |
| data/feedback_fit.csv | Counts and maximum discrepancies for the refitted feedback coefficients, support distances and covariances, by dataset-specific source holdout. |
| data/within_series_ranking.csv | Scores, ranks and choice flags for the historical within-series comparator. These are relative scores on the comparator scale. The 168 main and 29 additional untested routes give 197 rows. |
| data/independent_pairs.csv | Six comparisons from Supplementary Table S3. The method column specifies the minuend for both differences. |
| data/independent_rankings.csv | Five archived ranking criteria for each of the 29 remaining routes, by series and method. Rank 1 identifies the choice. Ties at nine decimal places preserve candidate order. Use score_measured to compare measured performance. |
| data/grid_selected.csv | Three datasets and two rules, repeated with hits or mean gain as the first objective. These are retrospective choices from the main series. The full grid is in inputs/records/recipe_selection_parameter_sweep_2026-12-02_v1/grid_metrics.csv. |
| data/hip_rankings.csv | Four remaining LPBF/09 candidates under R2, R5 and R11. R2 scores the corrected means. R5 and R11 use the expected score. |
| data/reference_by_series.csv | All 43 series twice. `fixed` uses the main scoring scale. `training_fold` recomputes regular training medians after exclusions. Compare choices and gains within the same scale. |
| data/reference_summary.csv | Reference sensitivity by dataset and rule, including an overall row for each rule and reference scheme. Counts of changes use the fixed scale as the comparator. |

The suffixes `_c`, `_h`, `_pct`, `_bar`, `_c_min`, `_w`, `_um`, `_mm_s`, `_mm_min`, `_deg` and `_s_inv` denote °C, hours, percent, bar, °C per minute, watts, micrometres, mm/s, mm/min, degrees and inverse seconds. For instance, 12.3 in elongation_pct means 12.3%. The direction codes bd, td and rd refer to build, transverse and rolling directions. Empty sequences and empty cells retain the original reporting limits. No absent operation has been imputed.

The tensile endpoints follow the individual studies. For the six additional series, the archived source audit identifies the original tables, figures and exclusions. We selected starting routes from the measured conditions. For SLM500 we used the as-built route, whereas the original study used T6B as its benchmark. Engineering elongation at failure, total elongation or the reported strain at failure was used as specified by the source. In CrCoNi–AlTi the endpoint is elongation at failure from Table 3.1 of the thesis.

## Scores and ranking

The score in points is 100 times the smallest ratio of a measured property to its reference. Reference values for strength (MPa) and elongation (%) are 527 and 31.45 for Borg, and 599.5 and 13.695 for LPBF. Wang uses strength alone with a 738.65 MPa reference. A score can exceed 100. The cumulative gain is the retained score minus the start. The second gain is the improvement over the better of the start and first trial. A hit allows an absolute tolerance of 1e-8 points. Differences use unrounded scores.

| Code | Rule |
| --- | --- |
| random | Uniform second choice among remaining candidates |
| R0 | Initial prediction ranking |
| pure | Within-series ranking |
| R1 | Direct residual transfer |
| R2 | Corrected mean |
| R4 | Expected improvement |
| R5 | Measurement feedback |
| R11 | Measurement feedback with matched literature |
| LM, LM+M, LM+L, LM+M+L | Base language-model inputs, measurements with updated predictions, literature, or both additions |

## Language-model records

The four directories below are relative to inputs/records/. Each contains protocol.json with the system prompt and settings, agent_inputs.json, replay_mapping.json and choices_before_scoring.json.

| Setting | Directory | Direct choices |
| --- | --- | ---: |
| LM | recipe_selection_agent_controls_2026-11-30_v1/agent | 49 |
| LM+M | recipe_selection_agent_2026-11-30_v1 | 49 |
| LM+L | recipe_selection_agent_controls_2026-11-30_v1/literature | 5 |
| LM+M+L | recipe_selection_agent_controls_2026-11-30_v2/joint | 5 |

For each of 44 series without a matched comparison, LM+L reused LM and LM+M+L reused LM+M. data/lm_choices.csv records all 196 entries, including 108 direct and 88 reused choices. The `input_origin` column distinguishes them. Filter on `included_in_analysis = 1` for the 144 analysed entries (78 direct and 66 reused). These cover 8 Borg, 22 LPBF and 6 additional series under four settings. We excluded all 52 Wang entries because the temperature correction changed predictor inputs and the first trial for Wang/13. The `exclusion_reason` column documents omissions. The sensitivity analysis in `generated/language_model_rate_subset.json` also omits the four main series with scaled rate features in their original prompts. The original records refer to the deepseek-flash service, temperature 0, candidate-order seed 20261130 and a 128-token output limit. The replay checks recorded choices and uses no network service.
