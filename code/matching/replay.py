"""Regenerate final literature matches from process records and two revealed observations.

Adapted from recipe_literature.py. The input recipes already contain split steps.
The source-disjoint R11 rule uses the low-temperature age direction.
"""
import argparse
import csv
import json
from collections import Counter
from dataclasses import asdict, dataclass
from itertools import combinations
from math import hypot, isclose
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from condition_units import physical_recipe


HERE = Path(__file__).resolve().parents[2] / "inputs/matching"
OUTPUTS = HERE.parent / "records"
KNOWLEDGE = OUTPUTS / "recipe_selection_knowledge_2026-11-24_v2"
PLAN = OUTPUTS / "recipe_selection_shortfalls_2026-11-24_v1"
RECIPES = OUTPUTS / "recipe_selection_agent_2026-11-30_v1"
POINT_TOL = 1e-6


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


def ambient_tensile(other):
    if not other.get("test/test_mode/T"):
        return False
    temperature = other.get("test/temperature_c")
    return temperature is None or .015 <= temperature <= .035


def canonical_route(point):
    _, steps, other = point
    normalized = []
    for step in steps:
        fields = dict(step)
        # A recorded 20 C roll and an explicitly called cold roll denote the same operation.
        if fields.get("kind/roll") and -30. <= fields.get("temp_c", 500.) <= 60.:
            fields["kind/cold_roll"] = fields.pop("kind/roll")
            if "operation/roll" in fields:
                fields["operation/cold_roll"] = fields.pop("operation/roll")
        normalized.append(tuple(sorted(fields.items())))
    return tuple(normalized), other


def ordered_routes(left, right):
    """Return the process order for a one-step addition or an unchanged prefix."""
    if len(left[1]) <= len(right[1]):
        return left, right
    return right, left


def add_step(left, right, operation):
    return (len(right) == len(left) + 1 and right[:-1] == left
            and dict(right[-1]).get("kind/" + operation))


def in_range(value, lower, upper):
    return value is not None and lower - POINT_TOL <= value <= upper + POINT_TOL


def fractions(material):
    return {item[0].removeprefix("element/"): item[1] for item in material
            if isinstance(item, tuple) and item[0].startswith("element/")}


def heavy_roll(step):
    fields = dict(step)
    return fields.get("kind/cold_roll") and in_range(fields.get("reduction_pct"), 60., 95.)


def restricted_anneal(step, temperature, hold, *, radius=15.):
    fields = dict(step)
    return (fields.get("kind/anneal") and in_range(fields.get("temp_c"), temperature-radius, temperature+radius)
            and in_range(fields.get("hold_h"), .8*hold, 1.25*hold))


def locally_supports_softening(routes, observations):
    if len(observations) != 2:
        return False
    (a, y_a), (b, y_b) = observations.items()
    left, right = routes[a], routes[b]
    if not left or left[:-1] != right[:-1] or len(left) != len(right):
        return False
    a_step, b_step = dict(left[-1]), dict(right[-1])
    t_a, t_b = a_step.pop("temp_c", None), b_step.pop("temp_c", None)
    return (a_step == b_step and a_step.get("kind/anneal") and t_a is not None and t_b is not None
            and abs(t_b - t_a) >= 50. and (t_b - t_a) * (y_b[0] - y_a[0]) < 0
            and abs(y_b[0] - y_a[0]) >= 25.)


