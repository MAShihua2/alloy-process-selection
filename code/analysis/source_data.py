"""Join condition scores with their process inputs, provenance and measured outcomes."""
import csv
import json
from pathlib import Path
from statistics import fmean
from collections import Counter
import sys
from math import isclose
from selection import RESULTS, ROOT, LM, load, write, check

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from condition_units import physical_recipe, RATE_RECORDS, RATE

def rows(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))

def packed(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"))

def check_language_model_subset(selected):
    # Use the same main-series cohort for both rules, excluding every series
    # whose historical prompt showed an encoded rate under a physical label.
    common = sorted(group for group, rule in selected
                    if rule == "R11" and selected[group, rule]["cohort"] == "main"
                    and selected[group, rule]["dataset"] in {"Borg", "LPBF"})
    retained = [g for g in common if g not in RATE_RECORDS]
    check((len(common), len(retained)) == (30, 26), "archived prompt rate subset")
    out = {}
    for rule, expected in (("R11", 20), ("LM+M+L", 18)):
        rows_used = [selected[g, rule] for g in retained]
        nhit = sum(float(r["hit"]) for r in rows_used)
        gain = fmean(float(r["cumulative_gain"]) for r in rows_used)
        check(nhit == expected, (rule, "hit count excluding encoded rates"))
        out[rule] = dict(hits=int(nhit), mean_gain=gain)
        print(f"Excluding prompts with encoded strain rates: {rule} {int(nhit)}/26, mean gain {gain:.6f}.")
    audit = dict(included=retained, excluded=sorted(set(common) - set(retained)), results=out)
    (RESULTS / "language_model_rate_subset.json").write_text(
        json.dumps(audit, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def main():
    papers = {r["series"]: r for r in rows(ROOT.parent/"data/series.csv")}
    records = rows(RESULTS/"condition_scores.csv")
    selected = {(r["series"],r["code"]):r for r in rows(RESULTS/"selection_by_series.csv")}
    cases = load(LM/"agent_inputs.json")
    aliases = load(LM/"replay_mapping.json")
    routes = {}
    for tag, case in cases.items():
        ids = aliases[tag]
        group = ids["group"]
        roles = {"start":ids["start"], "first_trial":ids["first"]}
        for item in case["measured"] + case["candidates"]:
            role = item.get("role", "candidate")
            name = roles[role] if role in roles else ids["aliases"][item["candidate_id"]]
            check((group,name) not in routes, (group,name))
            routes[group,name] = item
    check(len(routes)==len(records)==295, "Condition count")
    data = []
    for x in records:
        g, c = x["series"], x["condition"]
        item = routes.pop((g,c))
        p = papers[g]
        # The archived requests precede the temperature correction. Only use
        # their route identities and descriptions. Trial roles follow the refit.
        plan = selected[g, "R0"]
        role = ("start" if c == plan["start"] else
                "first_trial" if c == plan["first"] else "candidate")
        r = physical_recipe(g, c, item["recipe"])
        if "observed" in item:
            measured = [float(x[k]) for k in ("yield_strength_MPa", "elongation_pct") if x[k]]
            check(len(measured)==len(item["observed"]) and all(isclose(u,v,abs_tol=1e-7)
                  for u,v in zip(item["observed"],measured)), (g,c,"measured"))
        data.append(dict(cohort=x["cohort"],dataset=x["dataset"],series=g,condition=c,
                         role=role, yield_strength_MPa=x["yield_strength_MPa"],
                         elongation_pct=x["elongation_pct"], score=x["score"], optimum=x["optimum"],
                         material=packed(r["material"]),process_steps=packed(r["ordered_process_steps"]),
                         other_settings=packed(r["other_process_and_test_settings"]),
                         source=p["publication_url"],locator=p["locator"],link_basis=p["link_basis"]))
    check(not routes, "Unused condition")
    check(Counter(r["role"] for r in data) == {"start": 49, "first_trial": 49, "candidate": 197},
          "Reconstructed trial roles")
    rates = Counter(r["series"] for r in data if RATE in json.loads(r["other_settings"]))
    check(rates == {g: n for g, (_, rate, n) in RATE_RECORDS.items() if rate is not None},
          "Verified strain-rate records")
    write("conditions.csv", data)
    check_language_model_subset(selected)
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
