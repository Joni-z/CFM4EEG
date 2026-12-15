"""Generate the four Couplet v6 figures from the checked-in aggregate audits."""
from pathlib import Path
import argparse
import json
import os

os.environ.setdefault("SOURCE_DATE_EPOCH", "1797379200")
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter
import numpy as np
from pubfig import save_figure

PAPER = Path(__file__).resolve().parents[1]
AUDIT = PAPER.parents[1] / "experiments" / "audits"
INK, GRID, BLUE, RUST, GREEN = "#142F43", "#dce4ea", "#0072B2", "#C64D0C", "#007C69"
plt.rcParams.update({"font.size": 8, "font.family": "DejaVu Sans", "pdf.fonttype": 42,
                     "xtick.labelsize": 7, "ytick.labelsize": 7.5, "axes.labelsize": 8,
                     "axes.spines.top": False, "axes.spines.right": False,
                     "axes.spines.left": False, "axes.edgecolor": "#97a7b3",
                     "axes.linewidth": .6, "xtick.major.size": 2.5, "ytick.major.size": 0,
                     "xtick.color": INK, "ytick.color": INK, "axes.labelcolor": INK,
                     "text.color": INK, "mathtext.fontset": "dejavusans"})


def load(name):
    return json.loads((AUDIT / f"v6-{name}.json").read_text())


def title(ax, s):
    ax.set_title(s, loc="left", color=INK, weight="bold", pad=8, fontsize=8.5)


def grid(ax, zero=None):
    ax.set_axisbelow(True)
    ax.grid(axis="x", color=GRID, lw=.5)
    if zero is not None:
        ax.axvline(zero, color="#728696", lw=.85, zorder=1)


def interval(ax, y, x, ci, color, marker="o", ms=4):
    ax.plot(ci, [y, y], color=color, lw=1.15, solid_capstyle="round", zorder=3)
    ax.plot(x, y, marker=marker, color=color, ms=ms, mec="white", mew=.4, zorder=4)


def profiles():
    data = load("cluster")
    centers = np.array([c["mean_imputed"] for c in data["partitions"]["3"]["profiles"]])
    fig = plt.figure(figsize=(6.72, 2.1))
    ax = fig.add_axes([.018, .12, .414, .69])
    title(ax, "(a)  Profile means")
    ax.set_xlim(-.12, 4.7)
    ax.set_ylim(-.63, 4.6)
    ax.axis("off")
    colors = [RUST, BLUE, GREEN]
    for j, color in enumerate(colors):
        ax.text(2.04 + j, 4.02, "ABC"[j], color=color, weight="bold", ha="center")
    for i, lab in enumerate(["Persistence", "Alignment", "Carrier", "Recurrence"]):
        y = 3.2 - .96*i
        ax.text(-.12, y, lab, va="center", fontsize=7.5)
        for j, color in enumerate(colors):
            ax.add_patch(plt.Rectangle((1.57+j, y-.435), .94, .87, fc=color, alpha=.095))
            ax.text(2.04+j, y, f"{centers[j,i]:.2f}", va="center", ha="center", color=INK)
    groups = ["BCKG", "GPED", "PLED", "pathological_unassigned"]
    ax = fig.add_axes([.595, .23, .38, .58])
    title(ax, "(b)  Share in profiles B and C")
    for i, g in enumerate(groups):
        row = data["composition"][g]
        y = 3-i
        mean = 100*(1-row["weighted_share"][0])
        ci = 100*(1-np.array(row["ci"][0])[::-1])
        raw = 100*(1-row["annotation_counts"][0]/sum(row["annotation_counts"]))
        interval(ax, y+.09, mean, ci, BLUE, ms=4.8)
        ax.plot(raw, y-.12, "s", ms=3.3, mec=RUST, mfc="white", mew=1)
    ax.set(yticks=range(4), yticklabels=["Residual*", "PLED", "GPED", "BCKG"],
           xlim=(0,100), xticks=np.arange(0,101,20), ylim=(-.43,3.45))
    ax.xaxis.set_major_formatter(PercentFormatter(decimals=0))
    grid(ax)
    fig.text(.02, .045, "* Unassigned pathological units", fontsize=7)
    fig.text(.499, .045, "●  Waveform-weighted", fontsize=7.3, color=BLUE)
    fig.text(.775, .045, "□  Per annotation", fontsize=7.3, color=RUST)
    return fig


