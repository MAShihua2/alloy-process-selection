"""Repeat the main grid and verify the selections in Figs. S2 and S7 and Tables S2 and S6.

Adapted from the study's parameter sweep and LPBF calibration scripts.
Candidate pools, initial predictions, response models, measured anchors,
and matched contrasts are fixed. Tuning on the evaluation series is
retrospective. This script does not tune on the independent cohort.
"""

import csv
import sys
from collections import Counter, defaultdict
from dataclasses import asdict, dataclass, replace
from itertools import product
from math import log
from pathlib import Path

import numpy as np
from scipy.special import ndtr
from threadpoolctl import threadpool_limits

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "code"))
from feedback_fit.refit_feedback import input_data, read, require
from model import selection as r5, literature_update as literature

RECORDS = ROOT / "data/records"
MAIN = RECORDS / "recipe_selection_shortfalls_2026-11-24_v1"
LIT = RECORDS / "recipe_selection_knowledge_2026-11-24_v2"
SWEEP = RECORDS / "recipe_selection_parameter_sweep_2026-12-02_v1"
GRID = read(SWEEP / "protocol.json")["grid"]
SCALES = GRID["latent_sd_per_endpoint"]
SHRINKAGES = GRID["feedback_shrinkage"]
FAMILIES = GRID["literature_weights"]
BANDS = GRID["shortlist_bands"]
DEFAULT_SHRINKAGE = r5.ridge.SUPPORT_SHRINKAGE
BASELINE = "R5"


def forecast_r5(choice, model, features, scale):
    """Reproduce the R5 marginal and joint scores in the saved candidate order."""
    ids = (choice["start"], choice["first"], *choice["remaining"])
    candidates = tuple(choice["remaining"])
    baseline = np.asarray([choice["baseline_predictions"][sid] for sid in ids])
    revealed = {sid: np.asarray(y) for sid, y in choice["revealed_for_second_trial"].items()}
    if set(revealed) != set(ids[:2]):
        raise ValueError("Only the start and first assay can be revealed")
    observations = {i: revealed[sid] for i, sid in enumerate(ids[:2])}
    process = tuple(features[sid] for sid in ids)
    mean_full = r5.ridge_forecast(model["ridge"], process, baseline, observations)
    noise = np.asarray(model["measurement_covariance"])
    covariance = r5.joint.ResidualCovariance(
        model["kernel_length"], np.asarray(model["covariance_components"]), noise
    )
    _, cov = covariance.posterior(process, baseline, observations)
    width = baseline.shape[1]
    mean_cube, cov_cube = mean_full[2:], cov[2 * width :, 2 * width :]
    incumbent = 100.0 * max(np.min(y / scale) for y in observations.values())
    scores = expected(means=mean_cube, cov=cov_cube, scale=scale, incumbent=incumbent)
    stored = [choice["second_trial_scores"][BASELINE][sid] for sid in candidates]
    np.testing.assert_allclose(scores, stored, atol=1e-9, rtol=0.0)
    if winner(candidates, scores) != choice["second_trial"][BASELINE]:
        raise ValueError("R5 choice failed reproduction")
    return revealed, candidates, mean_cube, cov_cube, noise, incumbent, scores


def expected(means, cov, scale, incumbent):
    return r5.joint.expected_scores(means, cov, tuple(range(len(means))), scale, incumbent)[0]


def winner(candidates, scores):
    return candidates[int(np.argmax(np.round(scores, 9)))]


def unshrunk_correction(model, candidates, anchors, process, baseline):
    """Ridge residual propagation before applying n / (n + k)."""
    coefficients = model["coefficients"]
    deltas = []
    for sid in candidates:
        correction, mass = np.zeros_like(baseline[sid]), 0.0
        for aid, measured in anchors.items():
            features, distance = r5.ridge.change_features(
                process[aid], process[sid], measured, baseline[aid], baseline[sid]
            )
            residual = measured - baseline[aid]
            for name, value in features.items():
                if name in coefficients:
                    residual += value * np.asarray(coefficients[name])
            proximity = 1.0 / (1.0 + distance)
            support = min(1.0, model["max_distance"] / distance) if distance else 1.0
            correction += proximity * support * residual
            mass += proximity
        deltas.append(correction / mass)
    return np.stack(deltas)


