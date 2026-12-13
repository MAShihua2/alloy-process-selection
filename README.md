# Combining sparse measurements with literature evidence improves the selection of alloy processing routes

Source data and Python code for the paper and its Supplementary Information.

This study tests how to choose a processing route for a fixed alloy composition when only two additional trials are available. The repository includes 254 conditions in 43 main series and 41 conditions in six additional series.

[中文使用说明](README_zh.md) · [Data dictionary](DATA_DICTIONARY.md) · [Figure and table index](display_index.csv)

## Quick start

Clone this repository or download and extract the ZIP file. In the repository root, run the following command with Python 3.10 or later. No third-party packages or API keys are needed for this check.

```sh
python3 reproduce.py
```

The final line should report “All requested checks passed.” Results go to `generated/`. See [Run the analysis](#run-the-analysis) for model refitting and figure generation. For the data behind individual figures, start with the [figure and table index](display_index.csv).

## Find a result

| Question | Start here |
| --- | --- |
| What was made and measured? | [All 295 route records](data/conditions.csv), [material, build and test fields](data/route_features.csv), [ordered operations](data/processing_steps.csv) |
| Where did a measurement come from? | [49 series and source locators](data/series.csv), [original collections](data/datasets.csv) |
| How did the 12 rules compare? | [Summary](data/selection_summary.csv), [588 series-by-rule records](data/selection_by_series.csv) |
| Which second choices changed? | [Three main rules](data/main_comparison.csv), [Fig. 2 pairs](data/Fig2_paired.csv), [Fig. 3 and Table S7](data/Fig3_choices.csv) |
| Which studies supported literature updates? | [Contrasts and locators](data/literature_matches.csv), [HIP rankings](data/hip_rankings.csv) |
| Which records support the intervals? | [Fig. 2](data/Fig2_intervals.csv), [other paired intervals](data/paired_intervals.csv) |
| What happened from the six published reference routes? | [Candidate rankings](data/independent_rankings.csv), [paired comparisons](data/independent_pairs.csv) |
| What changes under alternative assumptions? | [Scoring references](data/reference_summary.csv), [sensitivity analyses](data/sensitivity_checks.csv), [retrospective tuning](data/grid_selected.csv) |

Use the series and condition identifiers together. Archived IDs beginning with Zenodo/ correspond to Wang/ in the paper. The file route_features.csv contains both names. The source address and locator identify the original study or collection record. A blank elongation in Wang indicates that the task used strength alone.

## Main evaluation

All selection rules started at the lowest measured score within each of 43 series and shared the first trial. Each series received equal weight. A hit means the best measured score retained after the two trials equalled the maximum for that series. Mean gain is the change from the starting score.

| Rule | Hits | Hit rate | Mean gain in points |
| --- | ---: | ---: | ---: |
| Initial ranking (R0) | 29/43 | 67.44% | 42.47 |
| Measurement feedback (R5) | 32/43 | 74.42% | 46.76 |
| Measurement feedback and literature (R11) | 35/43 | 81.40% | 47.14 |

The R11–R0 paired difference was 4.67 points, with a 95% source-bootstrap interval of 1.08 to 9.71. The hit-rate difference was 13.95 percentage points, with an interval of 2.33 to 26.00. All differences use unrounded scores. Only five series matched published comparisons. Four second choices changed relative to R5, and three retained scores increased.

The six additional series started from the reference routes defined by their original studies. They had no eligible literature matches. Feedback found four optima, compared with three under historical within-series ranking. The full 10.55-point mean difference came from the CrCoNi–AlTi series.

## Run the analysis

Run the commands from the repository root. Use a writable location and run Python without optimisation. Example commands use macOS or Linux. On Windows use the Python executable under the corresponding virtual environment's Scripts directory.

**1. Verify and rescore.** Python 3.10 or later suffices. The first command verifies the distributed files. The second includes that check, reconstructs literature matches from curated observations, scores recorded selections, computes paired intervals, verifies the prediction comparisons and checks 20 regenerated CSV tables. It uses only the Python standard library.

```sh
python reproduce.py --check-only
python reproduce.py
```

**2. Refit and replay.** The tested numerical environment is CPython 3.12.12 on macOS. The pinned package versions are in requirements.txt. Installation may require network access. The analysis runs offline.

```sh
python3.12 -m venv .analysis
.analysis/bin/python -m pip install -r requirements.txt
.analysis/bin/python reproduce.py --full
```

This mode checks 27 regenerated CSV tables in total and verifies the main parameter grid separately. The computations include 94 initial fits, 37 feedback fits, the within-series comparator, 168 remaining main candidates, 307 paired property observations, 82 property predictions for the additional series, the alternative scoring references and all 14,256 main-grid configurations. Successful runs end with “All requested checks passed.” A nonzero exit code indicates a failed check. See [the verification log](docs/verification.txt) for the tested run.

**3. Regenerate figures and tables.** Plotting uses a separate Python 3.10 environment because the NumPy requirements differ. A TeX installation is unnecessary for generating the figure files and table fragments.

```sh
python3.10 -m venv .graphics
.graphics/bin/python -m pip install -r code/plotting/requirements.txt
.graphics/bin/python redraw.py
```

The script writes 13 PDF and SVG pairs and their captions to generated/figures/ and nine editable LaTeX fragments to generated/tables/. Use `python redraw.py --tables-only` to generate only the tables with the standard library. The table inputs preserve the paper's display precision. For numerical work use data/. See [graphics instructions](code/plotting/README.md) for fonts, optional output formats and individual checks.

## What is fixed and what is recomputed?

| Analysis | Scope and limits |
| --- | --- |
| [Initial predictors](code/training/README.md) and [feedback models](code/feedback_fit/README.md) | Use curated predictors, historical measurements, source exclusions and the reported hyperparameters. Initial feature extraction from publications and original model selection are upstream steps. |
| [Literature matching](code/matching/README.md) | Applies the final rules to the curated comparisons. Literature discovery, transcription and related-source identification were manual. The matching criteria were developed retrospectively. |
| [Model decisions](code/model/README.md) | Recalculates the main numerical rules and checks them against saved choices. The within-series comparator is refitted separately for all 49 series. The six additional series use the saved feedback parameters. Evaluation scores are calculated from the recorded choices after comparison. |
| [Scoring checks](code/methods_checks/README.md) and tuning | Repeats the main grid using fixed predictions, models, starting routes, first trials and matches. The LPBF nested tuning and transfer comparisons use saved decisions. No new tuning is performed on the six additional series. |
| Language-model comparisons | Uses archived prompts, inputs, anonymised route mappings and choices. Of 196 rule–series entries, 108 are direct and 88 reuse choices when no evidence qualified. The scripts make no external model calls. |

Source inputs under inputs/records/ preserve original identifiers and protocol text. Paths and hashes embedded in those records refer to the study environment. The SHA256SUMS manifest covers the analysis scripts, input files, numerical results, requirements and display index. Documentation and Git settings can be edited without breaking the analysis checks. All reruns write to generated/, keeping supplied records intact. After an intentional local edit, `--skip-checksums` bypasses the release digest check. Statistical checks and reference comparisons still run.

## Attribution and provenance

When referring to these results, cite *Combining sparse measurements with literature evidence improves the selection of alloy processing routes* by Shihua Ma, Jiangpan Wei, Zhupan Cui, Wei Shao and Zhenggang Wu. Include the Git commit of the version you used.

The study combined processed measurements from [Borg](https://doi.org/10.6084/m9.figshare.12642953), [Wang](https://doi.org/10.5281/zenodo.18021833) and [LPBF](https://doi.org/10.5281/zenodo.6514897) with records from experimental papers and theses. See [dataset credits](data/datasets.csv) for the authors, source DOIs and attribution terms. The three collections are identified there as CC BY 4.0. We selected and harmonised records, grouped comparable routes, and derived predictions and evaluation scores. The terms of each source apply to its own material. Cite the relevant collections and individual studies when reusing the observations. Publisher PDFs, fonts and service credentials are excluded.

For Wang worksheet row 24, the study used 50 h at 750 °C following the original experimental procedure. Seven Wang series have publication links inferred from bibliographic and alloy information. The link_basis column flags these links, and locator gives the measurement records used. The targeted additional studies and exclusions are documented in [the source audit](inputs/records/independent_recipe_replay_2026-11-24_v1/source_audit.json).
