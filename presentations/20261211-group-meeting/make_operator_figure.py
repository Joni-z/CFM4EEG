"""Draw one real TUEV window passing through the trained CfFT operator.

Input is the .npz written by operator_trace.py (kept under .local because it
holds raw EEG). Panels share a 5 s time axis cut into 0.25 s patches.
"""
import argparse
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.collections import LineCollection

INK, GRAY, LIGHT, ACC, ACC2 = "#202124", "#9AA0A6", "#E8EAED", "#2F5597", "#9DB4DC"
plt.rcParams.update({"font.family": "Arial", "font.size": 11, "axes.spines.top": False,
                     "axes.spines.right": False, "axes.edgecolor": "#5F6368",
                     "savefig.dpi": 220, "savefig.bbox": "tight", "savefig.pad_inches": 0.05,
                     "mathtext.fontset": "dejavusans"})
FS, PATCH = 200, 50
SOURCE, TARGET = 6, 12          # 3.1-4.3 Hz phase -> 20-28 Hz amplitude


def patch_grid(ax, n_patch, top=True):
    for p in range(1, n_patch):
        ax.axvline(p * PATCH / FS, color=LIGHT, lw=0.6, zorder=0)


def clean(ax, label, ylabel=None):
    ax.set_yticks([])
    ax.spines["left"].set_visible(False)
    ax.text(-0.012, 0.5, label, transform=ax.transAxes, ha="right", va="center",
            fontsize=11, color=INK)
    if ylabel:
        ax.text(1.005, 0.5, ylabel, transform=ax.transAxes, ha="left", va="center",
                fontsize=10, color=GRAY)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--trace", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    d = np.load(args.trace)
    meta = json.loads(args.trace.with_suffix(".json").read_text())
    ch, bch = meta["event"]["channel"], meta["background"]["channel"]
    lo, hi = d["event_band_low"], d["event_band_high"]
    t = np.arange(1000) / FS
    n_patch = 1000 // PATCH
    centers = (np.arange(n_patch) + 0.5) * PATCH / FS

    fig, axes = plt.subplots(6, 1, figsize=(11, 9.2), sharex=True,
                             gridspec_kw=dict(height_ratios=[1.1, 0.8, 0.8, 0.9, 0.55, 0.9], hspace=0.28))
    # 1 raw EEG
    ax = axes[0]
    ax.plot(t, d["event_raw"][ch], color=INK, lw=0.9)
    patch_grid(ax, n_patch)
    clean(ax, "1 · Raw EEG", "F4–C4, spike/sharp wave (TUEV)")
    # 2 slow band coloured by phase
    ax = axes[1]
    slow, phase = d["event_filtered"][ch, SOURCE], d["event_phase"][ch, SOURCE]
    points = np.stack([t, slow], 1)[:, None]
    segments = np.concatenate([points[:-1], points[1:]], 1)
    lc = LineCollection(segments, cmap="hsv", norm=plt.Normalize(-np.pi, np.pi), lw=2.2)
    lc.set_array(phase[:-1])
    ax.add_collection(lc)
    ax.set_ylim(slow.min() * 1.15, slow.max() * 1.15)
    patch_grid(ax, n_patch)
    clean(ax, f"2 · Sinc band + Hilbert\nslow {lo[SOURCE]:.1f}–{hi[SOURCE]:.1f} Hz", "colour = phase φ(t)")
    cax = ax.inset_axes([1.005, 0.08, 0.09, 0.12])
    cb = fig.colorbar(plt.cm.ScalarMappable(norm=plt.Normalize(-np.pi, np.pi), cmap="hsv"), cax=cax, orientation="horizontal")
    cb.set_ticks([-np.pi, 0, np.pi], labels=["−π", "0", "π"]); cb.ax.tick_params(labelsize=8, length=2); cb.outline.set_visible(False)
    # 3 fast band with envelope
    ax = axes[2]
    fast, env = d["event_filtered"][ch, TARGET], d["event_amplitude"][ch, TARGET]
    ax.plot(t, fast, color=ACC2, lw=0.7)
    ax.plot(t, env, color=ACC, lw=1.6)
    patch_grid(ax, n_patch)
    clean(ax, f"2 · Sinc band + Hilbert\nfast {lo[TARGET]:.0f}–{hi[TARGET]:.0f} Hz", "line = envelope A(t)")
    # 4 local PAC moment per patch (event) and 5 background on the same scale
    Z = d["event_Z"][ch, :, SOURCE, TARGET]
    Zb = d["background_Z"][bch, :, SOURCE, TARGET]
    scale = np.abs(Z).max()
    for ax, value, label, color, note in (
            (axes[3], Z, "3 · Local PAC moment\n$Z$ per 0.25 s patch", ACC, "arrow = strength and preferred phase"),
            (axes[4], Zb, "same step on\nbackground EEG", GRAY, "same arrow scale")):
        u, v = value.real / scale, value.imag / scale
        ax.quiver(centers, np.zeros(n_patch), u, v, angles="uv", scale_units="y", scale=2.2,
                  width=0.0035, color=color, headwidth=4, headlength=4.5)
        ax.axhline(0, color=LIGHT, lw=0.6, zorder=0)
        ax.set_ylim(-0.55, 0.55)
        patch_grid(ax, n_patch)
        clean(ax, label, note)
    # 6 token coordinate before vs after rotation
    ax = axes[5]
    q, h = d["event_q"][ch, :, TARGET], d["event_h"][ch, :, TARGET]
    k = int(np.argmax(np.abs(h - q).std(0)))
    edges = np.arange(n_patch + 1) * PATCH / FS
    ax.stairs(q[:, k].real, edges, color=GRAY, lw=1.6, label="before rotation (no coupling)")
    ax.stairs(h[:, k].real, edges, color=ACC, lw=1.8, label="after PAC-guided rotation")
    ax.axhline(0, color=LIGHT, lw=0.6, zorder=0)
    patch_grid(ax, n_patch)
    clean(ax, f"4 · Token, {lo[TARGET]:.0f}–{hi[TARGET]:.0f} Hz", "coordinate with the\nlargest change of 64")
    ax.legend(frameon=False, fontsize=10, loc="upper left", ncol=2, bbox_to_anchor=(0, 1.22))
    ax.set_xlabel("time (s)   ·   grid = 0.25 s patches")
    ax.set_xlim(0, 5)
    fig.savefig(args.out, facecolor="white")
    print(args.out, "coordinate", k, "scale", float(scale),
          "background/event |Z| ratio", float(np.abs(Zb).mean() / np.abs(Z).mean()))


if __name__ == "__main__":
    main()