def bridge():
    src = load("bridge")["classes"]
    fig = plt.figure(figsize=(6.72, 1.78))
    specs = [(.096, .164, "(a)  Persistence", (4, 16), [5, 10, 15], "Effective patches"),
             (.317, .18, "(b)  PAC readout", (-.20, 1.9), [0, .8, 1.6], "Error reduction"),
             (.555, .172, "(c)  Recall", (-30, 60), [-25, 0, 25, 50], "Change (pp)"),
             (.790, .192, "(d)  Adjusted slope", (-35, 35), [-30, 0, 30], "pp per 4 patches")]
    for j, (left, width, heading, limits, ticks, xlabel) in enumerate(specs):
        ax = fig.add_axes([left, .33, width, .465])
        title(ax, heading)
        ax.set(xlim=limits, ylim=(-.48, 1.48), yticks=[0, 1],
               yticklabels=["PLED", "GPED"] if not j else [], xticks=ticks, xlabel=xlabel)
        grid(ax, 0 if j else None)
        for y, name in enumerate(["PLED", "GPED"]):
            row = src[name]["annotation"]
            if j == 0:
                _, lo, median, hi, _ = row["slope"]["persistence_q10_25_50_75_90"]
                interval(ax, y, median, [lo, hi], GREEN, "D", 4.5)
                continue
            for seed, dy, marker, color in [("s0", .133, "o", BLUE), ("s2", -.133, "s", RUST)]:
                if j == 3:
                    v = row["slope"][seed]["adjusted"]
                else:
                    v = row["coupled"][seed]["pac_error_reduction" if j == 1 else "delta_pp"]
                ci = v["ci98_75" if j == 3 else "ci95"]
                assert limits[0] <= min(ci) <= max(ci) <= limits[1]
                interval(ax, y+dy, v["estimate"], ci, color, marker, 4.6)
    fig.text(.091, .026, "◆   Median and IQR", color=GREEN, fontsize=7.1)
    fig.text(.317, .026, "●   Seed 0", color=BLUE, fontsize=7.1)
    fig.text(.47, .026, "■   Seed 2", color=RUST, fontsize=7.1)
    fig.text(.64, .026, "pp = percentage points", fontsize=7.1)
    return fig


def sleep():
    src = load("sleep")
    synth = src["evaluation"]["protocols"]["slow_sigma_30s"]["counts"]
    real = src["test"]["protocols"]["slow_sigma_30s"]["q90"]["stages"]
    fig = plt.figure(figsize=(6.72, 1.96))
    ax = fig.add_axes([.175, .26, .235, .55])
    title(ax, "(a)  Synthetic controls")
    for y, key in enumerate(["random_packets", "sparse", "packets", "sustained"]):
        v = synth[key]["unconditional"]
        interval(ax, y, v["rate"]*100, np.array(v["ci95"])*100, BLUE if y >= 2 else RUST)
        ax.text(1.05, y, f"{synth[key]['hits']}/600", transform=ax.get_yaxis_transform(),
                va="center", fontsize=7)
    ax.set(yticks=range(4), yticklabels=["Random timing", "Two packets", "Eight packets", "Sustained"],
           xticks=[0, 25, 50, 75, 100], xlim=(-4,104), ylim=(-.42,3.42), xlabel="Detection rate (%)")
    grid(ax)
    ax = fig.add_axes([.665, .26, .244, .55])
    title(ax, "(b)  ISRUC sleep stages")
    for y, key in enumerate(["REM", "N3", "N2", "N1", "W"]):
        v = real[key]["subjects"]["hit_rate"]
        interval(ax, y, v["mean"]*100, np.array(v["ci95"])*100, GREEN)
        ax.text(1.03, y, f"{real[key]['counts']['hits']} hits", va="center", fontsize=7,
                transform=ax.get_yaxis_transform())
    ax.set(yticks=range(5), yticklabels=["REM", "N3", "N2", "N1", "Wake"], xticks=[0,.1,.2],
           xlim=(-.012,.25), ylim=(-.5,4.5), xlabel="Mean per subject (%)")
    grid(ax)
    return fig


