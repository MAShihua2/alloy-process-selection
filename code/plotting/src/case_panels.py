"""Draw the matched-literature and independent-series cases from frozen records."""
import csv
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, Normalize
from matplotlib.lines import Line2D
from matplotlib.patches import Rectangle

from overview import selection_ramp, selection_heading, _axis_arrows, _prediction_axes
from nc_style import configure, heading, save, WIDTH, GAIN_RAMP, cell_ink, INITIAL, DENSITY_FILL, EVIDENCE_FILL, INK, MUTED, FEEDBACK, EVIDENCE, GRID, WHITE

KNOWLEDGE = Path("records/recipe_selection_knowledge_2026-11-24_v2")
INDEPENDENT = Path("records/independent_recipe_replay_2026-11-24_v1/independent")
FIGURE_WIDTH = WIDTH
SIZE = 7.0


def read_json(path):
    with path.open(encoding="utf-8-sig") as handle:
        return json.load(handle)


def value_of(record):
    return record["oracle_utility"] - record["remaining_gap"]


def draw_choices(ax, audit, plans, results, monochrome=False):
    """Three rows use the same routes and unrounded scores as the text."""
    ax.set(xlim=(0, 1), ylim=(0, 1))
    ax.axis("off")
    hip, anneal = (plans["second_trial"][v] for v in ("R11", "R5"))
    names = {hip: "HIP", anneal: "2 h anneal", plans["first"]: "4 h anneal"}
    cols = (.022, .475, .703, .922)
    header = ("Information used", "Trial 2", "Retained", "Score")
    rows = [("Start only", audit["only_second"], audit["only_retained"], float(audit["only_score"]))]
    for version, label in (("R5", "Start + trial 1"), ("R11", "Start + trial 1\n+ literature")):
        entry = results[version]
        rows.append((label, entry["tested"][-1], entry["retained"], value_of(entry)))
    shades = (WHITE, "#F0F0F0", "#E5E5E5") if monochrome else (WHITE, "#E9F3FA", "#FCEEE9")
    for i, (label, second, retained, score) in enumerate(rows):
        y = .80 - i * .267
        ax.add_patch(Rectangle((0, y-.267), 1, .267, fc=shades[i], ec="none", zorder=0))
        for j, value in enumerate((label, names[second], names[retained], f"{score:.2f}")):
            ax.text(cols[j], y-.1335, value, color="black", ha="left" if j==0 else "center",
                    va="center", fontsize=7.95, linespacing=1.04, weight="bold" if j==3 else "normal")
    for j, label in enumerate(header):
        ax.text(cols[j], .9, label, color="black", va="center",
                ha="left" if j==0 else "center", weight="bold", fontsize=7.89)
    for y, lw in ((1,.72),(.8,.54),(0,.72)):
        ax.plot([0,1],[y,y], color="black", lw=lw, clip_on=False, solid_capstyle="butt")


def draw_scores(ax, plans, monochrome=False):
    scores = plans["second_trial_scores"]
    hip, anneal = (plans["second_trial"][v] for v in ("R11","R5"))
    ax.set(xlim=(-.22,1.32), ylim=(52.5,80), xticks=[0,1],
           xticklabels=["Feedback", "Feedback + literature"], yticks=range(55,81,5))
    ax.set_yticks([57.5,62.5,67.5,72.5,77.5], minor=True)
    _axis_arrows(ax)
    ax.tick_params(axis="both", labelsize=7.65)
    ax.set_ylabel("Expected score (points)", labelpad=2, color="black")
    ax.grid(axis="y", lw=.36, color="#DEDEDE" if monochrome else "#DDE6ED")
    for candidate, marker, style, name, colour, shifts in (
            (hip, "s", "-", "HIP", EVIDENCE, ((5,-5),(-5,7))),
            (anneal, "o", (0,(3.8,2.0)), "2 h anneal", FEEDBACK, ((-2,10),(-5,-8)))):
        values = [scores[k][candidate] for k in ("R5","R11")]
        if candidate == anneal:
            assert abs(values[0]-values[1]) < 1e-8
        ink = "black" if monochrome else colour
        ax.plot([0,1], values, color=ink, lw=1.18, ls=style, marker=marker,
                mfc=ink, mec=WHITE, mew=.55, ms=5.35, zorder=3)
        for i, val in enumerate(values):
            txt = (name+"  " if not i else "")+f"{val:.2f}"
            ax.annotate(txt, (i,val), xytext=shifts[i], textcoords="offset points",
                        va="center", ha="left" if not i else "right", fontsize=7.7,
                        color="black", weight="bold", bbox=dict(fc=WHITE,ec="none",pad=.18))


