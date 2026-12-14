# Alloy process selection with two additional trials

[中文](README_zh.md) · [Data dictionary](DATA_DICTIONARY.md) · [Figure and table index](display_index.csv) · [Reproduction guide](docs/guide.md)

For a given alloy, we start with one measured route and test the candidate with the highest predicted score. We use both measurements and comparable published results to [choose the second trial](code/model/replay_main.py), then retain the route with the highest measured score.

<details>
<summary>View the selection workflow (Fig. 1)</summary>

![The model selects the first trial, updates predictions for the remaining routes and chooses the second trial.](docs/figures/fig1.png)

</details>

## Main results

We replayed [43 experimental series](data/main_comparison.csv) from published studies. All three methods started from the lowest-scoring route and shared the same first trial.

| Second trial based on | Best route found | Mean gain over start |
| --- | ---: | ---: |
| Initial ranking | 28/43 (65.12%) | 42.00 points |
| Measurement feedback | 31/43 (72.09%) | 45.96 points |
| Feedback and literature | **34/43 (79.07%)** | **46.34 points** |

Feedback added 3.96 points on average. [Literature matches](data/literature_matches.csv) in 5 series added another 0.38 points across all 43 series, for a total gain of **4.34 points** over the initial ranking.

## Quick start

Run the [Ti–6Al–4V example](docs/guide.md#ti64-example) and verify the archived results from the repository root with Python 3.10 or later. Both commands use only the standard library.

```sh
python3 examples/ti64.py
python3 reproduce.py
```

[Measurements](data/conditions.csv) · [Full refit and figures](docs/guide.md#run-the-analysis) · [Robustness checks](docs/guide.md#data-and-result-checks) · [Citation and sources](docs/guide.md#attribution-and-provenance)
