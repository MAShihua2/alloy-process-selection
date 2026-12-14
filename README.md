# Alloy process selection with two additional trials

[中文说明](README_zh.md) · [Ti–6Al–4V example](#ti64-example) · [Run the analysis](#run-the-analysis) · [Data dictionary](DATA_DICTIONARY.md) · [Figure and table index](display_index.csv)

**For a fixed alloy composition, which processing route should we test next?** Heat treatment and deformation can change both strength and ductility. Testing every route is costly, and historical data cover only a fraction of the possible combinations. Given measurements for one route and a budget of two more trials, can we identify the best route among the candidates?

We replayed published experiments one trial at a time. With the same starting route and first trial, the initial ranking found the best measured route in **28 of 43 series**. Updating the predictions with measurements and comparable published experiments raised that count to **34**.

## How the method works

![Figure 1. Starting with a measured route S, the model chooses B, updates the remaining candidates using prediction errors and matched evidence, then tests D and retains the best measured route.](docs/figures/fig1.png)

1. **Choose the first trial.** Begin with the measured properties of one route. A [model fitted to historical data](code/training/README.md) ranks the untested routes. Test the route with the highest initial predicted score.
2. **Update the remaining predictions.** Use the errors observed at the start and first trial to [correct predictions](code/feedback_fit/README.md) for related routes. When a [published comparison](code/matching/README.md) links a measured route to a candidate under comparable conditions, use the reported direction or magnitude of change to update that candidate.
3. **Choose the second trial and retain a route.** Test the candidate with the highest expected score. Among the starting route and the two trials, retain the one with the highest **measured** score.

The five routes in Fig. 1 illustrate the procedure. The [decision code](code/model/replay_main.py) receives only the two available measurements when it chooses the second trial. The [Ti–6Al–4V example](#ti64-example) below follows a real six-route series.

## Main evaluation

In each main series, we used the full published record to set the lowest-scoring route as the common start. We then hid the other measurements until each trial. A hit means that the retained route attained the highest measured score in its series. Mean gain is the increase over the starting score, averaged equally across series.

| Information used for the second trial | Hits | Hit rate | Mean gain (points) |
| --- | ---: | ---: | ---: |
| Initial predictions (R0) | 28/43 | 65.12% | 42.00 |
| Measurement feedback (R5) | 31/43 | 72.09% | 45.96 |
| Measurement feedback and matched literature (R11) | **34/43** | **79.07%** | **46.34** |

**When did better predictions change the choice?** In 32 series, at least two candidates remained after the first trial. Feedback reduced mean absolute error for every evaluated property in 20 of them. In 13 of those 20, the [second choice stayed the same](data/Fig3_choices.csv).

**When did literature help?** Only five series had a usable comparison. Adding literature changed the second trial in four and improved the retained score in three. Across all 43 series, feedback contributed 3.96 points and literature another 0.38, for a total of **4.34 points** over the initial ranking. The small number of matches limits how far we can generalise the literature effect.

[Summary by method](data/selection_summary.csv) · [Decisions by series](data/main_comparison.csv) · [Paired intervals](data/Fig2_intervals.csv) · [Sensitivity to data overlap](#data-and-result-checks)

## Data

Each series groups routes for the same alloy under comparable test conditions. For strength and elongation, the score is the smaller of the two ratios to their reference values, multiplied by 100. Wang uses yield strength alone. See the [score definition and reference values](DATA_DICTIONARY.md#scores-and-ranking).

| Evaluation | Series | Route records | Starting condition |
| --- | ---: | ---: | --- |
| Main | 43 | 254 | Lowest measured score in each series |
| Additional | 6 | 41 | A measured reference route chosen from each publication |

The 295 records include shared measurements across tasks. Use `series` and `condition` together to identify a route, or `series` and `code` for a rule's result. The [route features](data/route_features.csv) map archived `Zenodo/` identifiers to the paper's `Wang/` labels. Blank elongation values in Wang indicate that only strength was evaluated.

## Find a result

| What do you want to inspect? | Where to start |
| --- | --- |
| Measurements and processing history | [Route records](data/conditions.csv) · [Ordered steps](data/processing_steps.csv) · [Source publications](data/series.csv) |
| Predictions and decisions | [Candidate predictions](data/main_model_predictions.csv) · [Prediction metrics](data/prediction_metrics.csv) · [536 rule–series records](data/selection_by_series.csv) |
| A particular figure or table | [Index of all 23 displays](display_index.csv) · [Fig. 2 pairs](data/Fig2_paired.csv) · [Fig. 3 and Table S7](data/Fig3_choices.csv) |
| Additional series | [Candidate rankings](data/independent_rankings.csv) · [Paired comparisons](data/independent_pairs.csv) |
| Inputs and code | [Saved model and trial records](inputs/records/) · [Selection algorithm](code/model/README.md) · [Analysis scripts](code/analysis/) |

To read the [summary table](data/selection_summary.csv), select `cohort=main` and `dataset=All`. The eight numerical rules cover all 43 main series. The four language-model settings cover 30 main series (8 Borg and 22 LPBF). Compare methods on the same series. All 12 rules cover the six additional series.

<a id="ti64-example"></a>

## Worked example · Ti–6Al–4V

**Would you try another anneal or switch to hot isostatic pressing (HIP)?** In the transverse Ti–6Al–4V series `LPBF/09`, both rules start with the as-built condition and first test a 4 h vacuum anneal at 800 °C. Four candidates remain.

Run the [example](examples/ti64.py) from the repository root with Python 3.10 or later. It reads four CSV files and checks the archived choices using only the standard library.

```sh
python3 examples/ti64.py
```

[Qiu et al.](https://doi.org/10.1016/j.msea.2013.04.099) reported lower yield strength and higher elongation after HIP relative to the as-built state. Transferring those directions raised the **expected** HIP score from 57.06 to 75.74. The other three scores stayed the same.

| Rule | HIP rank | Second trial | Retained route | Measured score |
| --- | ---: | --- | --- | ---: |
| R5 | 4 of 4 | Anneal at 800 °C for 2 h | First trial, 4 h anneal | 89.81 |
| R11 | 1 of 4 | HIP at 920 °C and 100 MPa for 2 h | Second trial, HIP | 94.93 |

[Tao et al.](https://doi.org/10.1007/s41230-018-8064-8) measured 861 MPa yield strength and 13.0% elongation for HIP. Elongation limited the score for both retained routes. The measured gain from switching to HIP was **5.11 points** using unrounded scores.

<details>
<summary>View Fig. 5 and trace the measurements, evidence and rankings</summary>

![Figure 5. Expected scores, measured tensile properties and changes in retained score for the five matched series.](docs/figures/fig5.png)

Look up `LPBF/09` and `lpbf:xlsx:1310` in the [measurements](data/conditions.csv), [matched comparisons](data/literature_matches.csv) and [candidate rankings](data/hip_rankings.csv). In the [trial records](data/selection_by_series.csv), compare `second` with `retained`. A trial can leave the earlier route ahead.

</details>

## Run the analysis

Clone the repository or extract the downloaded ZIP. Run the commands from its root in a writable location. The examples use macOS or Linux. On Windows, use the Python executable under the environment's `Scripts` directory. Run Python without optimisation so the checks stay active.

### Quick start

```sh
python3 reproduce.py --check-only
python3 reproduce.py
```

Python 3.10 or later suffices. The first command verifies the [checksums](SHA256SUMS). The second also reconstructs literature matches, scores recorded choices, computes intervals and verifies 24 CSV tables. Look for `All requested checks passed.` All analysis outputs go to `generated/`. No API key or third-party package is required.

### Replay the example or refit the models

```sh
python3.12 -m venv .analysis
.analysis/bin/python -m pip install -r requirements.txt
.analysis/bin/python examples/ti64.py --replay
.analysis/bin/python reproduce.py --full
```

The example calls the [selection algorithm](code/model/replay_main.py) with saved predictions, fitted parameters and matched evidence. It recomputes both second choices and checks all eight expected scores before reading candidate outcomes. The full run refits the predictors and feedback models, verifies 31 CSV tables and checks 14,256 parameter settings. See the [verification log](docs/verification.txt).

The numerical environment was tested with CPython 3.12.13 on macOS. If tree predictions differ on x86-64 Linux, follow the [optional FMA build instructions](docs/numerical_environment.md). After dependency installation, all analyses run offline.

### Regenerate figures and tables

```sh
python3.10 -m venv .graphics
.graphics/bin/python -m pip install -r code/plotting/requirements.txt
.graphics/bin/python redraw.py --zh
```

The [graphics environment](code/plotting/README.md) uses a different NumPy version. The command generates 13 English figures as PDF and SVG, their captions, a Chinese version of Fig. 1 and 10 editable LaTeX tables. Use `python3 redraw.py --tables-only` for the tables with the standard library.

## Data and result checks

The 43 main series come from 36 publications. Borg/02 and Wang/02 share three yield-strength measurements but have different objectives. They count as two tasks and one source for resampling. We excluded the target source, related publications and equivalent inputs from each refit.

**How sensitive is the result?** The combined method gained 4.34 points over the initial ranking across all series. Excluding Borg/05 reduced the difference to 2.40 points. With both restrictions in Table S9, the intervals for the score and hit-rate differences include zero.

<details>
<summary>Table S9 · Source overlap, the contribution of Borg/05 and paired intervals</summary>

The [original fitting data](data/robustness_overlap.csv) shared 124 condition identifiers and outcomes with the 254 main records. The validation set used for early model selection shared 39 of its 48 records with 21 main series by identifier and outcome. Inputs matched for 38. In Wang/01 the final annealing time was corrected from 50 min to 50 h. At the source level, 25 series overlapped with early fitting, including 22 that also overlapped with early model selection.

In the [series audit](data/robustness_series.csv), 18 series came from 16 sources absent from early fitting and model selection (91 conditions). The R0, R5 and R11 rules recovered 12, 14 and 15 optima in this subset, with mean gains of 44.67, 52.46 and 52.81 points. Borg/05 belonged to this subset and contributed 86.23 of the 186.83 net points gained across the full evaluation (46.2%). We repeated the scoring with fixed choices. Parentheses give 95% percentile intervals from 2,000 paired resamples of publication sources. Differences use unrounded scores.

| Selection of series | Series | Sources | Hit difference in percentage points | Mean gain difference in points |
| --- | ---: | ---: | ---: | ---: |
| All main series | 43 | 36 | 13.95 (2.33 to 26.67) | 4.34 (1.00 to 9.44) |
| No early source overlap | 18 | 16 | 16.67 (−5.88 to 38.89) | 8.14 (0.74 to 19.30) |
| Excluding Borg/05 | 42 | 35 | 11.90 (0.00 to 23.81) | 2.40 (0.71 to 4.48) |
| Both restrictions | 17 | 15 | 11.76 (−11.76 to 33.33) | 3.54 (−0.21 to 8.18) |

Both intervals include zero when the two restrictions apply together. The literature-matching criteria were developed retrospectively, including on the 18 series without early source overlap.

[Outcomes by subset](data/robustness_summary.csv) · [Paired differences](data/robustness_paired.csv) · [Analysis code](code/robustness.py)

</details>

<details>
<summary>Additional series, source corrections and sensitivity checks</summary>

The six additional series started from four as-built routes, one solution-treated route and one cold-rolled route. None had eligible literature matches. Feedback found four optima, compared with three under historical within-series ranking. The entire 10.55-point difference in mean gain came from the CrCoNi–AlTi series.

Correcting the Wang/02 temperatures changed the predictor inputs and the first trial in Wang/13. The archived prompts predate this correction, so all 13 Wang series were excluded from the language-model comparison.

The [source notes](docs/record_corrections.md) document the orientations of LPBF/14, LPBF/15 and LPBF/17 and the room-temperature test for 17-4 PH on the EOS M280. The [temperature audit](docs/temperature_correction.md) traces the Wang/02 corrections through the model inputs. For AlSi10Mg on the SLM500 we started from the as-built condition. The original paper used T6B as its benchmark.

To check the influence of the strain-rate encoding with the analysis dependencies installed, run `python code/analysis/check_rate_scale.py`. The original [language-model choices](data/lm_choices.csv) remain archived. Four of the 30 eligible main series used a scaled rate in those prompts. Excluding them gives 20/26 hits for R11 and 18/26 for the language model supplied with measurements and literature.

[Paired intervals](data/paired_intervals.csv) · [Scoring references](data/reference_summary.csv) · [Sensitivity checks](data/sensitivity_checks.csv) · [Retrospective tuning](data/grid_selected.csv)

</details>

<details>
<summary>What is fixed and what is recomputed?</summary>

| Analysis | Scope and limits |
| --- | --- |
| [Initial predictors](code/training/README.md) and [feedback models](code/feedback_fit/README.md) | Use curated predictors, historical measurements, source exclusions and the reported hyperparameters. Initial feature extraction from publications and original model selection are upstream steps. |
| [Literature matching](code/matching/README.md) | Applies the final rules to the curated comparisons. Literature discovery, transcription and related-source identification were manual. The matching criteria were developed retrospectively. |
| [Model decisions](code/model/README.md) | Recalculates the main numerical rules and checks them against saved choices. The within-series comparator is refitted separately for all 49 series. The six additional series use the saved feedback parameters. Evaluation scores are calculated from the recorded choices after comparison. |
| [Scoring checks](code/methods_checks/README.md) and tuning | Repeats the main grid using fixed predictions, models, starting routes, first trials and matches. The LPBF nested tuning and transfer comparisons use saved decisions. No new tuning is performed on the six additional series. |
| Language-model comparisons | Uses archived prompts, inputs, anonymised route mappings and choices. Of 196 rule–series entries, 108 are direct and 88 reuse choices when no evidence qualified. The analysis includes 144 entries (78 direct and 66 reused) across the main and additional series. The scripts make no external model calls. |

Source inputs under `inputs/records/` preserve original identifiers and protocol text. Paths and hashes embedded in those records refer to the study environment. `SHA256SUMS` covers the example, analysis code, inputs, numerical results, the figure and table index, requirements and the build script. It excludes the manifest itself, documentation, figure previews and Git settings. Analysis and graphics outputs go to `generated/`, keeping supplied records intact. After an intentional local edit, `--skip-checksums` bypasses the release digest check. Statistical checks and reference comparisons still run.

</details>

## Attribution and provenance

When referring to these results, cite *Combining sparse measurements with literature evidence improves the selection of alloy processing routes* by Shihua Ma, Jiangpan Wei, Zhupan Cui, Wei Shao and Zhenggang Wu. Include the Git commit of the version you used.

The study combined processed measurements from [Borg](https://doi.org/10.6084/m9.figshare.12642953), [Wang](https://doi.org/10.5281/zenodo.18021833) and [LPBF](https://doi.org/10.5281/zenodo.6514897) with records from experimental papers and theses. See [dataset credits](data/datasets.csv) for the authors, source DOIs and attribution terms. The three collections are identified there as CC BY 4.0. We selected and harmonised records, grouped comparable routes, and derived predictions and evaluation scores. The terms of each source apply to its own material. Cite the relevant collections and individual studies when reusing the observations. Publisher PDFs, fonts and service credentials are excluded.

For Wang worksheet rows 100 and 101, 1123 K and 1173 K correspond to 849.85 °C and 899.85 °C. For Wang worksheet row 24, the study used 50 h at 750 °C following the original experimental procedure. Seven Wang series have publication links inferred from bibliographic and alloy information. The link_basis column flags these links, and locator gives the measurement records used. The targeted additional studies and exclusions are documented in [the source audit](inputs/records/independent_recipe_replay_2026-11-24_v1/source_audit.json).
