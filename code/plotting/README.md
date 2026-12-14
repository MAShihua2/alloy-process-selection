# Rebuild the figures and tables

Run these commands from the repository root in a separate Python 3.10 environment. The model fitting environment uses a different NumPy version. The graphics were checked with Python 3.10.8, Matplotlib 3.9.1, NumPy 1.26.4 and PyQt5 5.15.4 on macOS.

```sh
python -m pip install -r code/plotting/requirements.txt
python redraw.py
```

The command writes six main figures and seven supplementary figures as PDF and SVG, copies 13 LaTeX captions to `generated/figures/`, and generates ten LaTeX table fragments in `generated/tables/`. It replaces files of the same name. No TeX installation, model refitting or network connection is required after installation. Figures and tables use records supplied in the archive. The captions and tables are fragments for use in the manuscript, with citation keys and cross-references.

- Use `python redraw.py --tables-only` to generate the ten tables with the Python standard library.
- Use `python redraw.py --figures-only` for the English figures and captions.
- Add `--zh` to include a Chinese version of Fig. 1. Add `--png 600` to export raster images with Poppler's `pdftocairo`.
- The original fonts are Arial, Times New Roman and STIX Two Math. The Chinese figure also uses PingFang SC. System substitutions can change the spacing and placement of text. The font files are excluded.

## Check the records

Run the following optional checks in order. The first creates the output directory and uses only the standard library. The other commands write paired records for Figs. 2 and 3. Run without Python's `-O` option so that all checks are active.

```sh
python code/plotting/src/verify.py
python code/plotting/src/selection_pairs.py --csv generated/plotting_audit/Fig2_paired.csv
python code/plotting/src/prediction_choices.py --csv generated/plotting_audit/Fig3_choices.csv
```

The first command reconstructs 43 series from the roster, archived choices, fit audit and scored trajectories. It compares the result with `data/series_audit.csv` and saves the audit and the LPBF/09 example under `generated/plotting_audit/`.

The Fig. 2 file contains all 43 series. Panel c displays the 14 series with different second choices. The paired estimates use all series and 2,000 resamples of the 36 publication sources, with seed 20261123. Panels d and e use all 43 series for the eight numerical rules. The four language-model rows are restricted to Borg and LPBF (30 series), with dashes for Wang and the 43-series aggregate. The Fig. 3 file compares initial and feedback predictions in the 32 series with at least two remaining routes. Its counts are checked against the lower part of Table S7.

## Locate the inputs

| Contents | Source |
| --- | --- |
| Measurements, trial order, trajectories and derived records | `inputs/records/` and `inputs/plots/` |
| Shared colors, fonts and vector export | `code/plotting/src/nc_style.py` |
| Figs. 1 and S6 | `code/plotting/src/workflows.py` |
| Figs. 2 and 3 | `code/plotting/src/overview.py` |
| Fig. 4 | `code/plotting/src/first_trial.py` |
| Figs. 5 and 6 | `code/plotting/src/case_panels.py` |
| Figs. S1–S5 and S7 | `code/plotting/src/draw_supp.py` |
| Figure captions | `inputs/captions/` |
| Table 1 and Tables S1–S8 display values, LaTeX markup and layout | `inputs/tables/` |
| Table S9 | `data/robustness_summary.csv`, `data/robustness_paired.csv`, `inputs/tables/tableS9.tex` |

Table S9 is regenerated from unrounded source-level comparisons and checked against the display values in `inputs/tables/tableS9.csv`. The drawing script also checks Tables S1, S2, S6 and S7 against the archived metrics. The four cohorts share the same recorded trial choices. Fig. S3 shows 18 groups whose publication sources were absent from both early fitting and model selection.

The five routes in Fig. 1 illustrate the procedure. The Ti–6Al–4V case in Fig. 5 contains six actual routes. The label Wang corresponds to Zenodo in the archived identifiers. The table CSV files preserve manuscript rounding. Use the numerical records for further analysis. The graphics script checks all input digests listed in `code/plotting/checksums.json` before drawing.
