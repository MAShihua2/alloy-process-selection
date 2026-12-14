"""Regenerate the main and supplementary figures, captions and editable LaTeX tables without a TeX installation."""
from pathlib import Path
import argparse
import csv
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parent
PLOT = ROOT / "code/plotting"
DATA = ROOT / "inputs"
SRC = PLOT / "src"
FIGURES = [f"fig{i}" for i in range(1, 7)] + [f"figS{i}" for i in range(1, 8)]
CSV_TABLES = ["table1"] + [f"tableS{i}" for i in range(1, 9)]


def verify_inputs():
    hashes = json.loads((PLOT / "checksums.json").read_text(encoding="utf-8"))
    for rel, expected in hashes.items():
        if hashlib.sha256((ROOT / rel).read_bytes()).hexdigest() != expected:
            raise ValueError(f"Input has changed: {rel}. Check the data and update checksums.json.")


def draw_figures(tmp, args):
    out = tmp / "figures"
    out.mkdir()
    os.environ.setdefault("MPLCONFIGDIR", str(tmp / "mpl-cache"))
    os.environ["MPLBACKEND"] = "Agg"
    os.environ["QT_QPA_PLATFORM"] = "offscreen"
    options = ["--zh"] if args.zh else []
    subprocess.run([sys.executable, "-B", str(SRC / "workflows.py"), *options],
                   cwd=tmp, check=True)
    import overview, first_trial, case_panels, draw_supp
    for module in (overview, first_trial, case_panels, draw_supp):
        module.draw(DATA, out)
    for name in FIGURES:
        caption = DATA / "captions" / name.replace("fig", "figure")
        shutil.copyfile(caption.with_suffix(".tex"), out / (caption.name + ".tex"))
    names = FIGURES + (["fig1_ZH"] if args.zh else [])
    for name in names:
        for ext in ("pdf", "svg"):
            path = out / (name + "." + ext)
            if path.stat().st_size < 3000:
                raise RuntimeError(f"Incomplete artwork: {path.name}")
        if args.png:
            subprocess.run(["pdftocairo", "-png", "-singlefile", "-r", str(args.png),
                            str(out / (name + ".pdf")), str(out / name)], check=True)


def check_prediction_tables(name, rows):
    """Check the displayed values in Tables S1 and S7 at manuscript precision."""
    with (ROOT / "data/prediction_metrics.csv").open(encoding="utf-8-sig", newline="") as f:
        metrics = {(r["dataset"], r["endpoint"], r["split"], r["model"]): r for r in csv.DictReader(f)}
    endpoints = {"YS": "yield_strength_mpa", "EF": "fracture_elongation_pct"}
    for row in rows[:5]:
        dataset, prop = row[:2] if name == "tableS1" else row[0].split(", ")
        key = (dataset, endpoints[prop])
        if name == "tableS1":
            values = [metrics[key + (split, "initial")] for split in ("fit", "validation", "held_out")]
            held = values[-1]
            share = held["offset_share_pct"]
            expected = [format(float(r["pooled_r2"]), ".3f") for r in values] + [
                format(float(held["mae"]), ".2f"), format(float(held["within_r2"]), ".3f"),
                format(float(share), ".1f") if share else "---"]
            shown = [cell.strip("$") for cell in row[2:]]
        else:
            values = [metrics[key + ("untested", model)] for model in ("initial", "feedback")]
            expected = [values[0]["n"]]
            for field, precision in (("pooled_r2", ".3f"), ("mae", ".2f"), ("within_r2", ".3f")):
                expected.append(r"\to".join(format(float(r[field]), precision) for r in values))
            shown = [cell.strip("$") for cell in row[1:]]
        if shown != expected:
            raise ValueError(f"{name} differs from prediction_metrics.csv for {dataset}, {prop}: {expected}")


def check_comparison_tables(name, rows):
    """Cross-check Tables S2 and S6 with the values used for Figs. S2 and S7."""
    metrics = json.loads((DATA / "plots/comparison_metrics.json").read_text(encoding="utf-8"))
    cohort = "fixed" if name == "tableS2" else "selected"
    entries = {(dataset, method): f"{hits}/{n}, {gain:.2f}"
               for dataset, method, hits, n, gain in metrics[cohort]}
    datasets = ("Borg", "Zenodo", "LPBF", "all")
    if name == "tableS2":
        expected = [[entries.get((dataset, method), "---") for dataset in datasets]
                    for method in ("R11", "Shortlist+Lit", "fixed_feedback_shrinkage")]
    else:
        expected = [[entries[dataset, method] for method in ("R5", "R11")] for dataset in datasets]
    if [r[1:] for r in rows] != expected:
        raise ValueError(f"{name} differs from the {cohort} entries in comparison_metrics.json.")