def show_ti_measurements(ax, root, plans, monochrome=False):
    roster = read_json(root / "records/process_recipe_groups_2026-11-24_v1/roster.json")["groups"]
    states = next(g["states"] for g in roster
                  if plans["start"] in {s["state_id"] for s in g["states"]})
    hits = {s["state_id"]: s for s in states}
    ax.set(xlim=(6,14), ylim=(800,1225), xticks=range(6,15), yticks=range(800,1201,50))
    ax.set_xticks([v+.5 for v in range(6,14)], minor=True)
    ax.set_yticks(range(825,1201,50), minor=True)
    _axis_arrows(ax)
    ax.tick_params(axis="both", labelsize=7.65)
    ax.set_xlabel("Elongation at fracture (%)", color="black", labelpad=2.2)
    ax.set_ylabel("Yield strength (MPa)", color="black", labelpad=2.2)
    grid = "#E0E0E0" if monochrome else "#DDE6ED"
    for x in (8,10,12,14):
        ax.axvline(x, color=grid, lw=.36, zorder=0)
    for y in (900,1000,1100,1200):
        ax.axhline(y, color=grid, lw=.36, zorder=0)
    # Positions are in print points relative to the measured data, with no leader lines.
    notes = (
        (plans["start"], "As built", (6,-3), "left", "center", "D", INITIAL),
        (plans["first"], "4 h anneal", (0,6), "center", "bottom", "^", FEEDBACK),
        (plans["second_trial"]["R5"], "2 h anneal", (0,-6), "center", "top", "o", FEEDBACK),
        (plans["second_trial"]["R11"], "HIP", (-6,0), "right", "center", "s", EVIDENCE),
    )
    for key, name, offset, ha, va, marker, colour in notes:
        record = hits[key]
        y, x = record["yield_strength_mpa"], record["fracture_elongation_pct"]
        ink = "black" if monochrome else colour
        ax.plot(x, y, marker=marker, mfc=ink, mec=WHITE, mew=.5, ms=5.9, zorder=3)
        ax.annotate(f"{name}\n{y:g} / {x:.1f}", (x,y), xytext=offset, textcoords="offset points",
                    fontsize=7.7, color="black", va=va, ha=ha, linespacing=1.09,
                    bbox=dict(fc=WHITE,ec="none",pad=.35), zorder=4)


def plot_matched_series(ax, plans, trajectories, monochrome=False):
    keys = sorted(group for group, plan in plans.items() if plan["evidence_by_version"]["R11"])
    keys.sort(key=lambda k: ("Borg","Zenodo","LPBF").index(k.split("/")[0]))
    ax.set(ylim=(len(keys)-.48,-.48), xlim=(0,8), xticks=range(9),
           yticks=range(len(keys)), yticklabels=[x.replace("Zenodo","Wang") for x in keys])
    ax.set_xticks([i+.5 for i in range(8)], minor=True)
    _axis_arrows(ax)
    ax.tick_params(axis="both", labelsize=7.65)
    ax.tick_params(axis="y", length=0, pad=5.5, labelsize=7.72)
    ax.set_xlabel("Change in retained score (points)", labelpad=2.2, color="black")
    ax.grid(axis="x", lw=.36, color="#E0E0E0" if monochrome else "#DDE6ED")
    for i, key in enumerate(keys):
        first, updated = (trajectories[key, k] for k in ("R5","R11"))
        delta = value_of(updated)-value_of(first)
        changed = first["tested"][-1] != updated["tested"][-1]
        ink = "black" if monochrome else (EVIDENCE if changed else FEEDBACK)
        ax.plot([0,delta], [i,i], color=ink, lw=1.17, solid_capstyle="butt")
        ax.plot(delta, i, marker="o", ms=5.0, mec=ink, mew=.9, clip_on=False,
                mfc=ink if changed else WHITE, zorder=3)
        emphasis = "bold" if key=="LPBF/09" else "normal"
        ax.get_yticklabels()[i].set_weight(emphasis)
        label = f"{delta:+.2f}" if abs(delta)>1e-9 else "0.00"
        ax.annotate(label, (delta,i), xytext=(5.7,0), textcoords="offset points",
                    ha="left", va="center", fontsize=7.9, color="black", weight=emphasis,
                    bbox=dict(fc=WHITE,ec="none",pad=.45))


