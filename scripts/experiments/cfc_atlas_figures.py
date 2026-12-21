"""Figures of the CFC atlas, drawn from the public aggregates only.

    python cfc_atlas_figures.py experiments/audits/cfc-atlas-20261221/atlas.json OUT_DIR
"""
import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import LinearSegmentedColormap

MAIN = ("PAC", "AAC", "PPC", "PFC")
NAME = dict(tuev="TUEV", iiic="IIIC", tusz="TUSZ", isruc="ISRUC", tuab="TUAB", chbmit="CHB-MIT")
TASK = dict(tuev="events", iiic="critical care", tusz="seizure", isruc="sleep", tuab="abnormal", chbmit="seizure")
INK, SOFT, GRID, AXIS = "#191919", "#666666", "#e7e7e7", "#c2c2c2"
VAL, TEST = "#257de0", "#f47230"
DIVERGING = LinearSegmentedColormap.from_list("d", ["#ec4647", "#efefef", "#257de0"])
plt.rcParams.update({"font.family": ["Helvetica Neue", "Arial", "DejaVu Sans"], "font.size": 9, "text.color": INK,
                     "axes.edgecolor": AXIS, "axes.labelcolor": SOFT, "xtick.color": SOFT, "ytick.color": INK,
                     "axes.spines.top": False, "axes.spines.right": False, "axes.spines.left": False,
                     "figure.facecolor": "white", "savefig.dpi": 200, "savefig.bbox": "tight"})


def share(report, split, value):
    """Percent of what the single-band baseline leaves unexplained."""
    return 100 * np.asarray(value, float) / report["base"]["M"][split]["bits"]


def measured(atlas):
    """Cohorts with enough patients for an interval. CHB-MIT holds two in each split."""
    return {d: r for d, r in atlas["cohorts"].items() if r["relations"]["four"]["M"]["specific"]["val"]["ci"]}


def relations(atlas, out, limit=9):
    data = measured(atlas)
    fig, axes = plt.subplots(1, 5, figsize=(11, .6 * len(data) + 1.2), sharey=True, sharex=True)
    for ax, t in zip(axes, (*MAIN, "four")):
        ax.axvline(0, color=AXIS, lw=1)
        ax.grid(axis="x", color=GRID, lw=.6)
        ax.set_axisbelow(True)
        for i, (d, r) in enumerate(data.items()):
            for split, color, dy in (("val", VAL, -.16), ("test", TEST, .16)):
                e = r["relations"][t]["M"]["specific"][split]
                v = share(r, split, e["value"])
                lo, hi = share(r, split, e["ci"])
                ax.plot([max(lo, -limit), min(hi, limit)], [i + dy] * 2, color=color, lw=2, solid_capstyle="butt")
                for edge, mark in ((lo, "<"), (hi, ">")):
                    if abs(edge) > limit:
                        ax.plot(np.sign(edge) * limit, i + dy, mark, color=color, ms=5, clip_on=False)
                ax.plot(np.clip(v, -limit, limit), i + dy, "o", ms=5.5, color=color, mew=1, mec="white", zorder=3)
        ax.set_title("all four" if t == "four" else t, fontsize=10, loc="left", color=INK)
        ax.set_xlim(-limit * 1.03, limit * 1.03)
        ax.tick_params(length=0)
    axes[0].set_yticks(range(len(data)), [f"{NAME[d]}\n{TASK[d]}" for d in data])
    axes[0].invert_yaxis()
    axes[2].set_xlabel("coupling-specific gain, % of the uncertainty left by single-band features")
    handles = [plt.Line2D([], [], color=c, marker="o", lw=2, ms=7, mec="white", label=n)
               for c, n in ((VAL, "validation"), (TEST, "test"))]
    fig.legend(handles=handles, loc="lower right", ncol=2, frameon=False, bbox_to_anchor=(.91, .95))
    fig.savefig(out / "relations.png")
    plt.close(fig)


def pairs(atlas, out, split="pooled"):
    data = measured(atlas)
    far = ("delta-alpha", "delta-beta", "delta-gamma", "theta-beta", "theta-gamma", "alpha-gamma")
    glyph = dict(delta="δ", theta="θ", alpha="α", beta="β", gamma="γ")
    fig, axes = plt.subplots(1, 4, figsize=(11, 3), sharey=False)
    table = {}
    for t in MAIN:
        rows = [k for k in next(iter(data.values()))["pairs"][t] if any(k.startswith(p) for p in far)]
        base = {d: np.mean([r["base"]["M"][s]["bits"] for s in ("val", "test")]) for d, r in data.items()}
        table[t] = rows, np.array([[100 * data[d]["pairs"][t][k]["specific"][split]["value"] / base[d]
                                    for d in data] for k in rows])
    top = np.percentile(np.abs(np.concatenate([v.ravel() for _, v in table.values()])), 97)
    for ax, t in zip(axes, MAIN):
        rows, v = table[t]
        im = ax.imshow(v, cmap=DIVERGING, vmin=-top, vmax=top, aspect="auto")
        for i, k in enumerate(rows):
            for j, d in enumerate(data):
                q = atlas["fdr"]["pairs"].get(f"{d}|{t}|{k}")
                star = "*" if q is not None and q < .05 and v[i, j] > 0 else ""
                ax.text(j, i, f"{round(v[i, j], 1) + 0:.1f}{star}", ha="center", va="center", fontsize=7.5,
                        color="white" if abs(v[i, j]) > .75 * top else INK)
        label = []
        for k in rows:
            a, b, *ratio = k.split("-")
            label.append(f"{glyph[a]}–{glyph[b]}" + (f" {ratio[0]}" if ratio else ""))
        ax.set_yticks(range(len(rows)), label)
        ax.set_xticks(range(len(data)), [NAME[d] for d in data], rotation=45, ha="right")
        ax.set_xticks(np.arange(len(data) + 1) - .5, minor=True)
        ax.set_yticks(np.arange(len(rows) + 1) - .5, minor=True)
        ax.grid(which="minor", color="white", lw=2)
        ax.tick_params(which="both", length=0)
        ax.spines["bottom"].set_visible(False)
        ax.set_title(t, fontsize=10, loc="left")
    fig.tight_layout(w_pad=2)
    bar = fig.colorbar(im, ax=axes, shrink=.8, pad=.015)
    bar.outline.set_visible(False)
    bar.set_label("specific gain, %", color=SOFT)
    fig.savefig(out / "pairs.png")
    plt.close(fig)


if __name__ == "__main__":
    atlas = json.loads(Path(sys.argv[1]).read_text())
    folder = Path(sys.argv[2])
    folder.mkdir(parents=True, exist_ok=True)
    relations(atlas, folder)
    if all("pooled" in r["base_gain"]["M-F"] for r in atlas["cohorts"].values()):
        pairs(atlas, folder)
