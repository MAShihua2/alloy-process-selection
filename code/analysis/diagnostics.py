"""Verify prediction diagnostics, source mappings and paired intervals."""
from collections import Counter, defaultdict
import csv
from statistics import mean
import sys
from selection import BASE, CHOICES, LIT, REPLAY, RESULTS, ROOT
from selection import check, load, measurements, near, write

sys.path.insert(0, str(ROOT.parent / "code"))
from verify_results import paired_interval

DATA = ROOT / "analysis"


def read(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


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
    # Table S1 reports the error decomposition for each of the five held-out tasks.
    printed = {("Borg",0):(.846,.909,-.976,451.55,-.270,75.2),
               ("Borg",1):(.797,.919,-1.590,29.28,-.076,82.0),
               ("Zenodo",0):(1.,.758,-.025,267.24,.365,78.4),
               ("LPBF",0):(.988,.929,.204,167.22,-.197,78.0),
               ("LPBF",1):(.958,.953,-.256,24.32,.130,90.)}
    split = load(DATA / "predictor_diagnostics.json")
    plan = load(BASE / CHOICES)
    obs = measurements(plan)
    feedback = load(LIT / CHOICES)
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
                    check(round(m[f],precision)==values[k], (ds,ep,f,m))
            rows.append(dict(dataset=label,endpoint=ep,split=stage,model="initial",
                             within_r2="",offset_share_pct="") | m)
    raw = read(DATA / "candidate_predictions.csv")
    tasks = [("Wang" if ds == "Zenodo" else ds,
              ("yield_strength_mpa", "fracture_elongation_pct")[j]) for ds, j in printed]
    check(set(tasks) == {(r["dataset"], r["endpoint"]) for r in raw}, "Table S7 endpoints")
    for ds, ep in tasks:
        ix = 0 if ep.startswith("yield") else 1
        selected = [r for r in raw if r["dataset"]==ds and r["endpoint"]==ep]
        prefix = "Zenodo" if ds == "Wang" else ds
        candidates = {(g, s) for g, v in plan.items() if g.startswith(prefix + "/")
                      for s in v["remaining"]}
        keys = {(r["group_id"], r["candidate_id"]) for r in selected}
        check(len(selected) == len(keys) and keys == candidates, ("Table S7 candidates", ds, ep))
        for r in selected:
            g,s = r["group_id"],r["candidate_id"]
            check(s in plan[g]["remaining"], (g,s))
            near(obs[g][s][ix],float(r["observed"]), (g,s))
            near(plan[g]["baseline_predictions"][s][ix],float(r["initial_prediction"]), (g,s))
            near(feedback[g]["candidate_means"]["R5"][s][ix],float(r["feedback_prediction"]), (g,s))
        for model in ("initial","feedback"):
            m = metrics([(float(r["observed"]),float(r[model+"_prediction"]),r["group_id"]) for r in selected])
            m.pop("offset_share_pct")
            rows.append(dict(dataset=ds,endpoint=ep,split="untested",model=model) | m)
    # check_tables.py compares all five tasks to the archived numerical results.
    write("prediction_metrics.csv", rows)
    print("Verified fitting, validation and held-out diagnostics and five paired tasks (Tables S1, S7).")


def intervals():
    rows = read(RESULTS / "selection_by_series.csv")
    keyed = {(r["series"],r["code"]):r for r in rows}
    index = read(ROOT / "series.csv")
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
    pairs = [(r["source"],float(r["gain"])) for r in read(DATA / "first_trial_ablation.csv")]
    lo,hi = paired_interval(pairs)
    check((round(lo,2),round(hi,2))==(-.45,2.86), "Fig. 4 interval")
    out.append(dict(cohort="main, >=2 remaining",contrast="both measurements minus start only",series=len(pairs),
                    sources=len(set(s for s,_ in pairs)),measure="cumulative_gain",unit="points",
                    difference=mean(v for _,v in pairs),lower_95=lo,upper_95=hi))
    write("paired_intervals.csv",out)
    print("Verified 49 source records and five paired intervals (2,000 source resamples each).")


if __name__=="__main__":
    RESULTS.mkdir(exist_ok=True)
    diagnostics()
    intervals()
