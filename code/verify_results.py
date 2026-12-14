"""Recompute the reported decisions, scores, paired intervals and prediction errors."""

import csv
from collections import defaultdict
import gzip
import json
from math import isclose
from pathlib import Path
from statistics import mean


ROOT = Path(__file__).resolve().parents[1] / "data"
DATA = ROOT / "analysis"
OUT = ROOT / "records"
MAIN = OUT / "recipe_selection_shortfalls_2026-11-24_v1"
LITERATURE = OUT / "recipe_selection_knowledge_2026-11-24_v2"
INDEP = OUT / "independent_recipe_replay_2026-11-24_v1"
EPS = 1e-8


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def read_csv(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def require(condition, message):
    if not condition:
        raise ValueError(message)


def check(label, value, reported):
    require(round(value, 2) == reported, f"{label} = {value}, expected {reported}")
    print(f"  {label}: {value:.2f}")


def utility(measurement, reference):
    return 100 * min(value / scale for value, scale in zip(measurement, reference, strict=True))


def retained(utilities, start, first, second):
    require(len({start, first, second}) == 3, "A condition was tested twice")
    tested = (start, first, second)
    condition = max(tested, key=utilities.__getitem__)
    score = utilities[condition]
    hit = max(utilities.values()) - score <= EPS
    return condition, score - utilities[start], hit


def paired_interval(pairs):
    # Source order follows first occurrence in the archived series records.
    clusters = defaultdict(list)
    for source, difference in pairs:
        clusters[source].append(difference)
    totals = [sum(group) for group in clusters.values()]
    counts = [len(group) for group in clusters.values()]
    path = ROOT / "bootstrap" / f"source_indices_{len(clusters)}.csv.gz"
    samples = []
    with gzip.open(path, "rt", encoding="ascii", newline="") as stream:
        for row in csv.reader(stream):
            indices = [int(i) for i in row]
            require(len(indices) == len(clusters), "Incorrect draw width")
            samples.append(sum(totals[i] for i in indices) / sum(counts[i] for i in indices))
    require(len(samples) == 2000, "Incorrect number of bootstrap draws")
    samples.sort()

    def percentile(p):
        position = (len(samples) - 1) * p
        lower = int(position)
        return samples[lower] + (samples[lower + 1] - samples[lower]) * (position - lower)

    return percentile(0.025), percentile(0.975)


def case_scores():
    roster = read(OUT / "process_recipe_groups_2026-11-24_v1/roster.json")["groups"]
    by_conditions = {frozenset(s["state_id"] for s in group["states"]): group for group in roster}
    refs = read(INDEP / "frozen.json")["scales"]
    main = read(MAIN / "choices_before_scoring.json")
    lit = read(LITERATURE / "choices_before_scoring.json")
    relative = read(INDEP / "development/choices_before_scoring.json")
    require(len(by_conditions) == len(main) == len(lit) == 43, "Main cohort size")
    sources = {r["group"]: r["source"] for r in read(LITERATURE / "trajectories.json")}
    cases = {}
    for name, plan in main.items():
        start, first = plan["start"], plan["first"]
        group = by_conditions[frozenset([start, first, *plan["remaining"]])]
        scales = refs[group["dataset"]]
        scores = {}
        for state in group["states"]:
            values = [state["yield_strength_mpa"]]
            if len(scales) == 2:
                values.append(state["fracture_elongation_pct"])
            scores[state["state_id"]] = utility(values, scales)
        require(scores[start] - min(scores.values()) <= EPS, f"Starting score in {name}")
        require((start, first) == (lit[name]["start"], lit[name]["first"]), f"Shared trials in {name}")
        arms = {"R0": plan["second_trial"]["R0"], "R5": plan["second_trial"]["R5"],
                "pure": relative[name]["second"]["pure"], "R11": lit[name]["second_trial"]["R11"]}
        scored = {arm: retained(scores, start, first, second) for arm, second in arms.items()}
        cases[name] = {"scores": scores, "start": start, "first": first, "source": sources[name],
                       "outcomes": scored, "arms": arms, "evidence": lit[name]["evidence_by_version"]["R11"]}
    return cases


def main_evaluation(cases):
    print("Main evaluation (43 series)")
    for arm, n, gain in [("R0", 28, 42.00), ("pure", 32, 45.79), ("R5", 31, 45.96), ("R11", 34, 46.34)]:
        outcomes = [c["outcomes"][arm] for c in cases.values()]
        hits = sum(result[2] for result in outcomes)
        require(hits == n, f"{arm} hit count")
        check(f"{arm}: {hits}/43 best-condition hits, mean gain", mean(r[1] for r in outcomes), gain)
    deltas = [c["outcomes"]["R5"][1] - c["outcomes"]["R0"][1] for c in cases.values()]
    require((sum(x > EPS for x in deltas), sum(x < -EPS for x in deltas)) == (8, 2), "R5 paired outcomes")
    check("R5 minus R0, 8 improvements and 2 losses", mean(deltas), 3.96)
    check("R5 minus within-series ranking", mean(c["outcomes"]["R5"][1] - c["outcomes"]["pure"][1]
                                                  for c in cases.values()), 0.17)
    first_gains = [max(0.0, c["scores"][c["first"]] - c["scores"][c["start"]]) for c in cases.values()]
    first_hits = sum(max(c["scores"].values()) - c["scores"][c["first"]] <= EPS
                     for c in cases.values())
    require(first_hits == 19, "Common first trial hit count")
    check("Common first trial, 19/43 hits, mean cumulative gain", mean(first_gains), 38.02)
    diff = [(c["source"], c["outcomes"]["R11"][1] - c["outcomes"]["R5"][1]) for c in cases.values()]
    matched = sum(bool(c["evidence"]) for c in cases.values())
    changed = sum(c["arms"]["R11"] != c["arms"]["R5"] for c in cases.values())
    require((matched, changed) == (5, 4), "Literature matches and changed choices")
    require(len(set(src for src, _ in diff)) == 36, "Source count")
    check("Matched literature minus R5 (5 matched, 4 switched)", mean(d for _, d in diff), 0.38)
    low, high = paired_interval(diff)
    check("Literature paired interval, lower limit", low, 0.00)
    check("Literature paired interval, upper limit", high, 0.85)


def first_trial(cases):
    print("First-trial measurement ablation (32 series)")
    rows = read_csv(DATA / "first_trial_ablation.csv")
    hits = [0, 0]
    changes = 0
    by_source = []
    for r in rows:
        c = cases[r["group"]]
        require(len(c["scores"]) >= 4 and r["first"] == c["first"], "Ablation cohort")
        scores = [retained(c["scores"], c["start"], c["first"], r[k]) for k in ("only_second", "full_second")]
        for i, (_, _, hit) in enumerate(scores):
            hits[i] += hit
        delta = scores[1][1] - scores[0][1]
        require(isclose(delta, float(r["gain"]), abs_tol=EPS), "Ablation score mismatch")
        changes += r["only_second"] != r["full_second"]
        by_source.append((r["source"], delta))
    require(hits == [20, 20] and changes == 5 and len(rows) == 32, "Ablation counts")
    nonzero = sorted(round(d, 2) for _, d in by_source if abs(d) > EPS)
    require(nonzero == [-5.11, 29.57], "Per-series ablation differences")
    check("5/32 switched, hits 20 to 20, mean paired gain", mean(d for _, d in by_source), 0.76)
    low, high = paired_interval(by_source)
    check("First-trial paired interval, lower limit", low, -0.45)
    check("First-trial paired interval, upper limit", high, 2.86)


def predictions():
    print("Paired predictive accuracy (168 untested conditions, 307 condition-property pairs)")
    rows = read_csv(DATA / "candidate_predictions.csv")
    require(len(rows) == 307 and len({(r["group_id"],r["candidate_id"]) for r in rows}) == 168, "Paired counts")
    tasks = sorted({(r["dataset"], r["endpoint"]) for r in rows})
    require(len(tasks) == 5, "Five dataset and property combinations")
    for dataset, endpoint in tasks:
        matched = [r for r in rows if (r["dataset"], r["endpoint"]) == (dataset, endpoint)]
        truth = [float(r["observed"]) for r in matched]
        denominator = sum((y - mean(truth))**2 for y in truth)
        values = {}
        for stage in ("initial","feedback"):
            residuals = [y - float(r[f"{stage}_prediction"]) for y, r in zip(truth, matched)]
            values[stage] = {"r2": 1 - sum(e**2 for e in residuals) / denominator,
                             "mae": mean(abs(e) for e in residuals)}
        print(f"  {dataset} {endpoint}: R2 {values['initial']['r2']:.3f} to {values['feedback']['r2']:.3f}")


def independent():
    print("Independent evaluation (six sources, 41 conditions)")
    inputs = read(INDEP / "independent/inputs.json")
    locked = read(INDEP / "independent/choices_before_scoring.json")["groups"]
    readings = read(INDEP / "readings.json")
    require(sum(map(len, readings.values())) == 41 and len(locked) == 6, "Independent cohort")
    pairs, hits, contributions = [], defaultdict(int), []
    for name, decision in locked.items():
        case = inputs["groups"][name]
        scores = {k: utility(y, inputs["scales"][case["dataset"]]) for k,y in readings[name].items()}
        results = {k: retained(scores, decision["start"], decision["first"], v)
                   for k,v in decision["second"].items()}
        for k, (_, _, hit) in results.items():
            hits[k] += hit
        require(results["R1"] == results["R5"], f"R1/R5 independent retention in {name}")
        delta = results["R5"][1] - results["pure"][1]
        pairs.append((case["source"], delta))
        if abs(delta) > EPS:
            contributions.append((name, delta))
    require((hits["R5"], hits["pure"]) == (4,3) and len(contributions) == 1, "Independent hit counts")
    require(contributions[0][0] == "Borg/CrCoNi-AlTi-anneal", "Contributing series")
    check("CrCoNi–AlTi paired improvement", contributions[0][1], 63.28)
    check("R5 vs within-series ranking, 4/6 vs 3/6 hits, mean difference", mean(x for _,x in pairs), 10.55)
    low, high = paired_interval(pairs)
    check("Independent paired interval, lower limit", low, 0.00)
    check("Independent paired interval, upper limit", high, 31.64)


if __name__ == "__main__":
    cohort = case_scores()
    main_evaluation(cohort)
    first_trial(cohort)
    predictions()
    independent()
    print("All reported checks passed.")
