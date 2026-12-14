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
from matplotlib.colors import LinearSegmentedColormap, hsv_to_rgb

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


def slide(d, meta, out, view):
    """16:9 version for one slide. The last two rows show all 64 complex
    coordinates of the fast-band token before and after the rotation.

    view="phase": colour = phase of each coordinate, darkness = magnitude.
    view="real":  the 128 real numbers the encoder receives (Re above, Im below).
    """
    big = 15
    ch = meta["event"]["channel"]
    lo, hi = d["event_band_low"], d["event_band_high"]
    t = np.arange(1000) / FS
    n_patch = 1000 // PATCH
    centers = (np.arange(n_patch) + 0.5) * PATCH / FS
    fig, axes = plt.subplots(6, 1, figsize=(13.333, 7.5), sharex=True,
                             gridspec_kw=dict(height_ratios=[1.0, 0.75, 0.75, 0.7, 1.05, 1.05], hspace=0.22,
                                              left=0.135, right=0.815, top=0.985, bottom=0.085))

    def label(ax, text, note=None):
        ax.set_yticks([])
        ax.spines["left"].set_visible(False)
        ax.text(-0.015, 0.5, text, transform=ax.transAxes, ha="right", va="center", fontsize=big, color=INK)
        if note:
            ax.text(1.012, 0.5, note, transform=ax.transAxes, ha="left", va="center", fontsize=12, color=GRAY)

    ax = axes[0]
    ax.plot(t, d["event_raw"][ch], color=INK, lw=1.0)
    label(ax, "EEG", "real TUEV window\n(spike / sharp wave,\npicked for high PAC)")
    ax = axes[1]
    slow, phase = d["event_filtered"][ch, SOURCE], d["event_phase"][ch, SOURCE]
    points = np.stack([t, slow], 1)[:, None]
    lc = LineCollection(np.concatenate([points[:-1], points[1:]], 1), cmap="hsv",
                        norm=plt.Normalize(-np.pi, np.pi), lw=2.6)
    lc.set_array(phase[:-1])
    ax.add_collection(lc)
    ax.set_ylim(slow.min() * 1.15, slow.max() * 1.15)
    label(ax, f"slow phase\n{lo[SOURCE]:.0f}–{hi[SOURCE]:.0f} Hz")
    cax = ax.inset_axes([1.014, 0.36, 0.085, 0.16])
    cb = fig.colorbar(plt.cm.ScalarMappable(norm=plt.Normalize(-np.pi, np.pi), cmap="hsv"), cax=cax,
                      orientation="horizontal")
    cb.set_ticks([-np.pi, 0, np.pi], labels=["−π", "0", "π"])
    cb.ax.tick_params(labelsize=11, length=2, colors=GRAY)
    cb.outline.set_visible(False)
    ax.text(1.012, 0.78, "colour = phase", transform=ax.transAxes, ha="left", va="center", fontsize=12, color=GRAY)
    ax = axes[2]
    ax.plot(t, d["event_filtered"][ch, TARGET], color=ACC2, lw=0.7)
    ax.plot(t, d["event_amplitude"][ch, TARGET], color=ACC, lw=2.0)
    label(ax, f"fast envelope\n{lo[TARGET]:.0f}–{hi[TARGET]:.0f} Hz")
    ax = axes[3]
    Z = d["event_Z"][ch, :, SOURCE, TARGET]
    scale = np.abs(Z).max()
    ax.quiver(centers, np.zeros(n_patch), Z.real / scale, Z.imag / scale, angles="uv", scale_units="y",
              scale=2.2, width=0.004, color=ACC, headwidth=4, headlength=4.5)
    ax.axhline(0, color=LIGHT, lw=0.6, zorder=0)
    ax.set_ylim(-0.55, 0.55)
    label(ax, "PAC moment $Z$\nper 0.25 s patch", "length = strength\nangle = preferred phase\n(this band pair only)")
    for a in axes[:4]:
        patch_grid(a, n_patch)

    # All 64 coordinates of the fast-band token, 20 patches on the shared time axis.
    q, h = d["event_q"][ch, :, TARGET], d["event_h"][ch, :, TARGET]      # (patch, 64) complex
    gain = np.abs(np.abs(h) - np.abs(q)).max()
    if view == "phase":
        peak = np.abs(q).max()
        for ax, z in ((axes[4], q), (axes[5], h)):
            value = np.sqrt(np.abs(z.T) / peak)
            rgb = hsv_to_rgb(np.stack([(np.angle(z.T) + np.pi) / (2 * np.pi), np.ones_like(value),
                                       np.ones_like(value)], -1))
            ax.imshow(1 - value[..., None] * (1 - rgb), aspect="auto", extent=(0, 5, 0, 64),
                      interpolation="nearest", origin="lower")
        notes = ("64 coordinates\ncolour = phase\ndarkness = √magnitude", "magnitudes unchanged\nphases set by $Z$\n(all slower bands)")
    else:
        cmap = LinearSegmentedColormap.from_list("ga", ["#5F6368", "white", ACC])
        limit = np.percentile(np.abs(np.concatenate([q.real, q.imag, h.real, h.imag])), 99)
        for ax, z in ((axes[4], q), (axes[5], h)):
            ax.imshow(np.concatenate([z.real.T, z.imag.T]), aspect="auto", extent=(0, 5, 0, 128), cmap=cmap,
                      vmin=-limit, vmax=limit, interpolation="nearest", origin="lower")
            ax.axhline(64, color="white", lw=1.5)
            for y, part in ((32, "Re"), (96, "Im")):
                ax.text(5.03, y, part, ha="left", va="center", fontsize=11, color=GRAY)
        notes = ("     all 64 complex\n     coordinates", "     same magnitudes,\n     rotated by $Z$\n     (all slower bands)")
    for ax, text, note in ((axes[4], "token\nbefore rotation", notes[0]), (axes[5], "token\nafter rotation", notes[1])):
        label(ax, text, note)
        for side in ("bottom",):
            ax.spines[side].set_visible(True)
    axes[5].set_xlabel("time (s)", fontsize=big)
    axes[5].tick_params(axis="x", labelsize=13)
    axes[5].set_xlim(0, 5)
    with plt.rc_context({"savefig.bbox": "standard"}):   # keep the exact 16:9 canvas
        fig.savefig(out, facecolor="white")
    print(out, "max ||h|-|q||", float(gain), "mean |angle(h/q)|", float(np.abs(np.angle(h * q.conj())).mean()))


