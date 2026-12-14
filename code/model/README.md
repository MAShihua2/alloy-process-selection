# Replaying the main decisions

Run these commands from the archive root in the numerical environment. The two module commands run inside code/.

```sh
(cd code && python -m model.replay_main && python -m model.test_replay)
```

The first module recalculates the first trial, candidate distributions, scores and second trials in the 43 main series. It reads the frozen initial predictions, fitted feedback parameters and eligible literature contrasts by default. The second module verifies both Wang/02 conversions and runs four tests on the transverse Ti–6Al–4V series. They check the rejection of undisclosed measurements, the effect of removing evidence, the change induced by matched evidence and the independence of the start-only scores from the first-trial measurement.

To substitute freshly computed inputs, run these commands in a clean copy of the archive.

```sh
python code/training/refit.py --output generated/predictions.json
python code/feedback_fit/refit_feedback.py --predictions generated/predictions.json
python code/matching/replay.py --json generated/literature_matches.json
(cd code && python -m model.replay_main --predictions ../generated/predictions.json --models ../generated/response_models.json --evidence ../generated/literature_matches.json)
```

Each option is independent. The prediction file maps fit identifiers to condition identifiers and predicted property vectors. The feedback models use dataset-by-source fold identifiers. The evidence file uses series identifiers and includes empty lists for series without a match. The separate training and matching directories document the upstream inputs.

## What enters a decision

The starting condition is fixed retrospectively by the reported protocol. The initial predictions determine the first trial and break ties among the remaining candidates. The selection function accepts measurements for the start and first trial only. It rejects an additional observed state. The start-only comparison withholds the first-trial measurement during the update while keeping the same candidate pool.

The file `inputs/model/physical_descriptors.json` maps the 254 condition identifiers to their numeric process descriptors. These entries were exported from the original curated study inputs, using the fields with prefix `physical/` for the 43 series in the roster. They include normalized process values, operation counts, thermal and forming descriptors, transitions and reporting indicators. The raw dimensions and transforms are in `code/model/process_fields.py` and `code/model/decision_process_features.py`. The replay applies `process_embedding` to the stored descriptors. It uses the authors’ curation of process histories and does not extract conditions from original publications.

The archived files under `inputs/records/recipe_selection_shortfalls_2026-11-24_v1/` provide the initial predictions and revealed measurements, the source holdouts and the fitted parameters. The corresponding knowledge directory `inputs/records/recipe_selection_knowledge_2026-11-24_v2/` provides the normalization, source exclusions and matched contrasts. The trial choices and candidate means stored with these inputs are used for verification. All 168 candidate scores for each rule and both updated means are checked. The first and second choices must match exactly. The absolute numerical tolerance is 10⁻⁸ for the original models and 10⁻⁶ for supplied feedback models, allowing small differences between linear algebra implementations.

## Outputs

The replay writes two UTF-8 tables in `generated/`. The 43 rows of `main_model_choices.csv` give the trial identifiers and numbers of remaining candidates and matched endpoint contrasts. The 168 rows of `main_model_predictions.csv` give the property means and criterion values used to rank each remaining candidate. Yield strength uses MPa and elongation at fracture uses percent. The Wang dataset is labelled `Zenodo` and has no elongation endpoint. The criterion values describe predictions before the second trial. The observed outcomes are evaluated separately in `code/analysis/selection.py`.

| Column | Ranking criterion |
| --- | --- |
| R0 | Composite score of initial predictions |
| R1 | Composite score after direct transfer of measured residuals |
| R2 | Composite score at the corrected mean |
| R3 | Expected score using the joint covariance model for the mean and covariance, an intermediate control in the original records |
| R4 | Expected improvement over the highest measured score using the feedback distribution |
| R5 | Expected score under measurement feedback |
| start_only | Expected score with only the starting measurement in the update |
| R11 | Expected score after feedback and literature reweighting |

The replay also checks the initial and feedback predictions in all 307 property records for Fig. 3, and the two second-trial choices for the 32 series with multiple candidates in Fig. 4. The remaining 11 series allow a single second trial. To replay the six reference-start series from their separate frozen inputs, run `python code/replay_independent.py`.
