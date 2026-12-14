# Initial property models

Run python reproduce.py --full from the archive root to include the downstream comparisons. The following commands can also be run separately after installing the numerical requirements.

```sh
python code/training/refit.py --output generated/predictions.json
python code/training/refit_diagnostics.py
python code/training/refit_reference.py
```

The first command rebuilds 94 distinct fits from the inputs/training/ files encoded_inputs.json, training_rows.json, predictors.json and holdouts.json. The split audit identifies outer and inner source exclusions. Some exclusions produce identical training sets. The code checks the signatures of training and target records and compares outputs for all 2,038 fit–condition pairs. The two additional scripts check the original fitting and model-selection sets and the six reference-start series with 41 conditions. The reference fits exclude the target experimental sources and check for duplicate encoded inputs against the recorded exclusion lists. The independent comparison uses the measured values for scoring after the replay.

encoding.py contains the numerical feature transformations. Inputs are the curated pre-test fields, which were extracted from experimental records before model fitting. The software does not recover these fields by reading the published papers. The order of predicted properties is yield strength in MPa followed by elongation in percent when included. Wang uses only strength.

## Refitting the tree models on Linux

The archived predictions were generated on macOS with an Arm processor. The
precomputed decisions and the standard-library replay do not require a compiler.
For the full refit, installing the same package versions does not always ensure
identical decisions in extremely randomised trees. In the tested x86-64 Linux
wheel, differences in floating-point contraction affected split selection.

On an x86-64 Linux processor supporting fused multiply-add (FMA), with GCC
and the Python development headers installed, use the optional build below if
the default tree fit differs. From the directory containing `reproduce.py`,
in a fresh Python 3.12 environment, run

```sh
python -m pip install -r requirements.txt Cython==3.2.6
bash tools/prepare_fma.sh
PYTHONPATH="$PWD/.analysis/fma:${PYTHONPATH:-}" python -B reproduce.py --full
```

The helper compiles the installed scikit-learn 1.9.0 sources for three tree
extensions in a separate directory. It leaves the installed packages intact.
It requires no network access after dependencies are installed. Use an
absolute path if passing a different build destination to the helper.
The estimator settings, seeds, input order and validation tolerances remain
unchanged. A failure of a prediction check should be investigated before
using results from a different numerical environment.
