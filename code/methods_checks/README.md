# Checks for the paired interval, HIP example and score references

Run from the package root. Both scripts use the same underlying records as the main replay. New tables go to `generated/`. The two CSV files in `data/` are the manuscript reference results.

## First-trial comparison and HIP rankings

```sh
python code/methods_checks/check_scores.py
```

This command uses the Python standard library. For Fig. 4, it pairs the retained scores with and without the first-trial measurement for the 32 eligible series in `inputs/plots/fig2_group_audit.csv`. It clusters these series by 27 publication sources in order of first appearance. Each of the 2,000 draws in `inputs/bootstrap/source_indices_27.csv.gz` selects 27 sources with replacement. All series of each selected source contribute to the mean, including repeated selections. The mean paired difference is 0.76 points and the 95% percentile interval is −0.45 to 2.86 points.

For the example accompanying Supplementary Fig. S6 and Fig. 5, the script reconstructs the scores of the corrected means from the predicted strengths and elongations. It also reads the archived expected scores before and after the literature update. It checks the selected condition under each rule against the corresponding scores in `inputs/records/`. The full model replay recalculates these expected scores separately.

The 12 rows of `generated/hip_rankings.csv` list all four remaining LPBF/09 conditions for each rule. Rank 1 denotes the highest score. The fields `is_hip` and `chosen` indicate hot isostatic pressing (HIP) and the selected second trial, respectively.

| Rule | HIP score | HIP rank |
| --- | ---: | ---: |
| R2, score of the corrected means | 83.36 | 1 |
| R5, expected score after measurement feedback | 57.06 | 4 |
| R11, expected score after the literature update | 75.74 | 1 |

## Sensitivity to score references

```sh
python code/methods_checks/reference_sensitivity.py
```

Install the packages in the root `requirements.txt` to run this post hoc analysis. It uses the archived parameters, prediction records, source exclusions and literature matches. The script reads `inputs/model/`, `inputs/training/`, `inputs/matching/` and `inputs/records/` directly. It checks all 86 series records and 24 summary rows against the supplied results before writing the two tables. The tolerance for floating-point comparisons is 1e−8. An optional `--output DIRECTORY` selects another destination.

The primary analysis (`fixed`) uses dataset-wide medians of the original regular fitting records. For each source holdout, the alternative (`training_fold`) uses unweighted medians of the remaining eligible regular fitting records after excluding the target source, related studies and equivalent inputs. Both sets of medians exclude the six auxiliary Wang examples. Wang appears as Zenodo in archived fit identifiers.

The three rules share the same references within each holdout. The script recomputes the minimum-scoring start and all optimal conditions in each series. When several conditions tie for the lowest score, it keeps the archived starting condition if eligible. It repeats first-trial selection, literature matching and the three second-trial decisions with model parameters held fixed. The update and selection functions receive measurements from the start and first trial only.

- `reference_by_series.csv` contains one row per series for each set of references. It records the regular fitting sample count, references for strength (MPa) and elongation (%), trial choices, matched comparisons, optima, final route, hits and cumulative gains. Each matched property contrast counts once in `n_matches`.
- `reference_summary.csv` gives results by dataset and across all 43 series with equal series weights. Change counts refer to the fixed-reference result for the same rule. R0 follows the initial predictions. R5 applies measurement feedback. R11 adds matched literature.

The references changed for 22 series. All starting conditions, optimal conditions and matched comparisons remained the same. The first trial changed in LPBF/05 and LPBF/06. Using training-fold references, R0, R5 and R11 found 28, 32 and 35 optima, respectively. Only LPBF/05 changed hit status, adding one optimum for each feedback rule. Compare gains within each set of references because the scale also changes.
