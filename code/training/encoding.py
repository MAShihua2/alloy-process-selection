"""Outcome-free canonical and compact views of frozen pre-test feature facts.

Numerical transformations and schemas from the original analysis. The
model fitting, training-only imputation and column selection are in refit.py.
"""

from collections import defaultdict
import math
import re
from itertools import combinations

import numpy as np





VIEWS = ("original", "semantic", "physical")
MAX_STEPS = 8
ELEMENTS = "H He Li Be B C N O F Ne Na Mg Al Si P S Cl Ar K Ca Sc Ti V Cr Mn Fe Co Ni Cu Zn Ga Ge As Se Br Kr Rb Sr Y Zr Nb Mo Tc Ru Rh Pd Ag Cd In Sn Sb Te I Xe Cs Ba La Ce Pr Nd Pm Sm Eu Gd Tb Dy Ho Er Tm Yb Lu Hf Ta W Re Os Ir Pt Au Hg Tl Pb Bi Po At Rn Fr Ra Ac Th Pa U Np Pu Am Cm Bk Cf Es Fm Md No Lr Rf Db Sg Bh Hs Mt Ds Rg Cn Nh Fl Mc Lv Ts Og".split()
DESCRIPTORS = ("atomic_mass", "atomic_size_mismatch", "electronegativity", "electronegativity_spread",
               "element_data_coverage", "elemental_melting_temperature", "valence_electrons", "nominal_grade_reference")
MATERIAL_CORE = tuple(k for k in DESCRIPTORS if k not in {"element_data_coverage", "nominal_grade_reference"})
PARAMS = {"temp_c": (1000, False), "hold_h": (24, True), "pressure_bar": (2000, True),
          "reduction_pct": (100, False), "angle_deg": (360, False), "angular_rate_deg_s": (1, True),
          "cooling_rate_c_min": (100, True), "heating_rate_c_min": (100, True),
          "temp_low_c": (1000, False), "temp_high_c": (1000, False),
          "hold_low_h": (24, True), "hold_high_h": (24, True), "substeps": (3, False)}
OPERATIONS = ("arc_melt", "vacuum_induction_melt", "remelt", "cast", "directional_cast", "drop_cast",
              "lpbf", "anneal", "age", "homogenize", "solution", "stress_relief", "hip", "sps",
              "thermal", "heat", "water_quench", "vacuum_hot_pressing", "recrystallize", "sinter",
              "roll", "cold_roll", "hot_roll", "forge", "cold_forge", "hot_forge", "extrude",
              "draw", "swage", "high_pressure_torsion", "ecap", "friction_stir_process", "other")
ALIASES = {"arc_melting": "arc_melt", "vacuum_induction_melting": "vacuum_induction_melt",
           "remelting": "remelt", "casting": "cast", "aging": "age", "annealing": "anneal",
           "homogenization": "homogenize", "homogenise": "homogenize", "rolling": "roll",
           "cold_rolling": "cold_roll", "hot_rolling": "hot_roll", "forging": "forge",
           "hot_forging": "hot_forge", "hot_isostatic_pressing": "hip", "spark_plasma_sintering": "sps",
           "directional_casting": "directional_cast", "friction_stir_processing": "friction_stir_process"}
HEAT = {"anneal", "age", "homogenize", "solution", "stress_relief", "hip", "sps", "thermal",
        "heat", "water_quench", "vacuum_hot_pressing", "recrystallize", "sinter"}
DEFORM = {"roll", "cold_roll", "hot_roll", "forge", "cold_forge", "hot_forge", "extrude", "draw",
          "swage", "high_pressure_torsion", "ecap", "friction_stir_process"}
CATEGORIES = {"cooling": ("air", "furnace", "water", "water_quench", "oil", "oil_quench", "gas", "other"),
              "atmosphere": ("air", "argon", "nitrogen", "vacuum", "helium", "hydrogen", "inert", "other"),
              "medium": ("copper_mold", "steel_mold", "water", "oil", "other"),
              "purpose": ("recrystallization", "stress_relief", "solution", "aging", "homogenization", "other")}
CATEGORY_ALIASES = {"ac": "air", "air_cooling": "air", "air_cooled": "air", "fc": "furnace",
                    "furnace_cooling": "furnace", "furnace_cooled": "furnace", "wq": "water_quench",
                    "water_quenched": "water_quench", "oil_quenched": "oil_quench"}
