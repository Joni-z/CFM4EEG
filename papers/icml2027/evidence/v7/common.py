"""Shared plotting utilities for the Couplet paper. Input files are aggregate reports."""

import argparse
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D

PAPER = Path(__file__).resolve().parents[2]
AUDIT = PAPER.parents[1] / "experiments" / "audits"
INK, GREY, LINE = "#142F43", "#526B7A", "#CCD8DF"
BLUE, GREEN, RUST = "#0072B2", "#007C69", "#BB4A13"
plt.rcParams.update(
    {
        "font.size": 8,
        "font.family": "DejaVu Sans",
        "pdf.fonttype": 42,
        "xtick.labelsize": 7,
        "ytick.labelsize": 7.5,
        "axes.labelsize": 8,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.spines.left": False,
        "axes.edgecolor": "#97a7b3",
        "axes.linewidth": 0.6,
        "xtick.major.size": 2.5,
        "ytick.major.size": 0,
        "xtick.color": INK,
        "ytick.color": INK,
        "axes.labelcolor": INK,
        "text.color": INK,
        "mathtext.fontset": "dejavusans",
    }
)


def read(name):
    return json.loads((AUDIT / (name + ".json")).read_text())


def primary():
    report = read("iiic-shape/report")
    return report["analyses"][report["primary_scheme"]]


def draw_interval(ax, y, estimate, color, marker="o", center="value", size=4.2):
    lo, hi = estimate["ci"]
    val = estimate[center]
    if not ax.get_xlim()[0] < lo <= val <= hi < ax.get_xlim()[1]:
        raise ValueError((ax.get_xlim(), lo, val, hi))
    ax.plot([lo, hi], [y, y], lw=1.2, color=color, solid_capstyle="round")
    ax.plot(val, y, marker=marker, color=color, ms=size, mec="white", mew=0.45)


def rule(fig, x0, y0, x1, y1):
    fig.add_artist(Line2D([x0, x1], [y0, y1], transform=fig.transFigure, lw=0.6, color=LINE))


def label(fig, x, y, text, size=7.6, align="center", color=INK, bold=False):
    return fig.text(
        x, y, text, size=size, color=color, ha=align, va="center", weight="bold" if bold else "normal"
    )


def export(plot):
    parser = argparse.ArgumentParser(description=plot.__doc__)
    parser.add_argument("--out", type=Path, default=PAPER / "figures")
    directory = parser.parse_args().out
    directory.mkdir(parents=True, exist_ok=True)
    file = directory / f"v7_{plot.__name__}.pdf"
    fig = plot()
    fig.savefig(file, metadata={"CreationDate": None, "ModDate": None})
    print(file)
    plt.close(fig)