def analog_contrasts(dataset, points, observations, sources, blocked):
    """Match only process facts, using measured history for the specified transport gate."""
    routes = {sid: canonical_route(point)[0] for sid, point in points.items()}
    context = {sid: canonical_route(point)[1] for sid, point in points.items()}
    results = []

    def add(rule, left, right, endpoint, sign, delta=None, transfer_sd=None):
        record = sources[rule]
        if record["doi"] not in blocked:
            results.append(Contrast(record["doi"], rule, left, right, endpoint, sign,
                                    delta, transfer_sd, record["locator"]))

    def refractory_level(seq):
        if seq and heavy_roll(seq[-1]):
            return seq, "rolled"
        if len(seq) >= 2 and heavy_roll(seq[-2]):
            for level in ("700", "800"):
                if restricted_anneal(seq[-1], float(level), 1.):
                    return seq[:-1], level
        return None

    for a, b in combinations(points, 2):
        if (not ({a, b} & observations.keys()) or {a, b} <= observations.keys()
                or points[a][0] != points[b][0] or not points[a][0]
                or context[a] != context[b] or not ambient_tensile(context[a])):
            continue
        (a, left), (b, right) = ordered_routes((a, routes[a]), (b, routes[b]))
        composition = fractions(points[a][0])
        co_cr_fe_ni = [composition.get(e, 0.) for e in ("Co", "Cr", "Fe", "Ni")]
        if (dataset == "Borg" and left and min(co_cr_fe_ni) >= .10 and sum(co_cr_fe_ni) >= .80
                and add_step(left, right, "anneal") and heavy_roll(left[-1])):
            step = dict(right[-1])
            if in_range(step.get("temp_c"), 750., 1000.) and in_range(step.get("hold_h"), .25, 1.5):
                add("fcc_anneal", a, b, 1, 1)

        if (dataset == "Zenodo" and set(composition) == {"Al", "Co", "Cr", "Fe", "Ni"}
                and abs(composition["Al"] - .3/4.3) <= .003
                and all(abs(v - 1/4.3) <= .003 for v in co_cr_fe_ni) and left
                and add_step(left, right, "age")):
            parent, age = dict(left[-1]), dict(right[-1])
            if ((parent.get("kind/anneal") or parent.get("kind/solution"))
                    and in_range(parent.get("temp_c"), 700., 1200.)):
                if in_range(age.get("temp_c"), 500., 575.) and in_range(age.get("hold_h"), 25., 100.):
                    add("al02_age_direction", a, b, 0, 1)

        if (dataset == "Zenodo" and composition.get("Ti", 0.) + composition.get("V", 0.) >= .65
                and composition.get("V", 0.) >= .10 and {"Al", "Cr"} <= composition.keys()):
            profile_a, profile_b = refractory_level(left), refractory_level(right)
            if profile_a and profile_b and profile_a[0] == profile_b[0] and profile_a[1] != profile_b[1]:
                strength = sources["ti_cr_al_roll"]["strength_mpa"]
                delta = strength[profile_b[1]] - strength[profile_a[1]]
                corroborates = locally_supports_softening(routes, observations)
                add("ti_cr_al_roll", a, b, 0, 1 if delta > 0 else -1, delta if corroborates else None,
                    120. if corroborates else None)

        if (dataset == "LPBF" and points[a][0] == ("grade/TI6AL4V",)
                and context[a].get("test/ambient")
                and any(k.startswith("test/direction/") for k in context[a])
                and len(right) == 1 and dict(right[0]).get("kind/hip")):
            hip = dict(right[0])
            if not (in_range(hip.get("temp_c"), 900., 940.) and in_range(hip.get("hold_h"), 1.5, 4.)
                    and in_range(hip.get("pressure_bar"), 950., 1100.)):
                continue
            if not left:
                add("ti64_hip_as_built", a, b, 0, -1)
                add("ti64_hip_as_built", a, b, 1, 1)
            old = dict(left[0]) if len(left) == 1 else {}
            if ((old.get("kind/anneal") or old.get("kind/stress_relief"))
                    and in_range(old.get("temp_c"), 630., 700.) and in_range(old.get("hold_h"), 2., 6.)):
                record = sources["ti64_hip_stress_relief"]
                # The within-study scale is the sum of the two reported dispersions.
                reported = record["reported_dispersions"]
                for j, sign in enumerate((-1, 1)):
                    spread = reported["stress_relief"][j] + reported["hip"][j]
                    require(isclose(spread, record["spread"][j]), "LPBF/08 dispersion sum")
                    add("ti64_hip_stress_relief", a, b, j, sign, record["delta"][j],
                        float(hypot(spread, (100., 4.)[j])))
    return results


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def parse_recipe(recipe):
    material = tuple(tuple(v) if isinstance(v, list) else v for v in recipe["material"])
    steps = tuple(tuple(sorted(step.items())) for step in recipe["ordered_process_steps"])
    return material, steps, recipe["other_process_and_test_settings"]


