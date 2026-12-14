"""Render the English vector PDFs for Supplementary Figs. S1–S5 and S7.

Run using python code/plotting/src/draw_supp.py --data-root inputs --output-dir figures
The data root contains plots and records.
Requires Python 3.10+, Matplotlib and NumPy.
"""

import argparse
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
from matplotlib import pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.ticker import MultipleLocator
import numpy as np


from nc_style import EVIDENCE, FEEDBACK, GRID, INITIAL, MUTED, PANEL, TITLE, WHITE
from nc_style import WIDTH, configure, save
DATASETS = ("Borg", "Zenodo", "LPBF", "all")
NAMES = {"Borg": "Borg", "Zenodo": "Wang", "LPBF": "LPBF", "all": "All"}


def panel(ax, label, x=-0.12, y=1.05):
    ax.text(x, y, label, transform=ax.transAxes, va="bottom", ha="left",
            fontsize=10.5, fontweight="bold", color=PANEL)


def metric_lookup(rows):
    return {(dataset, method): (hits, groups, score)
            for dataset, method, hits, groups, score in rows}


def change(before, after):
    before_hits, n, before_score = before
    hits, n_after, score = after
    if n != n_after:
        raise ValueError("The paired settings must use the same groups")
    return 100 * (hits - before_hits) / n, score - before_score


def number(value):
    return "0" if abs(value) < 0.005 else f"{value:+.2f}".replace("-", "−")


HIT_DIFFERENCE = "Optimum hit-rate difference\n(percentage points)"
GAIN_DIFFERENCE = "Difference in mean cumulative gain\n(score points)"
# Distinct reference colours keep the parity guide separate from the method key in S3.
REFERENCE_LINE = {"color": INITIAL, "linewidth": 0.8, "linestyle": (0, (4, 3))}
PARITY_LINE = {**REFERENCE_LINE, "color": EVIDENCE}
HELD_OUT = "#4887B3"


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def grid(ax, axis="y"):
    ax.set_axisbelow(True)
    ax.grid(axis=axis, color=GRID, linewidth=0.45)


