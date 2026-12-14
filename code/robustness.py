"""Rebuild the early-overlap audit and fixed-choice source sensitivity analyses.

Run after analysis/manuscript.py. Each cluster comprises the series from the same
publication, in first-appearance order in Fig2_paired.csv. The analysis compares
fixed decisions, without repeating model selection or literature curation.
"""
from collections import Counter, defaultdict
import csv
import json
from pathlib import Path
from statistics import mean

from verify_results import paired_interval

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "generated"
METHODS = ("R0", "R5", "R11", "pure", "R4", "random")
PAIRS = (("R11", "R0"), ("R5", "R0"), ("R11", "R5"),
         ("R11", "pure"), ("R11", "R4"), ("R11", "random"))


def read(name):
    with (OUT / (name + ".csv")).open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def training(name):
    return json.loads((ROOT / "data/training" / (name + ".json")).read_text(encoding="utf-8"))


def write(name, rows):
    with (OUT / ("robustness_" + name + ".csv")).open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def paper(key):
    return key.replace("Zenodo/", "Wang/")


def link_records(groups):
    fit_rows = [row for batch in training("training_rows").values() for row in batch]
    fit = {row["state_id"]: row for row in fit_rows}
    validation = {key: row for batch in training("validation_rows").values()
                  for key, row in batch.items()}
    assert len(fit) == len(fit_rows) and len(validation) == 48
    features = training("encoded_inputs")
    # These archived vectors document early fitting only. The evaluated
    # models use encoded_inputs, including for records in both sets.
    fit_features = training("early_features")
    assert fit.keys() == fit_features.keys()
    index = training("source_index")
    fit_sources = {row["source_component"] for row in fit_rows}
    validation_ids = {s.casefold() for row in validation.values() for s in row["source_ids"]}
    fit_ids = {s.casefold() for src in fit_sources for s in index[src]}

    def linked(group, ids):
        aliases = {s.casefold() for s in index.get(group["source"], [])}
        aliases.add(group["paper"].casefold())
        return bool(aliases & ids)

    early_fit = {key for key, group in groups.items() if linked(group, fit_ids)}
    early_selection = {key for key, group in groups.items() if linked(group, validation_ids)}
    assert len(early_fit) == 25 and len(early_selection) == 22
    assert len({groups[g]["source"] for g in early_fit}) == 20
    assert len({groups[g]["source"] for g in early_selection}) == 18
    rows = []
    for row in read("conditions"):
        if row["cohort"] != "main":
            continue
        key, state = paper(row["series"]), row["condition"]
        assert state in groups[key]["states"]
        measured = [float(row[k]) for k in ("yield_strength_MPa", "elongation_pct") if row[k]]
        fit_same = state in fit and measured == fit[state]["measurements"]
        fit_inputs = state in fit and features[state] == fit_features[state]
        val_same = state in validation and measured == validation[state]["measurements"]
        val_inputs = state in validation and features[state] == validation[state]["features"]
        assert not fit_same or key in early_fit
        assert not val_same or key in early_selection
        rows.append(dict(series=key, archive_series=row["series"], condition=state,
                         role=row["role"], source=groups[key]["source"],
                         early_fit_source=int(key in early_fit),
                         early_selection_source=int(key in early_selection),
                         no_early_overlap=int(key not in early_fit | early_selection),
                         fit_id=int(state in fit), fit_id_outcomes=int(fit_same),
                         selection_id=int(state in validation), selection_id_outcomes=int(val_same),
                         selection_inputs_equal=int(val_inputs) if state in validation else "",
                         fit_inputs_equal=int(fit_inputs) if state in fit else ""))
    assert len(rows) == len({(r["series"], r["condition"]) for r in rows}) == 254
    assert sum(r["fit_id"] for r in rows) == sum(r["fit_id_outcomes"] for r in rows) == 124
    fit_shared = [r for r in rows if r["fit_id_outcomes"]]
    assert sum(r["fit_inputs_equal"] for r in fit_shared) == 119
    assert Counter(r["series"] for r in fit_shared if not r["fit_inputs_equal"]) == {"Wang/02": 2, "Wang/04": 3}
    shared = [r for r in rows if r["selection_id_outcomes"]]
    assert sum(r["selection_id"] for r in rows) == len(shared) == 39
    assert sum(r["selection_inputs_equal"] for r in shared) == 37
    assert {r["series"] for r in shared if not r["selection_inputs_equal"]} == {"Wang/01", "Wang/04"}
    assert Counter(r["role"] for r in shared) == {"candidate": 32, "first_trial": 6, "start": 1}
    assert early_selection - {r["series"] for r in shared} == {"LPBF/11"}
    assert len({r["series"] for r in shared}) == 21
    write("overlap", rows)
    print("Earlier fitting: 124 shared conditions, 119 identical inputs. Earlier selection: 39/48 shared, 37 identical inputs.")
    return early_fit, early_selection


