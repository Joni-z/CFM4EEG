"""Rebuild the validation contrasts from aggregate results. No test scores plotted."""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from verify import DATASETS, METRICS, patient

HERE = Path(__file__).resolve().parent
data = json.loads((HERE/"probe-results.json").read_text())
plt.rcParams.update({"font.size": 9, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.spines.left": False, "axes.edgecolor": "#a5afb7", "axes.labelcolor": "#24394b",
                     "text.color": "#162e40", "xtick.color": "#516675", "ytick.color": "#162e40"})
cols = [("all-MI", "MI baseline", "#00756c"), ("all-fine", "Fine β power", "#3e679c"),
        ("all-env", "Single-band envelopes", "#a05b1c")]
fig, axes = plt.subplots(1, 3, figsize=(9.4, 4.22), sharey=True, sharex=True)
fig.subplots_adjust(left=.222, right=.97, top=.76, bottom=.23, wspace=.18)
for ax, (k, name, color) in zip(axes, cols):
    ax.axvline(0, color="#788692", lw=.8)
    for i, d in enumerate(DATASETS):
        m = patient(data, d, "full", k)
        ax.axhline(5-i, lw=.6, color="#e2e7ea", zorder=0)
        v = m["value"]
        if m["ci"]:
            ax.plot(m["ci"], [5-i]*2, color=color, lw=1.6, solid_capstyle="round")
        ax.scatter([v], [5-i], s=34, edgecolors=color, facecolors=color if m["ci"] else "white", zorder=5)
    ax.tick_params(axis="y", length=0, pad=10)
    ax.tick_params(axis="x", length=3)
    ax.set_title(name, fontsize=10, pad=10)
    ax.set_ylim(-.62, 5.62)
ticks = [f'{name}   ·   {METRICS[data[d]["results"]["tasks"]["full"]["metric"]]}' for d, name in DATASETS.items()]
axes[0].set_yticks(range(5, -1, -1), ticks)
for ax in axes:
    ax.xaxis.set_major_locator(matplotlib.ticker.MaxNLocator(4))
fig.text(.035, .927, "What do the four PAC descriptors add?", fontsize=14, weight="normal")
fig.text(.035, .86, "Validation difference in the task metric. Positive values favor P, B, H and R over the named comparator.", fontsize=9.3)
fig.text(.035, .089, "All inputs include spectral features and three MI pairs. The two right columns match the 24 added dimensions.", fontsize=8.6)
fig.text(.035, .039, "95% paired intervals by patient, except IIIC (blocks) and CHB-MIT (two patients, point only). TUAB excludes overlapping patients.", fontsize=8.4)
fig.savefig(HERE / "validation.png", dpi=185)