def predictor_diagnostics(data):
    fig, axes = plt.subplots(2, 3, figsize=(WIDTH, 4.78))
    fig.subplots_adjust(left=0.105, right=0.965, bottom=0.116, top=0.87, wspace=0.36, hspace=0.50)
    panels = (
        (axes[0, 0], "a", "Borg", 0),
        (axes[0, 1], "b", "Zenodo", 0),
        (axes[0, 2], "c", "LPBF", 0),
        (axes[1, 0], "d", "Borg", 1),
        (axes[1, 2], "e", "LPBF", 1),
    )
    for ax, letter, dataset, endpoint in panels:
        pairs = [(np.asarray(measured)[:, endpoint], np.asarray(predicted)[:, endpoint])
                 for measured, predicted in data[dataset]]
        fitted, validation, held_out = pairs
        label = "yield strength (MPa)" if endpoint == 0 else "elongation (%)"
        limit, interval = (2250, 500) if endpoint == 0 else (106, 25)
        ax.set(xlim=(-.025 * limit, limit), ylim=(-.025 * limit, limit), aspect="equal")
        ax.xaxis.set_major_locator(MultipleLocator(interval))
        ax.yaxis.set_major_locator(MultipleLocator(interval))
        grid(ax, "both")
        ax.plot((0, limit), (0, limit), zorder=1, **PARITY_LINE)
        ax.scatter(*held_out, s=11, color=HELD_OUT, linewidths=0, alpha=0.80, zorder=2)
        ax.scatter(*fitted, s=14, facecolors="none", edgecolors=FEEDBACK, linewidths=0.52, zorder=3)
        ax.scatter(*validation, s=20, marker="^", color=EVIDENCE, edgecolors=WHITE,
                   linewidths=0.45, zorder=4)
        panel(ax, letter, x=0, y=1.16)
        ax.text(0.11, 1.16, f"{NAMES[dataset]} {label}", transform=ax.transAxes, va="bottom", fontsize=8.6, fontweight="bold", color=TITLE)
        scores = []
        for measured, predicted in pairs:
            residual = np.square(measured - predicted).sum()
            total = np.square(measured - measured.mean()).sum()
            scores.append(f"{1 - residual / total:.3f}".replace("-", "−"))
        scores = " / ".join(scores)
        ax.text(0.11, 1.04, f"R²  {scores}", transform=ax.transAxes, va="bottom", color=TITLE)

    key = axes[1, 1]
    key.axis("off")
    handles = (
        Line2D([], [], marker="o", markerfacecolor="none", markeredgecolor=FEEDBACK,
               markersize=4, linestyle="none", label="Fitting set"),
        Line2D([], [], marker="^", color=EVIDENCE, markersize=3.6, linestyle="none", label="Model-selection set"),
        Line2D([], [], marker="o", color=HELD_OUT, alpha=0.80, markersize=3.6,
               linestyle="none", label="Source-held-out set"),
        Line2D([], [], **PARITY_LINE, label="Parity line"),
    )
    key.legend(handles=handles, loc="upper left", bbox_to_anchor=(-0.02, 1.01),
               frameon=False, labelcolor='black', handlelength=1.45, borderaxespad=0, labelspacing=0.45)
    key.text(0, 0.48, "Sample sizes in legend order", transform=key.transAxes, color=TITLE, weight="bold")
    for index, dataset in enumerate(DATASETS[:-1]):
        counts = [len(measured) for measured, _ in data[dataset]]
        y = 0.355 - index * 0.11
        key.text(0, y, NAMES[dataset], transform=key.transAxes)
        for x, count, color in zip((0.52, 0.71, 0.90), counts, (FEEDBACK, EVIDENCE, FEEDBACK), strict=True):
            key.text(x, y, str(count), transform=key.transAxes, ha="right", color=color)
    fig.supxlabel("Measured value", y=0.035, fontsize=8.6, color=TITLE)
    fig.supylabel("Predicted value", x=0.025, fontsize=8.6, color=TITLE)
    return fig


def change_figure(defaults, comparison, rules, bounds, ticks):
    fig, axes = plt.subplots(1, 2, figsize=(WIDTH, 2.65), sharey=True)
    fig.subplots_adjust(left=0.112, right=0.967, bottom=0.225, top=0.79, wspace=0.22)
    labels = [f"{NAMES[dataset]} ({defaults[dataset, 'R11'][1]})" for dataset in DATASETS]
    axes[0].set_yticks(range(len(labels)), labels)
    axes[0].set_ylim(3.53, -0.52)
    for index, ax in enumerate(axes):
        ax.set(xlim=bounds[index], xticks=ticks[index], xlabel=(HIT_DIFFERENCE, GAIN_DIFFERENCE)[index])
        ax.tick_params(axis="y", length=0, pad=4)
        grid(ax, "x")
        ax.axvline(0, color=MUTED, linewidth=0.8, zorder=1)
        ax.axhline(2.5, color=GRID, linewidth=0.65, zorder=1)
        panel(ax, "ab"[index], x=0, y=1.035)
        for y, dataset in enumerate(DATASETS):
            active = [rule for rule in rules if (dataset, rule[0]) in comparison]
            for rank, (method, baseline, _, marker, color) in enumerate(active):
                value = change(defaults[dataset, baseline], comparison[dataset, method])[index]
                position = y + (rank - (len(active) - 1) / 2) * 0.36
                ax.plot((0, value), (position, position), color=color, alpha=1.0,
                        linestyle="--" if method=="fixed_feedback_shrinkage" else "-",
                        linewidth=0.9, zorder=2)
                ax.scatter(value, position, s=20, marker=marker, color=color, zorder=3)
                left = value < 0
                ax.annotate(number(value), (value, position), xytext=(-4.5 if left else 4.5, 0),
                            textcoords="offset points", ha="right" if left else "left",
                            va="center", color=color, fontsize=8.2, zorder=4)
    handles = [Line2D([], [], marker=marker, label=label, color=color,
                      linestyle=("--" if key=="fixed_feedback_shrinkage" else "-") if key in ("fixed_feedback_shrinkage","Shortlist+Lit") else "none",
                      markersize=4.6) for key, _, label, marker, color in rules]
    fig.legend(handles=handles, loc="upper center", bbox_to_anchor=(0.54, 0.99), ncol=2,
               frameon=False, labelcolor='black', handlelength=2.0, columnspacing=2.2)
    return fig


