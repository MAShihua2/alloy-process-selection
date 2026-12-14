"""Paired results for the 43 series in Fig. 2."""

import csv
import json


INITIAL_LOG = "records/recipe_selection_shortfalls_2026-11-24_v1/trajectories.json"
UPDATED_LOG = "records/recipe_selection_knowledge_2026-11-24_v2/trajectories.json"


def compare(root):
    """Keep first occurrence order of publications for reproducible resampling."""
    results = root.parent / "generated"
    with (results / "series_audit.csv").open(encoding="utf-8-sig", newline="") as f:
        audit = {row["group"]: row for row in csv.DictReader(f)}
    with (results / "selection_by_series.csv").open(encoding="utf-8-sig", newline="") as f:
        fixed = {
            (r["series"].replace("Zenodo/", "Wang/"), r["code"]): float(r["cumulative_gain"])
            for r in csv.DictReader(f)
            if r["cohort"] == "main"
        }

    def trials(file, rule):
        data = json.loads((root / file).read_text(encoding="utf-8"))
        return {r["group"]: r for r in data if r["budget"] == 2 and r["version"] == rule}

    base = trials(INITIAL_LOG, "R0")
    combined = trials(UPDATED_LOG, "R11")
    assert len(combined) == 43 and combined.keys() == base.keys()
    pairs = []
    for key, b in combined.items():
        a = base[key]
        assert a["source"] == b["source"] and a["start"] == b["start"]
        assert a["tested"][0] == b["tested"][0]
        series = key.replace("Zenodo/", "Wang/")
        row = audit[series]
        delta = b["gain"] - a["gain"]
        feedback_vs_ranking = fixed[series, "R5"] - fixed[series, "pure"]
        assert abs(fixed[series, "R0"] - a["gain"]) < 1e-8
        assert (
            abs(fixed[series, "R5"] - (float(row["R5_score"]) - float(row["start_score"]))) < 1e-8
        )
        assert abs(delta - (float(row["R11_score"]) - float(row["R0_score"]))) < 1e-8
        for rule, r in (("R0", a), ("R11", b)):
            assert r["tested"][1] == row[rule + "_second"]
            assert r["optimal_hit"] == int(row[rule + "_hit"])
        pairs.append(
            dict(
                series=series,
                source=b["source"],
                remaining=int(row["remaining"]),
                changed=a["tested"][1] != b["tested"][1],
                initial_hit=int(a["optimal_hit"]),
                combined_hit=int(b["optimal_hit"]),
                initial_score=float(row["R0_score"]),
                combined_score=float(row["R11_score"]),
                feedback_vs_ranking=feedback_vs_ranking,
                gain=delta,
                hit_pp=100 * (int(b["optimal_hit"]) - int(a["optimal_hit"])),
            )
        )
    assert len({r["source"] for r in pairs}) == 36
    assert sum(r["remaining"] > 1 for r in pairs) == 32
    assert all(r["changed"] or abs(r["gain"]) < 1e-8 for r in pairs)
    changed = [r for r in pairs if r["changed"]]
    assert len(changed) == 14
    assert [
        sum(((r["gain"] > 0) - (r["gain"] < 0)) == sign for r in changed) for sign in (1, 0, -1)
    ] == [10, 3, 1]
    assert [sum(r["hit_pp"] == diff for r in pairs) for diff in (100, -100)] == [7, 1]
    return pairs