def atlas():
    src = load("atlas")["datasets"]
    groups = [("tuev", "TUEV", "periodic"), ("iiic", "IIIC", "periodic"), ("isruc", "ISRUC", "N2"),
              ("tusz", "TUSZ", "Seizure"), ("chbmit", "CHB-MIT*", "Seizure"), ("tuab", "TUAB", "Abnormal")]
    fig = plt.figure(figsize=(6.72, 2.38))
    ax = fig.add_axes([.13, .21, .233, .635])
    bx = fig.add_axes([.687, .21, .285, .635])
    title(ax, "(a)  Added PAC features")
    title(bx, "(b)  δ–β enrichment")
    delta, ratio = [], []
    for i,(key, name, group) in enumerate(groups):
        d = src[key]
        v = d["test"]["increment"]
        y = len(groups)-1-i
        ci = v["ci"]
        color = [BLUE, BLUE, BLUE, GREEN, GREEN, RUST][i]
        interval(ax, y, v["value"], ci, color)
        delta.extend(ci)
        suffix = ["κ", "κ", "κ", "PR", "PR", "ROC"][i]
        ax.text(1.03, y, f"{v['value']:+.3f} {suffix}", va="center", fontsize=7.2,
                transform=ax.get_yaxis_transform(), color=color)
        ratios = d["mi"]["delta-beta"]
        r = ratios["classes"][group]["ratio"]
        ref = ratios["reference"]
        ref = {"Non-seizure": "non-sz", "BCKG": "bg", "Normal": "normal", "W": "wake"}.get(ref, ref)
        label = {"periodic": "PD", "Seizure": "Sz"}.get(group, group)
        bx.text(-.04, y, f"{label} / {ref}", va="center", ha="right", fontsize=7,
                transform=bx.get_yaxis_transform())
        if r.get("ci") is not None:
            interval(bx, y, r["value"], r["ci"], color)
            ratio.extend(r["ci"])
        else:
            bx.scatter([r["value"]], [y], s=13, facecolors="none", edgecolors=color)
            ratio.append(r["value"])
    for a, values, origin in [(ax,delta,0), (bx,ratio,1)]:
        grid(a,origin)
        left = min(min(values), origin)
        right = max(max(values), origin)
        a.set_xlim(left - (right-left)*.06, right + (right-left)*.06)
        a.set_ylim(-.46, 5.46)
        for y in (2.5,.5):
            a.axhline(y, color=GRID, lw=.7)
        a.locator_params(axis="x", nbins=4)
    ax.set(yticks=range(6), yticklabels=[r[1] for r in groups[::-1]], xlabel="Change in task score")
    bx.set(yticks=[], xlabel="Median MI ratio")
    return fig


def main():
    figs = dict(profiles=profiles, bridge=bridge, sleep=sleep, atlas=atlas)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=PAPER / "figures")
    parser.add_argument("--only", choices=sorted(figs))
    args = parser.parse_args()
    args.out.mkdir(exist_ok=True, parents=True)
    for key, fn in figs.items():
        if args.only and key != args.only:
            continue
        fig = fn()
        w, h = fig.get_size_inches() * 25.4
        save_figure(fig, args.out / f"v6_{key}.pdf", width=float(w), height_mm=float(h), trim=False)
        plt.close(fig)


if __name__ == "__main__":
    main()