def held_out_cohorts(data):
    methods = (
        ("R0", "Initial ranking", INITIAL, "o"),
        ("R5", "Measurement feedback", FEEDBACK, "o"),
        ("R11", "Feedback + literature", EVIDENCE, "s"),
    )
    rows = (
        ("a", "Optimum hit rate (%)", (27, 107), (40, 60, 80, 100), lambda hit, n, gain: 100 * hit / n),
        ("b", "Mean cumulative gain\n(points)", (31, 75), (40, 50, 60, 70), lambda hit, n, gain: gain),
    )
    fig, axes = plt.subplots(2, 3, figsize=(WIDTH, 3.48), sharex=True, sharey="row")
    fig.subplots_adjust(left=0.108, right=0.97, bottom=0.07, top=0.80, wspace=0.17, hspace=0.30)
    handles = [Line2D([], [], color=color, marker=marker, markersize=4.7,
                      markerfacecolor=WHITE if color==INITIAL else color,
                      linestyle="none", label=label) for _, label, color, marker in methods]
    handles.append(Line2D([], [], **REFERENCE_LINE, label="Random selection"))
    fig.legend(handles=handles, loc="upper center", bbox_to_anchor=(0.52, 0.982),
               frameon=False, labelcolor='black', ncol=4, handlelength=1.7, columnspacing=1.7)
    for column, dataset in enumerate(DATASETS[:-1]):
        n = data[dataset, "R0"][1]
        axes[0, column].set_title(f"{NAMES[dataset]} ({n} groups)", pad=5, color=TITLE)
    for row, (letter, ylabel, limits, ticks, measure) in enumerate(rows):
        left = axes[row, 0]
        left.set_ylabel(ylabel)
        panel(left, letter, x=-0.16, y=1.045)
        for column, dataset in enumerate(DATASETS[:-1]):
            ax = axes[row, column]
            ax.set(xlim=(-0.5, 2.5), ylim=limits, yticks=ticks, xticks=[])
            grid(ax)
            ax.axhline(measure(*data[dataset, "random_second"]), zorder=2, **REFERENCE_LINE)
            values = [measure(*data[dataset, method]) for method, _, _, _ in methods]
            # Match each segment to the method entered at its right endpoint.
            for end in (1, 2):
                ax.plot([end - 1, end], values[end - 1:end + 1],
                        color=methods[end][2], linewidth=0.75, zorder=3)
            for position, ((_, _, color, marker), value) in enumerate(zip(methods, values, strict=True)):
                ax.scatter(position, value, facecolors=WHITE if color==INITIAL else color, marker=marker, s=22,
                           edgecolors=INITIAL if color==INITIAL else WHITE,
                           linewidths=1.0 if color==INITIAL else 0.5, zorder=4)
    return fig