def literature_figure(root, monochrome=False):
    plans = read_json(root / KNOWLEDGE / "choices_before_scoring.json")
    trajectories = {(row["group"], row["version"]): row for row in
                    read_json(root / KNOWLEDGE / "trajectories.json") if row["budget"] == 2}
    with (root / "plots/fig2_group_audit.csv").open(encoding="utf-8-sig") as f:
        audit = next(row for row in csv.DictReader(f) if row["group"]=="LPBF/09")
    case = plans["LPBF/09"]
    height = 282
    fig = plt.figure(figsize=(WIDTH,height/72))
    for x, y, letter, title in [
            (.015,10.8,"a","Second trial and retention in LPBF/09"),
            (.506,10.8,"b","Effect of matched evidence on expected scores"),
            (.015,140.5,"c","Measured Ti–6Al–4V properties"),
            (.506,140.5,"d","Five series with matched literature")]:
        selection_heading(fig, x, 1-y/height, letter, title)
    draw_choices(_prediction_axes(fig, 11,21,234,90), audit, case,
                 {v:trajectories["LPBF/09",v] for v in ("R5","R11")}, monochrome)
    draw_scores(_prediction_axes(fig, 305,24,200,87), case, monochrome)
    show_ti_measurements(_prediction_axes(fig, 43,154,202,98), root, case, monochrome)
    plot_matched_series(_prediction_axes(fig, 305,154,200,98), plans, trajectories, monochrome)
    return fig


def draw_literature(root, output, monochrome=False):
    """Export Figure 5 independently of Figure 6."""
    with plt.rc_context():
        configure()
        plt.rcParams["axes.labelsize"] = 7.7
        fig = literature_figure(Path(root), monochrome)
        save(fig, output, "fig5_bw" if monochrome else "fig5")
        plt.close(fig)


def strength_ductility(ax, record, case, monochrome=False):
    """Plot reported measurements at their original coordinates, including both errors."""
    measured = record["measured"]
    errors = record["source_table"]["reported_plus_minus"]
    # Label positions in data coordinates keep the three low-elongation results distinct.
    info = {
        case["start"]: ("CR", (10.3, 1845), "s", FEEDBACK),
        case["first"]: ("400 °C", (8.5, 2040), "o", INITIAL),
        "A500": ("500 °C", (7.8, 2290), "o", INITIAL),
        "A600": ("600 °C", (5.6, 2410), "o", INITIAL),
        "A700": ("700 °C", (5.7, 2165), "o", INITIAL),
        case["arms"]["pure"]["chosen"]: ("800 °C", (6.7, 1610), "^", EVIDENCE),
        case["arms"]["R5"]["chosen"]: ("900 °C", (18.9, 1415), "v", FEEDBACK),
    }
    ax.set(xlim=(0, 28.55), ylim=(1100, 2480), xticks=range(0, 29, 4),
           yticks=range(1200, 2401, 200))
    ax.set_xticks(range(2, 28, 4), minor=True)
    ax.set_yticks(range(1300, 2401, 200), minor=True)
    _axis_arrows(ax)
    ax.tick_params(axis="both", labelsize=7.65)
    ax.set_xlabel("Elongation at fracture (%)", color="black", labelpad=2)
    ax.set_ylabel("Yield strength (MPa)", color="black", labelpad=2.2)
    ax.grid(axis="y", lw=.36, color="#E0E0E0" if monochrome else "#DDE6ED")
    for key, (strength, elongation) in measured.items():
        label, pos, marker, ink = info[key]
        if monochrome:
            ink = "black"
        strength_error, elongation_error = errors[key]
        ax.errorbar(elongation, strength, xerr=elongation_error, yerr=strength_error,
                    fmt=marker, ms=4.4 if marker != "o" else 2.7, color=ink,
                    ecolor=ink, capsize=1.5, elinewidth=.65, mew=.63,
                    mfc=WHITE if marker == "o" else ink, zorder=3)
        if key in (case["start"], case["arms"]["R5"]["retained"]):
            label += f"\n{strength:g} / {elongation:.1f}"
        ax.annotate(label, (elongation, strength), xytext=pos, fontsize=7.55,
                    ha="center" if marker == "v" else "left", va="center",
                    linespacing=1.03, color="black",
                    bbox=dict(facecolor=WHITE, edgecolor="none", pad=.35),
                    arrowprops=dict(arrowstyle="-", color=ink, lw=.60,
                                    shrinkA=1.0, shrinkB=3.8), zorder=4)


