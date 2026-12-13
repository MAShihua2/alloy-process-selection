"""Replay a fixed two-trial decision using frozen feature vectors and model parameters."""

import numpy as np

from . import selection as r5

METHODS = ("R0", "pure", "R1", "R2", "R5")


def covariance_from(record):
    return r5.joint.ResidualCovariance(record["kernel_length"], np.asarray(record["covariance_components"]),
                                       np.asarray(record["measurement_covariance"]))


def first_trials(inputs):
    first = {}
    for name, case in inputs["groups"].items():
        ids = case["ids"]
        scale = np.asarray(inputs["scales"][case["dataset"]])
        ranking = r5.ranking(ids, [i for i, sid in enumerate(ids) if sid != case["start"]],
                             np.asarray(case["baseline"]), scale)
        first[name] = {"start": case["start"], "first": ids[ranking[0]],
                       "remaining": [ids[i] for i in ranking[1:]]}
    return first


def choose(inputs, first, observed):
    if first.keys() != inputs["groups"].keys() or observed.keys() != first.keys():
        raise ValueError("The plans and revealed series differ.")
    decisions = {}
    for name, plan in first.items():
        case = inputs["groups"][name]
        ids = case["ids"]
        scales = np.asarray(inputs["scales"][case["dataset"]])
        if set(observed[name]) != {plan["start"], plan["first"]}:
            raise ValueError(f"Invalid observations at the second decision for {name}.")
        measurements = {ids.index(sid): np.asarray(value) for sid, value in observed[name].items()}
        if any(value.shape != scales.shape or not np.isfinite(value).all() or np.any(value < 0)
               for value in measurements.values()):
            raise ValueError(f"Invalid observed property vector for {name}.")
        remaining = [ids.index(sid) for sid in plan["remaining"]]
        record = inputs["models"][case["model"]]
        picks, scores = r5.choose_second(ids, case["process"], np.asarray(case["baseline"]), measurements,
                                         remaining, scales, record["ridge"], covariance_from(record))
        pure = max(remaining, key=lambda i: round(case["pure"][i], 9))
        decisions[name] = {"start": plan["start"], "first": plan["first"], "second": {
            method: ids[pure if method == "pure" else picks[method]] for method in METHODS},
            "scores": {method: ({ids[i]: case["pure"][i] for i in remaining} if method == "pure"
                                else scores[method]) for method in METHODS}}
    return decisions
