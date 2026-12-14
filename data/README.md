# Experimental data

[Measurements](conditions.csv) cover 254 processing routes in 43 main series and 41 routes in six additional series. These records were compiled from published experiments. [Series](series.csv) gives the original publication and source location for each series. [Datasets](datasets.csv) lists the collection DOIs, licences and attribution terms.

- Join measurements, [route features](route_features.csv) and [processing steps](processing_steps.csv) on `series` and `condition`. Keep routes without recorded steps. Blank cells indicate missing or inapplicable values.
- Yield strength is in MPa and fracture elongation in percent. Wang uses strength alone. The archived series prefix `Zenodo/` corresponds to `Wang/` in the paper. Borg/02 and Wang/02 share three strength measurements and one resampling source.
- In [literature comparisons](literature_matches.csv), `delta` is the right value minus the left value. A blank difference with a sign gives directional evidence only.

## Reproduction inputs

The [model inputs](training/), [process histories](routes.json) and [trial records](records/) support refitting and replay. The language-model comparisons use archived choices for Borg and LPBF. They exclude Wang because the original prompts predate the temperature correction. Historical references to `inputs/training` point to [training](training/) here.

Wang/02 temperatures of 1123 and 1173 K in [Liu et al., Table 3](https://doi.org/10.1016/j.actamat.2016.06.063) correspond to 849.85 and 899.85 °C. The [unit conversion](../code/condition_units.py) restores physical strain rates in s⁻¹ for 22 records. Four unverified rates in LPBF/21 remain blank. The full run checks the effect of rescaling on predictions.