def retained_scores(ax, case, monochrome=False):
    """Display the best score to date, including the reference condition."""
    u = case["utility"]
    start, first = u[case["start"]], u[case["first"]]
    shared = [start, max(start, first)]
    ax.set(xlim=(-.2, 2.2), ylim=(0, 103), xticks=[0, 1, 2],
           xticklabels=["Start", "Trial 1", "Trial 2"], yticks=range(0, 101, 20))
    ax.set_yticks(range(10, 100, 20), minor=True)
    _axis_arrows(ax)
    ax.tick_params(axis="both", labelsize=7.65)
    ax.set_ylabel("Best measured score (points)", color="black", labelpad=2.2)
    for y in range(20, 100, 20):
        ax.axhline(y, color="#E0E0E0" if monochrome else "#DDE6ED", lw=.36, zorder=0)
    ax.plot([0, 1], shared, color="black" if monochrome else INITIAL, lw=1.25,
            marker="o", ms=4.2, zorder=3)
    handles = []
    for method, name, ink, marker, style in (
            ("pure", "Within-series ranking", EVIDENCE, "^", (0, (4, 2.4))),
            ("R5", "Measurement feedback", FEEDBACK, "o", "-")):
        arm = case["arms"][method]
        final = u[arm["retained"]]
        assert abs(final - max(shared[-1], u[arm["chosen"]])) < 1e-8
        if monochrome:
            ink = "black"
        fill = WHITE if monochrome and method == "pure" else ink
        ax.plot([1, 2], [shared[-1], final], ls=style, lw=1.36, color=ink, zorder=2)
        ax.plot(2, final, marker=marker, ms=4.55, color=ink, mfc=fill, mew=.6, zorder=3)
        ax.annotate(f"{final:.2f}", (2, final), xytext=(0, 5.4),
                    textcoords="offset points", ha="center", va="bottom",
                    fontsize=7.85, weight="bold", color="black")
        handles.append(Line2D([], [], color=ink, marker=marker, ms=4.55, mfc=fill,
                              mew=.6, lw=1.36, linestyle=style, label=name))
    ax.annotate(f"{start:.2f}", (0, start), xytext=(0, 5.4),
                textcoords="offset points", ha="center", va="bottom",
                fontsize=7.85, color="black")
    ax.legend(handles=handles, loc="upper left", frameon=True, facecolor=WHITE,
              edgecolor="none", framealpha=1, borderaxespad=.18, borderpad=.28,
              labelcolor="black", fontsize=7.55, handlelength=2.35,
              handletextpad=.6, labelspacing=.4)


