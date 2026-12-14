#!/usr/bin/env bash
# Prepare a private scikit-learn overlay for a Linux x86-64 CPU with FMA.
# Use only if Linux tree fits differ from the archived macOS Arm predictions.
# Requires GCC, Python 3.12 development headers and an FMA-capable processor.
# From the repository root, in the active Python 3.12 environment, run
#   python -m pip install -r requirements.txt Cython==3.2.6
#   bash code/training/prepare_fma.sh
#   PYTHONPATH="$PWD/.analysis/fma:${PYTHONPATH:-}" python reproduce.py --full
# This builds a separate copy and leaves installed packages unchanged.
set -euo pipefail
if [[ "$(uname -sm)" != "Linux x86_64" ]] || ! grep -qw fma /proc/cpuinfo; then
  echo "This optional build is only for x86-64 Linux with FMA." >&2
  exit 1
fi
dst="${1:-.analysis/fma}"
mkdir -p "$(dirname "$dst")"
if [[ -e "$dst" ]]; then
  echo "Use a new output directory. Refusing to replace $dst." >&2
  exit 1
fi
mkdir "$dst"
dst=$(cd "$dst" && pwd)
python - "$dst" <<'PY'
from pathlib import Path
from importlib.metadata import version
import shutil, sys, sklearn
if version("scikit-learn") != "1.9.0" or version("Cython") != "3.2.6":
    raise RuntimeError("Use scikit-learn 1.9.0 and Cython 3.2.6.")
src = Path(sklearn.__file__).resolve().parent
dst = Path(sys.argv[1])
if not (src / "tree/_criterion.pyx").is_file():
    raise RuntimeError("Install the scikit-learn 1.9.0 wheel with its Cython sources.")
shutil.copytree(src, dst / "sklearn", ignore=shutil.ignore_patterns("__pycache__"))
libs = src.parent / "scikit_learn.libs"
if libs.exists():
    shutil.copytree(libs, dst / libs.name)
PY
(
  export PYTHONPATH="$dst:${PYTHONPATH:-}"
  cd "$dst"
  pyinc=$(python -c 'import sysconfig; print(sysconfig.get_paths()["include"])')
  ext=$(python -c 'import sysconfig; print(sysconfig.get_config_var("EXT_SUFFIX"))')
  npinc=$(python -c 'import numpy; print(numpy.get_include())')
  for name in _criterion _splitter _utils; do
    file="sklearn/tree/$name"
    python -m cython -3 -X boundscheck=False,wraparound=False,initializedcheck=False,cdivision=True -I . "$file.pyx"
    gcc -shared -fPIC -O3 -mfma -ffp-contract=fast -I"$pyinc" -I"$npinc" \
      -o "$file$ext" "$file.c" -lm
  done
  python -c 'from sklearn.tree import _criterion; print(_criterion.__file__)'
)
printf 'Private build ready. Run from the analysis root:\nPYTHONPATH="%s:${PYTHONPATH:-}" python -B reproduce.py --full\n' "$dst"
