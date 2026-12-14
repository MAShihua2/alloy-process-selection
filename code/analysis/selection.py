"""Re-score frozen decisions against measured properties (Figs. 2, 5 and 6).

Run with Python 3.10+ from any directory. No packages or network are required.
Inputs are never modified. All reported statistics use unrounded scores.
This script evaluates recorded selections, including the language-model
selections. It does not train predictors or issue new model requests.
"""

import csv
import json
import math
from pathlib import Path
from random import Random
from statistics import fmean

ROOT = Path(__file__).resolve().parents[2] / "inputs"
OUTPUTS = ROOT / "records"
RESULTS = ROOT.parent / "generated"
ROSTER = OUTPUTS / "process_recipe_groups_2026-11-24_v1"
BASE = OUTPUTS / "recipe_selection_shortfalls_2026-11-24_v1"
LIT = OUTPUTS / "recipe_selection_knowledge_2026-11-24_v2"
REPLAY = OUTPUTS / "independent_recipe_replay_2026-11-24_v1"
EXTRA = OUTPUTS / "lpbf_second_trial_optimization_2026-12-01_v1"
LM = OUTPUTS / "recipe_selection_agent_2026-11-30_v1"
CONTROLS = OUTPUTS / "recipe_selection_agent_controls_2026-11-30_v2"
CHOICES = "choices_before_scoring.json"
EPS = 1e-8

# The historical name "Zenodo" denotes the Wang dataset in all frozen inputs.
SCALES = {"Borg": [527.0, 31.45], "Zenodo": [738.65], "LPBF": [599.5, 13.695]}
LM_CODES = {"Agent": "LM", "Agent+实测": "LM+M", "Agent+文献": "LM+L",
            "Agent+实测+文献": "LM+M+L"}
RULES = {
    "random": "Uniform random second trial",
    "R0": "Initial prediction ranking",
    "pure": "Within-series ranking",
    "R1": "Residual transfer",
    "R2": "Corrected-mean ranking",
    "R4": "Expected improvement",
    "LM": "Language model",
    "LM+M": "Language model with measurements and updated predictions",
    "LM+L": "Language model with literature",
    "LM+M+L": "Language model with both inputs",
    "R5": "Measurement feedback",
    "R11": "Measurement feedback with matched literature",
}
# Original method labels in the source table. Use keyed comparisons, not row order.
FIG2_CODES = {
    "首测后随机选样": "random", "按初始预测排序": "R0", "组内预测排序": "pure",
    "实测残差传递": "R1", "按修正均值排序": "R2", "按期望增益排序": "R4",
    "语言模型": "LM", "语言模型＋实测及更新预测": "LM+M", "语言模型＋文献": "LM+L",
    "语言模型＋实测及更新预测＋文献": "LM+M+L", "实测反馈": "R5",
    "实测反馈加匹配文献": "R11",
}


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def check(condition, context):
    if not condition:
        raise ValueError(f"Replay mismatch: {context}")


def near(x, y, context):
    check(math.isclose(x, y, rel_tol=0.0, abs_tol=EPS), f"{context}: {x} vs {y}")


