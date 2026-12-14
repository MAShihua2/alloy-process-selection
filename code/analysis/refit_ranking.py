"""Refit the within-series ranking comparator (pure) for Figs. 2 and 6.

The archived first-trial plans set the candidate order. Only historical
within-series differences enter training. Saved comparator scores and
selections are read for validation, never as fitting targets.
"""

import csv
from collections import Counter
from pathlib import Path
import sys

import numpy as np
from sklearn.feature_extraction import DictVectorizer
from sklearn.linear_model import Ridge
from threadpoolctl import threadpool_limits

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "code"))
from feedback_fit.refit_feedback import input_data, read, require

INPUTS = ROOT / "inputs"
REPLAY = INPUTS / "records/independent_recipe_replay_2026-11-24_v1"
TOL = 1e-8


def fit_relative(dataset, excluded, design, readings, recipes, scale, alpha):
    """Center features and scores within each eligible series, giving each source weight one."""
    blocked = set(design["excluded_signatures"][dataset][excluded]) if excluded else set()
    eligible = []
    for case in design["groups"].values():
        if case["dataset"] != dataset or case["source"] == excluded:
            continue
        ids = [sid for sid in case["states"] if design["states"][sid]["signature"] not in blocked]
        if len(ids) >= 2:
            eligible.append((case["source"], ids))
    counts = Counter(source for source, ids in eligible for _ in ids)
    encoder = DictVectorizer(sparse=False).fit(
        [recipes[s].process for _, ids in eligible for s in ids]
    )
    features, targets, weights = [], [], []
    for source, ids in eligible:
        x = encoder.transform([recipes[s].process for s in ids])
        y = 100 * np.min(np.asarray([readings[s] for s in ids]) / scale, axis=1)
        features.extend(x - x.mean(axis=0))
        targets.extend(y - y.mean())
        weights.extend([1.0 / counts[source]] * len(ids))
    model = Ridge(alpha=alpha, fit_intercept=False, solver="svd")
    model.fit(features, targets, sample_weight=weights)
    return (
        dict(zip(encoder.feature_names_, model.coef_.tolist(), strict=True)),
        len(counts),
        len(eligible),
        len(targets),
    )


def score(coefs, process):
    return sum(coefs.get(name, 0.0) * value for name, value in process.items())


def main():
    design = read(INPUTS / "training/holdouts.json")
    # The historical replay includes no Wang series among the six additional
    # tests. Keep its original files and hashes intact. Only the all-Wang
    # coefficients were refitted after converting 1123 K and 1173 K to °C.
    historical = read(REPLAY / "frozen.json")
    locked = read(REPLAY / "frozen_temperature_corrected.json")
    require(historical["scales"] == locked["scales"], "Changed reference scales")
    for ds in ("Borg", "LPBF"):
        require(historical["models"][ds] == locked["models"][ds],
                f"Unexpected change in {ds} reference model")
    alpha = locked["future_groups"]["ridge_alpha_for_pure"]
    scales = locked["scales"]
    readings, recipes = input_data()
    independent = read(REPLAY / "independent/inputs.json")
    require(alpha == 3 and independent["scales"] == scales, "Inconsistent ranking parameters")
    fits, rows = {}, []

    def fit(dataset, held=None):
        key = (dataset, held)
        if key not in fits:
            fits[key] = fit_relative(
                dataset, held, design, readings, recipes, scales[dataset], alpha
            )
        return fits[key]

    # Compare all three full-data models, including any dataset with no external series.
    for dataset in scales:
        coefs, *_ = fit(dataset)
        expected = locked["models"][dataset]["pure"]
        require(coefs.keys() == expected.keys(), f"{dataset} ranking features")
        np.testing.assert_allclose(
            list(coefs.values()),
            [expected[k] for k in coefs],
            rtol=0,
            atol=TOL,
            equal_nan=False,
            err_msg=dataset,
        )

    for cohort, folder, cases, count in [
        ("main", "development", design["groups"], 43),
        ("independent", "independent", independent["groups"], 6),
    ]:
        first = read(REPLAY / folder / "first.json")
        recorded = read(REPLAY / folder / "choices_before_scoring.json")
        if cohort == "independent":
            first, recorded = first["groups"], recorded["groups"]
        require(len(cases) == count and cases.keys() == first.keys() == recorded.keys(), cohort)
        for series, case in cases.items():
            dataset = case["dataset"]
            held = case["source"] if cohort == "main" else None
            coefs, n_sources, n_series, n_routes = fit(dataset, held)
            if cohort == "main":
                process = {s: recipes[s].process for s in case["states"]}
            else:
                process = dict(zip(case["ids"], case["process"], strict=True))
                np.testing.assert_allclose(
                    [score(coefs, process[s]) for s in case["ids"]],
                    case["pure"],
                    rtol=0,
                    atol=TOL,
                    equal_nan=False,
                    err_msg=series,
                )
            plan = first[series]
            candidates = plan["remaining"]
            require(
                set(process) == {plan["start"], plan["first"], *candidates}
                and len(process) == len(candidates) + 2,
                f"{series} candidate pool",
            )
            actual = {s: score(coefs, process[s]) for s in candidates}
            # Preserve the initial ranking for ties at nine decimal places.
            order = sorted(candidates, key=lambda s: round(actual[s], 9), reverse=True)
            reference = recorded[series]
            expected = reference["scores"]["pure"]
            require(
                actual.keys() == expected.keys()
                and order[0] == reference["second"]["pure"]
                and all(plan[k] == reference[k] for k in ("start", "first")),
                f"{series} choices",
            )
            np.testing.assert_allclose(
                [actual[s] for s in order],
                [expected[s] for s in order],
                rtol=0,
                atol=TOL,
                equal_nan=False,
                err_msg=series,
            )
            for rank, s in enumerate(order, 1):
                rows.append(
                    dict(
                        cohort=cohort,
                        dataset="Wang" if dataset == "Zenodo" else dataset,
                        series=series,
                        held_source=held or "",
                        training_sources=n_sources,
                        training_series=n_series,
                        training_conditions=n_routes,
                        condition=s,
                        relative_score=actual[s],
                        archived_score=expected[s],
                        abs_error=abs(actual[s] - expected[s]),
                        rank=rank,
                        chosen=int(rank == 1),
                    )
                )
    require(
        len(fits) == 40 and len(rows) == 197 and sum(r["chosen"] for r in rows) == 49,
        "Unexpected fit, candidate or decision count",
    )
    output = ROOT / "generated/within_series_ranking.csv"
    output.parent.mkdir(exist_ok=True)
    with output.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    print(
        f"Within-series ranking: {len(fits)} fits, {len(rows)} candidate scores, 43 main and 6 independent choices verified."
    )
    print(f"Maximum absolute score difference: {max(r['abs_error'] for r in rows):.3g}.")


if __name__ == "__main__":
    with threadpool_limits(limits=1):
        main()
