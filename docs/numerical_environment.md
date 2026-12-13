# Refitting the tree models on Linux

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
