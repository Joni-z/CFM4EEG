"""Regenerate the IIIC validation figures from aggregate counts and scores."""

import argparse
import json
from pathlib import Path

import matplotlib
import numpy as np

matplotlib.use("Agg")
from matplotlib import pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, Normalize
from matplotlib.ticker import MaxNLocator, StrMethodFormatter

INK = "#142e43"
GREY = "#50677a"
LINE = "#d6e0e5"
PLAN = "81be45abf5d4e23cc516e92779f323f9ebe5b13199222663a2571ac02bb2fc74"
LABELS = ("Other", "SZ", "LPD", "GPD", "LRDA", "GRDA")
COLS = (
    ("LPD vs LRDA", "2v4", "Lateralized"),
    ("GPD vs GRDA", "3v5", "Generalized"),
    ("Waveform mean", "morphology", "Two comparisons"),
    ("Spatial mean", "spatial", "Two controls"),
)
ROWS = (
    ("B-F", "Add L/R power to F", "#145b92"),
    ("MI-B", "Add MI to B", "#145b92"),
    ("measured-identity", "Rotated − identity", "#00766a"),
    ("measured-content", "After − before rotation", "#00766a"),
    ("logit_measured-logit_identity", "Rotated − identity", "#ab4816"),
)


def heading(fig, title, subtitle):
    fig.text(0.035, 0.953, title, fontsize=20, weight="bold", color=INK, va="top")
    fig.text(0.035, 0.887, subtitle, fontsize=11.5, color=GREY, va="top")


def forest(data):
    fig = plt.figure(figsize=(15.6, 7.0))
    heading(
        fig,
        "IIIC validation   /   Change in pairwise AUROC",
        "Dots show paired differences. Lines span the central 95% of 2,000 resamples of contiguous 368-window blocks.",
    )
    intervals = [data["auc"][key]["contrasts"][row]["ci"] for _, key, _ in COLS for row, _, _ in ROWS]
    extent = np.max(np.abs(intervals)) * 1.13
    ys = np.array([4.6, 3.6, 2.3, 1.3, 0.0])
    bottom, height = 0.19, 0.545

    def tofig(y):
        return bottom + height * ((y + 0.68) / 6.0)

    for i, text in zip([0, 2, 4], ["SIGNAL", "TOKEN PROBES", "SIX-CLASS LOGITS"]):
        fig.text(0.035, tofig(ys[i] + 0.44), text, va="center", fontsize=10, color=ROWS[i][2], weight="bold")
    for y, (_, label, _) in zip(ys, ROWS):
        fig.text(0.035, tofig(y), label, va="center", fontsize=12, color=INK)
    for j, (title, key, subtitle) in enumerate(COLS):
        left = 0.224 + j * 0.193
        ax = fig.add_axes([left, bottom, 0.167, height])
        ax.set_xlim(-extent, extent)
        ax.set_ylim(-0.68, 5.32)
        ax.set_yticks([])
        ax.xaxis.set_major_locator(MaxNLocator(nbins=4, symmetric=True, steps=[1, 2, 2.5, 5, 10]))
        ax.xaxis.set_major_formatter(StrMethodFormatter("{x:.3f}"))
        ax.tick_params(axis="x", labelsize=9.2, colors=GREY, length=0, pad=7)
        ax.grid(axis="x", color=LINE, lw=0.8, zorder=0)
        ax.axvline(0, color=GREY, lw=1.1)
        ax.spines[:].set_visible(False)
        ax.set_facecolor("#eff6f6" if key == "morphology" else "#f7f9fb")
        cx = left + 0.0835
        fig.text(cx, 0.802, title, ha="center", weight="bold", fontsize=12.5, color=INK)
        fig.text(cx, 0.764, subtitle, ha="center", fontsize=10.5, color=GREY)
        for y, (name, _, color) in zip(ys, ROWS):
            stat = data["auc"][key]["contrasts"][name]
            value = stat["value"]
            ax.hlines(y, *stat["ci"], color=color, lw=2, zorder=3)
            ax.plot(value, y, "o", ms=8.5, markeredgecolor="white", color=color, zorder=4)
            dx = np.clip(value, -0.66 * extent, 0.66 * extent)
            ax.text(
                dx,
                y + 0.18,
                f"{value:+.4f}".replace("-", "−"),
                ha="center",
                va="bottom",
                fontsize=10,
                weight="bold",
                color=color,
            )
    fig.text(
        0.035,
        0.087,
        "F = spectral features. B = F plus left–right power differences. MI = δ–β modulation index. Each token probe also includes B.",
        fontsize=10.7,
        color=GREY,
    )
    fig.text(
        0.035,
        0.043,
        "Spatial controls compare LPD vs GPD and LRDA vs GRDA. Intervals condition on the fitted models and probes.",
        fontsize=10.7,
        color=GREY,
    )
    return fig


