"""Post hoc sensitivity to the score references for R0, R5 and R11.

Use the numerical dependencies from the package root. The model inputs
default to the parent archive. The two outputs are checked against the
reference files in data/ before writing them to generated/.
"""

import argparse
import csv
from dataclasses import asdict
from pathlib import Path
import sys

import numpy as np
from threadpoolctl import threadpool_limits

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
RULES = ("R0", "R5", "R11")
MODES = ("fixed", "training_fold")


def require(condition, detail):
    if not condition:
        raise RuntimeError(detail)


def save(path, rows):
    with path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def check_reference(name, rows):
    """Test every reproduced value at full precision, allowing round-off."""
    with (HERE.parents[1] / "data" / name).open(encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        require(reader.fieldnames == list(rows[0]), f"Unexpected columns in {name}")
        expected = list(reader)
    require(len(expected) == len(rows), f"Unexpected number of rows in {name}")
    for line, (actual, saved) in enumerate(zip(rows, expected), 2):
        for key, value in actual.items():
            if isinstance(value, (float, np.floating)):
                equal = abs(value - float(saved[key])) <= 1e-8
            else:
                equal = str(value) == saved[key]
            require(equal, f"{name}, row {line}, {key}: {value} differs from {saved[key]}")


def replay(root, out):
    sys.path.insert(0, str(root.parent / "code"))
    from model import replay_main as model
    from matching import replay as match
    from training import refit

    read = model.read
    main, lit = model.MAIN, model.LIT
    roster = root / "records/process_recipe_groups_2026-11-24_v1/roster.json"
    choices = read(main / "choices_before_scoring.json")
    literature = read(lit / "choices_before_scoring.json")
    protocol = read(lit / "protocol.json")
    original = read(main / "protocol.json")["normalization"]
    require(original == protocol["normalization"], "Reference scales differ between archives")
    trained = read(main / "response_models.json")
    audit = read(main / "fit_audit.json")
    folds = audit["response_folds"]
    pools = refit.read("training_rows.json")
    # split_rows independently checks source exclusions, equivalent inputs
    # and fit membership against the saved fit audit.
    fits, _ = refit.split_rows(pools, refit.read("holdouts.json"), audit, True)
    require(len(folds) == 37 and len(choices) == 43, "Unexpected evaluation design")

    def medians(rows):
        return np.median([r["measurements"] for r in rows], axis=0)

    for dataset in original:
        np.testing.assert_allclose(medians(pools[dataset]), original[dataset], atol=1e-10, rtol=0)

    recipes = match.load_groups()
    blocked = set(protocol["excluded_dois"]) | set(
        protocol["r5_training_dois_excluded_from_r10_and_r11"]
    )
    # regenerate verifies that all strict index entries were blocked.
    locked = match.regenerate()
    match.check(locked)
    process = {
        sid: model.process_embedding(record)
        for sid, record in read(root / "model/physical_descriptors.json").items()
    }
    measurements = {}
    for entry in read(roster)["groups"]:
        for row in entry["states"]:
            values = [row["yield_strength_mpa"]]
            if entry["dataset"] != "Zenodo":
                values.append(row["fracture_elongation_pct"])
            measurements[row["state_id"]] = np.asarray(values)
    require(len(measurements) == 254, "Unexpected series roster")
    records = {
        (t["group"], t["version"]): t
        for path in (main, lit)
        for t in read(path / "trajectories.json")
        if t["budget"] == 2 and t["version"] in RULES
    }

    output = []
    for mode in MODES:
        for group, plan in sorted(choices.items()):
            fold = plan["fold"]
            trial = folds[fold]["test"]
            states = trial["groups"][group]
            fid = trial["baseline_fit"]
            dataset, regular, auxiliary = fits[fid]
            require(fid == plan["prediction_fit"] and dataset == group.split("/")[0], group)
            require(not set(states) & {r["state_id"] for r in regular}, group)
            # Use only regular observations, without auxiliary Wang rows or
            # sample weights. Use this one scale for all three rules in a fold.
            scale = medians(regular) if mode == "training_fold" else np.array(original[dataset])
            require(np.all(scale > 0), group)

            def utility(s):
                return float(100 * np.min(measurements[s] / scale))

            # The measured minimum defines the retrospective starting condition.
            # All other measurements remain unavailable to the trial selectors.
            # Preserve the archived starting route for a tie at the minimum.
            minimum = min(map(utility, states))
            starts = [s for s in states if abs(utility(s) - minimum) <= 1e-8]
            start = plan["start"] if plan["start"] in starts else starts[0]
            prior = plan["baseline_predictions"]
            ordering = model.selection.ranking(
                states,
                [i for i, s in enumerate(states) if s != start],
                np.array([prior[s] for s in states]),
                scale,
            )
            first = states[ordering[0]]
            revealed = {sid: measurements[sid] for sid in (start, first)}
            source_dataset, points, _ = recipes[group]
            require(dataset == source_dataset and set(states) == set(points), group)
            # Repeat the matching step even if the first choice changed.
            matches = match.analog_contrasts(
                dataset, points, revealed, protocol["sources"], blocked
            )
            require(all(e.source not in blocked for e in matches), group)
            edges = [model.Contrast(**asdict(e)) for e in matches]
            actual, remaining, picks, scores, _ = model.decide(
                states, start, prior, process, revealed, trained[fold], scale, edges
            )
            require(actual == first and all(picks[m] in remaining for m in RULES), group)
            # Compare completed choices with the measured outcomes.
            best = max(map(utility, states))
            optima = sorted(s for s in states if abs(utility(s) - best) <= 1e-8)
            result = dict(
                series=group.replace("Zenodo/", "Wang/"),
                dataset=dataset.replace("Zenodo", "Wang"),
                mode=mode,
                fold=fold,
                fit=fid,
                n_regular=len(regular),
                ref_ys_mpa=scale[0],
                ref_ef_pct=scale[1] if len(scale) == 2 else "",
                start=start,
                first=first,
                start_score=utility(start),
                first_score=utility(first),
                optimum_ids=";".join(optima),
                best_score=best,
                n_matches=len(matches),
                matches_equal_to_fixed=int(matches == locked[group]),
            )
            for rule in RULES:
                second = picks[rule]
                retained = max((start, first, second), key=utility)
                hit = int(abs(utility(retained) - best) <= 1e-8)
                gain = utility(retained) - utility(start)
                result.update(
                    {
                        rule + "_second": second,
                        rule + "_retained": retained,
                        rule + "_hit": hit,
                        rule + "_gain": gain,
                    }
                )
                if mode == "fixed":
                    saved = records[group, rule]
                    ref = plan if rule == "R0" else literature[group]
                    require(
                        matches == locked[group]
                        and start == saved["start"]
                        and [first, second] == saved["tested"]
                        and retained == saved["retained"]
                        and hit == saved["optimal_hit"]
                        and abs(gain - saved["gain"]) < 1e-8
                        and saved["oracle"] in optima
                        and abs(best - saved["oracle_utility"]) < 1e-8,
                        f"Baseline trajectory mismatch for {group}, {rule}",
                    )
                    np.testing.assert_allclose(
                        [scores[rule][i] for i in remaining],
                        [ref["second_trial_scores"][rule][i] for i in remaining],
                        rtol=0,
                        atol=1e-8,
                    )
            output.append(result)

    summary = []
    fixed = {r["series"]: r for r in output if r["mode"] == "fixed"}
    for mode in MODES:
        for part in ("All", "Borg", "Wang", "LPBF"):
            rows = [
                r for r in output if r["mode"] == mode and (part == "All" or r["dataset"] == part)
            ]

            def differences(*keys):
                return sum(any(r[k] != fixed[r["series"]][k] for k in keys) for r in rows)

            for rule in RULES:
                hits = sum(r[rule + "_hit"] for r in rows)
                summary.append(
                    dict(
                        mode=mode,
                        dataset=part,
                        rule=rule,
                        n=len(rows),
                        hits=hits,
                        hit_pct=100 * hits / len(rows),
                        mean_gain=np.mean([r[rule + "_gain"] for r in rows]),
                        changed_scale=differences("ref_ys_mpa", "ref_ef_pct"),
                        changed_start=differences("start"),
                        changed_first=differences("first"),
                        changed_second=differences(rule + "_second"),
                        changed_retained=differences(rule + "_retained"),
                        changed_optima=differences("optimum_ids"),
                        different_hits=differences(rule + "_hit"),
                        n_matched=sum(r["n_matches"] > 0 for r in rows),
                        changed_matches=sum(1 - r["matches_equal_to_fixed"] for r in rows),
                    )
                )
                if part == "All":
                    print(
                        f"{mode} {rule}: {hits}/{len(rows)} hits, "
                        f"mean gain {summary[-1]['mean_gain']:.2f} points"
                    )
    check_reference("reference_by_series.csv", output)
    check_reference("reference_summary.csv", summary)
    print(f"Verified {len(output)} series records and {len(summary)} summaries.")
    out.mkdir(parents=True, exist_ok=True)
    save(out / "reference_by_series.csv", output)
    save(out / "reference_summary.csv", summary)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=HERE.parents[1] / "generated")
    args = parser.parse_args()
    if args.output.resolve() in {HERE, HERE.parents[1] / "data"}:
        parser.error("Select an output directory outside the archived reference tables.")
    with threadpool_limits(limits=1):
        replay(HERE.parents[1] / "inputs", args.output.resolve())
