"""Refit the 37 feedback models from source-isolated historical predictions."""

import argparse
import csv
from dataclasses import dataclass
import json
from pathlib import Path
import sys

import numpy as np
from threadpoolctl import threadpool_limits

HERE = Path(__file__).resolve().parents[2] / "inputs/feedback_fit"
ROOT = HERE.parent
MAIN = ROOT / "records" / "recipe_selection_shortfalls_2026-11-24_v1"
ROSTER = ROOT / "records" / "process_recipe_groups_2026-11-24_v1" / "roster.json"
sys.path.insert(0, str(ROOT.parent / "code"))
from model.decision_process_features import process_embedding
from model.recipe_shortfall_selection import fit_covariance
from model.selection import fit_ridge


@dataclass(frozen=True)
class Recipe:
    process: dict


@dataclass(frozen=True)
class Series:
    source: str
    ids: tuple
    recipes: tuple
    measured: np.ndarray
    baseline: np.ndarray


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def require(condition, label):
    if not condition:
        raise ValueError(label)


def load_predictions():
    """Rejoin the inner and outer predictions by baseline fit ID and route ID."""
    records = read(HERE / "cross_predictions.json")
    for plan in read(MAIN / "choices_before_scoring.json").values():
        fit = records.setdefault(plan["prediction_fit"], {})
        for sid, values in plan["baseline_predictions"].items():
            require(sid not in fit, f"Repeated prediction for {sid}")
            fit[sid] = values
    return records


def input_data():
    readings = {}
    for group in read(ROSTER)["groups"]:
        for row in group["states"]:
            sid = row["state_id"]
            require(sid not in readings, f"Repeated route {sid}")
            readings[sid] = [row["yield_strength_mpa"]]
            if group["dataset"] != "Zenodo":
                readings[sid].append(row["fracture_elongation_pct"])
    descriptors = read(ROOT / "model" / "physical_descriptors.json")
    require(len(readings) == 254 and readings.keys() == descriptors.keys(), "Route identifiers")
    recipes = {key: Recipe(process_embedding(feats)) for key, feats in descriptors.items()}
    return readings, recipes


def training_data(fold, entry, fits, readings, recipes, predictions):
    """Assemble historical groups in the archived source and condition order."""
    dataset = fold.split("/")[0]
    held = entry["held_source"]
    require(held == entry["test"]["source"], f"{fold}: held-out source")
    target = {sid for ids in entry["test"]["groups"].values() for sid in ids}
    seen = set()
    training = []
    for block in entry["response_training"]:
        source = block["source"]
        excluded = {held, source}
        fit_id = block["baseline_fit"]
        fit = fits[fit_id]
        train_ids = set(fit["train_states"] + fit["auxiliary_states"])
        require(fit["dataset"] == dataset, f"{fold}: incorrect dataset for {fit_id}")
        require(held != source and excluded == set(block["excluded"]), f"{fold}: exclusions")
        require(excluded.isdisjoint(fit["source_groups"]), f"{fold}: source in baseline fit")
        for group, ids in block["groups"].items():
            ids = tuple(ids)
            require(len(ids) >= 2 and len(set(ids)) == len(ids), f"{fold}: group {group}")
            require(seen.isdisjoint(ids) and target.isdisjoint(ids), f"{fold}: overlap in {group}")
            require(train_ids.isdisjoint(target.union(ids)), f"{fold}: route in baseline fit")
            seen.update(ids)
            y = np.asarray([readings[sid] for sid in ids], dtype=float)
            prior = np.asarray([predictions[fit_id][sid] for sid in ids], dtype=float)
            require(y.shape == prior.shape and np.isfinite(y).all() and np.isfinite(prior).all(),
                    f"{fold}: input arrays for {group}")
            training.append(Series(source, ids, tuple(recipes[sid] for sid in ids), y, prior))
    return training


def refit(training, held):
    width = training[0].measured.shape[1]
    ridge = fit_ridge(training, width)
    cov = fit_covariance(training)
    return {
        "held_source": held,
        "ridge": ridge,
        "kernel_length": cov.length,
        "covariance_components": cov.components.tolist(),
        "measurement_covariance": cov.noise.tolist(),
    }


def compare(fold, actual, expected):
    """Check all coefficients and covariance parameters, including the feature labels."""
    ridge = actual["ridge"]
    original = expected["ridge"]
    require(actual["held_source"] == expected["held_source"], f"{fold}: target")
    for key in ("training_sources", "directed_pairs"):
        require(ridge[key] == original[key], f"{fold}: {key}")
    labels = sorted(ridge["coefficients"])
    require(labels == sorted(original["coefficients"]), f"{fold}: feature inventory")
    errors = {}
    for name, values, reference in [
        ("coefficients", [ridge["coefficients"][k] for k in labels],
         [original["coefficients"][k] for k in labels]),
        ("max_distance", ridge["max_distance"], original["max_distance"]),
        *((k, actual[k], expected[k]) for k in
          ("kernel_length", "covariance_components", "measurement_covariance")),
    ]:
        # Sparse LSQR coefficients can differ slightly across numerical backends.
        atol = 1e-6 if name == "coefficients" else 1e-8
        np.testing.assert_allclose(values, reference, rtol=1e-8, atol=atol, equal_nan=False,
                                   err_msg=f"{fold}: {name}")
        errors[name] = float(np.max(np.abs(np.asarray(values) - np.asarray(reference))))
    return errors


def run(predictions, output):
    audit = read(MAIN / "fit_audit.json")
    folds = audit["response_folds"]
    original = read(MAIN / "response_models.json")
    require(len(folds) == 37 and folds.keys() == original.keys(), "Feedback fold identifiers")
    readings, recipes = input_data()
    models, rows = {}, []
    with threadpool_limits(limits=1):
        for fold, entry in folds.items():
            data = training_data(fold, entry, audit["baseline_fits"], readings, recipes, predictions)
            model = refit(data, entry["held_source"])
            errors = compare(fold, model, original[fold])
            models[fold] = model
            rows.append({
                "fold": fold, "held_source": entry["held_source"],
                "training_sources": len(model["ridge"]["training_sources"]),
                "training_series": len(data), "training_routes": sum(len(s.ids) for s in data),
                "directed_pairs": model["ridge"]["directed_pairs"],
                **{f"max_abs_error_{key}": value for key, value in errors.items()},
            })
    output.mkdir(parents=True, exist_ok=True)
    with (output / "feedback_fit.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0])
        writer.writeheader()
        writer.writerows(rows)
    (output / "response_models.json").write_text(
        json.dumps(models, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    print(f"Feedback model checks passed for {len(models)} folds across "
          f"{len({r['held_source'] for r in rows})} sources.")
    for item in ("coefficients", "covariance_components"):
        largest = max(row["max_abs_error_" + item] for row in rows)
        print(f"  Largest absolute difference in {item}: {largest:.3g}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--predictions", type=Path,
                        help="Use a full set of refitted predictions keyed by fit ID and route ID.")
    args = parser.parse_args()
    run(read(args.predictions) if args.predictions else load_predictions(), ROOT.parent / "generated")
