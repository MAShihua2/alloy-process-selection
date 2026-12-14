"""Join condition scores with their process inputs, provenance and measured outcomes."""
import csv
import sys
from collections import Counter
import json
from selection import RESULTS, ROOT, load, write, check

sys.path.insert(0, str(ROOT.parent / "code"))
from condition_units import (published_material, published_settings, ENCODED, RATE, COUNT,
                             UNVERIFIED, EXPORT_COUNTS)


def rows(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))

def packed(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"))

def main():
    papers = {r["series"]: r for r in rows(ROOT / "series.csv")}
    records = rows(RESULTS/"condition_scores.csv")
    # The current replay determines which measurements were available for each trial.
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
                         material=packed(published_material(g, r["material"])),
                         process_steps=packed(r["ordered_process_steps"]),
                         other_settings=packed(published_settings(g, r["other_process_and_test_settings"])),
                         source=p["publication_url"],locator=p["locator"],link_basis=p["link_basis"]))
    check(not routes, "Unused condition")
    check(Counter(r["series"] for r in data if r["series"] in ENCODED) == COUNT, "Archived rate count")
    expected = {g: n for g, n in COUNT.items() if g != UNVERIFIED} | EXPORT_COUNTS
    reported = Counter(r["series"] for r in data if RATE in json.loads(r["other_settings"]))
    check(reported == expected and sum(reported.values()) == 41, "Physical rate count")
    check(all(RATE not in json.loads(r["other_settings"]) for r in data if r["series"] == UNVERIFIED),
          "Unverified conventional tensile rate")
    check(sum(r["series"] == "Zenodo/04" for r in data) == 4, "Wang/04 composition count")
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
    print("Joined 295 processing records to the 49 source entries and 43 main comparisons.")

if __name__=="__main__":
    main()
