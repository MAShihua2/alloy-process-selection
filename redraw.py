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
TABLES = ["table1"] + [f"tableS{i}" for i in range(1, 9)]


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


def draw_tables(tmp):
    records = DATA / "tables"
    out = tmp / "tables"
    out.mkdir()
    layouts = json.loads((records / "layout.json").read_text(encoding="utf-8"))
    if set(layouts) != set(TABLES):
        raise ValueError("Expected one main table and eight supplementary tables.")
    for name, layout in layouts.items():
        lines = [layout["header"], r"\midrule"]
        with (records / (name + ".csv")).open(encoding="utf-8-sig", newline="") as f:
            rows = list(csv.reader(f))
        if [len(row) for row in rows] != layout["columns"]:
            raise ValueError(f"Check the row and column counts for {name}.")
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