def aging_case(root):
    source = root / "records" / "recipe_selection_knowledge_2026-11-24_v2"
    group = "Zenodo/06"
    plan = read_json(source / "choices_before_scoring.json")[group]
    arms = ("R5", "R11")
    trajectories = {row["version"]: row for row in read_json(source / "trajectories.json")
                    if row["group"] == group and row["budget"] == 2 and row["version"] in arms}
    labels = ("600 °C, 48 h", "500 °C, 48 h")
    styles = ((FEEDBACK, "o", (0, (4, 3))), (EVIDENCE, "s", "-"))
    start, first = (plan["revealed_for_second_trial"][plan[key]][0] for key in ("start", "first"))

    fig, (left, right) = plt.subplots(1, 2, figsize=(WIDTH, 2.30))
    fig.subplots_adjust(left=0.10, right=0.97, bottom=0.135, top=0.86, wspace=0.31)
    left.set(xlim=(-0.12, 1.12), ylim=(72, 103), ylabel="Expected score (points)")
    left.set_xticks((0, 1), ("Feedback", "+ literature"))
    left.yaxis.set_major_locator(MultipleLocator(5))
    right.set(xlim=(-0.21, 2.32), ylim=(194, 855), ylabel="Measured yield strength (MPa)")
    right.set_xticks((0, 1, 2), ("Start", "Trial 1", "Trial 2"))
    right.set_yticks((250, 400, 550, 700))
    for ax, letter in ((left, "a"), (right, "b")):
        grid(ax)
        panel(ax, letter, x=0, y=1.04)
    right.plot((0, 1), (start, first), color=FEEDBACK, marker="o", linewidth=1.0, markersize=4, zorder=4)
    for x, value in enumerate((start, first)):
        right.annotate(f"{value:g}", (x, value), xytext=(0, 6), textcoords="offset points",
                       color=FEEDBACK, ha="center", va="bottom")

    for index, (arm, label, (color, marker, linestyle)) in enumerate(zip(arms, labels, styles, strict=True)):
        candidate = plan["second_trial"][arm]
        result = trajectories[arm]
        if result["tested"][-1] != candidate or result["retained"] != candidate:
            raise ValueError(f"Unexpected second trial or retained candidate for {group} {arm}")
        scores = [plan["second_trial_scores"][setting][candidate] for setting in arms]
        if index == 0:
            assert abs(scores[1] - scores[0]) < 1e-8
        left.plot((0, 1), scores, color=color, linestyle=linestyle, linewidth=1.10 if index==1 else .88, zorder=3)
        for x, value in enumerate(scores):
            tone = EVIDENCE if index == 1 and x == 1 else FEEDBACK
            left.plot(x, value, marker=marker, markersize=5, markeredgewidth=0.55,
                      markeredgecolor=WHITE, color=tone, zorder=5)
            txt = (label + "   " if x==1 else "") + f"{value:.2f}"
            offset = -8 if (x == 0) == (index == 1) else 8
            left.annotate(txt, (x, value), xytext=(6 if x == 0 else -6, offset),
                          textcoords="offset points", color=tone, weight="bold",
                          bbox=dict(facecolor=WHITE, edgecolor="none", pad=0.6),
                          ha="left" if x==0 else "right", va="center")
        measured = result["retained_measurements"][0]
        right.plot((1, 2), (first, measured), color=color, linestyle=linestyle, linewidth=1, zorder=3)
        right.scatter(2, measured, color=color, marker=marker, s=21, zorder=4)
        offset = -9 if index == 0 else 10
        right.annotate(f"{label}   {measured:g}", (2, measured), xytext=(1, offset),
                       textcoords="offset points", color=color, ha="right", va="center")
    return fig