BUILD = {"power_w": 300, "speed_mm_s": 1500, "layer_um": 60, "hatch_um": 100,
         "build_plate_c": 500, "rotation_deg": 180, "beam_um": 100, "focus_offset_mm": 10}
BUILD_EXTRA = ("stripe_mm/min", "stripe_mm/max", "point_distance_um", "exposure_time_us",
               "line_energy_j_mm", "volume_energy_j_mm3")
SCANS = ("bidirectional", "chessboard", "cross_scan", "meander", "stripe", "unidirectional", "other")
TEST_NUMERIC = ("temperature_c", "strain_rate_s_inv", "crosshead_speed_mm_min", "gauge_length_mm",
                "gauge_width_mm", "gauge_thickness_mm", "gauge_diameter_mm", "extensometer_gauge_length_mm",
                "orientation_xy_fraction_of_90", "orientation_xz_fraction_of_90")
ROLES = ("homogenize", "solution", "age", "anneal", "hip", "sinter", "other_heat")
GROUPS = ("heat", "deform", "melt", "cast", "build", "other")


def _op(kind):
    token = ALIASES.get(kind, kind)
    return token if token in OPERATIONS else "other"


def _group(kind):
    if kind in HEAT: return "heat"
    if kind in DEFORM: return "deform"
    if kind in {"arc_melt", "vacuum_induction_melt", "remelt"}: return "melt"
    if kind in {"cast", "directional_cast", "drop_cast"}: return "cast"
    return "build" if kind == "lpbf" else "other"


def _role(kind):
    if kind in {"sps", "vacuum_hot_pressing", "sinter"}: return "sinter"
    return kind if kind in ROLES else "other_heat"


def stages(row):
    result = {}
    for key, value in row.items():
        match = re.fullmatch(r"stage(\d+)/kind/(.+)", key)
        if match and value > 0:
            result[int(match[1])] = (match[2], _op(match[2]))
    return [(i, *result[i]) for i in sorted(result)]


def _emit(result, key, value):
    result[key] = float(value)
    result[key + "/reported"] = 1.


def _present(row, key):
    return key in row and row.get(key + "/reported", 0) > 0


def _decoded(row, prefix, parameter):
    key = prefix + "/" + parameter
    if not _present(row, key): return None
    scale, logarithmic = PARAMS[parameter]
    return math.expm1(row[key] * math.log1p(scale)) if logarithmic else row[key] * scale


def _scaled(value, parameter):
    scale, logarithmic = PARAMS[parameter]
    return math.log1p(value) / math.log1p(scale) if logarithmic else value / scale


def _thermal_exposure(row):
    key = "physical/thermal/temperature_hold"
    if _present(row, key): return row[key]
    # A documented absence is a real zero of treatment exposure, not an
    # unknown temperature or duration. Never infer zero from missing steps.
    if row.get("lpbf/treatment/n", 0) > 0 and not any(kind in HEAT for _, _, kind in stages(row)):
        return 0.
    return None


