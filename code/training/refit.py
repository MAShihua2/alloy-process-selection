"""Rebuild the initial predictions from pre-test numerical inputs only."""
from collections import Counter, defaultdict
from hashlib import sha256
import argparse
import csv
import json
from pathlib import Path

import numpy as np
from sklearn.ensemble import ExtraTreesRegressor
from sklearn.linear_model import Ridge
from threadpoolctl import threadpool_limits

if __package__:
    from . import encoding
else:
    import encoding

HERE = Path(__file__).resolve().parents[2] / "inputs/training"
ORIGINAL = HERE.parent / "records" / "recipe_selection_shortfalls_2026-11-24_v1"


def read(name):
    return json.loads((HERE / name).read_text(encoding="utf-8"))


def signature(row):
    fields = encoding.semantic(row)[0] | {k: v for k, v in row.items() if k.startswith(("grade/", "family/"))}
    facts = sorted((k, round(float(v), 12)) for k, v in fields.items() if v != 0)
    return sha256(json.dumps(facts, ensure_ascii=False).encode()).hexdigest()


def source_weights(rows):
    """Equal mass per source, then task, then condition. Mean weight is one."""
    counts = Counter(r["task_id"] for r in rows)
    tasks = defaultdict(set)
    for r in rows:
        tasks[r["source_component"]].add(r["task_id"])
    return np.array([len(rows) / (len(tasks) * len(tasks[r["source_component"]]) * counts[r["task_id"]])
                     for r in rows])


def design(block, train, targets):
    """Learn the schema, numeric medians and varying columns using the fitting rows."""
    if block == "physical":
        names, numeric = encoding.schema(block)
        facts = [encoding.physical(r)[0] for r in train + targets]
    else:
        names, numeric = encoding.block_schema(block, train)
        facts = [encoding.block_facts(r, block)[0] for r in train + targets]
    positions = {k: j for j, k in enumerate(names)}
    matrix = np.zeros((len(facts), len(names)))
    matrix[:, [positions[k] for k in numeric]] = np.nan
    for i, row in enumerate(facts):
        for name, value in row.items():
            if name in positions:
                matrix[i, positions[name]] = value
    n = len(train)
    for j in (positions[k] for k in numeric):
        col = matrix[:n, j]
        known = col[np.isfinite(col)]
        matrix[np.isnan(matrix[:, j]), j] = np.median(known) if len(known) else 0.
    active = np.flatnonzero(np.ptp(matrix[:n], axis=0) > 1e-12)
    return [names[j] for j in active], matrix[:, active]


def predict_two(dataset, train, rows, targets, heads):
    weights = source_weights(rows)
    n = len(train)
    y = np.asarray([r["measurements"] for r in rows])
    _, base = design("physical", train, targets)
    predictions = []
    for j, head in enumerate(heads[dataset]):
        block = head["view"].removeprefix("physical").lstrip("_")
        matrix = np.column_stack((base, design(block, train, targets)[1])) if block else base
        if head["model"] == "ridge":
            mean = np.average(matrix[:n], axis=0, weights=weights)
            sd = np.sqrt(np.average((matrix[:n] - mean)**2, axis=0, weights=weights))
            scale = np.where(sd > 10*np.finfo(float).eps*np.maximum(1., np.abs(mean)), sd, 1.)
            matrix = (matrix - mean) / scale
            estimator = Ridge(**head["parameters"])
        elif head["model"] == "extra_trees":
            estimator = ExtraTreesRegressor(**head["parameters"])
        else:
            raise ValueError("Unknown predictor")
        estimator.fit(matrix[:n], y[:, j], sample_weight=weights)
        predictions.append(estimator.predict(matrix[n:]))
    return np.column_stack(predictions)


def predict_wang(train, rows, targets, extras, aux_rows, tracks, spec):
    """Use the fixed 25-column model with conditional auxiliary training."""
    names, matrix = design("physical", train, extras + targets)
    features = train + extras + targets
    x = np.column_stack([
        [r.get(name, 0.) for r in features] if name.startswith("element/") else
        matrix[:, names.index(name)] if name in names else np.zeros(len(features))
        for name in spec["columns"]
    ])
    n, m = len(train), len(train) + len(extras)
    y = np.array([r["measurements"][0] for r in rows + aux_rows])
    standard = ExtraTreesRegressor(**spec["heads"]["no_aux"]).fit(x[:n], y[:n])
    prediction = standard.predict(x[m:])
    if extras:
        weights = np.r_[np.ones(n), np.full(len(extras), spec["auxiliary_weight"])]
        augmented = ExtraTreesRegressor(**spec["heads"]["plus_six"]).fit(x[:m], y[:m], sample_weight=weights)
        compositions = [{k: round(v, 12) for k, v in row.items() if k.startswith("element/") and round(v, 12)}
                        for row in targets]
        use = [c == spec["routes"][t] for c, t in zip(compositions, tracks, strict=True)]
        prediction = np.where(use, augmented.predict(x[m:]), prediction)
    return prediction.reshape(-1, 1)


