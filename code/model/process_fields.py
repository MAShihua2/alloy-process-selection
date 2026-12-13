"""Encoding utilities for physical process descriptors."""

import re


KIND_NAMES = {
    "annealing": "anneal", "aging": "age", "ageing": "age",
    "casting": "cast", "as_cast": "cast",
    "cold_rolling": "cold_roll", "hot_rolling": "hot_roll", "rolling": "roll",
    "hot_forging": "hot_forge", "forging": "forge",
    "homogenization": "homogenize", "homogenise": "homogenize",
    "solution_treatment": "solution", "recrystallization": "recrystallize",
    "hot_isostatic_pressing": "hip", "spark_plasma_sintering": "sps",
}


def normalized_kind(value):
    key = re.sub(r"[\s-]+", "_", value.strip().casefold())
    return KIND_NAMES.get(key, key)

NUMERIC_FIELDS = {
    "temp_c": (1000, False),
    "hold_h": (24, True),
    "pressure_bar": (2000, True),
    "reduction_pct": (100, False),
    "angle_deg": (360, False),
    "angular_rate_deg_s": (1, True),
    "cooling_rate_c_min": (100, True),
    "heating_rate_c_min": (100, True),
    "temp_low_c": (1000, False),
    "temp_high_c": (1000, False),
    "hold_low_h": (24, True),
    "hold_high_h": (24, True),
    "substeps": (3, False),
}


COOLING_ALIASES = {
    "ac": "air", "air_cooling": "air", "air_cooled": "air",
    "fc": "furnace", "furnace_cooling": "furnace", "furnace_cooled": "furnace",
    "water_cooling": "water", "water_cooled": "water",
    "wq": "water_quench", "water_quenched": "water_quench", "water_quenching": "water_quench",
    "oil_quenched": "oil_quench", "oil_quenching": "oil_quench",
    "not_reported": "unreported", "unknown": "unreported",
}


KINDS = {
    "directional_casting": "directional_cast",
    "friction_stir_processing": "friction_stir_process",
    "fsp": "friction_stir_process",
    "heat_then_water_quench": "heat",
    "unknown": "unreported",
}


def _token(value):
    return re.sub(r"[^\w]+", "_", str(value).strip().casefold()).strip("_")


def _step_kind(step):
    kind = normalized_kind(step.get("kind") or "unreported")
    return KINDS.get(kind, _token(kind))