def semantic(row):
    """Keep one ordered copy of each fact, not repeated final/shared/physical summaries."""
    result, unknown = {}, []
    for element in ELEMENTS:
        if "element/" + element in row: result["element/" + element] = row["element/" + element]
    for name in DESCRIPTORS:
        key = "descriptor/" + name
        if key in row: _emit(result, key, row[key])
    for index, raw_kind, kind in stages(row):
        if index > MAX_STEPS:
            raise ValueError("Ordered process exceeds predeclared eight-stage schema")
        prefix = f"step{index}"
        result[prefix + "/operation/" + kind] = 1.
        result[prefix + "/group/" + _group(kind)] = 1.
        if kind == "other": unknown.append(f"stage{index}/kind/{raw_kind}")
        for parameter in PARAMS:
            key = f"stage{index}/{parameter}"
            if _present(row, key): _emit(result, prefix + "/" + parameter, row[key])
        for category, values in CATEGORIES.items():
            for key, value in row.items():
                marker = f"stage{index}/{category}/"
                if key.startswith(marker) and value > 0:
                    raw = key[len(marker):]; token = CATEGORY_ALIASES.get(raw, raw)
                    if token not in values: token = "other"; unknown.append(key)
                    result[f"{prefix}/{category}/{token}"] = 1.
    for kind in OPERATIONS:
        absent = any(value > 0 and _op(key.split("/", 1)[1]) == kind for key, value in row.items()
                     if key.startswith("reported_absent/"))
        if absent: result["absent/" + kind] = 1.
        reported = any(value > 0 and _op(key.split("/", 1)[1]) == kind for key, value in row.items()
                       if key.startswith("reported_present/"))
        if reported and not any(op == kind for _, _, op in stages(row)): result["present/" + kind] = 1.
    for name in BUILD.keys() | set(BUILD_EXTRA):
        key = "physical/build/" + name
        if _present(row, key): _emit(result, "build/" + name, row[key])
    exposure = _thermal_exposure(row)
    if exposure is not None: _emit(result, "heat/exposure_proxy", exposure)
    for key, value in row.items():
        if key.startswith("physical/build/scan/") and value > 0:
            raw = key.split("/scan/", 1)[1]
            token = {"chess": "chessboard", "checkerboard": "chessboard"}.get(raw, raw)
            if token not in SCANS: token = "other"; unknown.append(key)
            result["build/scan/" + token] = 1.
    for name in TEST_NUMERIC:
        key = "test/" + name
        known = row.get("test/temperature_known", 0) if name == "temperature_c" else row.get(key + "/reported", 0)
        if name.startswith("orientation_"): known = row.get("test/orientation_angles_reported", 0)
        if key in row and known > 0: _emit(result, key, row[key])
    for direction in ("bd", "td"):
        if row.get("test/direction/" + direction, 0) > 0: result["test/direction/" + direction] = 1.
    if any(v > 0 for k, v in row.items() if k.startswith("test/direction/") and k.rsplit("/", 1)[1] not in {"bd", "td"}):
        result["test/direction/other"] = 1.
    if row.get("test/ambient_reported", 0) > 0: result["test/ambient_reported"] = 1.
    for form in ("ingot", "mold", "cold_rolled_sheet", "billet", "sheet"):
        for dimension in ("length_mm", "width_mm", "thickness_mm", "diameter_mm"):
            key = f"preform/{form}/{dimension}"
            if _present(row, key): _emit(result, key, row[key])
    return result, unknown


