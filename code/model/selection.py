"""Select the second trial from fixed baseline predictions and observed measurements."""

from itertools import combinations

import numpy as np

from . import recipe_shortfall_selection as joint
from . import whole_recipe_shortfalls as ridge

ITERATIONS = ("R0", "R1", "R2", "R3", "R4", "R5")


def fit_ridge(training, width):
    examples = []
    for series in training:
        for a, b in combinations(range(len(series.ids)), 2):
            for left, right in ((a, b), (b, a)):
                examples.append((series.source, series.recipes[left].process, series.recipes[right].process,
                                 series.measured[left], series.measured[right],
                                 series.baseline[left], series.baseline[right]))
    return ridge.fit(examples, width)


def rank_key(values, scale):
    normalized = np.asarray(values) / scale
    return -float(normalized.min()), -float(normalized.mean())


def ranking(ids, indices, predictions, scale):
    return sorted(indices, key=lambda i: (*rank_key(predictions[i], scale), ids[i]))


def ridge_forecast(bundle, process, baseline, observations, *, learned=True):
    anchors = [(process[a], y, baseline[a]) for a, y in observations.items()]
    return np.stack([ridge.forecast(bundle, x, pred, anchors, learned=learned)
                     for x, pred in zip(process, baseline, strict=True)])


def choose_second(ids, process, prior, observations, remaining, scale, learned, covariance):
    """Rank the remaining recipes using inputs and the two revealed outcomes."""
    if set(remaining) & observations.keys() or len(observations) != 2:
        raise ValueError("Second-trial scoring requires only an initial and first-trial measurement")
    anchored = ridge_forecast(learned, process, prior, observations, learned=False)
    corrected = ridge_forecast(learned, process, prior, observations)
    cov_mean, cov = covariance.posterior(process, prior, observations)
    incumbent = 100. * max(-rank_key(y, scale)[0] for y in observations.values())
    joint_score, _ = joint.expected_scores(cov_mean, cov, remaining, scale, incumbent)
    corrected_score, expected_gain = joint.expected_scores(corrected, cov, remaining, scale, incumbent)
    values = {
        "R0": 100. * (prior[remaining] / scale).min(axis=1),
        "R1": 100. * (anchored[remaining] / scale).min(axis=1),
        "R2": 100. * (corrected[remaining] / scale).min(axis=1),
        "R3": joint_score,
        "R4": expected_gain,
        "R5": corrected_score,
    }
    picks = {"R0": remaining[0],
             "R1": ranking(ids, remaining, anchored, scale)[0],
             "R2": ranking(ids, remaining, corrected, scale)[0]}
    for version in ("R3", "R4", "R5"):
        picks[version] = remaining[int(np.argmax(np.round(values[version], 9)))]
    diagnostics = {version: {ids[i]: float(v) for i, v in zip(remaining, values[version], strict=True)}
                   for version in ITERATIONS}
    return picks, diagnostics
