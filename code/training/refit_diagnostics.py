"""Verify the original fit and model-selection panels of Supplementary Fig. S1."""
import numpy as np
from threadpoolctl import threadpool_limits

if __package__:
    from .refit import HERE, predict_two, predict_wang, read
else:
    from refit import HERE, predict_two, predict_wang, read


def main():
    inputs, pools = read("encoded_inputs.json"), read("training_rows.json")
    spec, validation = read("predictors.json"), read("validation_rows.json")
    checks = read(HERE.parent / "analysis/predictor_diagnostics.json")
    errors = []
    with threadpool_limits(limits=1):
        for ds, examples in validation.items():
            lookup = {r["state_id"]: r for r in pools[ds]}
            if set(lookup) & examples.keys():
                raise ValueError(f"Repeated validation condition in {ds}")
            rows = [lookup[sid] for sid in spec["original_order"][ds]]
            train = [inputs[r["state_id"]] for r in rows]
            # Figure records are sorted by condition ID within each split.
            targets = [inputs[s] for s in sorted(lookup)] + [examples[s]["features"] for s in sorted(examples)]
            if ds == "Zenodo":
                aux = pools["auxiliary"]
                extra = [inputs[r["state_id"]] for r in aux]
                predicted = predict_wang(train, rows, targets, extra, aux, ["frozen"]*len(targets), spec["zenodo"])
            else:
                predicted = predict_two(ds, train, rows, targets, spec["heads"])
            predicted = np.maximum(predicted, 0.)
            for i, group in enumerate((lookup, examples)):
                measured = [group[sid]["measurements"] for sid in sorted(group)]
                np.testing.assert_array_equal(measured, checks[ds][i][0])
                values = predicted[len(rows):] if i else predicted[:len(rows)]
                expected = checks[ds][i][1]
                np.testing.assert_allclose(values, expected, rtol=0., atol=1e-8, err_msg=f"{ds} split {i}")
                errors.extend(np.abs(values - expected).ravel())
    print(f"Matched the original fitting and model-selection diagnostics for {len(errors)} "
          f"property values. Maximum absolute difference {max(errors):.3g}.")


if __name__ == "__main__":
    main()
