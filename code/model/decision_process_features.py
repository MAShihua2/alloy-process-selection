"""Position-independent process descriptors for alloy decision tasks."""

from collections import Counter, defaultdict
from itertools import pairwise
from math import atan, fsum, isfinite, log1p, pi
import re
from statistics import fmean

from .process_fields import COOLING_ALIASES, NUMERIC_FIELDS, _step_kind


THERMAL_OPERATIONS = {
    "age", "anneal", "heat", "hip", "homogenize", "recrystallize", "solution",
    "sps", "thermal", "vacuum_hot_pressing", "water_quench",
}
PHYSICAL_FIELDS = NUMERIC_FIELDS | {
    "cooling_target_c": (1000, False),
    "cooling_duration_h": (24, True),
}
BUILD_FIELDS = {
    "power_w": 300,
    "speed_mm_s": 1500,
    "layer_um": 60,
    "hatch_um": 100,
    "build_plate_c": 500,
    "rotation_deg": 180,
    "beam_um": 100,
    "focus_offset_mm": 10,
}
NUMBER = r"[+-]?(?:\d+(?:\.\d+)?|\.\d+)"
FURNACE_TARGET = re.compile(rf"\bto\s+({NUMBER})\s*°?\s*c\b", re.I)
RAMP_DURATION = re.compile(rf"\bover\s+({NUMBER})\s*(h(?:ours?|rs?)?|min(?:ute)?s?)\b", re.I)
RAMP_RATE = re.compile(rf"\bat\s+({NUMBER})\s*°?\s*c\s*/\s*(h(?:ours?|rs?)?|min(?:ute)?s?)\b", re.I)
RECTANGLE = re.compile(rf"\s*({NUMBER})\s*[x×]\s*({NUMBER})\s*", re.I)
SCAN_ALIASES = {"chess": "chessboard", "checkerboard": "chessboard"}
GEOMETRY_WEIGHTS = {"overall": 1.0, "thermal": 1.0, "operation": 0.65,
                    "path": 0.65, "build": 1.0}


def _number(value):
    if isinstance(value, bool):
        return None
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if isfinite(number) else None


def _scaled(number, scale, logarithmic=False):
    return log1p(number) / log1p(scale) if logarithmic else number / scale


def _emit(features, key, value):
    features[key] = float(value)
    features[f"{key}/reported"] = 1.0


def _token(value):
    return re.sub(r"[^a-z0-9]+", "_", str(value or "").strip().casefold()).strip("_")


def _cooling(step, measurements):
    raw = str(step.get("cooling") or "").strip()
    cooling = _token(raw)
    if cooling in {"", "unknown", "not_reported", "unreported", "not_applicable"}:
        return None
    if not cooling.startswith("furnace"):
        return COOLING_ALIASES.get(cooling, cooling)

    target = FURNACE_TARGET.search(raw)
    duration = RAMP_DURATION.search(raw)
    rate = RAMP_RATE.search(raw)
    if target:
        measurements.setdefault("cooling_target_c", float(target[1]))
    if duration and float(duration[1]) >= 0:
        hours = float(duration[1]) / (60 if duration[2].casefold().startswith("min") else 1)
        measurements.setdefault("cooling_duration_h", hours)
    if rate:
        per_minute = abs(float(rate[1])) / (60 if rate[2].casefold().startswith("h") else 1)
        measurements.setdefault("cooling_rate_c_min", per_minute)
    start = measurements.get("temp_c")
    end = measurements.get("cooling_target_c")
    hours = measurements.get("cooling_duration_h", 0.0)
    if start is not None and end is not None and start >= end and hours > 0:
        measurements.setdefault("cooling_rate_c_min", (start - end) / (60 * hours))
    return "furnace"


def _step_measurements(step):
    result = {}
    for key, (_, logarithmic) in PHYSICAL_FIELDS.items():
        value = _number(step.get(key))
        if value is not None and (not logarithmic or value >= 0):
            result[key] = value
    return result


def _summarize(features, prefix, entries):
    features[f"{prefix}/count"] = float(len(entries))
    measurements = defaultdict(list)
    categories = Counter()
    exposures = []
    for _, values, labels in entries:
        for key, value in values.items():
            measurements[key].append(value)
        categories.update(labels.items())
        if "temp_c" in values and "hold_h" in values:
            temperature_k = max(values["temp_c"] + 273.15, 0)
            # A simple coupled descriptor. The factor is not an activation energy.
            exposures.append(temperature_k / 1000 * _scaled(values["hold_h"], 24, True))

    for (field, category), count in sorted(categories.items()):
        features[f"{prefix}/{field}/{category}/count"] = float(count)
    for key, values in sorted(measurements.items()):
        scale, logarithmic = PHYSICAL_FIELDS[key]
        value = fsum(values) if key in {"hold_h", "cooling_duration_h"} else fmean(values)
        _emit(features, f"{prefix}/{key}", _scaled(value, scale, logarithmic))
        features[f"{prefix}/{key}/coverage"] = len(values) / len(entries)
        if len(values) > 1:
            features[f"{prefix}/{key}/range"] = _scaled(max(values) - min(values), scale, logarithmic)
    if exposures:
        _emit(features, f"{prefix}/temperature_hold", fsum(exposures))