def paper(d, meta, out):
    """Full-width figure for the manuscript (about 7 x 3.9 in, vector except the token maps).

    Rows: raw EEG; slow band coloured by phase; fast band with envelope; local PAC
    moment Z per 0.25 s patch for this window and, in grey, a background window;
    the 128 real token coordinates of the fast band before and after rotation.
    """
    small, tiny = 7.5, 6.5
    ch, bch = meta["event"]["channel"], meta["background"]["channel"]
    lo, hi = d["event_band_low"], d["event_band_high"]
    t = np.arange(1000) / FS
    n_patch = 1000 // PATCH
    centers = (np.arange(n_patch) + 0.5) * PATCH / FS
    with plt.rc_context({"font.size": small, "axes.linewidth": 0.6, "xtick.major.width": 0.6,
                         "xtick.labelsize": tiny, "savefig.bbox": "standard"}):
        fig, axes = plt.subplots(6, 1, figsize=(7.0, 3.35), sharex=True,
                                 gridspec_kw=dict(height_ratios=[1.0, 0.75, 0.75, 0.8, 1.0, 1.0], hspace=0.16,
                                                  left=0.155, right=0.80, top=0.99, bottom=0.10))

        def label(ax, text, note=None):
            ax.set_yticks([])
            ax.spines["left"].set_visible(False)
            ax.text(-0.012, 0.5, text, transform=ax.transAxes, ha="right", va="center", fontsize=small, color=INK)
            if note:
                ax.text(1.01, 0.5, note, transform=ax.transAxes, ha="left", va="center", fontsize=tiny, color="#5F6368")

        ax = axes[0]
        ax.plot(t, d["event_raw"][ch], color=INK, lw=0.6)
        label(ax, "(a) raw EEG", "TUEV test window,\nF4-C4, class SPSW")
        ax = axes[1]
        slow, phase = d["event_filtered"][ch, SOURCE], d["event_phase"][ch, SOURCE]
        pts = np.stack([t, slow], 1)[:, None]
        lc = LineCollection(np.concatenate([pts[:-1], pts[1:]], 1), cmap="hsv", norm=plt.Normalize(-np.pi, np.pi), lw=1.4)
        lc.set_array(phase[:-1]); ax.add_collection(lc)
        ax.set_ylim(slow.min() * 1.15, slow.max() * 1.15)
        label(ax, f"(b) slow band\n{lo[SOURCE]:.1f}-{hi[SOURCE]:.1f} Hz", "colour = phase $\\phi_i(t)$")
        ax = axes[2]
        ax.plot(t, d["event_filtered"][ch, TARGET], color=ACC2, lw=0.4)
        ax.plot(t, d["event_amplitude"][ch, TARGET], color=ACC, lw=1.0)
        label(ax, f"(c) fast band\n{lo[TARGET]:.0f}-{hi[TARGET]:.0f} Hz", "line = envelope $A_j(t)$")
        ax = axes[3]
        Z = d["event_Z"][ch, :, SOURCE, TARGET]; Zb = d["background_Z"][bch, :, SOURCE, TARGET]
        scale = np.abs(Z).max()
        ax.quiver(centers, np.zeros(n_patch), Zb.real / scale, Zb.imag / scale, angles="uv", scale_units="y",
                  scale=2.2, width=0.0035, color=GRAY, headwidth=4, headlength=4.5)
        ax.quiver(centers, np.zeros(n_patch), Z.real / scale, Z.imag / scale, angles="uv", scale_units="y",
                  scale=2.2, width=0.0035, color=ACC, headwidth=4, headlength=4.5)
        ax.axhline(0, color=LIGHT, lw=0.5, zorder=0); ax.set_ylim(-0.55, 0.55)
        label(ax, "(d) local PAC\nmoment $Z_{ij}$", "per 0.25 s patch;\nlength = strength,\nangle = preferred phase;\ngrey: background window")
        for a in axes[:4]:
            for k in range(1, n_patch):
                a.axvline(k * PATCH / FS, color=LIGHT, lw=0.4, zorder=0)
        q, h = d["event_q"][ch, :, TARGET], d["event_h"][ch, :, TARGET]
        cmap = LinearSegmentedColormap.from_list("ga", ["#5F6368", "white", ACC])
        limit = np.percentile(np.abs(np.concatenate([q.real, q.imag, h.real, h.imag])), 99)
        for ax, z, text, note in ((axes[4], q, "(e) token\nbefore rotation", "Re (envelope) below,\nIm (waveform) above"),
                                  (axes[5], h, "(f) token\nafter rotation", "same norms,\nphases set by $Z$\nfrom all slower bands")):
            ax.imshow(np.concatenate([z.real.T, z.imag.T]), aspect="auto", extent=(0, 5, 0, 128), cmap=cmap,
                      vmin=-limit, vmax=limit, interpolation="nearest", origin="lower", rasterized=True)
            ax.axhline(64, color="white", lw=0.8)
            label(ax, text, note)
        axes[5].set_xlabel("time (s)", fontsize=small)
        axes[5].set_xlim(0, 5)
        fig.savefig(out, facecolor="white", dpi=300)
    print(out)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--trace", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--layout", choices=["rows", "slide-phase", "slide-real", "paper"], default="rows")
    args = parser.parse_args()
    d = np.load(args.trace)
    meta = json.loads(args.trace.with_suffix(".json").read_text())
    if args.layout == "paper":
        paper(d, meta, args.out)
        return
    if args.layout != "rows":
        slide(d, meta, args.out, args.layout.split("-")[1])
        return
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
