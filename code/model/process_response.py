"""Residual covariance kernel and training routines extracted from the research implementation."""

import numpy as np


MEASUREMENT_COV = np.diag(np.square([25.0, 1.25]))


LENGTH_MULTIPLIERS = (0.5, 2.0)


def task_weights(tasks):
    counts = {}
    for task in tasks:
        group = task["group"]
        counts[group] = counts.get(group, 0) + 1
    return np.array([1.0 / (len(counts) * counts[task["group"]]) for task in tasks])


def training_length(distances, weights):
    values, masses = [], []
    for distance, weight in zip(distances, weights, strict=True):
        upper = distance[np.triu_indices_from(distance, k=1)]
        positive = np.sqrt(upper[upper > 1e-24])
        if len(positive):
            values.extend(positive)
            masses.extend(np.full(len(positive), weight / len(positive)))
    if not values:
        return 1.0
    order = np.argsort(values, kind="stable")
    cumulative = np.cumsum(np.asarray(masses)[order])
    return float(np.asarray(values)[order][np.searchsorted(cumulative, cumulative[-1] / 2)])


def kernels(distance, length):
    n = len(distance)
    smooth = [np.exp(-0.5 * distance / (multiplier * length) ** 2)
              for multiplier in LENGTH_MULTIPLIERS]
    return np.stack([np.ones((n, n)), *smooth, np.eye(n)])


def positive_part(matrices):
    symmetric = (matrices + matrices.swapaxes(-1, -2)) / 2
    values, vectors = np.linalg.eigh(symmetric)
    return (vectors * np.maximum(values, 0.0)[..., None, :]) @ vectors.swapaxes(-1, -2)


def fit_psd_components(gram, target, reference):
    """Solve a convex four-matrix least-squares problem via PSD projections."""
    step = 1.0 / np.linalg.eigvalsh(gram)[-1]

    def projected_step(values):
        gradient = np.einsum("kl,lij->kij", gram, values) - target
        return positive_part(values - step * gradient)

    current = reference.copy()
    search = current.copy()
    speed = 1.0
    for iteration in range(1, 4001):
        update = projected_step(search)
        if np.max(np.abs(update - current)) <= 1e-9:
            error = float(np.max(np.abs(projected_step(update) - update)))
            if error <= 1e-9:
                return update, iteration, error
        next_speed = (1.0 + np.sqrt(1.0 + 4.0 * speed**2)) / 2.0
        search = update + ((speed - 1.0) / next_speed) * (update - current)
        current = update
        speed = next_speed
    raise RuntimeError("Positive semidefinite covariance fit did not converge")
