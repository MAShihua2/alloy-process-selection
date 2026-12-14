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
| How did the 12 rules compare? | [Summary](data/selection_summary.csv), [536 series-by-rule records](data/selection_by_series.csv) |
| Which second choices changed? | [Three main rules](data/main_comparison.csv), [Fig. 2 pairs](data/Fig2_paired.csv), [Fig. 3 and Table S7](data/Fig3_choices.csv) |
| Which studies supported literature updates? | [Contrasts and locators](data/literature_matches.csv), [HIP rankings](data/hip_rankings.csv) |
| Which records support the intervals? | [Fig. 2](data/Fig2_intervals.csv), [other paired intervals](data/paired_intervals.csv) |
| What happened in the six additional series? | [Candidate rankings](data/independent_rankings.csv), [paired comparisons](data/independent_pairs.csv) |
| How much did the data overlap with early model development? | [Condition identifiers and outcomes](data/robustness_overlap.csv), [series and source membership](data/robustness_series.csv) |
| How sensitive were the results to overlap and to Borg/05? | [Table S9 outcomes](data/robustness_summary.csv), [paired differences and intervals](data/robustness_paired.csv) |
| What changes under alternative assumptions? | [Scoring references](data/reference_summary.csv), [sensitivity analyses](data/sensitivity_checks.csv), [retrospective tuning](data/grid_selected.csv) |

Use the series and condition identifiers together. Archived IDs beginning with Zenodo/ correspond to Wang/ in the paper. The file route_features.csv contains both names. The source address and locator identify the original study or collection record. A blank elongation in Wang indicates that the task used strength alone.

## Main evaluation

The main evaluation covered 43 series from 36 publication sources. In each series, we chose the lowest measured score as the start and used the same first trial for all rules. Each series received equal weight. A hit means that the best measured score retained after the two trials equalled the series maximum. Mean cumulative gain is the change from the starting score.

| Rule | Hits | Hit rate | Mean gain in points |
| --- | ---: | ---: | ---: |
| Initial ranking (R0) | 28/43 | 65.12% | 42.00 |
| Measurement feedback (R5) | 31/43 | 72.09% | 45.96 |
| Measurement feedback and matched literature (R11) | 34/43 | 79.07% | 46.34 |

The mean gain over R0 was 3.96 points for feedback alone. Adding literature to feedback contributed another 0.38 points across all 43 series. Only five series matched published comparisons. Relative to R5, four second choices changed and three retained scores increased. The results offer limited evidence about the incremental value of literature in a new series.

**Data overlap.** The original fitting data shared 124 condition identifiers and outcomes with the 254 main records. Each refit excluded the target source, related publications and equivalent inputs. The validation set used for early model selection shared 39 of its 48 records with 21 main series by identifier and outcome. Inputs matched for 38. In Wang/01 the final annealing time was corrected from 50 min to 50 h. At the source level, 25 series overlapped with early fitting, including 22 that also overlapped with early model selection.

**Sensitivity of R11 relative to R0.** Eighteen series from 16 sources (91 conditions) had no source overlap with early fitting or model selection. The R0, R5 and R11 rules recovered 12, 14 and 15 optima in this subset, with mean gains of 44.67, 52.46 and 52.81 points. Borg/05 belonged to this subset and contributed 86.23 of the 186.83 net points gained across the full evaluation (46.2%). We repeated the scoring with fixed choices. Parentheses give 95% percentile intervals from 2,000 paired resamples of publication sources. Differences use unrounded scores.

| Selection of series | Series | Sources | Hit difference in percentage points | Mean gain difference in points |
| --- | ---: | ---: | ---: | ---: |
| All main series | 43 | 36 | 13.95 (2.33 to 26.67) | 4.34 (1.00 to 9.44) |
| No early source overlap | 18 | 16 | 16.67 (−5.88 to 38.89) | 8.14 (0.74 to 19.30) |
| Excluding Borg/05 | 42 | 35 | 11.90 (0.00 to 23.81) | 2.40 (0.71 to 4.48) |
| Both restrictions | 17 | 15 | 11.76 (−11.76 to 33.33) | 3.54 (−0.21 to 8.18) |

Both intervals include zero when the two restrictions apply together. The literature-matching criteria were developed retrospectively, including on the 18 series without early source overlap.

**Scope of comparisons.** Eight numerical rules cover all 43 series. The four language-model settings cover 30 main series (8 Borg and 22 LPBF). We excluded all 13 Wang series because correcting the Wang/02 temperatures changed predictor inputs and the Wang/13 first trial. The [record corrections](docs/record_corrections.md) explain the archived prompts, physical strain rates, sensitivity to their encoding and publication locations.

We chose starting conditions for the six additional series from the measured routes in the original studies (four as-built, one solution-treated and one cold-rolled). All 12 rules cover these series. None had eligible literature matches. Feedback found four optima, compared with three under historical within-series ranking. The full 10.55-point mean difference came from the CrCoNi–AlTi series.

## Reviewed source records

The [source notes](docs/record_corrections.md) document the orientations of LPBF/14, LPBF/15 and LPBF/17 and the room-temperature test for 17-4 PH on the EOS M280. The [temperature audit](docs/temperature_correction.md) traces the Wang/02 corrections through the model inputs. For AlSi10Mg on the SLM500 we started from the as-built condition. The original paper used T6B as its benchmark.

To check the influence of the strain-rate encoding with the analysis dependencies installed, run `python code/analysis/check_rate_scale.py`. The original prompts remain archived. Four of the 30 eligible main series used a scaled rate in those prompts. Excluding them gives 20/26 hits for R11 and 18/26 for the language model supplied with measurements and literature.

