"""Update matched candidate distributions from citable processing contrasts."""

from collections import Counter
from dataclasses import dataclass
from math import exp, log, sqrt

import numpy as np
from scipy.special import ndtr


ODDS_LIMIT = 3.


DIRECTION_SLACK = (75., 4.)


@dataclass(frozen=True)
class Contrast:
    source: str
    rule: str
    left: str
    right: str
    endpoint: int
    sign: int
    delta: float | None = None
    transfer_sd: float | None = None
    reference: str | None = None


def _factor(mean, covariance, axis, offset, evidence, repeats, use_numbers, direction):
    cross = covariance @ axis
    difference = float(axis @ mean) + offset
    variance = float(axis @ cross)
    if use_numbers and evidence.delta is not None:
        total = variance + evidence.transfer_sd**2 * repeats
        return mean + cross * (direction * evidence.delta - difference) / total, covariance - np.outer(cross, cross) / total

    signed_cross = direction * evidence.sign * cross
    variance += DIRECTION_SLACK[evidence.endpoint]**2
    scale = sqrt(variance)
    z = direction * evidence.sign * difference / scale
    mass = np.expm1(log(ODDS_LIMIT) / repeats)
    ratio = mass * exp(-.5*z*z) / (sqrt(2.*np.pi) * (1. + mass*ndtr(z)))
    return (mean + signed_cross * ratio / scale,
            covariance - np.outer(signed_cross, signed_cross) * (z*ratio + ratio**2) / variance)


def update(mean, covariance, noise, candidates, observations, contrasts, *, use_numbers, direction=1):
    """Condition only unmeasured recipes, treating observed contrast terms as constants."""
    if not contrasts:
        return mean, covariance
    width = mean.shape[1]
    order = {state: i for i, state in enumerate(candidates)}
    latent = covariance - np.kron(np.eye(len(candidates)), noise)
    updated = mean.ravel().copy()
    counts = Counter(c.source for c in contrasts)
    for evidence in sorted(contrasts, key=lambda c: (c.source, c.left, c.right, c.endpoint, c.rule)):
        axis, offset = np.zeros_like(updated), 0.
        for state, sign in ((evidence.left, -1), (evidence.right, 1)):
            if state in observations:
                offset += sign * observations[state][evidence.endpoint]
            else:
                axis[order[state]*width+evidence.endpoint] += sign
        if np.any(axis):
            updated, latent = _factor(updated, latent, axis, offset, evidence, counts[evidence.source], use_numbers, direction)
    return (np.maximum(updated.reshape(mean.shape), 0.),
            (latent + latent.T)/2. + np.kron(np.eye(len(candidates)), noise))


def update_matched_recipes(mean, covariance, noise, candidates, observations, contrasts, *, direction=1):
    """Update candidate marginals using evidence for that recipe's own contrast."""
    if not contrasts:
        return mean, covariance
    width = mean.shape[1]
    means = mean.copy()
    marginals = np.zeros_like(covariance)
    for i, state in enumerate(candidates):
        block = slice(i*width, (i+1)*width)
        evidence = [edge for edge in contrasts if state in (edge.left, edge.right)]
        means[i:i+1], marginals[block, block] = update(
            mean[i:i+1], covariance[block, block], noise, (state,), observations, evidence,
            use_numbers=True, direction=direction,
        )
    return means, marginals
