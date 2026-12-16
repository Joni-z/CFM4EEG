"""Common typography and point-based placement at the manuscript's print width."""

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
from matplotlib import pyplot as plt
from matplotlib.lines import Line2D

PAPER = Path(__file__).resolve().parents[2]
AUDITS = PAPER.parents[1] / "experiments" / "audits"
INK, SLATE, LIGHT = "#17232C", "#465763", "#C4CDD0"
BLUE, VERM, TEAL = "#29569A", "#B43E18", "#00695F"
GOLD = "#FFEDC8"
plt.rcParams.update(
    {
        "font.family": "DejaVu Sans",
        "mathtext.fontset": "dejavusans",
        "font.size": 7.6,
        "pdf.fonttype": 42,
        "lines.solid_capstyle": "round",
        "lines.solid_joinstyle": "round",
        "path.simplify": False,
        "text.color": INK,
        "axes.labelcolor": INK,
        "xtick.color": INK,
        "ytick.color": INK,
    }
)


def audit(name):
    return json.loads((AUDITS / (name + ".json")).read_bytes())


def profile():
    result = audit("feature-profile-tuev-20261213")["compare"]
    return [result[s]["scopes"]["tokenizer"]["groups"] for s in ("s0", "s2")]


class Page:
    """Use typographic points from the upper left. Only data axes use native units."""

    def __init__(self, height, width=486):
        self.w, self.h = width, height
        self.fig = plt.figure(figsize=(width / 72, height / 72))

    def axes(self, x, y, w, h, xlim=(0, 1), ylim=(0, 1)):
        ax = self.fig.add_axes(
            [x / self.w, 1 - (y + h) / self.h, w / self.w, h / self.h]
        )
        ax.set(xlim=xlim, ylim=ylim)
        ax.set_axis_off()
        return ax

    def text(self, x, y, s, size=7.6, color=INK, ha="left", bold=False, **kwargs):
        return self.fig.text(
            x / self.w,
            1 - y / self.h,
            s,
            color=color,
            size=size,
            ha=ha,
            va="center",
            weight="bold" if bold else "normal",
            **kwargs,
        )

    def title(self, letter, x, y, title):
        self.text(x, y - 0.4, letter, 11.5, bold=True)
        self.text(x + 13, y, title, 8.7, bold=True)

    def line(self, x, y, x2, y2, color=LIGHT, lw=0.65, **kw):
        self.fig.add_artist(
            Line2D(
                [x / self.w, x2 / self.w],
                [1 - y / self.h, 1 - y2 / self.h],
                color=color,
                lw=lw,
                transform=self.fig.transFigure,
                **kw,
            )
        )

    def save(self, directory, name):
        directory.mkdir(parents=True, exist_ok=True)
        path = directory / f"v8_{name}.pdf"
        self.fig.savefig(
            path, metadata={"CreationDate": None, "ModDate": None}, dpi=600
        )
        plt.close(self.fig)
        print(path.name)
