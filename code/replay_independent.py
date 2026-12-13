"""Recompute first and second trials for all six independent series from frozen model inputs."""

import argparse
import json
from pathlib import Path

from model.independent import choose, first_trials


def main():
    data = Path(__file__).resolve().parents[1] / "inputs" / "records/independent_recipe_replay_2026-11-24_v1/independent"

    def read(filename):
        return json.loads((data / filename).read_text(encoding="utf-8"))

    inputs = read("inputs.json")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--refit", action="store_true", help="Rebuild initial predictions for the six reference series")
    if parser.parse_args().refit:
        from training.refit_reference import refit_reference, check
        predictions = refit_reference()
        check(predictions)
        for key, group in inputs["groups"].items():
            group["baseline"] = [predictions[key][sid] for sid in group["ids"]]
    first = first_trials(inputs)
    if first != read("first.json")["groups"]:
        raise ValueError("First-trial selections differ from the frozen records")
    observed = read("revealed_feedback.json")["groups"]
    second = choose(inputs, first, observed)
    expected = read("choices_before_scoring.json")["groups"]
    compared = 0
    for name, plan in second.items():
        if plan["second"] != expected[name]["second"]:
            raise ValueError(f"Second-trial selections differ in {name}")
        print(f"{name}: first = {plan['first']}, second with feedback = {plan['second']['R5']}")
        compared += len(plan["second"])
    print(f"Reproduced {len(first)} shared first trials and {compared} second-trial choices.")


if __name__ == "__main__":
    main()
