"""Rebuild the initial predictions for all 41 routes from six additional sources."""

import numpy as np
from threadpoolctl import threadpool_limits

if __package__:
    from .refit import HERE, predict_two, read, signature
else:
    from refit import HERE, predict_two, read, signature


REFERENCE = HERE.parent / "records" / "independent_recipe_replay_2026-11-24_v1"


def refit_reference():
    """Fit on the original training pool and predict without consulting the measured target values."""
    x, pools, spec = read("encoded_inputs.json"), read("training_rows.json"), read("predictors.json")
    groups, inputs = read(REFERENCE / "candidates.json"), read("reference_inputs.json")
    lock = read(REFERENCE / "frozen.json")
    blocked = {ds: set(signatures) for ds, signatures in lock["blocked_signatures"].items()}
    by_dataset = {}
    for group, case in groups.items():
        ds = case["dataset"]
        if case["doi"] in lock["source_dois"]:
            raise ValueError(f"Source overlap in {group}")
        for row in case["states"]:
            sid = row["id"]
            feature = inputs[group][sid]
            digest = signature(feature)
            if digest in blocked[ds]:
                raise ValueError(f"Equivalent input for {group}, {sid}")
            blocked[ds].add(digest)
            by_dataset.setdefault(ds, []).append((group, sid, feature))
    if set(by_dataset) != {"Borg", "LPBF"} or len(groups) != 6:
        raise ValueError("Unexpected reference cohort")

    predictions = {}
    with threadpool_limits(limits=1):
        for ds, items in by_dataset.items():
            lookup = {r["state_id"]: r for r in pools[ds]}
            rows = [lookup[sid] for sid in spec["original_order"][ds]]
            train = [x[r["state_id"]] for r in rows]
            targets = [r[2] for r in items]
            values = np.maximum(predict_two(ds, train, rows, targets, spec["heads"]), 0.)
            for (group, sid, _), y in zip(items, values, strict=True):
                predictions.setdefault(group, {})[sid] = y.tolist()
    return predictions


def check(predictions):
    expected = read(REFERENCE / "independent/inputs.json")["groups"]
    if predictions.keys() != expected.keys():
        raise ValueError("Inconsistent series in the reference cohort")
    errors = []
    for group, case in expected.items():
        if predictions[group].keys() != set(case["ids"]):
            raise ValueError(f"Different conditions for {group}")
        values = np.array([predictions[group][sid] for sid in case["ids"]])
        np.testing.assert_allclose(values, case["baseline"], rtol=0., atol=1e-8, err_msg=group)
        errors.extend(np.abs(values - case["baseline"]).ravel())
    print(f"Matched {len(expected)} reference series, {sum(map(len, predictions.values()))} routes, "
          f"{len(errors)} property predictions. Maximum absolute difference {max(errors):.3g}.")


if __name__ == "__main__":
    check(refit_reference())
