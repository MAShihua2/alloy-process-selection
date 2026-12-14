"""Trace the second trial for transverse Ti–6Al–4V in Fig. 5."""
import argparse
import csv
import json
import math
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
SERIES = "LPBF/09"
RULES = ("R5", "R11")


def rows(name, key="series"):
    with (ROOT / "data" / f"{name}.csv").open(encoding="utf-8-sig", newline="") as stream:
        return [r for r in csv.DictReader(stream) if r[key] == SERIES]


def check(ok, message):
    if not ok:
        raise ValueError(f"{SERIES} — {message}")


def replay(trials, rankings):
    """Recompute both choices before looking up the candidate measurements."""
    sys.path.insert(0, str(ROOT / "code"))
    try:
        import numpy as np
        from threadpoolctl import threadpool_limits
        from model.replay_main import HERE, LIT, MAIN, Contrast, decide, process_embedding, read
    except ModuleNotFoundError as exc:
        raise SystemExit(f"Missing {exc.name}. For --replay, install {ROOT / 'requirements.txt'}.") from exc

    plan = read(MAIN / "choices_before_scoring.json")[SERIES]
    prior = plan["baseline_predictions"]
    descriptors = read(HERE / "physical_descriptors.json")
    model = read(MAIN / "response_models.json")[plan["fold"]]
    scale = read(LIT / "protocol.json")["normalization"]["LPBF"]
    evidence = read(LIT / "choices_before_scoring.json")[SERIES]["evidence_by_version"]["R11"]
    with threadpool_limits(limits=1):
        first, candidates, picks, scores, _ = decide(
            list(prior), plan["start"], prior,
            {key: process_embedding(descriptors[key]) for key in prior},
            plan["revealed_for_second_trial"], model, np.asarray(scale),
            [Contrast(**edge) for edge in evidence],
        )
    for rule in RULES:
        trial = trials[rule]
        check((plan["start"], first, picks[rule]) == (trial["start"], trial["first"], trial["second"]),
              f"{rule} replay chose different trials")
        check(set(candidates) == set(rankings[rule]), f"{rule} candidate mismatch")
        for key in candidates:
            check(math.isclose(scores[rule][key], float(rankings[rule][key]["score"]),
                               rel_tol=0, abs_tol=1e-8), f"{rule} replay score differs for {key}")


def route(row):
    steps = json.loads(row["process_steps"])
    if not steps:
        return "as-built"
    step, = steps
    treatment = "HIP" if step.get("kind/hip") else "anneal"
    pressure = f", {step['pressure_bar'] / 10:g} MPa" if "pressure_bar" in step else ""
    return f"{treatment} {step['temp_c']:g} °C{pressure}, {step['hold_h']:g} h"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--replay", action="store_true",
                        help="recompute choices from saved models and contrasts using the analysis environment")
    args = parser.parse_args()
    trials = {r["code"]: r for r in rows("selection_by_series") if r["code"] in RULES}
    check(set(trials) == set(RULES), "missing trial record")
    records = rows("hip_rankings")
    rankings = {rule: {r["condition"]: r for r in records if r["rule"] == rule} for rule in RULES}
    if args.replay:
        replay(trials, rankings)
        print("Replayed both decisions from saved models. Choices and expected scores match the archive.")

    conditions = {r["condition"]: r for r in rows("conditions")}
    start, first = trials["R5"]["start"], trials["R5"]["first"]
    candidates = {key for key, r in conditions.items() if r["role"] == "candidate"}
    print(f"\nFig. 5   {SERIES}   Transverse Ti–6Al–4V")
    print(f"Measurements from {conditions[start]['source']}")
    for label, key in [("Shared start", start), ("First trial", first)]:
        r = conditions[key]
        print(f"{label:<13}{key}  {route(r):<24} {r['yield_strength_MPa']} MPa, {r['elongation_pct']}% elongation")

    evidence = rows("literature_matches", "group")
    check(len(candidates) == 4 and all(set(r) == candidates for r in rankings.values()),
          "expected four ranked candidates for each rule")
    check(len(evidence) == 2 and {r["endpoint"] for r in evidence}
          == {"yield_strength_mpa", "fracture_elongation_pct"}, "missing literature comparison")
    hip, = [k for k in candidates if rankings["R5"][k]["is_hip"] == "1"]
    print(f"\nHot isostatic pressing (HIP) versus the as-built route in https://doi.org/{evidence[0]['source']}")
    for r in evidence:
        check((r["left"], r["right"], r["source"]) == (start, hip, evidence[0]["source"]),
              "unexpected literature comparison")
        direction = {"-1": "Lower", "1": "Higher"}[r["sign"]]
        endpoint = {"yield_strength_mpa": "yield strength", "fracture_elongation_pct": "elongation"}[r["endpoint"]]
        print(f"  {direction} {endpoint}")

    print("\nR5 uses measurement feedback. R11 also uses the published comparison.")
    print("Candidate       Treatment                     R5 score  Rank   R11 score  Rank")
    for key in sorted(candidates):
        values = [f"{float(r['score']):8.2f}  {r['rank']:>4}" for r in (rankings[v][key] for v in RULES)]
        print(f"{key}  {route(conditions[key]):<29} {values[0]}  {values[1]}")

    print("\nThe scores above are expected scores. Retain the route with the highest measured score.")
    retained = {}
    for rule in RULES:
        trial, ranking = trials[rule], rankings[rule]
        check((trial["start"], trial["first"]) == (start, first), "different starting measurements")
        order = sorted(candidates, key=lambda k: -float(ranking[k]["score"]))
        check([int(ranking[k]["rank"]) for k in order] == list(range(1, len(order) + 1)), f"{rule} rank mismatch")
        second = order[0]
        check(second == trial["second"], f"{rule} second trial mismatch")
        best = max([start, first, second], key=lambda k: float(conditions[k]["score"]))
        retained[rule] = float(conditions[best]["score"])
        check(best == trial["retained"] and math.isclose(retained[rule], float(trial["retained_score"])),
              f"{rule} retained outcome mismatch")
        print(f"{rule:<4} second trial {route(conditions[second])} | "
              f"retained {route(conditions[best])} | measured score {retained[rule]:.2f}")
    print(f"R11 minus R5 from unrounded scores   {retained['R11'] - retained['R5']:+.2f} points")


if __name__ == "__main__":
    main()
