"""Learn process-dependent prediction errors and condition them on trial readings."""

from dataclasses import dataclass

import numpy as np
from scipy.special import ndtr
from sklearn.feature_extraction import DictVectorizer

from . import process_response


SQRT_2PI = np.sqrt(2. * np.pi)
QUADRATURE_NODES, QUADRATURE_WEIGHTS = np.polynomial.legendre.leggauss(48)


def squared_distances(process):
    embedding = DictVectorizer(sparse=False).fit_transform(process)
    delta = embedding[:, None, :] - embedding[None, :, :]
    return np.einsum("ijk,ijk->ij", delta, delta)


@dataclass(frozen=True)
class ResidualCovariance:
    length: float
    components: np.ndarray
    noise: np.ndarray

    def posterior(self, process, baseline, observations):
        """Update the full joint distribution using revealed endpoint vectors."""
        width = baseline.shape[1]
        noise = np.kron(np.eye(len(baseline)), self.noise)
        basis = process_response.kernels(squared_distances(process), self.length)
        latent = sum(np.kron(k, b) for k, b in zip(basis, self.components, strict=True))
        covariance = latent + noise
        if not observations:
            return baseline.copy(), covariance
        observed = list(observations)
        columns = (np.asarray(observed)[:, None] * width + np.arange(width)).ravel()
        residuals = (np.stack([observations[i] for i in observed]) - baseline[observed]).ravel()
        cross = latent[:, columns]
        gain = np.linalg.solve(covariance[np.ix_(columns, columns)], cross.T).T
        posterior_mean = baseline + (gain @ residuals).reshape(baseline.shape)
        posterior_cov = covariance - gain @ cross.T
        return posterior_mean, (posterior_cov + posterior_cov.T) / 2


def fit_covariance(training):
    """Estimate four positive semidefinite residual covariance terms from OOF errors."""
    weights = process_response.task_weights([{"group": s.source} for s in training])
    distances = [squared_distances([r.process for r in s.recipes]) for s in training]
    length = process_response.training_length(distances, weights)
    errors = [s.measured - s.baseline for s in training]
    width = errors[0].shape[1]
    noise = process_response.MEASUREMENT_COV[:width, :width]
    empirical = sum(w * error.T @ error / len(error) for w, error in zip(weights, errors, strict=True))
    scale = np.sqrt(np.maximum(np.diag(empirical), np.diag(noise)))
    units = np.outer(scale, scale)
    normalized_noise = noise / units
    target_prior = process_response.positive_part(empirical / units - normalized_noise) / 4
    reference = np.repeat(target_prior[None], 4, axis=0)
    strength = 1. / len({s.source for s in training})
    gram, target = np.eye(4) * strength, reference * strength
    for distance, error, weight in zip(distances, errors, weights, strict=True):
        error = error / scale
        basis = process_response.kernels(distance, length)
        weight = weight / len(error) ** 2
        gram += weight * np.einsum("kij,lij->kl", basis, basis)
        moment = np.einsum("ia,kij,jb->kab", error, basis, error)
        moment -= np.trace(basis, axis1=1, axis2=2)[:, None, None] * normalized_noise
        target += weight * moment
    components, _, _ = process_response.fit_psd_components(gram, target, reference)
    return ResidualCovariance(length, components * units, noise)


def normal_gain(mean, std, incumbent):
    diff = mean - incumbent
    z = diff / std
    return diff * ndtr(z) + std * np.exp(-.5 * z**2) / SQRT_2PI


def expected_scores(mean, covariance, candidates, scale, incumbent):
    """Expected bottleneck utility and expected improvement over the incumbent."""
    width = len(scale)
    means = 100. * mean[list(candidates)] / scale
    columns = np.asarray(candidates)[:, None] * width + np.arange(width)
    blocks = covariance[columns[:, :, None], columns[:, None, :]] * (1e4 / np.outer(scale, scale))
    std = np.sqrt(np.diagonal(blocks, axis1=1, axis2=2))
    if width == 1:
        return means[:, 0], normal_gain(means[:, 0], std[:, 0], incumbent)

    # The expected minimum equals the first endpoint minus the positive part of their difference.
    difference_std = np.sqrt(blocks[:, 0, 0] + blocks[:, 1, 1] - 2. * blocks[:, 0, 1])
    utility = means[:, 0] - normal_gain(means[:, 0] - means[:, 1], difference_std, 0.)
    rho = blocks[:, 0, 1] / (std[:, 0] * std[:, 1])
    improvement = np.zeros(len(candidates))
    # Integrate separately over the event that each endpoint is the smaller one.
    for a, b in ((0, 1), (1, 0)):
        low = np.clip((incumbent - means[:, a]) / std[:, a], -10., 10.)
        half_width = (10. - low) / 2
        z = low[:, None] + half_width[:, None] * (1. + QUADRATURE_NODES)
        observed = means[:, a, None] + std[:, a, None] * z
        other_mean = means[:, b, None] + (rho * std[:, b])[:, None] * z
        other_std = std[:, b] * np.sqrt(np.maximum(1. - rho**2, np.finfo(float).eps))
        probability = ndtr((other_mean - observed) / other_std[:, None])
        integrand = (observed - incumbent) * probability * np.exp(-.5 * z**2) / SQRT_2PI
        improvement += half_width * (integrand @ QUADRATURE_WEIGHTS)
    return utility, np.maximum(improvement, 0.)
