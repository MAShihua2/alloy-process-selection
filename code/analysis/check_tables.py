"""Compare every regenerated CSV table with the saved reference records."""
import argparse
import csv
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
REFERENCE = ROOT / "data"
GENERATED = ROOT / "generated"
FULL = {"main_model_choices", "main_model_predictions", "feedback_fit",
        "reference_by_series", "reference_summary", "within_series_ranking", "grid_selected"}
INDEX = {"datasets", "series"}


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


def check(full):
    verified = []
    for path in sorted(REFERENCE.glob("*.csv")):
        if path.stem in INDEX or (path.stem in FULL and not full):
            continue
        actual = GENERATED / path.name
        if path.stem == "series_audit":
            actual = GENERATED / "plotting_audit" / path.name
        a, b = read(path), read(actual)
        if len(a) != len(b) or a[0] != b[0]:
            raise ValueError(f"{path.name} has different column names or row counts.")
        tolerance = 1e-6 if path.stem in ("main_model_predictions", "feedback_fit") else 1e-8
        for line, (expected, observed) in enumerate(zip(a[1:], b[1:], strict=True), 2):
            for field, x, y in zip(a[0], expected, observed, strict=True):
                if not equivalent(x, y, tolerance):
                    raise ValueError(f"{path.name}, row {line}, {field} differs, expected {x}, found {y}")
        verified.append(path.name)
    if len(verified) != (27 if full else 20):
        raise ValueError(f"Unexpected set of tables: {verified}")
    print(f"Verified {len(verified)} regenerated CSV tables against data/.")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--full", action="store_true")
    check(p.parse_args().full)
