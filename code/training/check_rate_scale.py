"""Audit sensitivity to rescaling the archived strain-rate feature.

Run from the archive root using the same dependencies as reproduce.py --full.
This is a unit-scale perturbation for a fixed feature, not an estimate of missing
physical rates. No request, input row, model file or source measurement is changed.
"""
from collections import Counter

import numpy as np
from threadpoolctl import threadpool_limits

from refit import ORIGINAL, design, predict_two, read, split_rows

RATE = "test/strain_rate_s_inv"


def rescaled(row):
    return {**row, RATE: row[RATE] / 1000} if RATE in row else row


def main():
    features = read("encoded_inputs.json")
    spec = read("predictors.json")
    audit = read(ORIGINAL / "fit_audit.json")
    fits, requests = split_rows(read("training_rows.json"), read("holdouts.json"), audit, False)
    if any("strain_rate" in name for name in spec["zenodo"]["columns"]):
        raise ValueError("Wang model now uses a strain-rate field")
    counts = Counter()
    errors = []
    with threadpool_limits(limits=1):
        for fid, (ds, rows, _) in fits.items():
            counts[ds] += 1
            if ds == "Zenodo":
                continue
            if audit["baseline_fits"][fid]["original_weights"]:
                by_id = {r["state_id"]: r for r in rows}
                rows = [by_id[sid] for sid in spec["original_order"][ds]]
            train = [features[r["state_id"]] for r in rows]
            test = [features[sid] for sid in sorted(requests[fid])]
            train_r = [rescaled(row) for row in train]
            test_r = [rescaled(row) for row in test]
            if ds == "LPBF":
                # Confirm the active columns and their values are invariant
                # for both LPBF heads in every fitting and evaluation split.
                blocks = {"physical"}
                for head in spec["heads"][ds]:
                    block = head["view"].removeprefix("physical").lstrip("_")
                    if block:
                        blocks.add(block)
                for block in sorted(blocks):
                    before, x = design(block, train, test)
                    after, y = design(block, train_r, test_r)
                    if before != after or RATE in before:
                        raise ValueError(f"{fid}: unexpected rate field in block {block}")
                    np.testing.assert_array_equal(x, y, err_msg=f"{fid} {block}")
            elif ds == "Borg":
                original = predict_two(ds, train, rows, test, spec["heads"])
                changed = predict_two(ds, train_r, rows, test_r, spec["heads"])
                np.testing.assert_allclose(original, changed, rtol=0., atol=1e-8, err_msg=fid)
                errors.extend(np.abs(original - changed).ravel())
            else:
                raise ValueError(f"Unrecognised dataset in {fid}")
    if sum(counts.values()) != 94 or not errors:
        raise ValueError("Unexpected set of fits")
    print(f"Borg: {counts['Borg']} fits, {len(errors)} predictions. "
          f"Maximum absolute difference after rescaling: {max(errors):.3g}.")
    print(f"LPBF: identical active matrices in {counts['LPBF']} fits. "
          f"Wang: fixed predictor columns exclude the rate in {counts['Zenodo']} fits.")


if __name__ == "__main__":
    main()
