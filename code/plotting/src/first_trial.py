"""Figure 4. Retained scores when the first trial informs the second choice."""
import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from nc_style import configure, FEEDBACK, EVIDENCE, WHITE, save
from overview import _axis_arrows, _prediction_axes


def csv_rows(path):
    with path.open(encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def bootstrap_means(records):
    """Source resampling for the Fig. 2 comparisons in selection_pairs.py."""
    sources = list(dict.fromkeys(row["source"] for row in records))
    source_index = {source: index for index, source in enumerate(sources)}
    ids = [source_index[row["source"]] for row in records]
    n = len(sources)
    count = np.bincount(ids, minlength=n)
    score_sum = np.bincount(ids, weights=[float(row["gain"]) for row in records], minlength=n)
    # The ordering, seed and source-level resampling follow the archived analysis.
    draws = np.random.default_rng(20261123).integers(n, size=(2000, n))
    return score_sum[draws].sum(axis=1) / count[draws].sum(axis=1)


def paired_scores(ax, records, monochrome=False):
    """Paired outcomes on identical scales. Do not jitter overlapping series."""
    grid = "#E0E0E0" if monochrome else "#DDE6ED"
    filled, outline = ("black", "black") if monochrome else (EVIDENCE, FEEDBACK)
    majors = np.arange(20, 221, 20)
    minors = np.arange(30, 220, 20)
    ax.set(xlim=(20, 220), ylim=(20, 220), aspect="equal", xticks=majors, yticks=majors)
    ax.set_xticks(minors, minor=True)
    ax.set_yticks(minors, minor=True)
    _axis_arrows(ax)
    ax.set_xlabel("Retained score, start only (points)", color="black", labelpad=2.1)
    ax.set_ylabel("Retained score, start + first trial (points)", color="black", labelpad=2.3)
    for pos in range(40, 220, 40):
        ax.axhline(pos, color=grid, lw=.36, zorder=0)
        ax.axvline(pos, color=grid, lw=.36, zorder=0)
    ax.plot([20, 220], [20, 220], color="black" if monochrome else "#566873", lw=.72, ls=(0, (4, 2.6)), zorder=1)
    for changed, label in [(False, "Same choice"), (True, "Changed choice")]:
        group = [r for r in records if (r["changed"] == "True") == changed]
        ax.scatter([float(r["only_score"]) for r in group],
                   [float(r["full_score"]) for r in group],
                   s=23 if changed else 15, marker="o",
                   facecolors=filled if changed else WHITE,
                   edgecolors=WHITE if changed else outline,
                   linewidths=.43 if changed else .76, zorder=4 if changed else 3,
                   label=f"{label} ({len(group)})")
    positions = {"Borg/06": (43.25, 112), "Wang/08": (101, 199), "LPBF/09": (150, 78)}
    for row in records:
        delta = float(row["gain"])
        if abs(delta) <= 1e-8:
            continue
        label = row["group"].replace("Zenodo/", "Wang/")
        xy = (float(row["only_score"]), float(row["full_score"]))
        ax.annotate(f"{label}\n{delta:+.2f}".replace("-", "−"),
                    xy=xy, xytext=positions[label], fontsize=7.0, fontweight="medium",
                    ha="center", va="center", linespacing=1.13, color="black",
                    bbox=dict(fc=WHITE, ec="none", pad=.7), zorder=5,
                    arrowprops=dict(arrowstyle="-", color="black", lw=.6,
                                    shrinkA=1.1, shrinkB=3.8))
    ax.legend(loc="lower right", bbox_to_anchor=(.994, .022), labelcolor="black",
              frameon=True, edgecolor="none", facecolor=WHITE, framealpha=1,
              fontsize=6.95, handlelength=1.05, labelspacing=.34, handletextpad=.48,
              borderpad=.34, borderaxespad=0)


def make_figure(records, monochrome=False):
    """Draw one equal-scale scatter plot on an 86 mm source canvas."""
    width = 86 * 72 / 25.4
    left, top, right, bottom = 33, 10, 11, 28
    side = width - left - right
    height = top + side + bottom
    fig = plt.figure(figsize=(width / 72, height / 72))
    paired_scores(_prediction_axes(fig, left, top, side, side), records, monochrome)
    return fig


def draw(root, output, monochrome=False):
    records = csv_rows(Path(root) / "plots/fig2_group_audit.csv")
    assert len(records) == 32 and len({r["source"] for r in records}) == 27
    assert sum(r["changed"] == "True" for r in records) == 6
    assert all(abs(float(r["full_score"])-float(r["only_score"])-float(r["gain"])) < 1e-8
               for r in records)
    gains = np.asarray([float(r["gain"]) for r in records])
    unchanged = np.asarray([r["changed"] != "True" for r in records])
    assert np.allclose(gains[unchanged], 0, atol=1e-8)
    assert np.count_nonzero(np.abs(gains) > 1e-8) == 3
    assert round(float(gains.mean()), 2) == 1.84
    with plt.rc_context():
        configure()
        fig = make_figure(records, monochrome)
        save(fig, Path(output), "fig4_bw" if monochrome else "fig4")
        plt.close(fig)