@dataclass(frozen=True)
class Forecast:
    anchors: dict
    ids: tuple
    mean: np.ndarray
    covariance: np.ndarray
    noise: np.ndarray
    scale: np.ndarray
    baseline: np.ndarray
    correction: np.ndarray
    training_sources: int

    def revised_mean(self, k):
        if k == DEFAULT_SHRINKAGE:
            return self.mean
        n = self.training_sources
        return np.maximum(self.baseline + n / (n + k) * self.correction, 0.0)

    @classmethod
    def frozen(cls, choice, model, process, scale):
        anchors, ids, mu, cov, noise, _, _ = forecast_r5(choice, model, process, scale)
        base = {sid: np.asarray(y) for sid, y in choice["baseline_predictions"].items()}
        correction = unshrunk_correction(model["ridge"], ids, anchors, process, base)
        original = np.stack([base[sid] for sid in ids])
        n = len(model["ridge"]["training_sources"])
        np.testing.assert_allclose(
            np.maximum(original + n / (n + DEFAULT_SHRINKAGE) * correction, 0.0),
            mu,
            atol=1e-9,
            rtol=0.0,
        )
        return cls(anchors, ids, mu, cov, noise, scale, original, correction, n)


def observed_contrast(forecast, edge, target):
    if edge.right == target:
        return 1.0, -forecast.anchors[edge.left][edge.endpoint]
    return -1.0, forecast.anchors[edge.right][edge.endpoint]


def update_literature(forecast, edges, weight, k):
    """R11's directly matched updates, with a multiplier on evidence strength."""
    mu, cov, noise = forecast.revised_mean(k), forecast.covariance, forecast.noise
    if not edges or weight == 0.0:
        return mu, cov
    if weight == 1.0:
        return literature.update_matched_recipes(
            mu, cov, noise, forecast.ids, forecast.anchors, edges
        )
    updated = mu.copy()
    posterior = np.zeros_like(cov)
    width = mu.shape[1]
    for i, sid in enumerate(forecast.ids):
        block = slice(i * width, (i + 1) * width)
        matches = [edge for edge in edges if sid in (edge.left, edge.right)]
        counts = Counter(edge.source for edge in matches)
        latent = cov[block, block] - noise
        estimate = mu[i].copy()
        for edge in sorted(matches, key=lambda x: (x.source, x.left, x.right, x.endpoint, x.rule)):
            sign, offset = observed_contrast(forecast, edge, sid)
            j = edge.endpoint
            if edge.delta is not None:
                weakened = replace(edge, transfer_sd=edge.transfer_sd / np.sqrt(weight))
                axis = np.zeros(len(estimate))
                axis[j] = sign
                estimate, latent = literature._factor(
                    estimate,
                    latent,
                    axis,
                    offset,
                    weakened,
                    counts[edge.source],
                    use_numbers=True,
                    direction=1,
                )
            else:
                cross = edge.sign * sign * latent[:, j]
                variance = latent[j, j] + literature.DIRECTION_SLACK[j] ** 2
                scale = np.sqrt(variance)
                z = edge.sign * (sign * estimate[j] + offset) / scale
                mass = np.expm1(weight * np.log(literature.ODDS_LIMIT) / counts[edge.source])
                ratio = mass * np.exp(-0.5 * z * z) / (np.sqrt(2 * np.pi) * (1.0 + mass * ndtr(z)))
                estimate += cross * ratio / scale
                latent -= np.outer(cross, cross) * (z * ratio + ratio**2) / variance
        updated[i] = np.maximum(estimate, 0.0)
        posterior[block, block] = (latent + latent.T) / 2.0 + noise
    return updated, posterior


def shrink_covariance(covariance, noise, ratio):
    """Shrink latent uncertainty while preserving the measurement noise floor."""
    repeats = len(covariance) // len(ratio)
    floor = np.kron(np.eye(repeats), noise)
    factor = np.tile(ratio, repeats)
    return (covariance - floor) * np.outer(factor, factor) + floor


@dataclass(frozen=True)
class Setting:
    feedback_shrinkage: float
    strength_sd: float
    elongation_sd: float | None
    literature_weight: float
    shortlist_band: float | None

    @property
    def sd(self):
        return (
            (self.strength_sd,)
            if self.elongation_sd is None
            else (self.strength_sd, self.elongation_sd)
        )

    def distance_from_default(self):
        return (
            sum(abs(log(sd)) for sd in self.sd)
            + abs(log((self.feedback_shrinkage + 1.0) / (DEFAULT_SHRINKAGE + 1.0)))
            + (abs(log(self.literature_weight)) if self.literature_weight else 0.0)
            + (self.shortlist_band or 0.0)
        )


@dataclass(frozen=True)
class Group:
    name: str
    dataset: str
    source: str
    forecast: Forecast
    edges: tuple
    default_choices: dict

    def __post_init__(self):
        known, candidates = set(self.forecast.anchors), set(self.forecast.ids)
        for edge in self.edges:
            endpoints = {edge.left, edge.right}
            if (
                edge.rule == "strict_paired"
                or len(endpoints & known) != 1
                or len(endpoints & candidates) != 1
            ):
                raise ValueError(
                    f"Expected a directly matched R11 contrast for {self.name}: {edge}"
                )


