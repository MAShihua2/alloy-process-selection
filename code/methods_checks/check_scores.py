"""Check the source-level paired interval (Fig. 4) and HIP rankings (Figs. 5 and S6)."""

import csv
import gzip
import json
import math
from pathlib import Path
from statistics import fmean, quantiles

ROOT = Path(__file__).resolve().parents[2] / "data"
MAIN = ROOT / "records/recipe_selection_shortfalls_2026-11-24_v1"
LIT = ROOT / "records/recipe_selection_knowledge_2026-11-24_v2"
SERIES = "LPBF/09"
HIP = "lpbf:xlsx:1310"


def require(test, message):
    if not test:
        raise ValueError(message)


def verify_interval():
    path = ROOT / "analysis/first_trial_ablation.csv"
    with path.open(encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    # Source order follows first occurrence in the paired audit.
    clusters = {}
    differences = []
    for row in rows:
        delta = float(row["full_score"]) - float(row["only_score"])
        require(abs(delta - float(row["gain"])) <= 1e-8, row["group"])
        differences.append(delta)
        clusters.setdefault(row["source"], []).append(delta)
    require(
        len(clusters) == 27 and len({r["group"] for r in rows}) == len(rows) == 32,
        "Expected 32 distinct series from 27 sources.",
    )
    totals = [math.fsum(group) for group in clusters.values()]
    counts = [len(group) for group in clusters.values()]
    boot = []
    with gzip.open(ROOT / "bootstrap/source_indices_27.csv.gz", "rt", encoding="ascii") as f:
        for record in csv.reader(f):
            draw = list(map(int, record))
            require(len(draw) == 27 and min(draw) >= 0 and max(draw) < 27, "Invalid resample.")
            boot.append(math.fsum(totals[i] for i in draw) / sum(counts[i] for i in draw))
    require(len(boot) == 2000, "Expected 2,000 source resamples.")
    # Inclusive linear quantiles at 1/40 and 39/40 match NumPy percentile.
    cutoffs = quantiles(boot, n=40, method="inclusive")
    result = (fmean(differences), cutoffs[0], cutoffs[-1])
    require([round(x, 2) for x in result] == [0.76, -0.45, 2.86], "Fig. 4 interval mismatch.")
    print("Fig. 4: mean %.2f points, 95%% interval %.2f to %.2f" % result)


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def verify_rankings():
    base = read(MAIN / "choices_before_scoring.json")[SERIES]
    lit = read(LIT / "choices_before_scoring.json")[SERIES]
    scales = read(LIT / "protocol.json")["normalization"]["LPBF"]
    require(scales == read(MAIN / "protocol.json")["normalization"]["LPBF"], "Score scales differ.")
    means = lit["candidate_means"]["R5"]
    require(
        len(means) == 4 and set(means) == set(base["remaining"]) == set(lit["remaining"]),
        "Expected the same four eligible routes.",
    )
    for state, values in means.items():
        computed = 100 * min(x / scale for x, scale in zip(values, scales, strict=True))
        require(
            abs(computed - base["second_trial_scores"]["R2"][state]) <= 1e-8,
            f"Corrected-mean score mismatch for {state}",
        )
    records = []
    for rule, plan, target, position in (
        ("R2", base, 83.36, 1),
        ("R5", lit, 57.06, 4),
        ("R11", lit, 75.74, 1),
    ):
        scores = plan["second_trial_scores"][rule]
        require(set(scores) == set(means), f"Unexpected {rule} candidates.")
        order = sorted(scores, key=scores.get, reverse=True)
        require(order[0] == plan["second_trial"][rule], f"Invalid {rule} selection.")
        require(
            round(scores[HIP], 2) == target and order[position - 1] == HIP,
            f"Invalid {rule} HIP result.",
        )
        for rank, state in enumerate(order, 1):
            records.append(
                dict(
                    series=SERIES,
                    rule=rule,
                    condition=state,
                    is_hip=int(state == HIP),
                    score=scores[state],
                    rank=rank,
                    chosen=int(rank == 1),
                )
            )
        print(f"{SERIES} HIP {rule}: score {scores[HIP]:.2f}, rank {order.index(HIP)+1}/4")
    out = ROOT.parent / "generated/hip_rankings.csv"
    out.parent.mkdir(exist_ok=True)
    with out.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(records[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(records)


if __name__ == "__main__":
    verify_interval()
    verify_rankings()