## Run the analysis

Run the commands from the repository root. Use a writable location and run Python without optimisation. Example commands use macOS or Linux. On Windows use the Python executable under the corresponding virtual environment's Scripts directory.

**1. Verify and rescore.** Python 3.10 or later suffices. The first command verifies the distributed files. The second includes that check, reconstructs literature matches from curated observations, scores recorded selections, computes paired intervals, verifies the prediction comparisons and checks 24 regenerated CSV tables. It uses only the Python standard library.

```sh
python reproduce.py --check-only
python reproduce.py
```

**2. Refit and replay.** The reviewed package was tested with CPython 3.12.13 on macOS. The pinned package versions are in requirements.txt. Installation may require network access. The analysis runs offline.

```sh
python3.12 -m venv .analysis
.analysis/bin/python -m pip install -r requirements.txt
.analysis/bin/python reproduce.py --full
```

For full refits on x86-64 Linux with fused multiply-add support, see [Linux x86-64 tree refit](docs/numerical_environment.md). If the tree predictions differ, install GCC, Python development headers and Cython 3.2.6, then run the following commands in the activated Python 3.12 environment.

```sh
python -m pip install Cython==3.2.6
bash tools/prepare_fma.sh
PYTHONPATH="$PWD/.analysis/fma:${PYTHONPATH:-}" python -B reproduce.py --full
```

Full mode checks 31 regenerated CSV tables in total and verifies the main parameter grid separately. The computations include 94 initial fits, 37 feedback fits, the within-series comparator, 168 remaining main candidates, 307 paired property observations, 82 property predictions for the additional series, the alternative scoring references and all 14,256 main-grid configurations. Successful runs end with “All requested checks passed.” A nonzero exit code indicates a failed check. See [the verification log](docs/verification.txt) for the tested run.

**3. Regenerate figures and tables.** Plotting uses a separate Python environment because the NumPy requirements differ. A TeX installation is unnecessary for generating the figure files and table fragments.

```sh
python3.10 -m venv .graphics
.graphics/bin/python -m pip install -r code/plotting/requirements.txt
.graphics/bin/python redraw.py
```

The script writes 13 PDF and SVG pairs and their captions to generated/figures/ and ten editable LaTeX fragments to generated/tables/. Use `python redraw.py --tables-only` to generate only the tables with the standard library. The table inputs preserve the paper's display precision. For numerical work use data/. See [graphics instructions](code/plotting/README.md) for fonts, optional output formats and individual checks.

## What is fixed and what is recomputed?

| Analysis | Scope and limits |
| --- | --- |
| [Initial predictors](code/training/README.md) and [feedback models](code/feedback_fit/README.md) | Use curated predictors, historical measurements, source exclusions and the reported hyperparameters. Initial feature extraction from publications and original model selection are upstream steps. |
| [Literature matching](code/matching/README.md) | Applies the final rules to the curated comparisons. Literature discovery, transcription and related-source identification were manual. The matching criteria were developed retrospectively. |
| [Model decisions](code/model/README.md) | Recalculates the main numerical rules and checks them against saved choices. The within-series comparator is refitted separately for all 49 series. The six additional series use the saved feedback parameters. Evaluation scores are calculated from the recorded choices after comparison. |
| [Scoring checks](code/methods_checks/README.md) and tuning | Repeats the main grid using fixed predictions, models, starting routes, first trials and matches. The LPBF nested tuning and transfer comparisons use saved decisions. No new tuning is performed on the six additional series. |
| Language-model comparisons | Uses archived prompts, inputs, anonymised route mappings and choices. Of 196 rule–series entries, 108 are direct and 88 reuse choices when no evidence qualified. The analysis includes 144 entries (78 direct and 66 reused) across the main and additional series. The scripts make no external model calls. |

Source inputs under inputs/records/ preserve original identifiers and protocol text. Paths and hashes embedded in those records refer to the study environment. SHA256SUMS covers code, inputs, numerical results, the figure and table index, requirements and the build script. It excludes the manifest itself, documentation and Git settings. Analysis and graphics outputs go to generated/, keeping supplied records intact. After an intentional local edit, `--skip-checksums` bypasses the release digest check. Statistical checks and reference comparisons still run.

## Attribution and provenance

When referring to these results, cite *Combining sparse measurements with literature evidence improves the selection of alloy processing routes* by Shihua Ma, Jiangpan Wei, Zhupan Cui, Wei Shao and Zhenggang Wu. Include the Git commit of the version you used.

The study combined processed measurements from [Borg](https://doi.org/10.6084/m9.figshare.12642953), [Wang](https://doi.org/10.5281/zenodo.18021833) and [LPBF](https://doi.org/10.5281/zenodo.6514897) with records from experimental papers and theses. See [dataset credits](data/datasets.csv) for the authors, source DOIs and attribution terms. The three collections are identified there as CC BY 4.0. We selected and harmonised records, grouped comparable routes, and derived predictions and evaluation scores. The terms of each source apply to its own material. Cite the relevant collections and individual studies when reusing the observations. Publisher PDFs, fonts and service credentials are excluded.

For Wang worksheet rows 100 and 101, 1123 K and 1173 K correspond to 849.85 °C and 899.85 °C. For Wang worksheet row 24, the study used 50 h at 750 °C following the original experimental procedure. Seven Wang series have publication links inferred from bibliographic and alloy information. The link_basis column flags these links, and locator gives the measurement records used. The targeted additional studies and exclusions are documented in [the source audit](inputs/records/independent_recipe_replay_2026-11-24_v1/source_audit.json).