def write(name, records):
    with (RESULTS / name).open("w", encoding="utf-8", newline="") as out:
        writer = csv.DictWriter(out, fieldnames=list(records[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(records)


def preference(values, scale):
    """Higher minimum normalized property wins. Break ties by the mean."""
    check(len(values) == len(scale) and all(map(math.isfinite, values)), values)
    ratios = [y / s for y, s in zip(values, scale)]
    return min(ratios), fmean(ratios)


def ranking(table, scale):
    def key(state):
        low, avg = preference(table[state], scale)
        return -low, -avg, state
    return sorted(table, key=key)


def measurements(plans):
    # The roster has no series ID. Join by the *entire* set of condition IDs.
    by_ids = {frozenset(p["baseline_predictions"]): k for k, p in plans.items()}
    groups = {}
    for item in load(ROSTER / "roster.json")["groups"]:
        obs = {}
        for state in item["states"]:
            values = [state["yield_strength_mpa"]]
            if item["dataset"] != "Zenodo":
                values.append(state["fracture_elongation_pct"])
            obs[state["state_id"]] = values
        group = by_ids[frozenset(obs)]
        check(group not in groups and group.startswith(item["dataset"] + "/")
              and len(obs) == len(item["states"]) == item["distinct_recipes"], group)
        groups[group] = obs
    check(groups.keys() == plans.keys() and len(groups) == 43
          and sum(map(len, groups.values())) == 254, "main cohort")
    return groups


def language_choices():
    """Resolve random candidate aliases and verify them against the recorded seed."""
    by_case = load(LM / "replay_mapping.json")
    controls = load(CONTROLS / CHOICES)["choices"]
    seed = load(LM / "protocol.json")["candidate_order_seed"]
    check(seed == 20261130 and len(by_case) == 49, "language-model protocol")
    check(controls.keys() == LM_CODES.keys() and
          all(c.keys() == by_case.keys() for c in controls.values()), "LM cases")
    rng = Random(seed)
    by_group = {}
    for tag, plan in sorted(by_case.items()):
        order = sorted(plan["remaining"])
        rng.shuffle(order)
        aliases = {f"C{i:02d}": s for i, s in enumerate(order, 1)}
        check(aliases == plan["aliases"], f"candidate order {tag}")
        group = plan["group"]
        check(group not in by_group, group)
        selected = {LM_CODES[name]: aliases[c[tag]] for name, c in controls.items()}
        by_group[group] = plan, selected
    return by_group


def lm_eligible(group):
    # New Wang predictions invalidate the former LM inputs, including a changed first trial.
    # Preserve the original prompt/answer checksums but never pool them with the current run.
    return not group.startswith("Zenodo/")


def cases():
    """Reconstruct eight rules on the main cohort and four LM rules where inputs remain valid."""
    main = load(BASE / CHOICES)
    measured = measurements(main)
    published = load(LIT / CHOICES)
    auxiliary = load(EXTRA / CHOICES)
    historical = load(REPLAY / "development" / CHOICES)
    lm = language_choices()
    # Source IDs join the two records of the same paper in Borg and Wang.
    sources = {x["group"]: x["source"] for x in load(BASE / "trajectories.json")}
    check(len(set(sources.values())) == 36, "main publication sources")
    independent = REPLAY / "independent"
    new = load(independent / "first.json")["groups"]
    inputs = load(independent / "inputs.json")
    choices = load(independent / CHOICES)["groups"]
    feedback = load(independent / "revealed_feedback.json")["groups"]
    conditions = load(REPLAY / "candidates.json")
    readings = load(REPLAY / "readings.json")
    check(inputs["scales"] == SCALES and len(new) == 6 and readings.keys() == new.keys()
          and sum(map(len, readings.values())) == 41, "reference-start cohort")
    check(lm.keys() == main.keys() | new.keys(), "language-model group coverage")
    for cohort, plans in (("development", main), ("independent", new)):
        for group, plan in sorted(plans.items()):
            extra = auxiliary[cohort][group]
            label, lm_picks = lm[group]
            check(label["cohort"] == cohort, group)
            start, first, remaining = (plan[x] for x in ("start", "first", "remaining"))
            for other in ((extra, label) if lm_eligible(group) else (extra,)):
                check((other["start"], other["first"], other["remaining"]) ==
                      (start, first, remaining), f"{group} candidate set")
            scale = SCALES[group.split("/")[0]]
            if cohort == "development":
                obs = measured[group]
                source = sources[group]
                lit = published[group]
                saved = historical[group]
                check((start, first, remaining) == (lit["start"], lit["first"], lit["remaining"]),
                      f"{group} literature inputs")
                check(plan["revealed_for_second_trial"] == lit["revealed_for_second_trial"],
                      f"{group} observed conditions")
                check(start == min(obs, key=lambda s: (*preference(obs[s], scale), s)),
                      f"{group} lowest start")
                revealed = plan["revealed_for_second_trial"]
                baseline = plan["baseline_predictions"]
                picks = {m: plan["second_trial"][m] for m in ("R0", "R1", "R2", "R4", "R5")}
                picks["pure"] = saved["second"]["pure"]
                picks["R11"] = lit["second_trial"]["R11"]
                scores = dict(plan["second_trial_scores"], pure=saved["scores"]["pure"],
                              R11=lit["second_trial_scores"]["R11"])
                matched = bool(lit["evidence_by_version"]["R11"])
                check(picks["R5"] == lit["second_trial"]["R5"], f"{group} feedback")
            else:
                case = inputs["groups"][group]
                obs = readings[group]
                source = conditions[group]["doi"]
                check(start == conditions[group]["start"] and set(obs) ==
                      {s["id"] for s in conditions[group]["states"]}, f"{group} reference")
                revealed = feedback[group]
                baseline = dict(zip(case["ids"], case["baseline"]))
                saved = choices[group]
                picks = dict(saved["second"], R4=extra["second_trial"]["R4"],
                             R11=extra["second_trial"]["R11"])
                scores = dict(saved["scores"], R4=extra["second_trial_scores"]["R4"],
                              R11=extra["second_trial_scores"]["R11"])
                matched = bool(extra["literature_edges"])
                check(not matched, f"{group} independent literature")
            check((start, first) == (saved["start"], saved["first"]), f"{group} common trials")
            check(revealed == {s: obs[s] for s in (start, first)}, f"{group} revealed values")
            check(obs.keys() == baseline.keys(), f"{group} prediction coverage")
            initial = [s for s in ranking(baseline, scale) if s != start]
            check(initial == [first, *remaining] and picks["R0"] == initial[1],
                  f"{group} initial ranking")
            for code, sid in picks.items():
                if code in extra["second_trial"]:
                    check(sid == extra["second_trial"][code], f"{group} {code} recorded choice")
                values = scores[code]
                check(set(values) == set(remaining), f"{group} {code} scores")
                if code in ("pure", "R4", "R5", "R11"):
                    check(sid == max(remaining, key=lambda s: round(values[s], 9)),
                          f"{group} {code} ranking")
                else:
                    near(values[sid], max(values.values()), f"{group} {code} score")
            if not matched:
                check(picks["R11"] == picks["R5"], f"{group} no matched evidence")
            if lm_eligible(group):
                picks.update(lm_picks)
            yield ("main" if cohort == "development" else "independent", group, source,
                   obs, start, first, remaining, picks, matched)


def evaluate():
    rows, conditions = [], []
    for cohort, group, source, obs, start, first, remaining, picks, matched in cases():
        dataset = group.split("/")[0]
        scale = SCALES[dataset]
        base = dict(cohort=cohort, dataset="Wang" if dataset == "Zenodo" else dataset,
                    series=group, source_id=source)
        score = {s: 100 * preference(y, scale)[0] for s, y in obs.items()}
        order = ranking(obs, scale)
        optimum = score[order[0]]
        incumbent = max(score[start], score[first])
        for state, y in sorted(obs.items()):
            conditions.append(dict(base, condition=state, yield_strength_MPa=y[0],
                                   elongation_pct=y[1] if len(y) == 2 else "",
                                   score=score[state], optimum=int(optimum - score[state] <= EPS)))
        for rule, name in RULES.items():
            # Uniform sampling is integrated exactly, separately within each series.
            if rule in LM_CODES.values() and not lm_eligible(group):
                continue
            uniform = rule == "random"
            second = remaining if uniform else [picks[rule]]
            check(set(second) <= set(remaining), f"{group} {rule} eligibility")
            kept = [min((start, first, s), key=order.index) for s in second]
            final = fmean(score[s] for s in kept)
            hit = fmean(int(optimum - score[s] <= EPS) for s in kept)
            rows.append(dict(base, code=rule, method=name, matched=int(matched),
                             start=start, first=first, n_remaining=len(remaining),
                             second="" if uniform else second[0], retained="" if uniform else kept[0],
                             start_score=score[start], after_first=incumbent, retained_score=final,
                             optimum_score=optimum, cumulative_gain=final - score[start],
                             second_gain=final - incumbent, first_hit=int(optimum - incumbent <= EPS),
                             hit=hit))
    return rows, conditions


def summarize(rows):
    summary = {}
    for cohort in ("main", "independent"):
        included = [r for r in rows if r["cohort"] == cohort]
        for rule, name in RULES.items():
            for dataset in ("Borg", "Wang", "LPBF", "All"):
                part = [r for r in included if r["code"] == rule and dataset in (r["dataset"], "All")]
                if not part:
                    continue
                n = len(part)
                hits = math.fsum(r["hit"] for r in part)
                first = sum(r["first_hit"] for r in part)
                summary[cohort, rule, dataset] = dict(
                    cohort=cohort, code=rule, method=name, dataset=dataset, series=n,
                    first_hits=first, additional_hits=hits-first, hits=hits, hit_rate_pct=100*hits/n,
                    mean_retained=fmean(r["retained_score"] for r in part),
                    mean_gain=fmean(r["cumulative_gain"] for r in part))
    return summary


def verify(rows, summary):
    # Compare the independent re-scoring to every cell in the original Fig. 2 table.
    keys = set()
    path = ROOT / "plots" / "fig2_method_comparison.csv"
    with path.open(encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            dataset = row["数据集"]
            key = ("main", FIG2_CODES[row["二测规则"]], "All" if dataset == "合计" else dataset)
            check(key not in keys, key)
            keys.add(key)
            for field, header in (("series", "工艺组数"), ("hits", "命中组数"),
                                  ("hit_rate_pct", "最优命中率（%）"), ("mean_gain", "平均累计提升（分）")):
                near(summary[key][field], float(row[header]), (key, field))
    plotted = {k for k in summary if k[0] == "main" and not (k[1] in LM_CODES.values() and k[2] == "All")}
    check(keys == plotted and len(keys) == 40, "Fig. 2 coverage")
    for method in LM_CODES.values():
        check(summary["main", method, "All"]["series"] == 30 and
              ("main", method, "Wang") not in summary, "Main LM analysis limited to Borg and LPBF")
    check(len(rows)==536, "Scored results")
    main = [summary["main", code, "All"] for code in ("R0", "R5", "R11")]
    check([x["hits"] for x in main] == [28, 31, 34] and main[0]["first_hits"] == 18,
          "Fig. 2 hit totals")
    initial, feedback, literature = [x["mean_retained"] for x in main]
    check([round(x, 2) for x in (feedback - initial, literature - feedback,
                                 literature - initial)] == [3.96, 0.38, 4.34], "score changes")
    by_key = {(r["series"], r["code"]): r for r in rows}
    matched = [r for r in rows if r["code"] == "R11" and r["matched"]]
    changed = [r for r in matched if r["second"] != by_key[r["series"], "R5"]["second"]]
    better = [r for r in changed if r["retained_score"] > by_key[r["series"], "R5"]["retained_score"] + EPS]
    check((len(matched), len(changed), len(better)) == (5, 4, 3), "Fig. 5")
    for record in load(CONTROLS / "trajectories.json"):
        if record["budget"] == 2 and lm_eligible(record["group"]):
            r = by_key[record["group"], LM_CODES[record["version"]]]
            check([r["first"], r["second"]] == record["tested"]
                  and r["retained"] == record["retained"] and r["hit"] == record["optimal_hit"],
                  (r["series"], r["code"]))
            near(r["cumulative_gain"], record["gain"], (r["series"], r["code"]))
    for record in load(REPLAY / "independent" / "trajectories.json"):
        for code, arm in record["arms"].items():
            r = by_key[record["group"], code]
            check((r["second"], r["retained"], r["hit"]) ==
                  (arm["chosen"], arm["retained"], arm["hit"]), (r["series"], code))
            near(r["cumulative_gain"], arm["gain"], (r["series"], code))
    pairs = []
    # Table S3 lists point estimates to two decimal places.
    for left, right, a, b, pp, points in (
            ("R5", "pure", 4, 3, 16.67, 10.55), ("R5", "R1", 4, 4, 0.0, 0.0),
            ("R5", "R4", 4, 5, -16.67, -1.34), ("R5", "LM", 4, 3, 16.67, 8.11),
            ("R5", "LM+M", 4, 2, 33.33, 5.97), ("R2", "R1", 3, 4, -16.67, -0.78)):
        x, y = (summary["independent", key, "All"] for key in (left, right))
        dh = x["hit_rate_pct"] - y["hit_rate_pct"]
        dg = x["mean_gain"] - y["mean_gain"]
        check((x["hits"], y["hits"], round(dh, 2), round(dg, 2)) == (a, b, pp, points),
              ("Table S3", left, right))
        pairs.append(dict(method=left, comparator=right, n=x["series"], method_hits=x["hits"],
                          comparator_hits=y["hits"], hit_difference_pp=dh, gain_difference=dg))
    check([round(summary["independent", key, "All"]["mean_gain"], 2)
           for key in ("R5", "pure")] == [23.71, 13.16], "Fig. 6")
    return pairs


def main():
    rows, conditions = evaluate()
    summary = summarize(rows)
    pairs = verify(rows, summary)
    RESULTS.mkdir(exist_ok=True)
    write("condition_scores.csv", conditions)
    write("selection_by_series.csv", rows)
    write("selection_summary.csv", list(summary.values()))
    write("independent_pairs.csv", pairs)
    print("Selection checks passed for 254 main and 41 independent conditions.")
    for cohort, methods in (("main", ("R0", "R5", "R11")), ("independent", ("pure", "R5"))):
        for code in methods:
            r = summary[cohort, code, "All"]
            print(f"{cohort:11s} {code:4s} {r['hits']:.0f}/{r['series']} hits, "
                  f"{r['hit_rate_pct']:.2f}%, mean cumulative gain {r['mean_gain']:.2f}")


if __name__ == "__main__":
    main()
