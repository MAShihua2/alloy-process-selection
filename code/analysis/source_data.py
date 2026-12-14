"""Join condition scores with their process inputs, provenance and measured outcomes."""
import csv
import sys
from collections import Counter
from statistics import fmean
import json
from pathlib import Path
from selection import RESULTS, ROOT, load, write, check

sys.path.insert(0, str(ROOT.parent / "code"))
from condition_units import physical_settings, ENCODED, RATE, COUNT, UNVERIFIED


def rows(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))

def packed(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"))

def main():
    papers = {r["series"]: r for r in rows(ROOT.parent/"data/series.csv")}
    records = rows(RESULTS/"condition_scores.csv")
    # Trial roles come from the current replay, not the archived language-model prompts.
    plans = {r["series"]: r for r in rows(RESULTS/"selection_by_series.csv") if r["code"]=="R5"}
    routes = {(g,c): r for g,group in load(ROOT/"routes.json").items() for c,r in group.items()}
    check(len(routes)==len(records)==295 and len(plans)==49, "Condition count")
    data = []
    for x in records:
        g, c = x["series"], x["condition"]
        r = routes.pop((g,c))
        p = papers[g]
        role = {plans[g]["start"]:"start",plans[g]["first"]:"first_trial"}.get(c,"candidate")
        data.append(dict(cohort=x["cohort"],dataset=x["dataset"],series=g,condition=c,
                         role=role, yield_strength_MPa=x["yield_strength_MPa"],
                         elongation_pct=x["elongation_pct"], score=x["score"], optimum=x["optimum"],
                         material=packed(r["material"]),process_steps=packed(r["ordered_process_steps"]),
                         other_settings=packed(physical_settings(g, r["other_process_and_test_settings"])),
                         source=p["publication_url"],locator=p["locator"],link_basis=p["link_basis"]))
    check(not routes, "Unused condition")
    check(Counter(r["series"] for r in data if r["series"] in ENCODED) == COUNT, "Archived rate count")
    check(sum(RATE in json.loads(r["other_settings"]) for r in data) == 22, "Physical rate count")
    check(all(RATE not in json.loads(r["other_settings"]) for r in data if r["series"] == UNVERIFIED),
          "Unverified conventional tensile rate")
    write("conditions.csv", data)
    selected = {(r["series"],r["code"]):r for r in rows(RESULTS/"selection_by_series.csv")}
    summary = []
    for g,p in papers.items():
        if p["cohort"]!="main":
            continue
        row=dict(series=g,dataset=p["dataset"],source=p["publication_url"],
                 matched=selected[g,"R11"]["matched"],start=selected[g,"R0"]["start"],
                 first=selected[g,"R0"]["first"])
        for key in ("R0","R5","R11"):
            v=selected[g,key]
            check((row["start"],row["first"])==(v["start"],v["first"]),g)
            for col in ("second","retained","retained_score","cumulative_gain","hit"):
                row[key+"_"+col]=v[col]
        row["literature_effect_points"]=float(row["R11_retained_score"])-float(row["R5_retained_score"])
        summary.append(row)
    check(len(summary)==43, "Comparison count")
    write("main_comparison.csv",summary)
    # Remove all four rate-affected series in the main language-model comparison.
    groups = sorted(r["series"] for r in papers.values() if r["cohort"] == "main"
                    and r["dataset"] in {"Borg", "LPBF"})
    included = [g for g in groups if g not in ENCODED]
    excluded = [g for g in groups if g in ENCODED]
    check((len(groups),len(included)) == (30,26), "Language-model sensitivity scope")
    report = {"included":included, "excluded":excluded, "results":{}}
    for code, ref_hits, ref_gain in [("R11",20,39.62), ("LM+M+L",18,34.59)]:
        hits = sum(float(selected[g, code]["hit"]) for g in included)
        gain = fmean(float(selected[g, code]["cumulative_gain"]) for g in included)
        check(hits == ref_hits and round(gain,2) == ref_gain, "Language-model sensitivity results")
        report["results"][code] = {"hits":int(hits), "mean_gain":gain}
        print(f"Excluding prompts with encoded strain rates: {code} {int(hits)}/26, mean gain {gain:.6f}.")
    (RESULTS/"language_model_rate_subset.json").write_text(json.dumps(report,indent=2)+"\n", encoding="utf-8")
    print("Joined 295 processing records to the 49 source entries and 43 main comparisons.")

if __name__=="__main__":
    main()