def lpbf_sensitivity(records):
    lookup = {(row["cohort"], row["policy"]): row for row in records}
    settings = (0, 1, 2, 4, 8, 16)
    positions = range(len(settings))
    cohorts = (("development", "Main evaluation (22 groups)", FEEDBACK, "o", "-", 6.2, 8),
               ("independent", "Additional series (5 groups)", EVIDENCE, "s", (0, (6, 3)), 2.65, 0))
    metrics = (("hit_delta_pp", HIT_DIFFERENCE, (-7.4, 24), (-5, 0, 5, 10, 15, 20)),
               ("gain_delta_points", GAIN_DIFFERENCE, (-1.32, 8.5), (0, 2, 4, 6, 8)))
    fig, axes = plt.subplots(1, 2, figsize=(WIDTH, 2.80))
    fig.subplots_adjust(left=0.112, right=0.97, bottom=0.21, top=0.79, wspace=0.35)
    for ax, letter, (metric, ylabel, limits, ticks) in zip(axes, "ab", metrics, strict=True):
        ax.set(xlim=(-0.45, 5.45), ylim=limits, yticks=ticks, ylabel=ylabel, xlabel="Feedback parameter $k$")
        ax.set_xticks(positions, ["2\n(default)" if k == 2 else str(k) for k in settings])
        grid(ax)
        panel(ax, letter, x=0, y=1.04)
        ax.axvline(settings.index(2), color=GRID, linewidth=1, zorder=1)
        ax.axhline(0, zorder=2, color=MUTED, lw=0.75, ls=(0,(1.6,2.2)))
        for cohort, label, color, marker, linestyle, size, highlight in cohorts:
            values = [lookup[cohort, f"1/1/1/{k}"][metric] for k in settings]
            ax.plot(positions, values, label=label, color=color, marker=marker, linestyle=linestyle,
                    markerfacecolor=WHITE if cohort=="development" else color, markeredgewidth=0.8, markersize=size, linewidth=1, zorder=3)
            key = settings.index(highlight)
            ax.annotate(number(values[key]), (key, values[key]), xytext=(0, 5),
                        textcoords="offset points", ha="center", va="bottom", color=color,
                        bbox=dict(facecolor=WHITE, edgecolor="none", pad=.55))
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, frameon=False, loc="upper center", bbox_to_anchor=(0.54, 0.99),
               ncol=2, labelcolor='black', handlelength=2.1, columnspacing=2.2)
    return fig


def draw(root, output):
    root, output = Path(root), Path(output)
    output.mkdir(parents=True, exist_ok=True)
    data = root / "plots"
    comparison = read_json(data / "comparison_metrics.json")
    fixed = metric_lookup(comparison["fixed"])
    selected = metric_lookup(comparison["selected"])
    with plt.rc_context():
        configure()
        # Keep text legible after the side-by-side plots are scaled to the page.
        plt.rcParams.update({
            "font.size": 8.3, "axes.labelsize": 8.6, "axes.titlesize": 8.8,
            "xtick.labelsize": 8.2, "ytick.labelsize": 8.2, "legend.fontsize": 8.2,
        })
        figures = (
            ("figS1", "Initial property predictions on three sample sets", predictor_diagnostics,
             (read_json(data / "predictor_diagnostics.json"),)),
            ("figS2", "Effects of exploratory second-test rules by dataset", change_figure,
             (fixed, fixed,
              (("Shortlist+Lit", "R11", "One-point candidate filter", "o", FEEDBACK),
               ("fixed_feedback_shrinkage", "R11", "Fixed $k=8$ (LPBF only)", "^", EVIDENCE)),
              ((-17.5, 11.4), (-5.7, 1.85)), ((-15, -10, -5, 0, 5, 10), (-5, -4, -3, -2, -1, 0, 1)))),
            ("figS3", "Sources absent from early fitting and model selection", held_out_cohorts,
             (metric_lookup(comparison["out_of_distribution"]),)),
            ("figS4", "Ageing evidence changes the second trial in Al0.3CoCrFeNi", aging_case, (root,)),
            ("figS5", "Sensitivity to feedback amplitude in LPBF", lpbf_sensitivity,
             (read_json(data / "lpbf_sensitivity.json"),)),
            ("figS7", "Effects of tuning and scoring on the same groups", change_figure,
             (fixed, selected,
              (("R5", "R5", "Measurement feedback", "o", FEEDBACK),
               ("R11", "R11", "Feedback + literature", "s", EVIDENCE)),
              ((-2, 22.5), (-0.35, 5.05)), ((0, 5, 10, 15, 20), (0, 1, 2, 3, 4)))),
        )
        for name, title, builder, args in figures:
            fig = builder(*args)
            save(fig, output, name)
            plt.close(fig)

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-root", type=Path, default=Path("."))
    parser.add_argument("--output-dir", type=Path, default=Path("figures"))
    args = parser.parse_args()
    draw(args.data_root, args.output_dir)