def load_groups():
    """Use the process fields of the archived input cases, with the original state order."""
    cases = load(RECIPES / "agent_inputs.json")
    mapping = load(RECIPES / "replay_mapping.json")
    plans = load(PLAN / "choices_before_scoring.json")
    groups = {}
    for key, meta in mapping.items():
        if meta["cohort"] != "development":
            continue
        data, name = cases[key], meta["group"]
        plan = plans[name]
        require(name not in groups and meta["dataset"] == name.split("/")[0], f"Group identity: {name}")
        # The archived prompt identifies recipes, not the new numerical trial order.
        require(meta["start"] == plan["start"], f"Starting condition: {name}")
        by_role = {item["role"]: item for item in data["measured"]}
        anchors = {meta["start"]: by_role["start"], meta["first"]: by_role["first_trial"]}
        observed = plan["revealed_for_second_trial"]
        require(len(observed) == 2 and set(observed) == {plan["start"], plan["first"]},
                f"Anchors: {name}")
        for sid in anchors.keys() & observed.keys():
            require(anchors[sid]["observed"] == observed[sid], f"Measurements: {name}, {sid}")
        candidates = {meta["aliases"][row["candidate_id"]]: row for row in data["candidates"]}
        require(set(candidates) == set(meta["remaining"]), f"Archived candidates: {name}")
        require(not (set(candidates) & set(anchors)), f"Repeated observation: {name}")
        entries = {**anchors, **candidates}
        # Only the keys supply the process order. Prediction values are ignored.
        order = list(plan["baseline_predictions"])
        require(set(order) == set(entries), f"State order: {name}")
        require(set(entries) - set(observed) == set(plan["remaining"]), f"Candidates: {name}")
        points = {sid: parse_recipe(physical_recipe(name, sid, entries[sid]["recipe"])) for sid in order}
        groups[name] = (meta["dataset"], points, observed)
    require(len(groups) == 43 and set(groups) == set(plans), "Main group coverage")
    require(sum(len(p) for _, p, _ in groups.values()) == 254, "Main condition count")
    return groups


def regenerate():
    protocol = load(KNOWLEDGE / "protocol.json")
    training = set(protocol["r5_training_dois_excluded_from_r10_and_r11"])
    excluded = set(protocol["excluded_dois"])
    blocked = excluded | training
    # Both directed entries in the frozen strict index have a training source.
    # Filtering their DOIs first is equivalent to discarding these matches later.
    strict = load(HERE / "strict_sources.json")
    require(len(strict) == protocol["strict_bank_keys"] == 2, "Strict index size changed")
    require(all(set(entry["doi"]) & training for entry in strict),
            "Unexpected eligible strict comparison. This release covers the frozen source set only.")
    result = {}
    for name, (dataset, points, observed) in load_groups().items():
        matches = analog_contrasts(dataset, points, observed, protocol["sources"], blocked)
        for edge in matches:
            require(edge.source not in blocked, f"Excluded publication: {edge.source}")
            require((edge.left in observed) != (edge.right in observed), f"Invalid contrast: {name}")
        result[name] = matches
    return result


def check(result):
    # The reference evidence is used only after all matches have been generated.
    locked = load(KNOWLEDGE / "choices_before_scoring.json")
    require(set(result) == set(locked), "Series mismatch")
    for name, edges in result.items():
        expected = locked[name]["evidence_by_version"]["R11"]
        require(len(edges) == len(expected), f"Evidence count: {name}")
        for edge, ref in zip(edges, expected, strict=True):
            actual = asdict(edge)
            require(actual.keys() == ref.keys(), f"Evidence fields: {name}")
            for field, value in actual.items():
                target = ref[field]
                if isinstance(value, float) and isinstance(target, (int, float)):
                    equal = isclose(value, target, rel_tol=0, abs_tol=1e-10)
                else:
                    equal = value == target
                require(equal, f"{name}, {field}: {value!r} differs from {target!r}")
    counts = Counter("directional" if c.delta is None else "quantitative"
                     for edges in result.values() for c in edges)
    require(counts == {"directional": 6, "quantitative": 4}, "Unexpected contrast counts")
    require(sum(bool(edges) for edges in result.values()) == 5, "Unexpected series coverage")


def save_csv(result, path):
    fields = ["group", "source", "rule", "left", "right", "endpoint", "sign",
              "delta", "transfer_sd", "reference"]
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        for name, edges in result.items():
            for edge in edges:
                row = asdict(edge)
                row["endpoint"] = ("yield_strength_mpa", "fracture_elongation_pct")[edge.endpoint]
                writer.writerow({"group": name, **row})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--csv", type=Path, help="Optional path for the matched endpoint records")
    parser.add_argument("--json", type=Path, help="Optional path for evidence by series, including empty lists")
    args = parser.parse_args()
    if args.json and args.csv and args.json.resolve() == args.csv.resolve():
        parser.error("Choose distinct paths for --json and --csv.")
    result = regenerate()
    check(result)
    for name, edges in sorted(result.items()):
        if edges:
            print(f"{name}: {len(edges)} endpoint contrasts, {edges[0].source}")
    print("R11 matches verified: 5/43 series, 6 directional and 4 quantitative contrasts.")
    if args.csv:
        save_csv(result, args.csv)
    if args.json:
        records = {key: [asdict(edge) for edge in edges] for key, edges in result.items()}
        args.json.parent.mkdir(parents=True, exist_ok=True)
        args.json.write_text(json.dumps(records, indent=2, ensure_ascii=False, allow_nan=False) + "\n",
                             encoding="utf-8")


if __name__ == "__main__":
    main()