def confusions(data):
    fig = plt.figure(figsize=(14, 8))
    heading(
        fig,
        "IIIC validation   /   Six-class decisions",
        "Each row uses all windows of the true class. Cells show the row percentage and the number of predictions.",
    )
    colors = LinearSegmentedColormap.from_list(
        "counts", ["#f7fafb", "#d5ebed", "#7fbec4", "#237784", "#123954"]
    )
    norm = Normalize(vmin=0, vmax=100)
    axes = []
    for j, (model, title) in enumerate((("measured", "Rotated"), ("identity", "Identity"))):
        ax = fig.add_axes([0.068 + 0.47 * j, 0.21, 0.412, 0.558])
        axes.append(ax)
        rates = np.array(data["row_percent"][model])
        cm = np.array(data["confusions"][model])
        image = ax.imshow(rates, cmap=colors, norm=norm, aspect="auto")
        kappa = data["kappa"][model]["value"]
        ax.set_title(f"{title}     κ = {kappa:.4f}", fontsize=14, color=INK, weight="bold", pad=16)
        ax.set_xticks(np.arange(6), LABELS)
        ax.set_yticks(np.arange(6), LABELS)
        ax.tick_params(length=0, labelsize=10.5, pad=8, colors=INK)
        ax.set_xlabel("Predicted label", fontsize=11, color=GREY, labelpad=11)
        ax.set_xticks(np.arange(-0.5, 6), minor=True)
        ax.set_yticks(np.arange(-0.5, 6), minor=True)
        ax.tick_params(which="minor", length=0)
        ax.grid(which="minor", color="white", lw=2.2)
        ax.spines[:].set_visible(False)
        for (i, k), rate in np.ndenumerate(rates):
            color = "white" if rate >= 65 else INK
            val = "<0.1%" if 0 < rate < 0.05 else f"{rate:.1f}%"
            ax.text(k, i - 0.13, val, ha="center", va="center", weight="bold", color=color, fontsize=11.6)
            ax.text(k, i + 0.17, f"{cm[i, k]:,}", ha="center", va="center", fontsize=9.3, color=color)
    cbar = fig.colorbar(image, cax=fig.add_axes([0.07, 0.066, 0.29, 0.016]), orientation="horizontal")
    cbar.outline.set_visible(False)
    cbar.ax.tick_params(labelsize=9, labelcolor=GREY, length=0)
    cbar.ax.xaxis.set_major_formatter(StrMethodFormatter("{x:.0f}%"))
    fig.text(
        0.405,
        0.067,
        f"{data['n']:,} windows per model   •   Both networks used seed 0 and separate training runs.",
        fontsize=10.5,
        color=GREY,
        va="center",
    )
    return fig