def physical(row):
    """Compact shared material descriptors and role-based quantitative process facts."""
    result, unknown = {}, []
    for name in MATERIAL_CORE:
        key = "descriptor/" + name
        if key in row: _emit(result, "material/" + name, row[key])
    result["material/nominal_reference"] = row.get("descriptor/nominal_grade_reference", 0.)
    result["material/property_coverage"] = row.get("descriptor/element_data_coverage", 0.)
    steps, thermal, deform = stages(row), defaultdict(list), []
    for index, raw_kind, kind in steps:
        if kind == "other": unknown.append(f"stage{index}/kind/{raw_kind}")
        if kind in HEAT: thermal[_role(kind)].append(index)
        if kind in DEFORM: deform.append((index, kind))
    for role in ROLES:
        indices = thermal[role]
        result[f"heat/{role}/present"] = float(bool(indices))
        absent_names = {role}
        if not indices and any(row.get("reported_absent/" + k, 0) > 0 for k in absent_names):
            result[f"heat/{role}/explicit_absence"] = 1.
    pressure = [_decoded(row, f"stage{i}", "pressure_bar") for i, _, kind in steps if kind in HEAT]
    pressure = [v for v in pressure if v is not None]
    if pressure: _emit(result, "heat/pressure_bar", _scaled(max(pressure), "pressure_bar"))
    heat_indices = [i for i, _, kind in steps if kind in HEAT]
    if heat_indices:
        for parameter in ("temp_c", "hold_h", "cooling_rate_c_min"):
            value = _decoded(row, f"stage{heat_indices[-1]}", parameter)
            if value is not None: _emit(result, "heat/final/" + parameter, _scaled(value, parameter))
        for parameter in ("temp_c", "hold_h"):
            known = [_decoded(row, f"stage{i}", parameter) for i in heat_indices[:-1]]
            known = [value for value in known if value is not None]
            if known:
                value = max(known) if parameter == "temp_c" else sum(known)
                _emit(result, "heat/prior/" + parameter, _scaled(value, parameter))
    for left, right in combinations(ROLES, 2):
        value = sum((1 if i < j else -1) for i in thermal[left] for j in thermal[right])
        result[f"sequence/heat_order/{left}/{right}"] = float(value)
    if heat_indices:
        for key, value in row.items():
            prefix = f"stage{heat_indices[-1]}/cooling/"
            if key.startswith(prefix) and value > 0:
                token = CATEGORY_ALIASES.get(key[len(prefix):], key[len(prefix):])
                token = "quench" if token in {"water", "water_quench", "oil", "oil_quench"} else token
                if token not in {"air", "furnace", "quench"}: token = "other"; unknown.append(key)
                result["heat/last_cooling/" + token] = 1.
    for parameter in ("reduction_pct", "temp_c", "pressure_bar", "angle_deg", "angular_rate_deg_s"):
        known = [_decoded(row, f"stage{i}", parameter) for i, _ in deform]
        known = [v for v in known if v is not None]
        if known:
            value = (100 * (1-math.prod(1-v/100 for v in known)) if parameter == "reduction_pct" else
                     sum(known)/len(known))
            _emit(result, "deform/" + parameter, _scaled(value, parameter))
    for kind in ("cold_roll", "hot_roll", "roll", "forge", "high_pressure_torsion", "other"):
        present = any((k == kind or kind == "forge" and k in {"forge", "hot_forge", "cold_forge"}
                       or kind == "other" and k not in {"cold_roll", "hot_roll", "roll", "forge", "hot_forge", "cold_forge", "high_pressure_torsion"}) for _, k in deform)
        result["deform/type/" + kind] = float(present)
    for kind in ("roll", "cold_roll", "hot_roll", "forge", "cold_forge", "hot_forge", "high_pressure_torsion"):
        if row.get("reported_absent/" + kind, 0) > 0: result["deform/absent/" + kind] = 1.
    if row.get("reported_present/forge", 0) > 0: result["deform/type/forge"] = 1.
    _emit(result, "sequence/steps", len(steps))
    for side, selected in (("first", steps[:1]), ("last", steps[-1:])):
        for _, _, kind in selected: result[f"sequence/{side}/{_group(kind)}"] = 1.
    _emit(result, "sequence/deform_before_heat", sum(i < j for i, _, a in steps for j, _, z in steps if a in DEFORM and z in HEAT))
    _emit(result, "sequence/heat_before_deform", sum(i < j for i, _, a in steps for j, _, z in steps if a in HEAT and z in DEFORM))
    for name in BUILD.keys() | set(BUILD_EXTRA):
        key = "physical/build/" + name
        if _present(row, key): _emit(result, "build/" + name, row[key])
    exposure = _thermal_exposure(row)
    if exposure is not None: _emit(result, "heat/exposure_proxy", exposure)
    for key, value in row.items():
        if key.startswith("physical/build/scan/") and value > 0:
            raw = key.split("/scan/", 1)[1]; token = {"chess": "chessboard", "checkerboard": "chessboard"}.get(raw, raw)
            if token not in SCANS: token = "other"; unknown.append(key)
            result["build/scan/" + token] = 1.
    for name in ("temperature_c", "strain_rate_s_inv", "orientation_xy_fraction_of_90", "orientation_xz_fraction_of_90"):
        key = "test/" + name
        known = row.get("test/temperature_known", 0) if name == "temperature_c" else row.get(key + "/reported", 0)
        if name.startswith("orientation_"): known = row.get("test/orientation_angles_reported", 0)
        if key in row and known > 0: _emit(result, key, row[key])
    for direction in ("bd", "td"):
        if row.get("test/direction/" + direction, 0) > 0: result["test/direction/" + direction] = 1.
    return result, unknown


