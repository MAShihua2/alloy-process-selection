"""Re-score archived trial choices for Figs. S2, S3, S5, S7 and Tables S2, S5, S6.

Run from the package root with python code/analysis/sensitivity.py. No third-party
dependencies. We reconstruct scores from tensile measurements, including the
exact expectation over admissible random choices. Model fits, second choices
and selected parameters are held fixed. The separate grid.py script reruns the main grid.
"""
import csv
import json
from math import isclose
from pathlib import Path
from statistics import fmean

ROOT = Path(__file__).resolve().parents[2] / "data"
OUT = ROOT / "records"
DATA = ROOT / "analysis"
REPLAY = OUT / "independent_recipe_replay_2026-11-24_v1"
OPT = OUT / "lpbf_second_trial_optimization_2026-12-01_v1"
SWEEP = OUT / "recipe_selection_parameter_sweep_2026-12-02_v1"
LPBF = OUT / "r11_lpbf_parameter_replay_2026-12-01_v1"
MAIN = "development"
DEFAULT = "1/1/1/2"  # strength SD / elongation SD / literature weight / k
EPS = 1e-8


def load(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def table(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def require(ok, context):
    if not ok:
        raise ValueError(context)


def compare(values, reference, context):
    require(len(values) == len(reference) and all(
        isclose(a, float(b), abs_tol=EPS, rel_tol=0) for a, b in zip(values, reference)),
        f"{context}: computed {values}, archived {reference}")


def measurements(plans):
    refs = load(REPLAY / "frozen.json")["scales"]
    roster = load(OUT / "process_recipe_groups_2026-11-24_v1/roster.json")["groups"]
    by_ids = {frozenset(s["state_id"] for s in r["states"]): r for r in roster}
    independent = load(REPLAY / "readings.json")
    scores = {}
    for cohort, groups in plans.items():
        for group, plan in groups.items():
            ids = frozenset([plan["start"], plan["first"], *plan["remaining"]])
            require(len(ids) == 2 + len(plan["remaining"]), group)
            dataset = group.split("/")[0]
            if cohort == MAIN:
                record = by_ids[ids]
                require(record["dataset"] == dataset, group)
                fields = ("yield_strength_mpa", "fracture_elongation_pct")[:len(refs[dataset])]
                obs = {s["state_id"]: [s[k] for k in fields] for s in record["states"]}
            else:
                obs = independent[group]
            require(ids == obs.keys() and group not in scores, group)
            scores[group] = {i: 100 * min(a / b for a, b in zip(y, refs[dataset], strict=True))
                             for i, y in obs.items()}
    return scores


def main():
    plans = load(OPT / "choices_before_scoring.json")
    scores = measurements(plans)
    archived = load(DATA / "comparison_metrics.json")
    panels = {section: {(dataset, method): (hits, n, gain)
                        for dataset, method, hits, n, gain in records}
              for section, records in archived.items()}
    output = []

    def outcome(group, choice):
        plan = all_plans[group]
        start, first = plan["start"], plan["first"]
        values = scores[group]
        trials = plan["remaining"] if choice is None else [choice]
        require(set(trials) <= set(plan["remaining"]), (group, choice))
        kept = [max(values[start], values[first], values[second]) for second in trials]
        return (fmean(max(values.values()) - x <= EPS for x in kept),
                fmean(kept) - values[start])

    def summarize(choices):
        results = [outcome(g, c) for g, c in choices.items()]
        return (sum(h for h, _ in results), len(results), fmean(v for _, v in results))

    def record(location, cohort, dataset, method, choices, expected, base=None, reference=""):
        h, n, gain = result = summarize(choices)
        compare(result, expected, (location, cohort, dataset, method))
        dh = dg = ""
        if base is not None:
            require(base.keys() == choices.keys(), method)
            bh, _, bg = summarize(base)
            dh, dg = (h - bh) * 100 / n, gain - bg
        output.append(dict(display=location, cohort=cohort, dataset="Wang" if dataset == "Zenodo" else dataset,
                           method=method, groups=n, hits=h, hit_rate_pct=100*h/n, mean_gain_points=gain,
                           reference=reference, hit_delta_pp=dh, gain_delta_points=dg,
                           status="PASS", basis="measured properties and archived choices"))
        return dh, dg

    all_plans = {g: p for groups in plans.values() for g, p in groups.items()}

    def fixed(groups, method):
        return {g: None if method == "random_second" else all_plans[g]["second_trial"][method]
                for g in groups}

    def subset(groups, dataset):
        return sorted(g for g in groups if dataset == "all" or g.startswith(dataset + "/"))

    # Rescore the three S2 rules on identical series, including the pooled row.
    # The full replay also verifies these second trials against the parameter grid.
    s2 = table(DATA / "s2_choices.csv")
    k8 = {row["group"]: row["unfiltered_k8"] for row in s2}
    require(set(k8) == set(plans[MAIN]) and len(k8) == len(s2), "S2 roster")
    for row in s2:
        group = row["group"]
        plan = all_plans[group]
        require(all(row[k] == plan[k] for k in ("start", "first")), group)
        require(row["default_k2"] == plan["second_trial"]["R11"], group)
        require(row["filter_k2"] == plan["second_trial"]["Shortlist+Lit"], group)
    # Identify series absent from original fits independently of reported results.
    audit = load(OUT / "recipe_selection_shortfalls_2026-11-24_v1/fit_audit.json")
    unseen = set()
    for fold in audit["response_folds"].values():
        test = fold["test"]
        if audit["baseline_fits"][test["baseline_fit"]]["original_weights"]:
            unseen.update(test["groups"])
    for dataset in ("Borg", "Zenodo", "LPBF", "all"):
        groups = subset(plans[MAIN], dataset)
        record("Fig. S7 (baseline)", MAIN, dataset, "R5", fixed(groups, "R5"),
               panels["fixed"][dataset, "R5"])
        base = fixed(groups, "R11")
        for method in ("R11", "Shortlist+Lit", "fixed_feedback_shrinkage"):
            weak = method == "fixed_feedback_shrinkage"
            # LPBF k=8 is checked and saved once below with the independent Fig. S5 replay.
            if weak and dataset == "LPBF":
                continue
            choices = {g: k8[g] for g in groups} if weak else fixed(groups, method)
            reference = panels["fixed"][dataset, method]
            labels = "Fig. S2 / Table S2" + (" / Table S5" if dataset == "LPBF" else "")
            record(labels, MAIN, dataset, "1/1/1/8" if weak else method, choices, reference, base, "R11")
        groups = subset(unseen, dataset)
        for method in ("random_second", "R0", "R5", "R11"):
            record("Fig. S3", MAIN, dataset, method, fixed(groups, method),
                   panels["out_of_distribution"][dataset, method],
                   fixed(groups, "random_second"), "random_second")

    # Use each cohort's own measured baseline. Resolve the held-out policy per series.
    policies = load(LPBF / "choices_before_scoring.json")
    metrics = {(r["cohort"], r["policy"]): r for r in load(LPBF / "metrics.json")}
    extra = ("0.5/0.5/1/2", "selected_feedback", "selected_uncertainty", "selected")
    for cohort, rows in policies.items():
        require(sorted(rows) == subset(plans[cohort], "LPBF"), cohort)
        base = fixed(rows, "R11")
        for policy in [f"1/1/1/{k}" for k in (0, 1, 2, 4, 8, 16)] + list(extra):
            choices = {}
            for group, row in rows.items():
                require(all(row[k] == all_plans[group][k] for k in ("start", "first")), group)
                setting = row["selected_params"].get(policy, policy)
                choices[group] = row["choices"][setting]
            if policy == DEFAULT:
                require(choices == base, (cohort, "LPBF default"))
            if cohort == MAIN and policy == "1/1/1/8":
                require(choices == {g: k8[g] for g in rows}, "LPBF disagreement between S2 and S5")
                compare(summarize(choices), panels["fixed"]["LPBF", "fixed_feedback_shrinkage"], policy)
            r = metrics[cohort, policy]
            label = "Fig. S5" if policy not in extra else "LPBF transfer"
            if cohort == MAIN:
                if policy == "1/1/1/8":
                    label += " / Fig. S2 / Table S2"
                if policy in extra:
                    label = "Table S5"
                elif policy in (DEFAULT, "1/1/1/8"):
                    label += " / Table S5"
            delta = record(label, cohort, "LPBF", policy, choices,
                           (r["optimal_hits"], r["groups"], r["mean_gain_points"]), base, DEFAULT)
            compare(delta, (r["hit_delta_pp"], r["gain_delta_points"]), (cohort, policy))

    # Compare the winning settings with the archived selections for each series.
    selected = load(SWEEP / "selected_choices_scored.json")["selected"]
    for r in table(SWEEP / "selected_metrics.csv"):
        cohort, dataset, method = r["cohort"], r["dataset"], r["method"]
        groups = subset(plans[cohort], dataset)
        rows = [x for x in selected[cohort][method] if x["group"] in groups]
        choices = {x["group"]: x["choice"] for x in rows}
        require(sorted(choices) == groups and len(rows) == len(groups), (cohort, dataset, method))
        for x in rows:
            g = x["group"]
            require(all(x[k] == all_plans[g][k] for k in ("start", "first")), g)
            require(x["default_choice"] == all_plans[g]["second_trial"][method], g)
            compare(outcome(g, x["choice"]), (x["optimal_hit"], x["gain"]), (g, method))
        if cohort == MAIN:
            compare(summarize(choices), panels["selected"][dataset, method], (dataset, method))
        label = "Fig. S7 / Table S6" if cohort == MAIN else "Parameter transfer"
        delta = record(label, cohort, dataset, method + " tuned", choices,
                       (r["optimal_hits"], r["groups"], r["mean_gain_points"]), fixed(groups, method), method)
        compare(delta, (r["hit_delta_pp"], r["mean_gain_delta_points"]), (cohort, dataset, method))

    path = ROOT.parent / "generated/sensitivity_checks.csv"
    path.parent.mkdir(exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(output[0]))
        writer.writeheader()
        writer.writerows(output)
    print(f"Verified {len(output)} settings from archived choices. Wrote {path.relative_to(ROOT.parent)}.")


if __name__ == "__main__":
    main()
