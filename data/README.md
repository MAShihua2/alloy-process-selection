# Experimental data

[Measurements](conditions.csv) cover 254 processing routes in 43 main series and 41 routes in six additional series. These records were compiled from published experiments. [Series](series.csv) gives the original publication and source location for each series. [Datasets](datasets.csv) lists the collection DOIs, licences and attribution terms.

- Join measurements, [route features](route_features.csv) and [processing steps](processing_steps.csv) on `series` and `condition`. Keep routes without recorded steps. Blank cells indicate missing or inapplicable values.
- Yield strength is in MPa and fracture elongation in percent. Wang uses strength alone. The archived series prefix `Zenodo/` corresponds to `Wang/` in the paper. Borg/02 and Wang/02 share three strength measurements and one resampling source.
- In [literature comparisons](literature_matches.csv), `delta` is the right value minus the left value. A blank difference with a sign gives directional evidence only.

## Sources and units

See the [source notes](../docs/data_provenance.md) for the Wang/02 heat treatments, Wang/04 elemental fractions, specimen orientations and tensile strain rates. The [bibliography](references.bib) covers the paper and Supplementary Information.

The physical tables include 41 strain rates in s⁻¹. Of these, 22 are converted from scaled features and 19 come directly from the cited procedures. The 19 additional rates and 13 rolling-direction labels serve as specimen metadata. The four LPBF/21 rates remain blank. The full run checks the effect of rescaling the model inputs.

## Reproduction inputs

[Model inputs](training/), [process histories](routes.json) and [trial records](records/) support refitting and replay. The [analysis inputs](analysis/) include the [three sets of second choices for Table S2](analysis/s2_choices.csv). The full run independently checks each choice against the parameter grid.

[Evaluation features](training/encoded_inputs.json) define the inputs used for prediction. [Early fitting features](training/early_features.json) and [model-selection records](training/validation_rows.json) allow condition-level comparisons in `generated/robustness_overlap.csv`. The [source notes](../docs/data_provenance.md#evaluation-inputs-and-overlap) explain how matching records and matching features are counted.

Paths in archived JSON provenance fields refer to the original analysis. The reproduction scripts use the files in this repository. In particular, `inputs/training` corresponds to [training](training/) here.
