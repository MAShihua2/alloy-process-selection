"""Selection outcomes and property predictions from the frozen series-level data."""

import csv
import json
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, Normalize, to_rgb
from matplotlib.lines import Line2D
import numpy as np

from nc_style import SANS, configure, WIDTH, HIT_RAMP, GAIN_RAMP, DENSITY_FILL, save, INK, INITIAL, FEEDBACK, EVIDENCE, GRID, WHITE


DATASETS = ("Borg", "Wang", "LPBF", "合计")
RULES = {
    "按初始预测排序": "Initial ranking",
    "实测反馈": "Measurement feedback (ours)",
    "实测反馈加匹配文献": "Feedback + literature (ours)",
    "首测后随机选样": "Random selection",
    "组内预测排序": "Within-series ranking",
    "实测残差传递": "Residual transfer",
    "按修正均值排序": "Corrected mean",
    "按期望增益排序": "Expected improvement",
    "语言模型": "LM only",
    "语言模型＋实测及更新预测": "LM + measurements",
    "语言模型＋文献": "LM + literature",
    "语言模型＋实测及更新预测＋文献": "LM + both",
}
RULE_COLORS = (INITIAL, FEEDBACK, EVIDENCE)
TRAJECTORIES = "records/recipe_selection_knowledge_2026-11-24_v2/trajectories.json"
STRENGTH = "yield_strength_mpa"
ELONGATION = "fracture_elongation_pct"
TASKS = (("Borg", STRENGTH), ("Borg", ELONGATION), ("Wang", STRENGTH),
         ("LPBF", STRENGTH), ("LPBF", ELONGATION))


