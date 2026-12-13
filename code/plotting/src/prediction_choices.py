"""Recompute Table S7 and partition the main series by scope for a second choice."""
import argparse
from collections import Counter, defaultdict
import csv
from pathlib import Path
from statistics import mean

SCORE_TOL = 1e-8


def read(root, name):
    with (root / "plots" / name).open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def series_records(root):
    """Use the score audit produced by verify.py from the archived trajectories."""
    with (root.parent / "data/series_audit.csv").open(encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    records = {row["group"]: row for row in rows}
    assert len(records) == len(rows) == 43
    return records


def second_trial_scope(root):
    """Count hits in mutually exclusive post hoc groups, classifying first hits first."""
    labels = ("First trial optimal", "First trial suboptimal and one route left",
              "First trial suboptimal and at least two routes left")
    rows = [[0, 0, 0, 0] for _ in labels]
    for record in series_records(root).values():
        best, first = float(record["series_best"]), float(record["first_score"])
        remaining = int(record["remaining"])
        assert remaining >= 1 and first <= best + SCORE_TOL
        index = 0 if abs(best - first) <= SCORE_TOL else (1 if remaining == 1 else 2)
        rows[index][0] += 1
        for col, method in enumerate(("R0", "R5", "R11"), 1):
            hit = abs(best - float(record[method + "_score"])) <= SCORE_TOL
            assert hit == int(record[method + "_hit"])
            if index < 2:
                assert hit
            rows[index][col] += int(hit)
    total = [sum(col) for col in zip(*rows)]
    assert total == [43, 28, 31, 34]
    return list(zip((*labels, "All series"), rows + [total]))


def compare(root):
    """Match each initial choice (R0) to feedback without literature (R5)."""
    choices = {(r["group"], r["method"]): r for r in read(root, "fig2_fixed_cases.csv")}
    audit = {r["group"]: r for r in read(root, "fig2_group_audit.csv")}
    records = series_records(root)
    pairs = read(root, "fig3_prediction_pairs.csv")
    groups = defaultdict(lambda: defaultdict(dict))
    for r in pairs:
        by_route = groups[r["group_id"]][r["endpoint"]]
        assert r["candidate_id"] not in by_route
        by_route[r["candidate_id"]] = r
    ys, ef = "yield_strength_mpa", "fracture_elongation_pct"
    assert len(groups) == 43 and len(pairs) == 307
    assert sum(len(props[ys]) for props in groups.values()) == 168
    results = []
    for group, props in sorted(groups.items()):
        initial, feedback = choices[group, "R0"], choices[group, "R5"]
        assert set(props) == ({ys} if initial["dataset"] == "Wang" else {ys, ef})
        assert all(p.keys() == props[ys].keys() for p in props.values())
        for field in ("start", "first"):
            assert initial[field] == feedback[field] and initial[field] not in props[ys]
        assert all(rule["second"] in props[ys] for rule in (initial, feedback))
        series = group.replace("Zenodo/", "Wang/")
        record = records[series]
        assert int(record["remaining"]) == len(props[ys])
        assert all(record[field] == initial[field] for field in ("start", "first"))
        for rule in (initial, feedback):
            method = rule["method"]
            assert record[method + "_second"] == rule["second"]
            gain = float(record[method + "_score"]) - float(record["start_score"])
            assert abs(gain - float(rule["gain_points"])) <= SCORE_TOL
        if len(props[ys]) < 2:
            assert group not in audit
            continue
        assert len(props[ys]) == int(audit[group]["n_remaining"])
        assert feedback["second"] == audit[group]["full_second"]
        delta = float(record["R5_score"]) - float(record["R0_score"])
        outcome = "equal" if abs(delta) <= SCORE_TOL else ("higher" if delta > 0 else "lower")
        result = dict(series=series, remaining=len(props[ys]),
                      initial_second=initial["second"], feedback_second=feedback["second"],
                      same_choice=initial["second"] == feedback["second"],
                      retained_score_difference=delta, retained_score_outcome=outcome)
        if result["same_choice"]:
            assert outcome == "equal"
        lower = []
        for prop, unit in ((ys, "ys_mpa"), (ef, "ef_pp")):
            if prop not in props:
                result["initial_mae_" + unit] = result["feedback_mae_" + unit] = ""
                continue
            a, b = (mean(abs(float(r["observed"]) - float(r[field]))
                         for r in props[prop].values())
                    for field in ("initial_prediction", "feedback_prediction"))
            result["initial_mae_" + unit], result["feedback_mae_" + unit] = a, b
            lower.append(b < a)
        result["lower_for_all"] = all(lower)
        results.append(result)
    assert len(results) == len(audit) == 32
    return results


def counts(results):
    """Classify retained scores only when the initial and feedback choices differ."""
    pairs = Counter((r["lower_for_all"], "same" if r["same_choice"]
                     else r["retained_score_outcome"]) for r in results)
    rows = []
    for lower in (True, False):
        same = pairs[lower, "same"]
        changed = [pairs[lower, key] for key in ("higher", "equal", "lower")]
        rows.append([same, *changed, sum(changed), same + sum(changed)])
    assert sum(row[-1] for row in rows) == len(results)
    return rows + [[sum(col) for col in zip(*rows)]]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--csv", type=Path, help="Optional path for the 32 paired records.")
    args = parser.parse_args()
    root = (Path(__file__).resolve().parents[3] / "inputs")
    results = compare(root)
    print("MAE change,Same choice,Changed higher,Changed equal,Changed lower,All changed,Total")
    for label, row in zip(("Lower for all", "Other", "All eligible series"), counts(results)):
        print(label, *row, sep=",")
    print("\nPost hoc group,Series,Initial ranking hits,Feedback hits,Feedback + literature hits")
    for label, row in second_trial_scope(root):
        print(label, *row, sep=",")
    if args.csv:
        with args.csv.open("w", encoding="utf-8", newline="") as stream:
            out = csv.DictWriter(stream, fieldnames=list(results[0]), lineterminator="\n")
            out.writeheader()
            out.writerows(results)