def main():
    groups = {paper(k): v for k, v in training("holdouts")["groups"].items()}
    early_fit, early_selection = link_records(groups)
    order = [r["series"] for r in read("Fig2_paired")]
    assert len(order) == 43 and set(order) == set(groups)
    scores = defaultdict(dict)
    for row in read("selection_by_series"):
        if row["cohort"] == "main" and row["code"] in METHODS:
            key = paper(row["series"])
            assert row["source_id"] == groups[key]["source"]
            assert row["code"] not in scores[key]
            scores[key][row["code"]] = row
    assert all(set(scores[k]) == set(METHODS) for k in order)

    def value(g, code, metric):
        return float(scores[g][code][metric])

    def diff(g, a, b, metric):
        return (value(g, a, metric) - value(g, b, metric)) * (100 if metric == "hit" else 1)

    source_totals = defaultdict(float)
    for g in order:
        source_totals[groups[g]["source"]] += diff(g, "R11", "R0", "cumulative_gain")
    largest = max(source_totals, key=lambda s: abs(source_totals[s]))
    net = sum(source_totals.values())
    omitted = {g for g in order if groups[g]["source"] == largest}
    clean = set(order) - early_fit - early_selection
    assert omitted == {"Borg/05"} and omitted <= clean
    assert round(100 * source_totals[largest] / net, 1) == 46.2
    print(f"Largest contributor: Borg/05, {source_totals[largest]:.2f} of {net:.2f} points.")
    series = []
    for g in sorted(groups):
        delta = diff(g, "R11", "R0", "cumulative_gain")
        series.append(dict(series=g, source=groups[g]["source"], conditions=len(groups[g]["states"]),
                           early_fit_source=int(g in early_fit), early_selection_source=int(g in early_selection),
                           no_early_overlap=int(g in clean), largest_contributor=int(g in omitted),
                           matched_literature=int(scores[g]["R11"]["matched"]), score_difference=delta,
                           hit_difference_pp=diff(g, "R11", "R0", "hit"), net_score_share_pct=100*delta/net))
    write("series", series)
    summary, paired = [], []
    for subset, selected in (("all", set(order)), ("no_early_overlap", clean),
                             ("exclude_largest", set(order)-omitted), ("both", clean-omitted)):
        keys = [g for g in order if g in selected]
        meta = dict(subset=subset, series=len(keys), sources=len({groups[g]["source"] for g in keys}))
        for method in METHODS:
            hits = sum(value(g, method, "hit") for g in keys)
            summary.append(dict(**meta, conditions=sum(len(groups[g]["states"]) for g in keys),
                                matched_series=sum(int(scores[g]["R11"]["matched"]) for g in keys),
                                code=method, hits=hits, hit_rate_pct=100*hits/len(keys),
                                mean_gain=mean(value(g, method, "cumulative_gain") for g in keys)))
        for a, b in PAIRS:
            row = dict(**meta, method=a, comparator=b)
            for metric, label, column in (("hit", "hit", "hit_difference_pp"),
                                          ("cumulative_gain", "score", "score_difference")):
                observations = [(groups[g]["source"], diff(g, a, b, metric)) for g in keys]
                row[column] = mean(v for _, v in observations)
                row[label+"_lower_95"], row[label+"_upper_95"] = paired_interval(observations)
            paired.append(row)
    assert [(r["series"], r["sources"], r["conditions"], r["matched_series"]) for r in
            summary if r["code"] == "R11"] == [(43,36,254,5), (18,16,91,1), (42,35,248,5), (17,15,85,1)]
    write("summary", summary)
    write("paired", paired)
    print("Rebuilt four subsets, 24 summary rows and 24 source-bootstrap comparisons.")


if __name__ == "__main__":
    main()
