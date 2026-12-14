"""Keep the previous command working after the audit moved to code/analysis."""
from pathlib import Path
from runpy import run_path


if __name__ == "__main__":
    run_path(str(Path(__file__).resolve().parents[1] / "analysis/check_rate_scale.py"),
             run_name="__main__")