def read_csv(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def selection_heading(fig, x, y, letter, title):
    """Use matching black labels and headings in the multi-panel results figures."""
    fig.text(x, y, f"({letter})", weight="bold", fontsize=9.5, color="black", va="baseline")
    fig.text(x+.030, y, title, weight="bold", fontsize=8.3, color="black", va="baseline")


def selection_ramp(name, colors):
    # Preserve the numeric ranges and hue, lifting dark fills for black numerals.
    rgb = np.array([to_rgb(color) for color in colors])
    mix = np.linspace(0, .34, len(colors))[:, None]
    return LinearSegmentedColormap.from_list(name, rgb + mix * (1 - rgb))


def matrix(ax, values, cmap, norm, names):
    nrows, ncols = values.shape
    cmap = cmap.copy()
    cmap.set_bad("#F0F2F4")
    ax.pcolormesh(np.arange(ncols+1), np.arange(nrows+1), np.ma.masked_invalid(values),
                  cmap=cmap, norm=norm, edgecolors=WHITE, linewidth=.65)
    ax.set(xlim=(0, ncols), ylim=(nrows, 0),
           xticks=np.arange(ncols)+.5, xticklabels=["Borg", "Wang", "LPBF", "All"], yticks=[])
    ax.xaxis.tick_top()
    ax.tick_params(axis="both", length=0, pad=3.8, labelsize=7.6)
    ax.get_xticklabels()[-1].set_fontweight("bold")
    if names:
        ax.set_yticks(np.arange(nrows)+.5, list(RULES.values()))
        ax.tick_params(axis="y", pad=7, labelsize=7.6)
        for lab in ax.get_yticklabels()[:len(RULE_COLORS)]:
            lab.set_fontweight("bold")
    for spine in ax.spines.values():
        spine.set_visible(False)
    for (i,j), value in np.ndenumerate(values):
        label = format(value, '.2f') if np.isfinite(value) else "—"
        ax.text(j+.5, i+.5, label, ha="center", va="center",
                color="black", family=SANS, fontsize=7.6, weight="normal")
    for pos in (3,5,8):
        ax.axhline(pos,color=WHITE,lw=2.3)
    ax.axvline(3,color=WHITE,lw=1.6)


def ramp_key(fig, right, y, cmap, norm):
    width=.1
    ax=fig.add_axes([right-width-.034,y-.006,width,.012])
    ax.pcolormesh(np.linspace(0,1,128).reshape(1,-1),cmap=cmap,edgecolors='face',linewidth=.07)
    ax.axis('off')
    for x,val,align in [(-.075,norm.vmin,'right'),(1.075,norm.vmax,'left')]:
        ax.text(x,.5,f'{val:g}',va='center',ha=align,fontsize=7.6,color="black",family=SANS,weight="normal",transform=ax.transAxes)


def paired_panel(ax, rows):
    """Order the 14 paired differences by magnitude, retaining explicit zeroes."""
    subset = sorted((r for r in rows if r["changed"]), key=lambda r: (-r["gain"], r["series"]))
    styles = {
        (0, 1): (EVIDENCE, EVIDENCE, "Feedback + literature only"),
        (0, 0): ("#F4CABC", EVIDENCE, "Neither method"),
        (1, 1): (WHITE, INITIAL, "Both methods"),
        (1, 0): (FEEDBACK, FEEDBACK, "Initial ranking only"),
    }
    ax.set(xlim=(-.55, len(subset)-.45), ylim=(-17, 103), yticks=[0, 20, 40, 60, 80],
           ylabel="Score difference (points)", xticks=range(len(subset)),
           xticklabels=[r["series"] for r in subset])
    ax.tick_params(axis="x", length=0, pad=2, labelsize=7.25)
    ax.tick_params(axis="y", length=0, pad=3)
    ax.spines["bottom"].set_visible(False)
    ax.spines["left"].set_visible(False)
    ax.grid(axis="y")
    ax.axhline(0, lw=.62, color=INITIAL)
    for x, row in enumerate(subset):
        value = row["gain"]
        face, edge, _ = styles[row["initial_hit"], row["combined_hit"]]
        if value:
            ax.bar(x, value, width=.56, facecolor=face, edgecolor=edge, linewidth=.5, zorder=3)
        else:
            ax.plot(x, 0, marker="o", mfc=WHITE, mec=edge, mew=.92, ms=4.1, zorder=4)
        label = f"{value:+.2f}".replace("-", "−") if value else "0"
        ax.annotate(label, (x, max(value, 0)), xytext=(0, 3 if value else 4),
                    textcoords="offset points", va="bottom", ha="center",
                    color=edge, weight="bold", fontsize=7.2)
    ax.text(.50,.894,"Optimum identified by",fontsize=7.5,weight="bold",
            color="black",transform=ax.transAxes,va="center",bbox=dict(fc=WHITE,ec="none",pad=1.3))
    for (key,(face,edge,label)),(xx,yy) in zip(styles.items(),[(.506,.725),(.506,.55),(.797,.55),(.797,.725)]):
        count = sum((r["initial_hit"],r["combined_hit"]) == key for r in subset)
        ax.plot(xx, yy, marker="o" if key==(1,1) else "s", color=edge, mfc=face,
                ms=4.65, mew=.72, transform=ax.transAxes, zorder=5)
        ax.text(xx+.015, yy, f"{label} ({count})", transform=ax.transAxes, fontsize=7.35,
                ha="left", va="center", color="black", bbox=dict(fc=WHITE,ec="none",pad=.6))


def selection_figure(root):
    from selection_pairs import compare, summary
    data = root / "plots"
    tab = {(r["二测规则"], r["数据集"]):r for r in read_csv(data/"fig2_method_comparison.csv")}
    featured = list(RULES)[:3]
    fixed = read_csv(data/"fig2_fixed_cases.csv")
    traces = json.loads((root/TRAJECTORIES).read_text(encoding="utf-8"))
    shared = sum(r["optimal_hit"] for r in traces if r["version"]=="R5" and r["budget"]==1)
    gains = [{r["group"]:float(r["gain_points"]) for r in fixed if r["method"]==method}
             for method in ("R0","R5")]
    gains.append({r["group"]:r["gain"] for r in traces if r["version"]=="R11" and r["budget"]==2})
    groups = sorted(gains[0])
    assert all(set(r)==set(groups) for r in gains)
    pairs = compare(root)
    for field, point, low, high in summary(pairs):
        print(f"Fig. 2 / {field}: {point:.2f}  [{low:.2f}, {high:.2f}]")
    height = 454
    fig = plt.figure(figsize=(WIDTH, height/72))
    def from_top(y):
        return 1 - y / height
    # Align the longest method label with the left edge of the panel headings.
    left,width,right=.236,.346,.633
    ax1 = fig.add_axes([left,from_top(99),width,68/height])
    ax2 = fig.add_axes([right,from_top(99),width-.060,68/height])
    selection_heading(fig,.015,from_top(11),"a","Identification of the best route")
    selection_heading(fig,right,from_top(11),"b","Gain over the starting score")
    for i,(key,g,method_color) in enumerate(zip(featured,gains,RULE_COLORS)):
        rec=tab[key,"合计"]
        n=int(rec["工艺组数"]); hits=int(rec["命中组数"]); assert n==len(g)==43 and shared==18
        y=2-i
        base=100*shared/n; rate=100*hits/n
        ax1.barh(y,base, height=.57,color=DENSITY_FILL,edgecolor=WHITE,linewidth=.55)
        ax1.barh(y,rate-base,left=base,height=.57,color=method_color,edgecolor=WHITE,linewidth=.55)
        ax1.text(base/2,y,str(shared),ha="center",va="center",color=INK,fontsize=7.7)
        ax1.text((base+rate)/2,y,"+"+str(hits-shared),ha="center",va="center",
                 color=WHITE,fontsize=7.7,weight="bold")
        ax1.text(rate+2.1,y,f"{rate:.1f}%",ha="left",va="center",fontsize=7.7,weight="bold",color=method_color)
        ax1.text(-.038,y,RULES[key],ha="right",va="center",transform=ax1.get_yaxis_transform(),
                 fontsize=7.6,weight="bold",color="black")
        xs = np.array([g[k] for k in groups])
        assert np.isclose(np.mean(xs),float(rec["平均累计提升（分）"]))
        jitter = np.random.default_rng(104).permutation(np.linspace(-.24,.24,len(xs)))
        ax2.scatter(xs,y+jitter,marker=['o','o','s'][i],s=[11,11,9.5][i],
                    facecolor=WHITE if i==0 else method_color,linewidths=.59 if i==0 else .30,
                    edgecolor=method_color if i==0 else WHITE,alpha=.95 if i==0 else .9)
        ax2.plot(np.mean(xs),y,marker="D",ms=5.5,mfc=INK,mec=WHITE,mew=.68)
        ax2.text(1.19,y,f"{np.mean(xs):.2f}",transform=ax2.get_yaxis_transform(),ha="right",va="center",
                 fontsize=7.7,weight="bold",color=method_color)
    ax1.set(xlim=(0,100),xticks=[0,25,50,75,100],xlabel="Optimum hit rate (%)")
    ax2.set(xlim=(-3,150),xticks=[0,40,80,120],xlabel="Composite score gain (points)")
    assert max(max(d.values()) for d in gains)<149
    for ax in (ax1,ax2):
        ax.set(ylim=(-.52,2.52),yticks=[])
        ax.spines["left"].set_visible(False)
        ax.grid(axis="x")
    ax1.text(.210,1.082,"Shared first trial",ha="center",transform=ax1.transAxes,color="black",fontsize=7.35)
    ax1.text(.595,1.082,"Additional hits",ha="center",transform=ax1.transAxes,color="black",fontsize=7.35)
    ax2.text(1.19,1.082,"Mean",transform=ax2.transAxes,ha="right",color="black",fontsize=7.35)
    ax2.plot(1.027,1.116,marker='D',ms=3.9,color=INK,transform=ax2.transAxes,clip_on=False)
    selection_heading(fig,.015,from_top(143),"c","Change in retained score across the 14 series with different second choices")
    fig.text(.978,from_top(143),"Feedback + literature (ours) − initial ranking", ha="right",
             va="baseline", color="black", fontsize=7.6)
    paired_panel(fig.add_axes([.072,from_top(232),.907,82/height]), pairs)
    selection_heading(fig,.015,from_top(264),"d","Optimum hit rate (%)")
    selection_heading(fig,right,from_top(264),"e","Mean gain (points)")
    ramps = [selection_ramp("hit", HIT_RAMP),
             selection_ramp("gain", GAIN_RAMP)]
    for j,(field,norm) in enumerate(zip(("最优命中率（%）","平均累计提升（分）"),
                                          (Normalize(50,100),Normalize(0,65)))):
        x=(left,right)[j]
        ax=fig.add_axes([x,from_top(448),width,163/height])
        # Each LM comparison uses archived inputs from Borg and LPBF only.
        # Omit Wang and the all-43 aggregate rather than pool unequal cohorts.
        expected = {(k, ds) for k in RULES for ds in DATASETS
                    if not k.startswith("语言模型") or ds in ("Borg", "LPBF")}
        assert set(tab) == expected and len(tab) == 40
        sizes = dict(zip(DATASETS, (8, 13, 22, 43)))
        assert all(int(row["工艺组数"]) == sizes[ds] for (_, ds), row in tab.items())
        vals = np.array([[float(tab[k, ds][field]) if (k, ds) in expected
                          else np.nan for ds in DATASETS] for k in RULES])
        assert np.isfinite(vals).sum() == len(expected)
        assert norm.vmin <= np.nanmin(vals) and np.nanmax(vals) <= norm.vmax
        ramp = ramps[j]
        matrix(ax,vals,ramp,norm,j==0)
        ramp_key(fig,x+width,from_top(261.7),ramp,norm)
    return fig


def _prediction_axes(fig, left, top, width, height):
    """Position an axis in printer's points, measured from the upper left."""
    w, h = fig.get_size_inches() * 72
    return fig.add_axes([left / w, 1 - (top + height) / h, width / w, height / h])


def _axis_arrows(ax, vertical=True):
    """Extend the numeric axes beyond the final tick, with constant-size arrowheads."""
    w, h = ax.get_position().size * ax.figure.get_size_inches() * 72
    for spine in ax.spines.values():
        spine.set_visible(False)
    ends = [(1 + 6.2 / w, 0)]
    if vertical:
        ends.append((0, 1 + 6.2 / h))
    for end in ends:
        arrow = ax.annotate('', xy=end, xytext=(0, 0), xycoords='axes fraction',
                            annotation_clip=False, zorder=1.75,
                            arrowprops=dict(arrowstyle='-|>,head_length=4.1,head_width=1.55',
                                            mutation_scale=1, color='black', lw=.66,
                                            shrinkA=0, shrinkB=0, capstyle='projecting'))
        arrow.arrow_patch.set_clip_on(False)
    ax.tick_params(which='major', direction='out', length=2.6, width=.55, pad=1.8,
                   colors='black', labelsize=7.25)
    ax.tick_params(which='minor', direction='out', length=1.45, width=.48,
                   colors='black')


def r2_plot(fig, left, rows, fields, labels):
    vals = np.array([[float(rows[t][f]) for f in fields] for t in TASKS])
    width = 127
    ax = _prediction_axes(fig, left, 17, width, 65)
    ax.set(xlim=(-1.8, 1), ylim=(4.5, -.5), xticks=np.arange(-1.5, 1.01, .5), yticks=[])
    ax.set_xticks(np.arange(-1.75, 1, .5), minor=True)
    _axis_arrows(ax, vertical=False)
    ax.axvline(0, color=EVIDENCE, lw=.84, zorder=1)
    for i, (a, b) in enumerate(vals):
        if labels:
            label = TASKS[i][0] + ' · ' + ('yield strength' if TASKS[i][1] == STRENGTH else 'elongation')
            ax.text(-5 / width, i, label, ha='right', va='center', color='black',
                    transform=ax.get_yaxis_transform(), fontsize=7.5)
        # Only displace closely spaced markers in the categorical direction.
        delta = .18 if abs(a - b) < .115 else 0
        ax.plot([a, b], [i - delta, i + delta], color='#71AACA', lw=1.35, zorder=2)
        ax.plot(a, i - delta, marker='o', mfc=WHITE, mec=INITIAL, mew=.92, ms=4.55, zorder=3)
        ax.plot(b, i + delta, marker='o', mfc=FEEDBACK, mec=WHITE, mew=.35, ms=4.65, zorder=4)
    for j, (offset, label, col) in enumerate(zip((26, 63), ('Initial', 'Feedback'), vals.T)):
        pos = 1 + offset / width
        ax.text(pos, 1 + 6.2 / 65, label, ha='center', va='baseline', fontsize=7.4,
                color='black', weight='bold', transform=ax.transAxes)
        for i, v in enumerate(col):
            ax.text(pos + 8.7 / width, i, f'{v:.3f}'.replace('-', '−'), ha='right',
                    va='center', fontsize=7.5, color='black', weight='bold' if j else 'normal',
                    transform=ax.get_yaxis_transform())
    for i in range(4):
        ax.plot([0, 1 + 79 / width], [i + .5] * 2, lw=.36, color=GRID, clip_on=False,
                transform=ax.get_yaxis_transform())


def prediction_figure(root):
    data = root / "plots"
    paired = read_csv(data / "fig3_prediction_pairs.csv")
    stats = {(r["dataset"], r["endpoint"]): r for r in read_csv(data / "fig3_prediction_metrics.csv")}
    centered = {(r["dataset"], r["endpoint"]): r for r in read_csv(data / "fig3_within_group_metrics.csv")}
    assert len(paired) == 307 and len({(r['group_id'], r['candidate_id']) for r in paired}) == 168
    height = 391
    width = WIDTH * 72
    fig = plt.figure(figsize=(WIDTH, height / 72))
    selection_heading(fig, .015, 1 - 10.8 / height, "a", "Pooled prediction (R²)")
    selection_heading(fig, 305 / width, 1 - 10.8 / height, "b", "Within-series prediction (R²)")
    r2_plot(fig, 85, stats, ('initial_r2', 'feedback_r2'), True)
    r2_plot(fig, 305, centered, ('initial_within_r2', 'feedback_within_r2'), False)
    for task, letter, col, row in [
        (("Borg", STRENGTH), "c", 0, 0), (("Wang", STRENGTH), "d", 1, 0),
        (("LPBF", STRENGTH), "e", 2, 0), (("Borg", ELONGATION), "f", 0, 1),
        (("LPBF", ELONGATION), "g", 2, 1)]:
        ds, endpoint = task
        strength = endpoint == STRENGTH
        left = .015 * width + 172 * col
        top = 106 + 146 * row
        size = 102
        ax = _prediction_axes(fig, left + 35, top + 13, size, size)
        selection_heading(fig, left / width, 1 - top / height, letter, ds)
        exam=[r for r in paired if (r["dataset"],r["endpoint"])==task]
        assert len(exam)==int(stats[task]["candidate_count"])
        observed=np.array([float(r["observed"]) for r in exam])
        initial=np.array([float(r["initial_prediction"]) for r in exam])
        updated=np.array([float(r["feedback_prediction"]) for r in exam])
        err1=float(np.abs(observed-initial).mean()); err2=float(np.abs(observed-updated).mean())
        assert np.allclose([err1,err2],[float(stats[task]['initial_mae']),float(stats[task]['feedback_mae'])])
        groups=np.array([r['group_id'] for r in exam])
        for v,method in ((initial,'initial'),(updated,'feedback')):
            for within in (False,True):
                pred,y=v.copy(),observed.copy()
                if within:
                    for group in set(groups):
                        ids=groups==group
                        pred[ids]-=pred[ids].mean()
                        y[ids]-=y[ids].mean()
                expected=(centered[task][method+'_within_r2'] if within else stats[task][method+'_r2'])
                r2=1.-np.sum((pred-y)**2)/np.sum((y-y.mean())**2)
                assert np.isclose(r2,float(expected))
        lim, step, unit = (2000, 500, 'MPa') if strength else (100, 20, 'pp')
        assert all(0 <= np.min(v) <= np.max(v) <= lim for v in (observed, initial, updated))
        ticks = np.arange(0, lim + 1, step)
        minor = np.arange(step / 2, lim, step)
        ax.set(xlim=(0, lim), ylim=(0, lim), xticks=ticks, yticks=ticks, aspect='equal')
        ax.set_xticks(minor, minor=True)
        ax.set_yticks(minor, minor=True)
        _axis_arrows(ax)
        ax.grid(which='major', color='#DDE6ED', lw=.36)
        ax.plot([0, lim], [0, lim], color=EVIDENCE, ls=(0, (4, 2.7)), lw=.88, zorder=1.8)
        # Keep the complete marker for predictions exactly on the zero line.
        ax.scatter(observed, initial, s=14, marker='o', facecolors='none', edgecolors='#4A92BD',
                   linewidths=.76, alpha=.96, zorder=2.1, clip_on=False)
        ax.scatter(observed, updated, s=12, marker='o', facecolors=FEEDBACK, edgecolors=WHITE,
                   linewidths=.32, alpha=.94, zorder=3, clip_on=False)
        fig.text((left + 147) / width, 1 - top / height,
                 f"MAE  {err1:.1f} → {err2:.1f} {unit}", ha='right', va='baseline',
                 fontsize=7.55, color='black')
        ax.set_ylabel("Predicted YS (MPa)" if strength else "Predicted EF (%)",
                      labelpad=2, color='black')
        ax.set_xlabel("Measured YS (MPa)" if strength else "Measured EF (%)",
                      labelpad=2, color='black')
    legend_ax = _prediction_axes(fig, 205, 268, 110, 95)
    legend_ax.set_axis_off()
    legend_ax.legend(handles=[
        Line2D([], [], ls='none', marker='o', markerfacecolor='none', markeredgecolor='#4A92BD',
               markeredgewidth=.8, markersize=4.2, label="Initial prediction"),
        Line2D([], [], ls='none', marker='o', color=FEEDBACK, markersize=4.2, label="After feedback"),
        Line2D([], [], ls=(0, (4, 2.7)), color=EVIDENCE, lw=.88, label="Perfect agreement"),
    ], loc='upper left', borderaxespad=0, borderpad=0, handletextpad=.95, labelspacing=.76,
       fontsize=7.75, labelcolor='black')
    legend_ax.plot([0, 1], [.5, .5], color=GRID, lw=.65, transform=legend_ax.transAxes)
    legend_ax.text(0, .396, "YS = yield strength\nEF = elongation at fracture\npp = percentage points",
                   color='black', fontsize=7.6, va='top', transform=legend_ax.transAxes, linespacing=1.62)
    return fig


def draw(root,output):
    root,output=Path(root),Path(output)
    with plt.rc_context():
        configure()
        # Keep axis labels and ticks legible when these two plates are reduced to ~150 mm.
        plt.rcParams.update({"axes.labelsize": 7.6, "xtick.labelsize": 7.25, "ytick.labelsize": 7.25})
        for index,make in ((2,selection_figure),(3,prediction_figure)):
            fig=make(root)
            save(fig,output,f"fig{index}")
            plt.close(fig)
