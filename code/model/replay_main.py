"""Recompute the main-cohort trial choices, property predictions and Fig. 4 control."""

import argparse
import csv
import json
from pathlib import Path

import numpy as np
from threadpoolctl import threadpool_limits

from . import selection
from .decision_process_features import process_embedding
from .independent import covariance_from
from .literature_update import Contrast, update_matched_recipes

HERE = Path(__file__).resolve().parents[2] / "data/model"
ROOT = HERE.parent
MAIN = ROOT / "records/recipe_selection_shortfalls_2026-11-24_v1"
LIT = ROOT / "records/recipe_selection_knowledge_2026-11-24_v2"
DATA = ROOT / "analysis"
GENERATED = ROOT.parent / "generated"
ENDPOINTS = ("yield_strength_mpa", "fracture_elongation_pct")


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def rows(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def save(name, records):
    with (GENERATED / name).open("w", encoding="utf-8", newline="") as stream:
        columns = list(dict.fromkeys(k for record in records for k in record))
        writer = csv.DictWriter(stream, fieldnames=columns)
        writer.writeheader()
        writer.writerows(records)


def require(test, message):
    if not test:
        raise ValueError(message)


def decide(ids, start, predictions, coordinates, readings, model, scale, evidence):
    """Only the designated start and first trial may supply endpoint measurements."""
    prior = np.asarray([predictions[sid] for sid in ids])
    i0 = ids.index(start)
    i1, *remaining = selection.ranking(ids, [i for i in range(len(ids)) if i != i0], prior, scale)
    require(set(readings) == {start, ids[i1]}, "The revealed states differ from the first-stage plan")
    observed = {i: np.asarray(readings[ids[i]]) for i in (i0, i1)}
    process = [coordinates[sid] for sid in ids]
    covariance = covariance_from(model)
    picks, scores = selection.choose_second(ids, process, prior, observed, remaining, scale,
                                            model["ridge"], covariance)
    selected = {version: ids[i] for version, i in picks.items()}
    candidates = [ids[i] for i in remaining]
    width = len(scale)
    columns = (np.asarray(remaining)[:, None] * width + np.arange(width)).ravel()

    def forecast(measured):
        means = selection.ridge_forecast(model["ridge"], process, prior, measured)
        _, joint = covariance.posterior(process, prior, measured)
        return means[remaining], joint[np.ix_(columns, columns)]

    def expected(means, matrix, measured):
        incumbent = max(100 * np.min(y / scale) for y in measured.values())
        values, _ = selection.joint.expected_scores(means, matrix, range(len(candidates)), scale, incumbent)
        return values, candidates[int(np.argmax(np.round(values, 9)))]

    # Keep the same first trial and pool when withholding the first-trial measurement.
    initial = {i0: observed[i0]}
    start_scores, selected["start_only"] = expected(*forecast(initial), initial)
    scores["start_only"] = dict(zip(candidates, start_scores, strict=True))

    # All final-run literature comparisons were analogies involving a measured state.
    # No candidate outcomes or previously selected second trials enter this update.
    for edge in evidence:
        pair = {edge.left, edge.right}
        require(len(pair.intersection(readings)) == len(pair.intersection(candidates)) == 1,
                f"Invalid measured-to-candidate contrast {edge}")
    mu, matrix = forecast(observed)
    updated, posterior = update_matched_recipes(mu, matrix, covariance.noise,
                                               candidates, readings, evidence)
    values, selected["R11"] = expected(updated, posterior, observed)
    scores["R11"] = dict(zip(candidates, values, strict=True))
    means = {key: dict(zip(candidates, array, strict=True))
             for key, array in (("R5", mu), ("R11", updated))}
    return ids[i1], candidates, selected, scores, means


def replay(models_path=None, predictions_path=None, evidence_path=None):
    # Refits can have small differences between BLAS and sparse solver implementations.
    tolerance = 1e-6 if models_path is not None else 1e-8
    max_error = 0.0

    def close(actual, expected, context):
        nonlocal max_error
        np.testing.assert_allclose(actual, expected, rtol=0, atol=tolerance, equal_nan=False, err_msg=context)
        max_error = max(max_error, float(np.max(np.abs(np.asarray(actual) - np.asarray(expected)))))

    refitted = read(predictions_path) if predictions_path is not None else None
    matched = read(evidence_path) if evidence_path is not None else None
    baseline = read(MAIN / "choices_before_scoring.json")
    literature = read(LIT / "choices_before_scoring.json")
    models = read(models_path or MAIN / "response_models.json")
    if matched is not None:
        require(matched.keys() == literature.keys(), "Incomplete literature matching results")
    folds = read(MAIN / "fit_audit.json")["response_folds"]
    protocol = read(LIT / "protocol.json")
    blocked = set(protocol["excluded_dois"]) | set(protocol["r5_training_dois_excluded_from_r10_and_r11"])
    coordinates = {sid: process_embedding(record)
                   for sid, record in read(HERE / "physical_descriptors.json").items()}
    require(len(baseline) == 43 and baseline.keys() == literature.keys(), "Incorrect series roster")
    require(len(models) == 37 and models.keys() == folds.keys(), "Incorrect source folds")
    require(len(coordinates) == 254 and coordinates.keys() ==
            {s for b in baseline.values() for s in b["baseline_predictions"]}, "Incorrect process inputs")

    decisions, predictions, pairs, controls = [], [], {}, {}
    n_matched = 0
    for group, choice in baseline.items():
        fold = choice["fold"]
        ref = literature[group]
        scale = np.asarray(protocol["normalization"][group.split("/")[0]])
        ids = folds[fold]["test"]["groups"][group]
        fit_id = folds[fold]["test"]["baseline_fit"]
        require(fit_id == choice["prediction_fit"], f"{group} prediction fold")
        if refitted is None:
            initial = choice["baseline_predictions"]
        else:
            initial = {sid: refitted[fit_id][sid] for sid in ids}
            close([initial[sid] for sid in ids], [choice["baseline_predictions"][sid] for sid in ids],
                  f"{group} initial predictions")
        require(models[fold]["held_source"] == folds[fold]["test"]["source"]
                and set(ids) == set(initial), f"{group} fold mismatch")
        require(choice["start"] == ref["start"] and choice["revealed_for_second_trial"] ==
                ref["revealed_for_second_trial"], f"{group} readings differ")
        matches = matched[group] if matched is not None else ref["evidence_by_version"]["R11"]
        evidence = [Contrast(**edge) for edge in matches]
        require(not ref["strict_contrasts"] and not blocked.intersection(e.source for e in evidence),
                f"{group} unexpected strict contrast or source overlap")
        n_matched += bool(evidence)
        first, candidates, selected, scores, means = decide(
            ids, choice["start"], initial, coordinates, choice["revealed_for_second_trial"],
            models[fold], scale, evidence)
        for record, versions in [(choice, selection.ITERATIONS), (ref, ("R5", "R11"))]:
            require(first == record["first"] and candidates == record["remaining"], f"{group} first trial")
            for version in versions:
                require(selected[version] == record["second_trial"][version], f"{group} {version} decision")
                close([scores[version][s] for s in candidates],
                      [record["second_trial_scores"][version][s] for s in candidates], f"{group} {version} scores")
        for version in means:
            close([means[version][s] for s in candidates], [ref["candidate_means"][version][s] for s in candidates],
                  f"{group} {version} predicted properties")
        if len(candidates) > 1:
            controls[group] = (selected["start_only"], selected["R5"])
        decisions.append(dict(group=group, fold=fold, start=choice["start"], first=first,
                              n_remaining=len(candidates), n_contrasts=len(evidence), **selected))
        for sid in candidates:
            item = dict(group=group, candidate_id=sid)
            for j, name in enumerate(ENDPOINTS[:len(scale)]):
                pairs[group, sid, name] = [initial[sid][j], means["R5"][sid][j]]
                item[f"initial_{name}"] = initial[sid][j]
                for version in means:
                    item[f"{version}_{name}"] = means[version][sid][j]
            item.update({f"{v}_score": values[sid] for v, values in scores.items()})
            predictions.append(item)

    # Read figure data only after computing all choices and candidate distributions.
    fig3 = rows(DATA / "candidate_predictions.csv")
    require(len(predictions) == 168 and len(fig3) == len(pairs) == 307 and n_matched == 5,
            "Unexpected number of candidates, endpoint records or matched groups")
    for row in fig3:
        key = row["group_id"], row["candidate_id"], row["endpoint"]
        close(pairs.pop(key), [float(row["initial_prediction"]), float(row["feedback_prediction"])], str(key))
    fig4 = rows(DATA / "first_trial_ablation.csv")
    require(len(controls) == len(fig4) == 32, "Unexpected number of series in Fig. 4")
    for row in fig4:
        require(controls.pop(row["group"]) == (row["only_second"], row["full_second"]),
                f"Fig. 4 decision mismatch for {row['group']}")
    GENERATED.mkdir(exist_ok=True)
    save("main_model_choices.csv", decisions)
    save("main_model_predictions.csv", predictions)
    print("Verified 37 folds, 43 first trials, R0-R5 and R11 scores and choices for 168 candidates,")
    print("307 paired property predictions, 32 start-only comparisons and 5 literature-matched series.")
    print(f"Maximum absolute score or prediction difference {max_error:.3g} (tolerance {tolerance:g}).")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--predictions", type=Path, help="Initial predictions by fit ID and condition ID (JSON)")
    parser.add_argument("--models", type=Path, help="Fitted feedback models by holdout fold (JSON)")
    parser.add_argument("--evidence", type=Path, help="Matched literature contrasts by series (JSON)")
    args = parser.parse_args()
    with threadpool_limits(limits=1):
        replay(args.models, args.predictions, args.evidence)