@dataclass(frozen=True)
class Outcomes:
    utility: dict
    retain: tuple
    hits: np.ndarray
    gain: np.ndarray
    oracle_gain: float

    @classmethod
    def score(cls, group, readings):
        forecast = group.forecast
        start, first = forecast.anchors
        if set(readings) != {start, first, *forecast.ids}:
            raise ValueError(f"Scoring inputs differ from locked candidates in {group.name}")
        utility = {
            sid: 100.0 * float(np.min(np.asarray(y) / forecast.scale))
            for sid, y in readings.items()
        }
        retained = tuple(max((start, first, sid), key=utility.__getitem__) for sid in forecast.ids)
        final = np.array([utility[sid] for sid in retained])
        oracle = max(utility.values())
        return cls(
            utility,
            retained,
            oracle - final <= 1e-8,
            final - utility[start],
            oracle - utility[start],
        )


def grid(dataset, method):
    strength, elongation = ((1.0,), (None,)) if dataset == "Zenodo" else (SCALES,) * 2
    return tuple(
        Setting(*p) for p in product(SHRINKAGES, strength, elongation, FAMILIES[method], BANDS)
    )


def default(dataset, method):
    weight = 0.0 if method == "R5" else 1.0
    return Setting(DEFAULT_SHRINKAGE, 1.0, None if dataset == "Zenodo" else 1.0, weight, None)


def load_groups(recipes):
    locked = read(MAIN / "choices_before_scoring.json")
    models = read(MAIN / "response_models.json")
    matched = read(LIT / "choices_before_scoring.json")
    cases = read(ROOT / "data/training/holdouts.json")["groups"]
    scales = read(LIT / "protocol.json")["normalization"]
    development = []
    for name, choice in locked.items():
        case = cases[name]
        dataset, source = case["dataset"], case["source"]
        model = models[choice["fold"]]
        sealed = matched[name]
        if model["held_source"] != source or any(
            choice[field] != sealed[field]
            for field in ("start", "first", "remaining", "revealed_for_second_trial")
        ):
            raise ValueError(f"R5 and R11 inputs differ or use the wrong held-out model for {name}")
        forecast = Forecast.frozen(
            choice,
            model,
            {sid: recipes[sid].process for sid in case["states"]},
            np.asarray(scales[dataset]),
        )
        edges = tuple(literature.Contrast(**row) for row in sealed["evidence_by_version"]["R11"])
        development.append(
            Group(
                name,
                dataset,
                source,
                forecast,
                edges,
                {"R5": choice["second_trial"]["R5"], "R11": sealed["second_trial"]["R11"]},
            )
        )
    return development


def choose(group, settings):
    """Compute each corrected distribution once per feedback/weight and each ranking once per SD."""
    grouped = defaultdict(lambda: defaultdict(list))
    forecast = group.forecast
    # Weight has no effect for an episode with no matches.
    for p in settings:
        grouped[p.feedback_shrinkage, p.literature_weight if group.edges else 0.0][p.sd].append(p)
    result = {}
    for (k, weight), by_sd in grouped.items():
        mu, cov = update_literature(forecast, group.edges, weight, k)
        point = (100.0 * mu / forecast.scale).min(axis=1)
        gap = point.max() - point
        slots = {
            band: np.arange(len(mu)) if band is None else np.flatnonzero(gap <= band)
            for band in BANDS
        }
        for sd, variants in by_sd.items():
            covariance = (
                cov
                if all(s == 1.0 for s in sd)
                else shrink_covariance(cov, forecast.noise, np.asarray(sd))
            )
            scores = np.round(expected(mu, covariance, forecast.scale, 0.0), 9)
            for p in variants:
                eligible = slots[p.shortlist_band]
                result[p] = int(eligible[np.argmax(scores[eligible])])
    return result


def verify_defaults(groups, choices):
    for group in groups:
        for method, previous in group.default_choices.items():
            current = group.forecast.ids[choices[group.name][default(group.dataset, method)]]
            if current != previous:
                raise ValueError(
                    f"Frozen {method} second choice changed for {group.name}: {current} != {previous}"
                )


def verify_s2(groups, plans):
    """Check both fixed variants against the same locked anchors and the default R11 rule."""
    with (ROOT / "data/analysis/s2_choices.csv").open(encoding="utf-8", newline="") as f:
        records = list(csv.DictReader(f))
    rows = {row["group"]: row for row in records}
    require(len(rows) == len(records) == len(groups), "Incomplete S2 series")
    for g in groups:
        row = rows[g.name]
        require((row["start"], row["first"]) == tuple(g.forecast.anchors), g.name)
        baseline = default(g.dataset, "R11")
        settings = {
            "default_k2": baseline,
            "filter_k2": replace(baseline, shortlist_band=1.0),
            "unfiltered_k8": replace(baseline, feedback_shrinkage=8.0),
        }
        for field, setting in settings.items():
            sid = g.forecast.ids[plans[g.name][setting]]
            require(sid == row[field], f"S2 choice differs for {g.name}, {field}")
    print(f"Verified all three S2 rules for {len(groups)} series.")


