"""Rebuild the series scores and verify publication-level exclusions."""

import collections
import csv
from statistics import mean

from selection import BASE, LIT, ROSTER, RESULTS, load


def main():
    if not __debug__:
        raise RuntimeError("Run Python without -O to enable the audit.")
    RESULTS.mkdir(exist_ok=True, parents=True)
    roster = load(ROSTER / "roster.json")["groups"]
    state = {
        s["state_id"]: [s[k] for k in ("yield_strength_mpa", "fracture_elongation_pct") if k in s]
        for g in roster
        for s in g["states"]
    }
    assert len(roster) == 43 and len(state) == 254
    raw = load(BASE / "choices_before_scoring.json")
    ext = load(LIT / "choices_before_scoring.json")
    fits = load(BASE / "fit_audit.json")
    labels = fits["baseline_fits"]
    logs = {
        (r["group"], r["version"]): r
        for d in [BASE, LIT]
        for r in load(d / "trajectories.json")
        if r["budget"] == 2
    }
    nfold = 0
    refit = 0
    idswith = []
    for f in fits["response_folds"].values():
        nfold += 1
        test = f["test"]
        held = f["held_source"]
        assert held == test["source"]
        tgt = set(sum(test["groups"].values(), []))
        refit += int(not labels[test["baseline_fit"]]["original_weights"])
        for stage in [test] + f["response_training"]:
            assert {held, stage["source"]} <= set(stage["excluded"])
            tr = labels[stage["baseline_fit"]]
            subjects = set(sum(stage["groups"].values(), []))
            if stage is not test:
                assert not tgt & subjects and stage["source"] != held
            assert not (subjects | tgt) & set(tr["train_states"] + tr["auxiliary_states"])
    assert nfold == 37
    sc = {"Borg": [527, 31.45], "LPBF": [599.5, 13.695], "Zenodo": [738.65]}
    for ds in sc:
        fit = max(
            (a for a in labels.values() if a["dataset"] == ds), key=lambda a: len(a["train_states"])
        )
        idswith.append((ds, len(fit["train_states"]), len(set(fit["train_states"]) & set(state))))
    print("Source holdouts, refitted:", nfold, refit, "original roster overlap", idswith)
    exported = []
    single = 0
    nmatch = 0
    groups = [{s["state_id"] for s in a["states"]} for a in roster]
    for g in sorted(raw):
        a = raw[g]
        b = ext[g]
        ds = g.split("/")[0]
        scale = sc[ds]

        def norm(v):
            assert len(v) == len(scale)
            return [100 * x / s for x, s in zip(v, scale)]

        def u(v):
            return min(norm(v))

        def y(i):
            return u(state[i])

        p = a["baseline_predictions"]
        s = a["start"]
        i = a["first"]
        rest = a["remaining"]
        assert set(p) in groups and abs(y(s) - min(map(y, p))) < 1e-8
        assert [i] + rest == sorted(
            set(p) - {s}, key=lambda t: (-min(norm(p[t])), -mean(norm(p[t])), t)
        )
        for key in ["start", "first", "remaining", "revealed_for_second_trial"]:
            assert a[key] == b[key]
        for t, v in a["revealed_for_second_trial"].items():
            assert state[t] == v
        assert set(a["revealed_for_second_trial"]) == {s, i}
        single += len(rest) == 1
        ev = b["evidence_by_version"]["R11"]
        match = set()
        for e in ev:
            assert len(set([e["left"], e["right"]]) & {s, i}) == 1
            match.update(set([e["left"], e["right"]]) & set(rest))
        nmatch += len(match)
        q = b["second_trial_scores"]
        for t in rest:
            if t not in match:
                assert abs(q["R5"][t] - q["R11"][t]) < 1e-8
        out = {
            "group": g.replace("Zenodo", "Wang"),
            "routes": len(p),
            "remaining": len(rest),
            "start": s,
            "start_score": y(s),
            "first": i,
            "first_score": y(i),
            "matched": len(match),
            "series_best": max(map(y, p)),
        }
        for key, plan in [("R0", a), ("R5", b), ("R11", b)]:
            r = logs[g, key]
            j = plan["second_trial"][key]
            kept = r["retained"]
            assert j == (rest[0] if key == "R0" else max(rest, key=lambda k: round(q[key][k], 9)))
            assert [i, j] == r["tested"] and r["start"] == s and kept in [s, i, j]
            assert abs(max(map(y, [s, i, j])) - y(kept)) < 1e-8
            assert abs(y(kept) - y(s) - r["gain"]) < 1e-8
            hit = (out["series_best"] - y(kept)) <= 1e-8
            assert hit == r["optimal_hit"]
            out.update(
                {
                    key + "_second": j,
                    key + "_retained": [s, i, j].index(kept),
                    key + "_score": y(kept),
                    key + "_hit": int(hit),
                }
            )
        exported.append(out)
    assert sum(e["routes"] for e in exported) == 254
    print(
        "eligible",
        len(exported) - single,
        "matched groups",
        sum(d["matched"] > 0 for d in exported),
        "matched conditions",
        nmatch,
        "switches",
        sum(d["R11_second"] != d["R5_second"] for d in exported),
    )
    for k in ["R0", "R5", "R11"]:
        print(
            k,
            "hit",
            sum(d[k + "_hit"] for d in exported),
            "retained mean",
            mean(d[k + "_score"] for d in exported),
            "retained trial, hit",
            collections.Counter((d[k + "_retained"], d[k + "_hit"]) for d in exported),
        )
    assert [sum(d[k + "_hit"] for d in exported) for k in ["R0", "R5", "R11"]] == [28, 31, 34]
    with open(RESULTS / "series_audit.csv", "w", encoding="utf-8-sig", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(exported[0]))
        writer.writeheader()
        writer.writerows(exported)
    print("Recomputed the 43 series in generated/series_audit.csv.")


if __name__ == "__main__":
    main()
