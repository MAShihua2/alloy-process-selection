"""Validate the regenerated tables against four source tables and 26 archived outputs.

Only this final check opens expected.zip. The models and selection rules do
not read its contents. The 14,256 grid rows are checked separately by grid.py.
"""

import argparse
import csv
import math
from pathlib import Path
from zipfile import Path as ZipPath, ZipFile

ROOT = Path(__file__).resolve().parents[2]
EXPECTED = Path(__file__).with_name("expected.zip")
GENERATED = ROOT / "generated"
FULL = {
    "main_model_choices",
    "main_model_predictions",
    "feedback_fit",
    "reference_by_series",
    "reference_summary",
    "within_series_ranking",
    "grid_selected",
}
SOURCE_TABLES = (
    "conditions.csv",
    "literature_matches.csv",
    "processing_steps.csv",
    "route_features.csv",
)


def read(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.reader(stream))


def equivalent(a, b, tolerance):
    if a == b:
        return True
    try:
        return math.isclose(float(a), float(b), rel_tol=0, abs_tol=tolerance)
    except ValueError:
        return False


def check(full, archive):
    verified = []
    sources = [ROOT / "data" / name for name in SOURCE_TABLES]
    tables = sources + list(ZipPath(archive).iterdir())
    names = {p.name for p in tables}
    if len(names) != len(tables) or not {name + ".csv" for name in FULL} <= names:
        raise ValueError("Missing or duplicate reference tables.")
    for path in sorted(tables, key=lambda file: file.name):
        if path.name.removesuffix(".csv") in FULL and not full:
            continue
        actual = GENERATED / path.name
        a, b = read(path), read(actual)
        if len(a) != len(b) or a[0] != b[0]:
            raise ValueError(f"{path.name} has different column names or row counts.")
        tolerance = (
            1e-6 if path.name in ("main_model_predictions.csv", "feedback_fit.csv") else 1e-8
        )
        for line, (expected, observed) in enumerate(zip(a[1:], b[1:], strict=True), 2):
            for field, x, y in zip(a[0], expected, observed, strict=True):
                if not equivalent(x, y, tolerance):
                    raise ValueError(
                        f"{path.name}, row {line}, {field} differs, expected {x}, found {y}"
                    )
        verified.append(path.name)
    if len(verified) != (30 if full else 23):
        raise ValueError(f"Unexpected set of tables: {verified}")
    print(
        f"Verified {len(verified)} regenerated CSV tables against the source and reference values."
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--full", action="store_true")
    args = p.parse_args()
    with ZipFile(EXPECTED) as archive:
        check(args.full, archive)