def paired_counts(data, switches):
    """Show the two disjoint groups of windows where exactly one prediction is correct."""
    from matplotlib.patches import Patch

    arms = ("identity", "measured")
    keys = ("Other", "SZ", "waveform", "space", "both")
    names = ("Other", "SZ", "Waveform only", "Space only", "Both attributes")
    colors = ("#345486", "#79a8cc", "#c16524", "#007e72", "#c3b0d5")
    rows = switches["by_true_class"]
    tables = np.asarray([rows[name]["identity_by_measured"] for name in LABELS])
    if switches["axes"] != list(arms) or switches["classes"] != list(LABELS):
        raise ValueError("unexpected paired axes")
    for axis, arm in zip((2, 1), arms):
        np.testing.assert_array_equal(tables.sum(axis), data["confusions"][arm])
    fig = plt.figure(figsize=(14, 6.6))
    heading(
        fig,
        "IIIC validation   /   Windows classified correctly by only one model",
        "Post hoc paired counts for the four focal classes. Each color identifies the wrong prediction by the other model.",
    )
    fig.legend(
        handles=[Patch(facecolor=color, label=name) for name, color in zip(names, colors)],
        loc="upper center",
        bbox_to_anchor=(0.5, 0.829),
        ncol=5,
        fontsize=11,
        labelcolor=INK,
        columnspacing=2.0,
        frameon=False,
        handlelength=1.4,
    )
    labels = ("LPD", "LRDA", "GPD", "GRDA")
    height, base = 0.50, 0.156
    y = np.array([3.2, 2.2, 1.0, 0.0])
    for label, yy in zip(labels, y):
        cy = base + height * (yy + 0.52) / 4.24
        net = rows[label]["counts"]["measured_only_correct"] - rows[label]["counts"]["identity_only_correct"]
        fig.text(0.5, cy + 0.014, label, ha="center", va="center", color=INK, weight="bold", fontsize=12.5)
        fig.text(
            0.5, cy - 0.021, f"{net:+,d}".replace("-", "−"), ha="center", va="center", fontsize=11, color=GREY
        )
    for j, (key, title) in enumerate(
        (("lost_to", "Only identity correct"), ("recovered_from", "Only rotated correct"))
    ):
        start = (0.045, 0.559)[j]
        ax = fig.add_axes([start, base, 0.396, height])
        ax.set_xlim((0, 530) if j else (530, 0))
        ax.set_ylim(-0.52, 3.72)
        ax.set_xticks(np.arange(0, 501, 100))
        ax.set_yticks([])
        ax.set_axisbelow(True)
        ax.grid(axis="x", color=LINE, lw=0.95)
        ax.spines[:].set_visible(False)
        ax.tick_params(length=0, labelsize=10, colors=GREY, pad=6)
        ax.set_title(title, pad=13, fontsize=13.5, weight="bold", color=INK)
        previous = np.zeros(4, int)
        for color, col in zip(colors, keys):
            count = np.array([rows[label][key][col] for label in labels])
            ax.barh(y, count, left=previous, height=0.55, color=color, edgecolor="white", linewidth=0.65)
            previous += count
        for yy, total, name in zip(y, previous, labels):
            if total != rows[name]["counts"][arms[j] + "_only_correct"]:
                raise ValueError("paired total mismatch")
            ax.text(
                total + 7,
                yy,
                str(total),
                va="center",
                ha="left" if j else "right",
                fontsize=12,
                color=INK,
                weight="bold",
            )
    fig.text(
        0.5,
        0.046,
        "Center values give the difference in correct counts (rotated minus identity). Both axes count validation windows.",
        ha="center",
        color=GREY,
        fontsize=11,
    )
    return fig


def render(report, out, switches=None):
    if (
        report["plan_sha256"] != PLAN
        or report["primary_scheme"] != "block368"
        or report["n_bootstrap"] != 2000
        or list(LABELS) != report["classes"]
    ):
        raise ValueError("unexpected analysis")
    main = report["analyses"]["block368"]
    expected = [2901, 3092, 2240, 2402, 2407, 2736]
    if main["class_counts"] != expected or main["n"] != sum(expected):
        raise ValueError("wrong cohort")
    for model in ("measured", "identity"):
        counts = np.array(main["confusions"][model])
        np.testing.assert_array_equal(counts.sum(1), expected)
        np.testing.assert_allclose(main["row_percent"][model], counts * 100 / np.array(expected)[:, None])
    out.mkdir(parents=True, exist_ok=True)
    for name, builder in (("stage-contrasts", forest), ("confusions", confusions)):
        fig = builder(main)
        fig.savefig(out / (name + ".png"), dpi=160, facecolor="white")
        plt.close(fig)
    if switches is not None:
        fig = paired_counts(main, switches)
        fig.savefig(out / "paired-decisions.png", dpi=160, facecolor="white")
        plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--switches", type=Path)
    args = parser.parse_args()
    paired = json.loads(args.switches.read_text()) if args.switches else None
    render(json.loads(args.report.read_text()), args.out, paired)
