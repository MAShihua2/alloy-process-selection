"""Transfer measured prediction residuals between complete process recipes."""

from collections import Counter
from math import sqrt

import numpy as np
from sklearn.feature_extraction import DictVectorizer
from sklearn.linear_model import Ridge

PROPERTY_SCALES = (300., 15.)


RIDGE_ALPHA = 3.


SUPPORT_SHRINKAGE = 2.


def change_features(left, right, anchor, base_anchor, base_candidate):
    """Encode signed changes in the existing physical process embedding."""
    scales = np.asarray(PROPERTY_SCALES[:len(anchor)])
    measured = np.asarray(anchor) / scales
    error = (np.asarray(anchor) - base_anchor) / scales
    base_change = (np.asarray(base_candidate) - base_anchor) / scales
    delta = {key: right.get(key, 0.) - left.get(key, 0.) for key in sorted(left.keys() | right.keys())}
    delta = {key: value for key, value in delta.items() if value}
    features = {f"change/{key}": value for key, value in delta.items()}
    for i in range(len(anchor)):
        features[f"base_change/{i}"] = float(base_change[i])
        for key, value in delta.items():
            features[f"observed/{i}/{key}"] = float(measured[i] * value)
            features[f"residual/{i}/{key}"] = float(error[i] * value)
    return features, sqrt(sum(value ** 2 for value in delta.values()))


def fit(examples, width):
    """Fit measured minus predicted change, giving each paper equal weight."""
    samples, targets, sources, distances = [], [], [], []
    scales = np.asarray(PROPERTY_SCALES[:width])
    for source, left, right, anchor, candidate, base_anchor, base_candidate in examples:
        features, distance = change_features(left, right, anchor, base_anchor, base_candidate)
        samples.append(features)
        targets.append(((np.asarray(candidate) - anchor) - (np.asarray(base_candidate) - base_anchor)) / scales)
        sources.append(source)
        distances.append(distance)
    source_counts = Counter(sources)
    if not samples:
        return {"coefficients": {}, "directed_pairs": 0, "training_sources": {}, "max_distance": 0.}
    encoder = DictVectorizer()
    design = encoder.fit_transform(samples)
    weights = [1. / source_counts[source] for source in sources]
    trained = Ridge(alpha=RIDGE_ALPHA, fit_intercept=False, solver="lsqr", tol=1e-9)
    trained.fit(design, targets, sample_weight=weights)
    coefficients = dict(zip(encoder.feature_names_, (trained.coef_.T * scales).tolist(), strict=True))
    return {"coefficients": coefficients, "directed_pairs": len(samples),
            "training_sources": dict(sorted(source_counts.items())), "max_distance": max(distances)}


def forecast(model, recipe, baseline, anchors, *, learned=True):
    """Each anchor contains process information and an already measured outcome."""
    prediction = np.asarray(baseline, dtype=float)
    n_sources = len(model["training_sources"])
    if not n_sources or not anchors:
        return prediction.copy()
    strength = n_sources / (n_sources + SUPPORT_SHRINKAGE)
    weighted, total = np.zeros_like(prediction), 0.
    coefficients = model["coefficients"]
    for process, measured, base_anchor in anchors:
        row, distance = change_features(process, recipe, measured, base_anchor, prediction)
        correction = np.asarray(measured, dtype=float) - base_anchor
        if learned:
            for key, value in row.items():
                if key in coefficients:
                    correction += value * np.asarray(coefficients[key])
        proximity = 1. / (1. + distance)
        support = min(1., model["max_distance"] / distance) if distance else 1.
        weighted += proximity * strength * support * correction
        total += proximity
    return np.maximum(prediction + weighted / total, 0.)