def robustness_table():
    """Populate both panels of Table S9 from the full-precision results."""
    with (ROOT / "data/robustness_summary.csv").open(encoding="utf-8-sig", newline="") as f:
        summary = {(row["subset"], row["code"]): row for row in csv.DictReader(f)}
    with (ROOT / "data/robustness_paired.csv").open(encoding="utf-8-sig", newline="") as f:
        paired = {row["subset"]: row for row in csv.DictReader(f)
                  if row["method"] == "R11" and row["comparator"] == "R0"}
    subsets = (("all", "All series"), ("no_early_overlap", "No early overlap"),
               ("exclude_largest", "Excluding Borg/05"), ("both", "Both restrictions"))

    def decimal(value):
        number = float(value)
        return f"${number:.2f}$" if number < 0 else f"{number:.2f}"

    def interval(row, key):
        difference = "hit_difference_pp" if key == "hit" else "score_difference"
        low, high = (decimal(row[f"{key}_{end}_95"]) for end in ("lower", "upper"))
        return f"{decimal(row[difference])} ({low} to {high})"

    levels, differences = [], []
    for subset, label in subsets:
        row = paired[subset]
        values = [label, row["sources"]]
        for method in ("R0", "R5", "R11"):
            result = summary[subset, method]
            if any(result[k] != row[k] for k in ("series", "sources")):
                raise ValueError(f"Inconsistent sample size for Table S9, {subset}")
            if not float(result["hits"]).is_integer():
                raise ValueError(f"Non-integer hit count for {subset}, {method}")
            values.append(f'{int(float(result["hits"]))}/{result["series"]}, {decimal(result["mean_gain"])}')
        levels.append(values)
        differences.append([label, interval(row, "hit"), interval(row, "score")])
    with (DATA / "tables/tableS9.csv").open(encoding="utf-8-sig", newline="") as f:
        if levels + differences != list(csv.reader(f)):
            raise ValueError("Table S9 disagrees with the robustness analysis.")
    template = (DATA / "tables/tableS9.tex").read_text(encoding="utf-8")
    def render(rows):
        return "\n".join(" & ".join(row) + r"\\" for row in rows)

    return template.replace("%OUTCOMES%", render(levels)).replace("%PAIRED%", render(differences))


def draw_tables(tmp):
    records = DATA / "tables"
    out = tmp / "tables"
    out.mkdir()
    layouts = json.loads((records / "layout.json").read_text(encoding="utf-8"))
    if set(layouts) != set(CSV_TABLES):
        raise ValueError("Expected CSV layouts for Table 1 and Tables S1 to S8.")
    (out / "tableS9.tex").write_text(robustness_table(), encoding="utf-8")
    for name, layout in layouts.items():
        lines = [layout["header"], r"\midrule"]
        with (records / (name + ".csv")).open(encoding="utf-8-sig", newline="") as f:
            rows = list(csv.reader(f))
        if [len(row) for row in rows] != layout["columns"]:
            raise ValueError(f"Check the row and column counts for {name}.")
        if name in ("tableS1", "tableS7"):
            check_prediction_tables(name, rows)
        if name in ("tableS2", "tableS6"):
            check_comparison_tables(name, rows)
        if name == "tableS7":
            from prediction_choices import compare, counts
            observed = counts(compare(DATA))
            if [list(map(int, row[1:])) for row in rows[-3:]] != observed:
                raise ValueError(f"Table S7 disagrees with the second-trial choices: {observed}")
        for i, cells in enumerate(rows):
            if str(i) in layout["gaps"]:
                lines.append(layout["gaps"][str(i)])
            # Keep names, expressions and paired measurements intact when wrapping.
            for term in layout.get("keep_together", []):
                cells = [cell.replace(term, r"\mbox{" + term + "}") for cell in cells]
            if name == "tableS4":
                cells[3] = cells[3].replace("~MPa, ", "~MPa,~")
            lines.append(" & ".join(cells) + r" \\")
        lines.extend([r"\bottomrule", layout["footer"]])
        (out / (name + ".tex")).write_text("\n".join(lines) + "\n", encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    scope = parser.add_mutually_exclusive_group()
    scope.add_argument("--tables-only", action="store_true", help="skip figure generation")
    scope.add_argument("--figures-only", action="store_true", help="keep existing LaTeX tables")
    parser.add_argument("--zh", action="store_true", help="also draw the Chinese Fig. 1")
    parser.add_argument("--png", type=int, choices=(190, 300, 600), help="also export PNGs at the specified dpi")
    parser.add_argument("--no-compile", action="store_true", help=argparse.SUPPRESS)
    args = parser.parse_args()
    if not __debug__:
        raise RuntimeError("Run without -O so that data checks remain enabled.")
    sys.path.insert(0, str(SRC))
    sys.dont_write_bytecode = True
    with tempfile.TemporaryDirectory(prefix="alloy-art-") as folder:
        tmp = Path(folder)
        verify_inputs()
        if not args.tables_only:
            draw_figures(tmp, args)
        if not args.figures_only:
            draw_tables(tmp)
        for subdir in ("figures", "tables"):
            dest = ROOT / "generated" / subdir
            dest.mkdir(exist_ok=True, parents=True)
            for f in sorted((tmp / subdir).glob("*")):
                if f.is_file():
                    shutil.copyfile(f, dest / f.name)
                    print(f"generated/{subdir}/{f.name}")


if __name__ == "__main__":
    main()