def all_series(ax, cax, trials, monochrome=False):
    """Match the gain scale and lighter fills of Figure 2e."""
    names = {
        "LPBF/17-4PH-AM250": "17-4 PH\nAM250",
        "LPBF/AlSi10Mg-SLM500": "AlSi10Mg\nSLM500",
        "LPBF/AlSi10Mg-RenAM500S": "AlSi10Mg\nRenAM 500S",
        "LPBF/17-4PH-EOSM280": "17-4 PH\nEOS M280",
        "LPBF/TA15-EOSM280": "TA15\nEOS M280",
        "Borg/CrCoNi-AlTi-anneal": "CrCoNi–AlTi\nannealing",
    }
    cmap = (LinearSegmentedColormap.from_list("gain_bw", [WHITE, "#A0A0A0"])
            if monochrome else selection_ramp("gain", GAIN_RAMP))
    norm = Normalize(0, 65)
    for i, method in enumerate(("pure", "R5")):
        for j, row in enumerate(trials):
            arm = row["arms"][method]
            gain = arm["gain"]
            ax.add_patch(Rectangle((j-.5, i-.5), 1, 1, facecolor=cmap(norm(gain)),
                                   edgecolor=WHITE, lw=.75))
            ax.text(j, i, f"{gain:.2f}", ha="center", va="center",
                    fontsize=7.9, color="black")
            if arm["hit"]:
                ax.plot(j+.27, i, marker="*", ms=5.6, mew=.3, color="black")
    ax.set(xlim=(-.5, len(trials)-.5), ylim=(1.5, -.5),
           xticks=range(len(trials)), xticklabels=[names[t["group"]] for t in trials],
           yticks=[0, 1], yticklabels=["Within-series\nranking", "Measurement\nfeedback"])
    ax.xaxis.tick_top()
    ax.tick_params(length=0, colors="black", labelsize=7.6, pad=3.2)
    for label in ax.get_xticklabels() + ax.get_yticklabels():
        label.set_linespacing(1.03)
    for spine in ax.spines.values():
        spine.set_visible(False)
    sm = matplotlib.cm.ScalarMappable(norm=norm, cmap=cmap)
    cb = ax.figure.colorbar(sm, cax=cax, orientation="horizontal", ticks=range(0, 61, 10))
    cb.solids.set_rasterized(False)
    cb.solids.set_edgecolor("face")
    cb.outline.set_edgecolor("black")
    cb.outline.set_linewidth(.45)
    cb.ax.set_xticks(range(5, 66, 10), minor=True)
    cb.ax.tick_params(colors="black", labelsize=7.6, pad=1.0, length=2.1, width=.48)
    cb.ax.tick_params(which="minor", colors="black", length=1.15, width=.4)


def independent_figure(root, monochrome=False):
    """Figure 6, with a compact point-based layout at the common artwork width."""
    trials = read_json(root / INDEPENDENT / "trajectories.json")
    record = read_json(root / "plots/case_crconi.json")
    case = next(t for t in trials if t["group"] == record["trajectory"]["group"])
    height = 277
    fig = plt.figure(figsize=(WIDTH, height/72))
    w = WIDTH*72
    selection_heading(fig, .015, 1-10.8/height, "a", "CrCoNi–AlTi annealing series")
    selection_heading(fig, .508, 1-10.8/height, "b", "Retained score by trial")
    selection_heading(fig, .015, 1-176/height, "c", "Gains across six independent series")
    strength_ductility(_prediction_axes(fig, 42, 24, 203, 118), record, case, monochrome)
    retained_scores(_prediction_axes(fig, 298, 24, 207, 118), case, monochrome)
    all_series(_prediction_axes(fig, 79, 198, 428, 43),
               _prediction_axes(fig, 333, 251, 174, 6.1), trials, monochrome)
    fig.add_artist(Line2D([83/w], [1-257/height], marker="*", ms=5.6, mew=.3,
                          color="black", transform=fig.transFigure))
    fig.text(90/w, 1-257/height, "Series optimum retained", fontsize=7.55,
             color="black", va="center")
    fig.text(326/w, 1-255/height, "Gain over starting score (points)", fontsize=7.55,
             color="black", ha="right", va="center")
    return fig


def draw_independent(root, output, monochrome=False):
    """Export Figure 6 without redrawing Figure 5."""
    with plt.rc_context():
        configure()
        plt.rcParams["axes.labelsize"] = 7.7
        fig = independent_figure(Path(root), monochrome)
        save(fig, output, "fig6_bw" if monochrome else "fig6")
        plt.close(fig)


def draw(root, output):
    root,output=Path(root),Path(output)
    output.mkdir(parents=True,exist_ok=True)
    configure()
    plt.rcParams["axes.labelsize"] = 7.7
    for name, builder in (("fig5",literature_figure),("fig6",independent_figure)):
        fig=builder(root)
        save(fig,output,name)
        plt.close(fig)
