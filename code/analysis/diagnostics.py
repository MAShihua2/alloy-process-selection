"""Verify tables S1, S3, S7 and S8, source mappings and the four LM comparisons."""
from collections import Counter, defaultdict
import csv
from hashlib import sha256
import json
from pathlib import Path
from statistics import mean
import sys
from math import isclose
from selection import BASE, CHOICES, CONTROLS, LIT, LM, LM_CODES, OUTPUTS, REPLAY, RESULTS, ROOT
from selection import check, load, measurements, near, write, lm_eligible

sys.path.insert(0, str(ROOT.parent / "code"))
from verify_results import paired_interval

DATA = ROOT / "plots"


def read(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def language_inputs():
    controls = OUTPUTS / "recipe_selection_agent_controls_2026-11-30_v1"
    combined = load(CONTROLS / CHOICES)
    combined_arms = {LM_CODES[k]: v for k, v in combined["choices"].items()}
    matched = set(combined["literature_matched"])
    aliases = load(LM / "replay_mapping.json")
    check(len(matched) == 5 and len(aliases) == 49, "LM case counts")
    found, rows = {}, []
    for code, folder in [("LM", controls / "agent"), ("LM+M", LM),
                         ("LM+L", controls / "literature"), ("LM+M+L", CONTROLS / "joint")]:
        protocol = load(folder / "protocol.json")
        actual = load(folder / CHOICES)
        check(digest(folder / "protocol.json") == actual["protocol_sha256"], code)
        for name, expected in protocol["input_sha256"].items():
            check(digest(folder / name) == expected, (code, name))
        cases = load(folder / "agent_inputs.json")
        key = load(folder / "replay_mapping.json")
        check(len(protocol["system_prompt"]) > 0 and protocol["candidate_order_seed"] == 20261130, code)
        check(set(cases) == set(key) == set(actual["choices"]) ==
              (matched if "+L" in code else set(aliases)), code)
        for tag, data in cases.items():
            check(key[tag] == aliases[tag], (code, tag))
            check(set(key[tag]["aliases"]) == {c["candidate_id"] for c in data["candidates"]}, tag)
        found[code] = dict(actual["choices"])
        if "+L" in code:
            parent = code[:-2]
            found[code] = {**found[parent], **found[code]}
        check(combined_arms[code] == found[code], code)
        for tag, choice in sorted(found[code].items()):
            meta = aliases[tag]
            include = lm_eligible(meta["group"])
            rows.append(dict(series=meta["group"], arm=code, case_id=tag,
                             input_origin="direct" if tag in cases else "reused from " + code[:-2],
                             chosen_alias=choice, chosen_condition=meta["aliases"][choice],
                             included=int(include), exclusion_reason="" if include else "Wang prompts predate the temperature correction"))
    check(len(rows)==196 and sum(r["input_origin"]=="direct" for r in rows)==108, "Archived LM coverage")
    retained = [r for r in rows if r["included"]]
    check(sum(r["input_origin"]=="direct" for r in retained)==78, "Included direct LM choices")
    check(len(retained)==144 and len({r["series"] for r in retained})==36, "Post-correction LM coverage")
    write("lm_choices.csv", rows)
    print("Verified original LM records. Retained 144 choices on 30 main and 6 additional series with unchanged inputs.")


def metrics(data):
    y, p, g = zip(*data)
    mu = mean(y)
    residuals = [a-b for a,b in zip(y,p)]
    error = sum(v*v for v in residuals)
    result = dict(n=len(data), pooled_r2=1-error/sum((v-mu)**2 for v in y),
                  mae=mean(map(abs, residuals)))
    if g[0] is not None:
        values = defaultdict(list)
        for a,b,c in data:
            values[c].append((a,b))
        sse, sst = 0., 0.
        for pairs in values.values():
            a0, b0 = map(mean,zip(*pairs))
            sse += sum(((a-a0)-(b-b0))**2 for a,b in pairs)
            sst += sum((a-a0)**2 for a,b in pairs)
        result.update(within_r2=1-sse/sst, offset_share_pct=100*(1-sse/error))
    return result


def diagnostics():
    # Printed Table S1. The last entry is omitted in the paper for LPBF strength.
    printed = {("Borg",0):(.846,.909,-.976,451.55,-.270,75.2),
               ("Borg",1):(.797,.919,-1.590,29.28,-.076,82.0),
               ("Zenodo",0):(1.,.767,-.017,260.24,.389,79.0),
               ("LPBF",0):(.988,.929,.204,167.22,-.197,None),
               ("LPBF",1):(.958,.953,-.256,24.32,.130,90.)}
    split = load(DATA / "predictor_diagnostics.json")
    plan = load(BASE / CHOICES)
    obs = measurements(plan)
    rows = []
    for (ds, j), values in printed.items():
        label = "Wang" if ds=="Zenodo" else ds
        ep = ("yield_strength_mpa","fracture_elongation_pct")[j]
        for i, stage in enumerate(("fit","validation","held_out")):
            y,p = split[ds][i]
            records = [(a[j],b[j],None) for a,b in zip(y,p,strict=True)]
            if i==2:
                groups = [(obs[g][s][j],pred[j],g) for g,v in plan.items() if g.startswith(ds+"/")
                          for s,pred in v["baseline_predictions"].items()]
                signature = lambda rr: sorted((round(a,6),round(b,6)) for a,b,_ in rr)
                check(signature(groups)==signature(records), (ds,j,stage))
                records = groups
            m = metrics(records)
            check(round(m["pooled_r2"],3)==values[i], (stage,label,ep,m))
            if i==2:
                for f,k,precision in [("mae",3,2),("within_r2",4,3),("offset_share_pct",5,1)]:
                    check(values[k] is None or round(m[f],precision)==values[k], (ds,ep,f,m))
                if values[5] is None:
                    m.pop("offset_share_pct")
            rows.append(dict(dataset=label,endpoint=ep,split=stage,model="initial",
                             within_r2="",offset_share_pct="") | m)
    raw = read(DATA / "fig3_prediction_pairs.csv")
    within = {(r["dataset"],r["endpoint"]):r for r in read(DATA / "fig3_within_group_metrics.csv")}
    for ref in read(DATA / "fig3_prediction_metrics.csv"):
        ds, ep = ref["dataset"], ref["endpoint"]
        ix = 0 if ep.startswith("yield") else 1
        selected = [r for r in raw if r["dataset"]==ds and r["endpoint"]==ep]
        for r in selected:
            g,s = r["group_id"],r["candidate_id"]
            check(s in plan[g]["remaining"], (g,s))
            near(obs[g][s][ix],float(r["observed"]), (g,s))
            near(plan[g]["baseline_predictions"][s][ix],float(r["initial_prediction"]), (g,s))
        for model in ("initial","feedback"):
            m = metrics([(float(r["observed"]),float(r[model+"_prediction"]),r["group_id"]) for r in selected])
            near(m["pooled_r2"],float(ref[model+"_r2"]), (ds,ep,model))
            near(m["mae"],float(ref[model+"_mae"]), (ds,ep,model))
            near(m["within_r2"],float(within[ds,ep][model+"_within_r2"]), (ds,ep,model))
            m.pop("offset_share_pct")
            rows.append(dict(dataset=ds,endpoint=ep,split="untested",model=model) | m)
    write("prediction_metrics.csv", rows)
    print("Verified fitting, validation and held-out diagnostics and five paired tasks (Tables S1, S7).")


def intervals():
    rows = read(RESULTS / "selection_by_series.csv")
    keyed = {(r["series"],r["code"]):r for r in rows}
    index = read(ROOT.parent / "data/series.csv")
    counts = Counter(r["series"] for r in read(RESULTS / "condition_scores.csv"))
    check(len(counts) == len(index) == 49 and len({r["series"] for r in index})==49, "Source index")
    for r in index:
        check(counts[r["series"]]==int(r["conditions"]) and r["resampling_source"] ==
              keyed[r["series"],"R5"]["source_id"] and r["publication_url"], r["series"])
    out = []
    for cohort,order,left,right,ref in [
        ("main",list(load(BASE / CHOICES)),"R11","R5",[(0.,.85),(0.,15.22)]),
        ("independent",list(load(REPLAY / "independent" / CHOICES)["groups"]),"R5","pure",
         [(0.,31.64),(0.,50.)])]:
        for k,(field,scale) in enumerate((("cumulative_gain",1),("hit",100))):
            pairs = []
            for g in order:
                a,b = keyed[g,left], keyed[g,right]
                pairs.append((a["source_id"],scale*(float(a[field])-float(b[field]))))
            lo,hi = paired_interval(pairs)
            check((round(lo,2),round(hi,2))==ref[k], (cohort,field,lo,hi))
            out.append(dict(cohort=cohort,contrast=left+" minus "+right,series=len(pairs),
                            sources=len(set(s for s,_ in pairs)),measure=field,unit="points" if k==0 else "percentage points",
                            difference=mean(v for _,v in pairs),lower_95=lo,upper_95=hi))
    pairs = [(r["source"],float(r["gain"])) for r in read(DATA / "fig2_group_audit.csv")]
    lo,hi = paired_interval(pairs)
    check((round(lo,2),round(hi,2))==(-.45,2.86), "Fig. 4 interval")
    out.append(dict(cohort="main, >=2 remaining",contrast="both measurements minus start only",series=len(pairs),
                    sources=len(set(s for s,_ in pairs)),measure="cumulative_gain",unit="points",
                    difference=mean(v for _,v in pairs),lower_95=lo,upper_95=hi))
    write("paired_intervals.csv",out)
    print("Verified 49 source records and five paired intervals (2,000 source resamples each).")


if __name__=="__main__":
    RESULTS.mkdir(exist_ok=True)
    language_inputs()
    diagnostics()
    intervals()
