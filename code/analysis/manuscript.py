"""Export the numerical comparisons, ordered process steps and other route features."""
import csv
import json
import sys
from pathlib import Path
from statistics import mean

from selection import BASE, CHOICES, REPLAY, RESULTS, ROOT, check, load, write, near

PACKAGE = ROOT.parent
sys.path.insert(0, str(PACKAGE / "code"))
import prediction_choices
import selection_pairs
from verify_results import paired_interval


def read(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def route_fields():
    # Material features can be grades or pairs of element names and encoded fractions.
    route_rows, operations = [], []
    for row in read(RESULTS / "conditions.csv"):
        key = {k: row[k] for k in ("cohort", "dataset", "series", "condition")}
        key["paper_series"] = key["series"].replace("Zenodo/", "Wang/")
        items = json.loads(row["material"])
        steps = json.loads(row["process_steps"])
        features = {**key, "n_steps": len(steps), "grade": ""}
        for item in items:
            if isinstance(item, str):
                check(item.startswith("grade/"), item)
                features["grade"] = item.split("/", 1)[1]
            else:
                k, value = item
                features[k] = value
        features.update(json.loads(row["other_settings"]))
        route_rows.append(features)
        for index, step in enumerate(steps, 1):
            record = {**key, "step": index}
            for k, value in step.items():
                if "/" in k:
                    field, label = k.split("/", 1)
                    check(field not in record and value == 1, (key, k))
                    record[field] = label
                else:
                    record[k] = value
            operations.append(record)
    check(len(route_rows) == 295 and len(operations) == 525, "process dimensions")
    check(len({(r["series"], r["condition"]) for r in route_rows}) == 295, "duplicate key")
    for name, rows, lead in [
            ("route_features.csv", route_rows, [*key, "n_steps", "grade"]),
            ("processing_steps.csv", operations, [*key, "step", "operation", "temp_c", "hold_h",
                                                  "reduction_pct", "pressure_bar", "cooling", "atmosphere"])]:
        fields = lead + sorted(set().union(*(r.keys() for r in rows)).difference(lead))
        write(name, [{k: r.get(k, "") for k in fields} for r in rows])
    print("Exported 295 route descriptions and 525 ordered processing steps.")


def paired():
    pairs = selection_pairs.compare(ROOT)
    scored = {(r["series"].replace("Zenodo/", "Wang/"), r["code"]): r
              for r in read(RESULTS / "selection_by_series.csv")}
    for p in pairs:
        group = p["series"]
        a, b, c, d = [scored[group, x] for x in ("R0", "R5", "R11", "pure")]
        check(a["source_id"] == p["source"] and (a["second"] != c["second"]) == p["changed"], group)
        near(float(c["retained_score"]) - float(a["retained_score"]), p["gain"], group)
        near(float(b["retained_score"]) - float(d["retained_score"]), p["feedback_vs_ranking"], group)
        near(100 * (float(c["hit"]) - float(a["hit"])), p["hit_pp"], group)
    write("Fig2_paired.csv", pairs)
    comparisons = [
        ("hit_pp", "R11 minus R0", "hit", "percentage points", (13.95, 2.33, 26.67)),
        ("gain", "R11 minus R0", "cumulative_gain", "points", (4.34, 1.00, 9.44)),
        ("feedback_vs_ranking", "R5 minus pure", "cumulative_gain", "points", (.17, -2.29, 2.45))]
    out = []
    for key, contrast, measure, unit, expected in comparisons:
        records = [(p["source"], p[key]) for p in pairs]
        delta = mean(v for _, v in records)
        lo, hi = paired_interval(records)
        check(tuple(round(v, 2) for v in (delta, lo, hi)) == expected, (contrast, key))
        out.append(dict(cohort="main", contrast=contrast, series=len(pairs), sources=36,
                        measure=measure, unit=unit, difference=delta, lower_95=lo, upper_95=hi))
        print(f"{contrast} ({unit}) = {delta:.2f} [{lo:.2f}, {hi:.2f}]")
    write("Fig2_intervals.csv", out)
    records = prediction_choices.compare(ROOT)
    write("Fig3_choices.csv", records)
    # Table S7 rows: all errors lower, other series, and both groups pooled.
    # Columns: unchanged, higher, tied, lower, changed, total.
    expected_counts = [[13, 4, 1, 2, 7, 20], [6, 4, 2, 0, 6, 12], [19, 8, 3, 2, 13, 32]]
    check(prediction_choices.counts(records) == expected_counts, "Table S7")
    groups = [dict(subset=label, series=n, R0_hits=x, R5_hits=y, R11_hits=z)
              for label, (n, x, y, z) in prediction_choices.second_trial_scope(ROOT)]
    check([g["series"] for g in groups] == [18, 5, 20, 43], "second trial scope")
    write("second_trial_scope.csv", groups)
    print("Checked 43 Fig. 2 comparisons, 32 Fig. 3 series and Table S7.")


def reference_choices():
    # Rank against other untested routes for each rule, never across rules.
    choices = load(REPLAY / "independent" / CHOICES)["groups"]
    by_id = {(r["series"], r["condition"]): r for r in read(RESULTS / "conditions.csv")}
    rows = []
    for series, saved in choices.items():
        for method, scores in saved["scores"].items():
            order = sorted(scores, key=lambda s: -round(scores[s], 9))
            check(order[0] == saved["second"][method], (series, method))
            for rank, condition in enumerate(order, 1):
                r = by_id[series, condition]
                check(r["role"] == "candidate", (series, condition))
                rows.append(dict(series=series, code=method, condition=condition,
                                 criterion=scores[condition], rank=rank, chosen=int(rank == 1),
                                 score_measured=r["score"]))
    check(len(rows) == 145, "reference cohort")
    ranks = {r["code"]: r["rank"] for r in rows if r["series"] == "Borg/CrCoNi-AlTi-anneal"
             and r["condition"] == "A900"}
    check((ranks["R0"], ranks["R5"]) == (5, 1), "Fig. 6")
    write("independent_rankings.csv", rows)


if __name__ == "__main__":
    route_fields()
    paired()
    reference_choices()
