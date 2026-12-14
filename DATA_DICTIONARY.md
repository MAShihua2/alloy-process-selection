# Data dictionary

The CSV tables in data/ use commas and UTF-8. Some original tables include a UTF-8 byte order mark. Read them with encoding utf-8-sig. Missing or inapplicable quantities are blank. Never replace them with zero. Some identifiers and labels in original exports use Chinese. The corresponding English analysis labels appear in data/selection_summary.csv.

## Linking tables

Use the tuple **series + condition** as a route identifier. For rule outcomes, use **series + code**. The original `group` and `group_id` fields also identify series. Keep the slash, the leading zero and the complete condition string. For example, LPBF/09 and lpbf:xlsx:1310 identify HIP in the transverse Ti–6Al–4V series. The state IDs A400 and AB are meaningful only within their series.

`Zenodo/06` in an archived record and `Wang/06` in the paper identify the same series. The paired tables for Figs. 2 and 3, the figure audit and the scoring-reference comparison use the paper names. The original identifiers remain unchanged in the model inputs. The columns `series` and `paper_series` in route_features.csv provide the mapping. Preserve the independent series names as written.

Borg/02 and Wang/02 use measurements from the same publication (10.1016/j.actamat.2016.06.063). Their three strength observations coincide. Borg uses both endpoints and Wang uses strength alone. They remain two evaluation tasks, sharing one publication identifier for resampling. The 295 rows count route records under the study design. They do not represent 295 independent experiments.

## Identifiers and measurements

| File | Unit of observation and important fields |
| --- | --- |
| data/datasets.csv | One row for each collection, including title, authors, publisher, DOI and attribution terms. |
| data/series.csv | One row per experimental series. cohort = main or independent. development in original files denotes the main cohort. series or group identifies a series. The prefix Zenodo refers to Wang. resampling_source joins groups from the same paper, including a paper represented in two collections. collection_url refers to a dataset and publication_url to the underlying study. locator identifies workbook rows, table, figure or text. The origin label v5 identifies the earlier compilation. It includes LPBF/13, transcribed directly from Rottler et al. (2026). Its collection_url is blank because these observations postdate the LPBF v1.1 workbook. |
| data/conditions.csv | One row per condition. Use series **and** condition as the key. role identifies the start, common first trial or a remaining candidate. The material, process_steps and other_settings columns are JSON fields taken from the model inputs. Numeric indicator keys encode operation and category membership. The steps preserve the processing order. The locator belongs to the whole series. |
| data/condition_scores.csv | The same 295 conditions with measured yield strength or proof stress in MPa, elongation in percent where reported, score in points and optimum = 1 for conditions tied at the highest measured score. |
| data/main_comparison.csv | One row per main series with the initial, feedback and literature choices. literature_effect_points is the final retained score under R11 minus that under R5. |
| data/selection_by_series.csv | One row per eligible series and rule (536 rows). The four LM settings exclude the 13 Wang series. first and second are the two trials. retained is the best measured condition among the start and trials. A first_hit or hit of 1 indicates recovery of a series optimum at that stage. The random rule integrates over all second choices, so identifiers can be blank and hit can be fractional. |
| data/selection_summary.csv | Means and hit counts by cohort, rule and dataset, plus All. For the main cohort, All pools 30 series for each LM setting and 43 for each numerical rule. Each series has equal weight. mean_retained is the final score and mean_gain is the change from the start. One cannot infer the mean gain from the hit count alone. |
| data/main_model_predictions.csv | One row per untested candidate after trial 1, with predicted properties and ranking criteria. R3 is an intermediate control that is outside the 12 displayed rules. R4 scores expected improvement. R5 and R11 score the expected composite score. |
| data/paired_intervals.csv | Difference is the first rule minus the second. Intervals use 2,000 publication-level resamples. Hit differences are percentage points. Changes in retained score and cumulative gain have the same paired difference when the starting score is shared. |
| data/literature_matches.csv | One row per property contrast. sign and delta refer to right minus left in the source comparison. Empty delta denotes directional evidence. Transfer standard deviations use MPa for strength or percentage points for elongation. The locator corrections and LPBF/08 uncertainty inputs are recorded in inputs/matching/source_corrections.json. The original prompts and decisions retain their archived wording. |
| data/prediction_metrics.csv | Cohort split, property, model, count, pooled and within-series R² and mean absolute error in the property's units. offset_share_pct is populated for reported tasks only. |
| data/sensitivity_checks.csv | One row per checked summary. Changing hit rates uses percentage points. Changes in mean gains use score points. The reference field identifies the comparison baseline. |

