# Alloy process selection

Data and code for *Combining sparse measurements with literature evidence improves the selection of alloy processing routes*.

[Experimental measurements](data/conditions.csv) · [Sources and field definitions](data/README.md) · [Analysis code](code/)

## Reproduce the results

From the repository root, run `python3 reproduce.py` with Python 3.10 or later. This replays the recorded choices and verifies 24 tables using only the standard library.

To refit the models and verify all 31 tables, use a clean Python 3.12 environment.

```sh
python -m pip install -r requirements.txt
python reproduce.py --full
```

Both runs use archived language-model responses and curated literature comparisons. No API key is needed. For differences in tree fits on x86-64 Linux, see the [build instructions](code/training/prepare_fma.sh).

## Main result

Open `generated/selection_summary.csv` and filter for `cohort=main` and `dataset=All`. The initial ranking (R0), measurement feedback (R5) and feedback with literature (R11) should recover **28, 31 and 34 optima out of 43**, respectively. See `generated/selection_by_series.csv` for the individual choices.