def _build_features(features, recipe):
    values = {key: value for key in BUILD_FIELDS if (value := _number(recipe.get(key))) is not None}
    prefix = "physical/build"
    for key, value in values.items():
        _emit(features, f"{prefix}/{key}", value / BUILD_FIELDS[key])
    strategy = _token(recipe.get("scan_strategy"))
    if strategy:
        features[f"{prefix}/scan/{SCAN_ALIASES.get(strategy, strategy)}"] = 1.0
    stripe = recipe.get("stripe_mm")
    rectangle = RECTANGLE.fullmatch(str(stripe or ""))
    if rectangle:
        sides = sorted(map(float, rectangle.groups()))
        if sides[0] > 0:
            _emit(features, f"{prefix}/stripe_mm/min", sides[0] / 10)
            _emit(features, f"{prefix}/stripe_mm/max", sides[1] / 10)
    else:
        width = _number(stripe)
        if width is not None and width > 0:
            _emit(features, f"{prefix}/stripe_mm/min", width / 10)

    power = values.get("power_w")
    speed = values.get("speed_mm_s")
    hatch = values.get("hatch_um")
    layer = values.get("layer_um")
    if power is not None and power >= 0 and speed is not None and speed > 0:
        line_energy = power / speed
        _emit(features, f"{prefix}/line_energy_j_mm", _scaled(line_energy, 0.3, True))
        if hatch is not None and hatch > 0 and layer is not None and layer > 0:
            energy = line_energy / (hatch * layer * 1e-6)
            _emit(features, f"{prefix}/volume_energy_j_mm3", _scaled(energy, 100, True))


def encode_process(recipe):
    """Encode predecision facts with shared thermal, process and build descriptors.

    The measurements have fixed physical scales. A reporting flag accompanies
    every numeric value so zero remains distinct from an unreported value.
    """
    features = {}
    entries = []
    by_kind = defaultdict(list)
    thermal = []
    for step in recipe.get("steps", ()):
        kind = _step_kind(step)
        measurements = _step_measurements(step)
        labels = {key: value for key in ("atmosphere", "medium", "purpose")
                  if (value := _token(step.get(key)))}
        cooling = _cooling(step, measurements)
        if cooling:
            labels["cooling"] = cooling
        entry = kind, measurements, labels
        entries.append(entry)
        by_kind[kind].append(entry)
        if kind in THERMAL_OPERATIONS or "hold_h" in measurements:
            thermal.append(entry)

    _summarize(features, "physical/overall", entries)
    _summarize(features, "physical/thermal", thermal)
    for kind, operations in sorted(by_kind.items()):
        _summarize(features, f"physical/operation/{kind}", operations)
    for kind, status in sorted(recipe.get("status", {}).items()):
        if status == "no":
            features[f"physical/operation/{_step_kind({'kind': kind})}/reported_absent"] = 1.0

    transitions = Counter((left[0], right[0]) for left, right in pairwise(entries))
    for (left, right), count in sorted(transitions.items()):
        features[f"physical/path/{left}/{right}/count"] = float(count)
    if entries:
        features[f"physical/path/first/{entries[0][0]}"] = 1.0
        features[f"physical/path/last/{entries[-1][0]}"] = 1.0
    temperature_changes = [right[1]["temp_c"] - left[1]["temp_c"] for left, right in pairwise(entries)
                           if "temp_c" in left[1] and "temp_c" in right[1]]
    if temperature_changes:
        _emit(features, "physical/path/temp_change_up_c", max(0.0, *temperature_changes) / 1000)
        _emit(features, "physical/path/temp_change_down_c", -min(0.0, *temperature_changes) / 1000)
    _build_features(features, recipe)
    return features


def process_embedding(features):
    """Use fixed-scale Euclidean coordinates for feedback, even on unseen operations.

    Fit-independent coordinates preserve meaningful distances in a held-out paper.
    Machine identifiers, model predictions and measured properties are excluded.
    """
    coordinates = {}
    for key, value in features.items():
        namespace, _, suffix = key.partition("/")
        group = suffix.partition("/")[0]
        if namespace != "physical" or group not in GEOMETRY_WEIGHTS:
            continue
        weight = GEOMETRY_WEIGHTS[group]
        if key.endswith(("/reported", "/coverage")):
            weight *= 0.25
        if key.endswith("/count"):
            weight *= 0.5
        coordinates[key] = weight * (2 / pi) * atan(value)
    return coordinates


def process_quality(features):
    """Estimate completeness of known process parameters, on a scale from 0 to 1.

    Average the available build and treatment blocks, counting a treatment
    block with unspecified parameters as low completeness. This estimates
    coverage of the recorded inputs and does not validate their accuracy.
    """
    build = ["power_w", "speed_mm_s", "layer_um", "hatch_um"]
    build_known = sum(features.get(f"physical/build/{key}/reported", 0.0) for key in build)
    coverage = [build_known / len(build)] if build_known else []

    if features.get("physical/thermal/count", 0.0):
        thermal = "physical/thermal"
        temperature = features.get(f"{thermal}/temp_c/coverage", 0.0)
        hold = features.get(f"{thermal}/hold_h/coverage", 0.0)
        # A named step is some evidence even when its parameters are missing.
        coverage.append(0.1 + 0.9 * (temperature + hold) / 2)
    elif features.get("physical/overall/count", 0.0):
        overall = "physical/overall"
        numeric_coverage = max(features.get(f"{overall}/{key}/coverage", 0.0)
                               for key in ("temp_c", "hold_h", "reduction_pct", "angle_deg"))
        coverage.append(0.1 + 0.9 * numeric_coverage)
    return fmean(coverage) if coverage else 0.0