def schema(view):
    numeric, flags, zeros = [], [], []
    def num(key): numeric.append(key); flags.append(key + "/reported")
    if view == "semantic":
        zeros += ["element/" + e for e in ELEMENTS]
        for name in DESCRIPTORS: num("descriptor/" + name)
        for i in range(1, MAX_STEPS+1):
            zeros += [f"step{i}/operation/{k}" for k in OPERATIONS]
            zeros += [f"step{i}/group/{k}" for k in GROUPS]
            for p in PARAMS: num(f"step{i}/{p}")
            for field, levels in CATEGORIES.items(): zeros += [f"step{i}/{field}/{v}" for v in levels]
        zeros += [status + "/" + k for status in ("absent", "present") for k in OPERATIONS] + ["test/direction/" + k for k in ("bd", "td", "other")] + ["test/ambient_reported"]
        for name in TEST_NUMERIC: num("test/" + name)
        for form in ("ingot", "mold", "cold_rolled_sheet", "billet", "sheet"):
            for dim in ("length_mm", "width_mm", "thickness_mm", "diameter_mm"): num(f"preform/{form}/{dim}")
    elif view == "physical":
        for name in MATERIAL_CORE: num("material/" + name)
        zeros += ["material/nominal_reference", "material/property_coverage"]
        for role in ROLES:
            zeros += [f"heat/{role}/present", f"heat/{role}/explicit_absence"]
        num("heat/pressure_bar")
        for p in ("temp_c", "hold_h", "cooling_rate_c_min"): num("heat/final/" + p)
        for p in ("temp_c", "hold_h"): num("heat/prior/" + p)
        zeros += [f"sequence/heat_order/{a}/{z}" for a, z in combinations(ROLES, 2)]
        zeros += ["heat/last_cooling/" + k for k in ("air", "furnace", "quench", "other")]
        for p in ("reduction_pct", "temp_c", "pressure_bar", "angle_deg", "angular_rate_deg_s"): num("deform/" + p)
        zeros += ["deform/type/" + k for k in ("cold_roll", "hot_roll", "roll", "forge", "high_pressure_torsion", "other")]
        zeros += ["deform/absent/" + k for k in ("roll", "cold_roll", "hot_roll", "forge", "cold_forge", "hot_forge", "high_pressure_torsion")]
        for p in ("steps", "deform_before_heat", "heat_before_deform"): num("sequence/" + p)
        for side in ("first", "last"): zeros += [f"sequence/{side}/{k}" for k in GROUPS]
        for name in ("temperature_c", "strain_rate_s_inv", "orientation_xy_fraction_of_90", "orientation_xz_fraction_of_90"): num("test/" + name)
        zeros += ["test/direction/" + k for k in ("bd", "td")]
    else:
        raise ValueError("Only canonical views have a fixed schema")
    for name in sorted(BUILD.keys() | set(BUILD_EXTRA)): num("build/" + name)
    num("heat/exposure_proxy")
    zeros += ["build/scan/" + k for k in SCANS]
    names = tuple(sorted(numeric + flags + zeros))
    if len(names) != len(set(names)): raise ValueError("Duplicate schema coordinate")
    return names, frozenset(numeric)


def block_facts(row, block):
    """Read only frozen pre-test input facts; no labels or provenance identifiers."""
    if block == "material":
        return {k: float(value) for k, value in row.items()
                if k.startswith(("element/", "grade/", "family/"))}, []
    facts, unknown = semantic(row)
    if block == "sequence":
        return {k: value for k, value in facts.items()
                if k.startswith(("step", "absent/", "present/"))}, [k for k in unknown if k.startswith("stage")]
    if block == "test":
        physical_names = set(schema("physical")[0])
        result = {k: value for k, value in facts.items()
                  if k.startswith("test/") and k not in physical_names}
        novel = []
        for key, value in row.items():
            if key.startswith("test/test_mode/") and value > 0:
                token = key.rsplit("/", 1)[1]
                if token not in {"T", "C"}:
                    novel.append(key)
                    token = "other"
                result["test/test_mode/" + token] = 1.
        return result, novel
    raise ValueError("Unknown restoration block: " + block)


def block_schema(block, training_rows):
    semantic_names, semantic_numeric = schema("semantic")
    if block == "material":
        # Element axes are predeclared; identity categories use training X only.
        names = {"element/" + symbol for symbol in ELEMENTS}
        names.update(k for row in training_rows for k in row if k.startswith(("grade/", "family/")))
        return tuple(sorted(names)), frozenset()
    if block == "sequence":
        names = {k for k in semantic_names if k.startswith(("step", "absent/", "present/"))}
    elif block == "test":
        physical_names = set(schema("physical")[0])
        names = {k for k in semantic_names if k.startswith("test/") and k not in physical_names}
        names.update("test/test_mode/" + mode for mode in ("T", "C", "other"))
    else:
        raise ValueError("Unknown restoration block: " + block)
    return tuple(sorted(names)), frozenset(names & semantic_numeric)
