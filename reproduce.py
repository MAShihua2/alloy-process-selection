"""Run the offline analysis from any working directory."""
import argparse
import hashlib
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parent


def integrity():
    path = ROOT / "code/SHA256SUMS"
    entries = path.read_text(encoding="utf-8").splitlines()
    for entry in entries:
        digest, name = entry.split("  ", 1)
        target = (ROOT / name).resolve()
        if not target.is_relative_to(ROOT) or not target.is_file():
            raise RuntimeError(f"Missing archive file {name}")
        if hashlib.sha256(target.read_bytes()).hexdigest() != digest:
            raise RuntimeError(f"Checksum mismatch for {name}")
    print(f"Validated {len(entries)} distributed files.", flush=True)


def execute(*args):
    print("\n[code] python " + " ".join(args), flush=True)
    subprocess.run([sys.executable, "-B", *args], check=True, cwd=ROOT / "code",
                   env=dict(os.environ, PYTHONUTF8="1", PYTHONIOENCODING="utf-8"))


def main():
    if not __debug__:
        raise RuntimeError("Please run Python without -O so validation remains active.")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--full", action="store_true", help="Refit predictors and replay model choices")
    parser.add_argument("--check-only", action="store_true", help="Only verify archive checksums")
    parser.add_argument("--skip-checksums", action="store_true", help="Allow locally edited inputs")
    args = parser.parse_args()
    if args.check_only and (args.skip_checksums or args.full):
        parser.error("--check-only is a standalone mode")
    if not args.skip_checksums:
        integrity()
    if args.check_only:
        return
    (ROOT / "generated").mkdir(exist_ok=True)
    execute("matching/replay.py", "--csv", "../generated/literature_matches.csv",
            "--json", "../generated/literature_matches.json")
    execute("matching/test_matching.py")
    if args.full:
        execute("training/refit.py", "--output", "../generated/predictions.json")
        execute("feedback_fit/refit_feedback.py", "--predictions", "../generated/predictions.json")
        execute("-m", "model.replay_main", "--predictions", "../generated/predictions.json",
                "--models", "../generated/response_models.json", "--evidence", "../generated/literature_matches.json")
        execute("-m", "model.test_replay")
        execute("training/refit_diagnostics.py")
        execute("analysis/check_rate_scale.py")
        execute("replay_independent.py", "--refit")
        execute("analysis/refit_ranking.py")
        execute("bootstrap/generate_draws.py")
        execute("analysis/grid.py")
    execute("analysis/selection.py")
    execute("verify_results.py")
    execute("analysis/diagnostics.py")
    execute("analysis/sensitivity.py")
    execute("analysis/source_data.py")
    execute("analysis/series_audit.py")
    execute("methods_checks/check_scores.py")
    execute("analysis/manuscript.py")
    if args.full:
        execute("methods_checks/reference_sensitivity.py")
    execute("robustness.py")
    execute("analysis/check_tables.py", *(["--full"] if args.full else []))
    print("\nAll requested checks passed. Tables are in generated/.")


if __name__ == "__main__":
    main()