def ordered(settings, groups, plans, outcomes):
    """Keep the grid's raw group-weighted hit counts and mean cumulative gains."""
    choices = np.array([[plans[g.name][p] for p in settings] for g in groups])
    hits = np.stack(
        [outcomes[g.name].hits[indices] for g, indices in zip(groups, choices, strict=True)]
    )
    gains = np.stack(
        [outcomes[g.name].gain[indices] for g, indices in zip(groups, choices, strict=True)]
    )
    return dict(
        zip(
            settings,
            zip(hits.sum(axis=0).tolist(), gains.mean(axis=0).tolist(), strict=True),
            strict=True,
        )
    )


def select(metrics, priority):
    def key(p):
        hits, gain = metrics[p]
        hit_key, gain_key = -hits, -round(gain, 10)
        objectives = (hit_key, gain_key) if priority == "hits" else (gain_key, hit_key)
        return (*objectives, p.distance_from_default())

    return min(metrics, key=key)


def read_csv(name):
    with (SWEEP / name).open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def verify_row(row, saved):
    for key, value in row.items():
        if key == "mean_gain_points":
            require(abs(value - float(saved[key])) <= 1e-10, f"Gain mismatch for {row}")
        else:
            require(
                saved[key] == ("" if value is None else str(value)), f"{key} mismatch for {row}"
            )


def run():
    readings, recipes = input_data()
    groups = load_groups(recipes)
    datasets = {d: [g for g in groups if g.dataset == d] for d in ("Borg", "Zenodo", "LPBF")}
    require(tuple(map(len, datasets.values())) == (8, 13, 22), "Unexpected roster")
    grids = {(d, m): grid(d, m) for d in datasets for m in FAMILIES}
    require({f"{d}/{m}": len(v) for (d, m), v in grids.items()} == GRID["grid_sizes"], "Grid size")
    plans = {g.name: choose(g, (*grids[g.dataset, "R5"], *grids[g.dataset, "R11"])) for g in groups}
    verify_defaults(groups, plans)
    verify_s2(groups, plans)
    # Reveal the remaining measurements only after generating all choices.
    outcomes = {
        g.name: Outcomes.score(
            g, {sid: readings[sid] for sid in (*g.forecast.anchors, *g.forecast.ids)}
        )
        for g in groups
    }
    rows, selected = [], []
    choices = read(SWEEP / "selected_choices_scored.json")
    # Both objectives selected the same settings in this archive. Check each
    # objective independently against the shared summary and its own choices.
    selected_metrics = read_csv("selected_metrics.csv")
    for (dataset, method), settings in grids.items():
        subset = datasets[dataset]
        scores = ordered(settings, subset, plans, outcomes)

        def record(p):
            hits, gain = scores[p]
            return dict(
                cohort="development",
                dataset=dataset,
                method=method,
                groups=len(subset),
                optimal_hits=hits,
                mean_gain_points=gain,
                **asdict(p),
            )

        rows.extend(record(p) for p in settings)
        for label, priority in (("selected", "hits"), ("mean_priority", "gain")):
            best = select(scores, priority)
            summary = record(best)
            saved = [
                r
                for r in selected_metrics
                if r["cohort"] == "development"
                and r["dataset"] == dataset
                and r["method"] == method
            ]
            require(len(saved) == 1, f"Expected one {label} summary for {dataset} {method}")
            verify_row(summary, saved[0])
            cases = {r["group"]: r for r in choices[label]["development"][method]}
            for g in subset:
                reference = cases[g.name]
                sid = g.forecast.ids[plans[g.name][best]]
                require(
                    asdict(best) == reference["parameters"] and reference["choice"] == sid,
                    f"{g.name} {label} {method} choice",
                )
            selected.append(dict(priority=priority, **summary))
        print(dataset, method, scores[select(scores, "hits")], flush=True)

    original = read_csv("grid_metrics.csv")
    require(len(rows) == len(original) == 14256 and len(selected) == 12, "Incomplete grid")
    for row, saved in zip(rows, original, strict=True):
        verify_row(row, saved)
    output = ROOT / "generated"
    output.mkdir(exist_ok=True)
    for name, records in [("grid_metrics.csv", rows), ("grid_selected.csv", selected)]:
        with (output / name).open("w", encoding="utf-8", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=list(records[0]))
            writer.writeheader()
            writer.writerows(records)
    print(
        "Verified 14,256 grid rows and six settings per objective, including all selected second trials."
    )


if __name__ == "__main__":
    with threadpool_limits(limits=1):
        run()