def split_rows(pools, holdouts, audit, outer_only):
    """Reconstruct the exclusion sets independently, then check the archived audit."""
    fits, requested = {}, defaultdict(set)
    for fold in audit["response_folds"].values():
        tests = [fold["test"]]
        if not outer_only:
            tests += fold["response_training"]
        for trial in tests:
            fid = trial["baseline_fit"]
            dataset = fid.split("/")[0]
            excluded = {trial["source"], fold["held_source"]}
            if set(trial["excluded"]) != excluded:
                raise ValueError(f"Wrong excluded sources in {fid}")
            signatures = holdouts["excluded_signatures"][dataset]
            blocked = set().union(*(signatures[s] for s in excluded))

            def eligible(pool):
                return [r for r in pool if r["source_component"] not in excluded and r["signature"] not in blocked]

            rows = eligible(pools[dataset])
            aux = eligible(pools["auxiliary"]) if dataset == "Zenodo" else []
            archived = audit["baseline_fits"][fid]
            if ([r["state_id"] for r in rows] != archived["train_states"] or
                    [r["state_id"] for r in aux] != archived["auxiliary_states"]):
                raise ValueError(f"Original fit membership differs for {fid}")
            fits[fid] = (dataset, rows, aux)
            for group, ids in trial["groups"].items():
                g = holdouts["groups"][group]
                allowed = [i for i in g["states"] if trial is fold["test"] or
                           holdouts["states"][i]["signature"] not in signatures[fold["held_source"]]]
                if g["source"] != trial["source"] or ids != allowed or g["dataset"] != dataset:
                    raise ValueError(f"Inconsistent prediction requests in {fid} for {group}")
                requested[fid].update(ids)
    return fits, requested


def refit(outer_only=False):
    """Predict by fit ID and condition ID, independently of saved forecasts."""
    x, pools, folds = read("encoded_inputs.json"), read("training_rows.json"), read("holdouts.json")
    spec, audit = read("predictors.json"), read(ORIGINAL / "fit_audit.json")
    for row in [r for pool in pools.values() for r in pool]:
        if signature(x[row["state_id"]]) != row["signature"]:
            raise ValueError(f"Invalid training signature for {row['state_id']}")
    for sid, info in folds["states"].items():
        if signature(x[sid]) != info["signature"]:
            raise ValueError(f"Invalid evaluation signature for {sid}")
    fits, requested = split_rows(pools, folds, audit, outer_only)
    predictions = {}
    with threadpool_limits(limits=1):
        for fid, (ds, rows, aux) in fits.items():
            # The original all-eligible model used the source experiment's row order.
            # Fits with deletions were trained in the archived audit order.
            if audit["baseline_fits"][fid]["original_weights"]:
                by_id = {r["state_id"]: r for r in rows}
                order = spec["original_order"][ds]
                if set(by_id) != set(order) or len(rows) != len(order):
                    raise ValueError(f"Original training order differs for {fid}")
                rows = [by_id[sid] for sid in order]
            train = [x[r["state_id"]] for r in rows]
            ids = sorted(requested[fid])
            targets = [x[i] for i in ids]
            if ds == "Zenodo":
                extras = [x[r["state_id"]] for r in aux]
                tracks = [folds["states"][i]["track"] for i in ids]
                values = predict_wang(train, rows, targets, extras, aux, tracks, spec["zenodo"])
            else:
                values = predict_two(ds, train, rows, targets, spec["heads"])
            predictions[fid] = dict(zip(ids, np.maximum(values, 0.).tolist(), strict=True))
    return predictions


def check(predictions, outer_only):
    records = read(ORIGINAL / "choices_before_scoring.json")
    expected = defaultdict(dict)
    for record in records.values():
        expected[record["prediction_fit"]].update(record["baseline_predictions"])
    if not outer_only:
        for fid, rows in read(HERE.parent / "feedback_fit" / "cross_predictions.json").items():
            expected[fid].update(rows)
    if expected.keys() != predictions.keys():
        raise ValueError("Unexpected set of training splits")
    errors = []
    for fid, rows in expected.items():
        if rows.keys() != predictions[fid].keys():
            raise ValueError(f"Missing prediction for {fid}")
        for sid, values in rows.items():
            predicted = predictions[fid][sid]
            np.testing.assert_allclose(predicted, values, rtol=0., atol=1e-8, err_msg=f"{fid} {sid}")
            errors.extend(np.abs(np.array(predicted) - values))
    print(f"Matched {len(predictions)} fits, {sum(map(len, predictions.values()))} fit–condition pairs, "
          f"{len(errors)} property predictions. Maximum absolute difference {max(errors):.3g}.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--outer-only", action="store_true", help="Only refit initial models for the 43 main series")
    parser.add_argument("--output", type=Path, help="Save as JSON or CSV. JSON files under generated/ may be refreshed.")
    args = parser.parse_args()
    estimates = refit(args.outer_only)
    check(estimates, args.outer_only)
    if args.output:
        args.output.parent.mkdir(exist_ok=True, parents=True)
    if args.output and args.output.suffix.lower() == ".json":
        target = args.output.resolve()
        output_root = HERE.parents[1] / "generated"
        replace = (target.is_relative_to(output_root) and not args.output.is_symlink()
                   and target.suffix == ".json")
        with target.open("w" if replace else "x", encoding="utf-8") as stream:
            json.dump(estimates, stream, allow_nan=False, indent=2)
            stream.write("\n")
    elif args.output:
        with args.output.open("x", encoding="utf-8", newline="") as stream:
            writer = csv.writer(stream)
            writer.writerow(["fit_id", "state_id", "yield_strength_MPa", "fracture_elongation_pct"])
            for fid, records in estimates.items():
                for sid, values in records.items():
                    writer.writerow([fid, sid, *values, *([""] if len(values) == 1 else [])])