## Route features, conditions and ordered operations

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

The tensile endpoints follow the individual studies. In the additional series we chose the starting routes from the measured controls in the original studies. In the SLM500 series, our start was AB and the original authors’ benchmark was T6B. The current locators in series.csv supersede the wording in archival records. Engineering elongation at failure, total elongation or the reported strain at failure was used as specified by the source. In CrCoNi–AlTi the endpoint is elongation at failure from Table 3.1 of the thesis.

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

The canonical process records are in inputs/routes.json. The original LM requests use pre-correction Wang features. They remain archived with original hashes and do not supply the corrected routes. The four directories below are relative to inputs/records/. Each contains protocol.json with the system prompt and settings, agent_inputs.json, replay_mapping.json and choices_before_scoring.json.

| Setting | Directory | Direct choices |
| --- | --- | ---: |
| LM | recipe_selection_agent_controls_2026-11-30_v1/agent | 49 |
| LM+M | recipe_selection_agent_2026-11-30_v1 | 49 |
| LM+L | recipe_selection_agent_controls_2026-11-30_v1/literature | 5 |
| LM+M+L | recipe_selection_agent_controls_2026-11-30_v2/joint | 5 |

The table above counts original requests, before excluding Wang. After filtering to 30 main and six additional series, three have a match. In the other 33 series LM+L reused LM and LM+M+L reused LM+M. data/lm_choices.csv lists 196 archived entries. Of those, 144 have included=1, with 78 direct and 66 reused choices. The 52 excluded Wang choices carry an exclusion_reason. input_origin distinguishes them. The original records refer to the deepseek-flash service, temperature 0, candidate-order seed 20261130 and a 128-token output limit. The replay checks recorded choices and uses no network service.

## Source overlap and paired sensitivity analyses

- [robustness_overlap.csv](data/robustness_overlap.csv) contains 254 rows. The two source flags indicate membership of the publication in the early data. The ID, endpoint and input flags describe record-level agreement. An empty feature comparison indicates that no record could be compared.
- [robustness_series.csv](data/robustness_series.csv) identifies early source overlap, literature coverage and net contributions to the R11 minus R0 difference.
- [robustness_summary.csv](data/robustness_summary.csv) has six methods in four samples. Mean gain is relative to the starting condition.
- [robustness_paired.csv](data/robustness_paired.csv) records method minus comparator. Hit-rate differences use percentage points. Lower and upper bounds are source-bootstrap percentiles.
- The sample keys all, no_early_overlap, exclude_largest and both refer to 43, 18, 42 and 17 series. Only the last two samples exclude Borg/05.
- See [record corrections](docs/record_corrections.md) for the physical strain-rate fields, test conditions and superseded source descriptions.

## Reading files from the previous GitHub revision

When updating scripts written for `e66eb77`, use column names because several fields have moved. In the sensitivity tables, the subset key `exclude_largest` replaces `omit_largest`. Both exclude Borg/05.

| File | Previous field | Current field |
| --- | --- | --- |
| lm_choices.csv | included_in_analysis | included |
| robustness_overlap.csv | early_fit_id, early_fit_outcome_match | fit_id, fit_id_outcomes |
| robustness_overlap.csv | early_selection_id, early_selection_outcome_match | selection_id, selection_id_outcomes |
| robustness_overlap.csv | early_selection_input_match | selection_inputs_equal |
| robustness_paired.csv | hit_pp, hit_pp_lo, hit_pp_hi | hit_difference_pp, hit_lower_95, hit_upper_95 |
| robustness_paired.csv | score, score_lo, score_hi | score_difference, score_lower_95, score_upper_95 |

For the condition count of a paired comparison, look up `conditions` in `robustness_summary.csv` by `subset` and method `code`.
