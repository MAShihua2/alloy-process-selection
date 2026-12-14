"""Check scale sensitivity without changing inputs, historical fits or source exclusions."""
import sys
from collections import Counter
from pathlib import Path

import numpy as np
from threadpoolctl import threadpool_limits

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from condition_units import RATE
from training.refit import read, ORIGINAL, split_rows, predict_two, design


def rescale(records):
    return [{k: (.001 * v if k == RATE else v) for k, v in r.items()} for r in records]


def main():
    x, pools, folds = read("encoded_inputs.json"), read("training_rows.json"), read("holdouts.json")
    spec, audit = read("predictors.json"), read(ORIGINAL / "fit_audit.json")
    fits, requested = split_rows(pools, folds, audit, False)
    if not any(RATE in r for r in x.values()):
        raise ValueError("No strain-rate inputs")
    counts = Counter()
    diffs = []
    with threadpool_limits(limits=1):
        for fid, (ds, rows, aux) in fits.items():
            counts[ds] += 1
            if ds == "Zenodo":
                cols = spec["zenodo"]["columns"]
                if len(cols) != 25 or any("strain_rate" in col for col in cols):
                    raise ValueError("Wang predictor columns changed")
                continue
            if audit["baseline_fits"][fid]["original_weights"]:
                by_id = {r["state_id"]: r for r in rows}
                rows = [by_id[sid] for sid in spec["original_order"][ds]]
            train = [x[r["state_id"]] for r in rows]
            target = [x[sid] for sid in sorted(requested[fid])]
            scaled_train, scaled_target = rescale(train), rescale(target)
            if ds == "LPBF":
                # Both model heads use the physical block and one additional block.
                blocks = {"physical"} | {h["view"].removeprefix("physical_") for h in spec["heads"][ds]}
                for key in sorted(blocks):
                    old_names, old_matrix = design(key, train, target)
                    new_names, new_matrix = design(key, scaled_train, scaled_target)
                    if old_names != new_names or any("strain_rate" in name for name in new_names):
                        raise ValueError(f"Unexpected rate column in {fid}, {key}")
                    np.testing.assert_array_equal(old_matrix, new_matrix)
            elif ds == "Borg":
                a = predict_two(ds, train, rows, target, spec["heads"])
                b = predict_two(ds, scaled_train, rows, scaled_target, spec["heads"])
                np.testing.assert_allclose(a, b, rtol=0., atol=1.e-8)
                diffs.extend(np.abs(a-b).ravel())
    if counts != {"Borg":11,"Zenodo":46,"LPBF":37} or len(diffs) != 324:
        raise ValueError(f"Unexpected scope {counts}, {len(diffs)} predictions")
    print(f"Borg: 11 fits, 324 predictions. Maximum absolute difference after rescaling: {max(diffs):.3g}.")
    print("LPBF: identical active matrices in 37 fits. Wang: fixed predictor columns exclude the rate in 46 fits.")


if __name__ == "__main__":
    main()
