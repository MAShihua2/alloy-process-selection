"""Rebuild all six source-resampling arrays from the seed and check the archived draws."""
import csv
import gzip
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[2]


def main():
    inputs = ROOT / "data"
    with (inputs / "analysis/first_trial_ablation.csv").open(encoding="utf-8-sig", newline="") as f:
        n_ablation = len({r["source"] for r in csv.DictReader(f)})
    out = ROOT / "generated/bootstrap"
    out.mkdir(exist_ok=True, parents=True)
    for size in sorted({6, 15, 16, n_ablation, 35, 36}):
        draws = np.random.default_rng(20261123).integers(size, size=(2000, size))
        name = f"source_indices_{size}.csv.gz"
        with gzip.open(inputs / "bootstrap" / name, "rt", encoding="ascii") as f:
            previous = np.loadtxt(f, delimiter=",", dtype=int)
        np.testing.assert_array_equal(draws, previous)
        with gzip.open(out / name, "wt", encoding="ascii", newline="") as f:
            csv.writer(f, lineterminator="\n").writerows(draws)
    print("Verified the 2,000 bootstrap samples for each set of 6, 15, 16, 27, 35 and 36 sources.")


if __name__ == "__main__":
    main()
