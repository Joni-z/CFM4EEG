#!/usr/bin/env python3
"""Generate publication-quality vector figures for CfFT ICML 2027 v2."""

from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
import numpy as np

OUT_DIR = Path(__file__).resolve().parent

plt.rcParams.update({
    "font.family": "sans-serif",
    "font.sans-serif": ["DejaVu Sans", "Helvetica", "Arial"],
    "mathtext.fontset": "dejavusans",
    "axes.edgecolor": "#334155",
    "axes.linewidth": 0.8,
    "pdf.fonttype": 42,
    "ps.fonttype": 42,
})


def draw_box(ax, x, y, w, h, title, subtitle="", fc="#F8FAFC", ec="#334155",
             title_color="#0F172A", sub_color="#475569", lw=1.1, fontsize=8.5, subsize=7.0,
             bold=True, radius=0.08):
    box = FancyBboxPatch(
        (x, y), w, h,
        boxstyle=f"round,pad=0.02,rounding_size={radius}",
        facecolor=fc, edgecolor=ec, linewidth=lw, zorder=3
    )
    ax.add_patch(box)
    if subtitle:
        ax.text(
            x + w / 2, y + h * 0.64, title,
            ha="center", va="center", fontsize=fontsize,
            fontweight="bold" if bold else "normal", color=title_color, zorder=4
        )
        ax.text(
            x + w / 2, y + h * 0.28, subtitle,
            ha="center", va="center", fontsize=subsize,
            color=sub_color, zorder=4, linespacing=1.15
        )
    else:
        ax.text(
            x + w / 2, y + h / 2, title,
            ha="center", va="center", fontsize=fontsize,
            fontweight="bold" if bold else "normal", color=title_color, zorder=4,
            linespacing=1.15
        )


def draw_arrow(ax, x0, y0, x1, y1, color="#334155", lw=1.15, rad=0.0, ls="-"):
    arr = FancyArrowPatch(
        (x0, y0), (x1, y1),
        arrowstyle="-|>,head_length=5,head_width=3",
        connectionstyle=f"arc3,rad={rad}",
        color=color, linewidth=lw, linestyle=ls, zorder=5
    )
    ax.add_patch(arr)


def make_architecture_figure():
    fig, ax = plt.subplots(figsize=(10.5, 3.55))
    ax.set_xlim(0, 10.5)
    ax.set_ylim(0, 3.55)
    ax.axis("off")

    # Background group containers
    grp1 = FancyBboxPatch((0.12, 0.16), 2.58, 3.22, boxstyle="round,pad=0.02,rounding_size=0.10",
                          fc="#F8FAFC", ec="#CBD5E1", lw=0.9, ls="--", zorder=1)
    grp2 = FancyBboxPatch((2.92, 0.16), 4.78, 3.22, boxstyle="round,pad=0.02,rounding_size=0.10",
                          fc="#EFF6FF", ec="#93C5FD", lw=0.9, ls="--", zorder=1)
    grp3 = FancyBboxPatch((7.92, 0.16), 2.46, 3.22, boxstyle="round,pad=0.02,rounding_size=0.10",
                          fc="#F0FDF4", ec="#86EFAC", lw=0.9, ls="--", zorder=1)
    ax.add_patch(grp1)
    ax.add_patch(grp2)
    ax.add_patch(grp3)

    ax.text(1.41, 3.22, "1. Filterbank & Analytic Split", ha="center", va="center",
            fontsize=8.2, fontweight="bold", color="#334155")
    ax.text(5.31, 3.22, "2. Local Phase-Amplitude Moment & Quadrature Rotation", ha="center", va="center",
            fontsize=8.2, fontweight="bold", color="#1D4ED8")
    ax.text(9.15, 3.22, "3. Two-Axis Encoder", ha="center", va="center",
            fontsize=8.2, fontweight="bold", color="#15803D")

    # Stage 1 boxes
    draw_box(ax, 0.28, 2.22, 2.26, 0.72, "Raw EEG Input",
             r"$x \in \mathbb{R}^{C \times T}$ (200 Hz)", fc="#FFFFFF", ec="#475569")
    draw_box(ax, 0.28, 1.26, 2.26, 0.72, "16-Band Sinc Filterbank",
             "201 taps, log [0.5, 75] Hz", fc="#FFFFFF", ec="#475569")
    draw_box(ax, 0.28, 0.32, 2.26, 0.72, "Full-Record FFT Hilbert",
             r"$A_b = |z_b|,\;\; p_b = z_b / \max(|z_b|, 10^{-6})$", fc="#FFFFFF", ec="#475569", subsize=6.7)

    draw_arrow(ax, 1.41, 2.22, 1.41, 2.00)
    draw_arrow(ax, 1.41, 1.26, 1.41, 1.06)

    # Stage 2: Top branch (Content projections)
    draw_box(ax, 3.12, 2.18, 2.10, 0.78, "Paired Content Projections",
             r"$\mathbf{a}_j = \mathbf{s}_a \odot L_a(\log(1+A_j))$" + "\n" + r"$\mathbf{w}_j = L_w(x_j),\;\; \mathbf{q}_j = \mathbf{a}_j + i\mathbf{w}_j$",
             fc="#FFFFFF", ec="#2563EB", subsize=6.5)

    # Stage 2: Bottom branch (Local moment Z -> Reference u_j)
    draw_box(ax, 3.12, 1.18, 2.10, 0.76, "Local Moment (0.25 s patch)",
             r"$Z_{ij} = \frac{1}{100}\langle (A_j - \bar{A}_j)\, p_i \rangle_{\mathcal{W}},\; i < j$",
             fc="#DBEAFE", ec="#1D4ED8", subsize=6.7)
    draw_box(ax, 3.12, 0.30, 2.10, 0.68, "Phase Projection (bias-free)",
             r"$\tilde{\mathbf{p}}_i = L_p(\mathrm{Re}\,p_i) + i\,L_p(\mathrm{Im}\,p_i) \in \mathbb{C}^{d/2}$",
             fc="#FFFFFF", ec="#2563EB", subsize=6.5)

    # Reference aggregation & rotation
    draw_box(ax, 5.56, 0.42, 1.98, 1.12, "",
             fc="#DBEAFE", ec="#1D4ED8")
    ax.text(6.55, 1.33, "Conjugate-Aligned Ref.", ha="center", va="center",
            fontsize=8.5, fontweight="bold", color="#0F172A", zorder=4)
    ax.text(6.55, 1.03, r"$\alpha_{ij} \propto |Z_{ij}|,\;\; \eta_{ij} = Z_{ij}^*/|Z_{ij}|$",
            ha="center", va="center", fontsize=6.6, color="#334155", zorder=4)
    ax.text(6.55, 0.77, r"$\mathbf{u}_j = \Sigma_{i<j}\,\alpha_{ij}\eta_{ij}\tilde{\mathbf{p}}_i$",
            ha="center", va="center", fontsize=6.8, color="#1E3A8A", zorder=4)
    ax.text(6.55, 0.54, r"(root $\mathbf{u}_0 = \tilde{\mathbf{p}}_0$)",
            ha="center", va="center", fontsize=6.3, color="#475569", zorder=4)

    draw_box(ax, 5.56, 1.90, 1.98, 0.96, "",
             fc="#1D4ED8", ec="#1E3A8A")
    ax.text(6.55, 2.66, "Unit Planar Rotation", ha="center", va="center",
            fontsize=8.5, fontweight="bold", color="#FFFFFF", zorder=4)
    ax.text(6.55, 2.34, r"$\mathbf{h}_j = \mathbf{q}_j \odot \mathbf{u}_j / \max(|\mathbf{u}_j|, 10^{-6})$",
            ha="center", va="center", fontsize=6.5, color="#EFF6FF", zorder=4)
    ax.text(6.55, 2.06, r"Interleave $(\mathrm{Re}\,\mathbf{h}_j, \mathrm{Im}\,\mathbf{h}_j) \in \mathbb{R}^d$",
            ha="center", va="center", fontsize=6.4, color="#DBEAFE", zorder=4)

    # Arrows from Stage 1 to Stage 2
    # Sinc filtered waveform x_j to Paired Content
    draw_arrow(ax, 2.54, 1.68, 3.10, 2.48, color="#2563EB", rad=-0.10)
    # Hilbert A_b, p_b to Local moment, Content, Phase proj
    draw_arrow(ax, 2.54, 0.78, 3.10, 1.48, color="#1D4ED8", rad=-0.06)
    draw_arrow(ax, 2.54, 0.56, 3.10, 0.58, color="#2563EB")
    draw_arrow(ax, 2.54, 0.88, 3.10, 2.30, color="#2563EB", rad=-0.12, ls=":")

    # Stage 2 internal arrows
    draw_arrow(ax, 5.22, 1.48, 5.54, 1.24, color="#1D4ED8")
    draw_arrow(ax, 5.22, 0.64, 5.54, 0.80, color="#1D4ED8")
    draw_arrow(ax, 6.55, 1.56, 6.55, 1.88, color="#1D4ED8", lw=1.35)
    draw_arrow(ax, 5.22, 2.50, 5.54, 2.42, color="#2563EB", lw=1.35)

    # Stage 3 boxes
    draw_box(ax, 8.10, 2.10, 2.10, 0.74, "Token Grid + PEs",
             r"$(C, n_b, P, d)$ + BandPE + XYZ", fc="#FFFFFF", ec="#15803D", subsize=6.7)
    draw_box(ax, 8.10, 1.14, 2.10, 0.78, "6 Two-Axis Blocks",
             "1. Time Attn (RoPE, over $P$)\n2. Joint Attn (over $C \\times n_b$) + FFN",
             fc="#DCFCE7", ec="#15803D", subsize=6.5)
    draw_box(ax, 8.10, 0.30, 2.10, 0.64, "Mean Pool & Head",
             "1.22M params (0 fusion params)", fc="#FFFFFF", ec="#15803D", subsize=6.7)

    draw_arrow(ax, 7.56, 2.42, 8.08, 2.44, color="#15803D", lw=1.35)
    draw_arrow(ax, 9.15, 2.08, 9.15, 1.94, color="#15803D")
    draw_arrow(ax, 9.15, 1.12, 9.15, 0.96, color="#15803D")

    plt.tight_layout(pad=0.2)
    fig.savefig(OUT_DIR / "cfft_architecture.pdf", bbox_inches="tight", dpi=300)
    fig.savefig(OUT_DIR / "cfft_architecture.png", bbox_inches="tight", dpi=200)
    plt.close(fig)


def make_motivation_readout_figure():
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.2, 3.25), gridspec_kw={"width_ratios": [1.08, 1.0]})

    # Panel A: Feature-level linear kappa on TUEV
    # Source: experiments/audits/pac-power-increment-20261123.md & cfc-pac-closure-20261122.md
    labels_a = [
        "Random\n(18D)",
        "AAC\n(12D)",
        "PAC\n(18D)",
        "Power\n(30D)",
        "Power +\nGauss",
        "Power +\nAAC",
        "Power +\nPAC",
        "Power +\nPAC+AAC",
    ]
    vals_a = [-0.0007, 0.229, 0.344, 0.374, 0.374, 0.453, 0.476, 0.492]
    colors_a = ["#94A3B8", "#CBD5E1", "#60A5FA", "#94A3B8", "#CBD5E1", "#F59E0B", "#1D4ED8", "#0F766E"]

    x_a = np.arange(len(labels_a))
    bars_a = ax1.bar(x_a, vals_a, width=0.64, color=colors_a, edgecolor="#1E293B", linewidth=0.6, zorder=3)
    ax1.axhline(0.0, color="#334155", linewidth=0.7, zorder=2)
    ax1.grid(axis="y", linestyle="--", alpha=0.45, color="#94A3B8", zorder=0)
    ax1.set_xticks(x_a)
    ax1.set_xticklabels(labels_a, fontsize=7.5)
    ax1.set_ylabel(r"TUEV test Cohen's $\kappa$", fontsize=8.8)
    ax1.set_ylim(-0.04, 0.56)
    ax1.set_title("(a) Standalone & incremental value of raw PAC (TUEV)", fontsize=9.2, fontweight="bold", pad=8)
    ax1.spines["top"].set_visible(False)
    ax1.spines["right"].set_visible(False)

    for b, v in zip(bars_a, vals_a):
        y_txt = v + 0.012 if v >= 0 else 0.012
        txt = f"{v:.3f}" if v >= 0 else "−0.001"
        ax1.text(b.get_x() + b.get_width() / 2, y_txt, txt, ha="center", va="bottom",
                 fontsize=7.2, fontweight="bold" if v in (0.344, 0.476) else "normal", color="#0F172A")

    # Panel B: TUEV frozen tokenizer PAC readout (seed 2)
    # Source: experiments/audits/pac-token-readout-twoaxis-20261113.json
    pairs = [r"$\delta$–$\beta$", r"$\theta$–$\gamma$", r"$\alpha$–$\gamma$"]
    arms = [
        ("Measured rotation (κ=0.713)", [0.444, 0.257, 0.231], "#1D4ED8"),
        ("Magnitude only (κ=0.662)",    [0.332, 0.220, 0.192], "#60A5FA"),
        ("No rotation (κ=0.699)",       [0.154, 0.059, 0.113], "#F59E0B"),
        ("Own phase (κ=0.601)",         [0.058, 0.000, 0.149], "#94A3B8"),
    ]
    x_b = np.arange(len(pairs))
    width = 0.19
    for idx, (label, vals, col) in enumerate(arms):
        offset = (idx - 1.5) * width
        bars = ax2.bar(x_b + offset, vals, width=width, label=label, color=col,
                       edgecolor="#1E293B", linewidth=0.55, zorder=3)
        for b, v in zip(bars, vals):
            ax2.text(b.get_x() + b.get_width() / 2, v + 0.008, f"{v:.3f}",
                     ha="center", va="bottom", fontsize=5.8,
                     fontweight="bold" if idx == 0 else "normal", color="#0F172A")

    ax2.grid(axis="y", linestyle="--", alpha=0.45, color="#94A3B8", zorder=0)
    ax2.set_xticks(x_b)
    ax2.set_xticklabels(pairs, fontsize=8.8)
    ax2.set_ylabel(r"Frozen token PAC readout (test $R^2$)", fontsize=8.8)
    ax2.set_ylim(0, 0.53)
    ax2.set_title("(b) Rotation raises frozen-token PAC readability (TUEV)", fontsize=9.2, fontweight="bold", pad=8)
    ax2.legend(frameon=True, facecolor="#FFFFFF", edgecolor="#CBD5E1", fontsize=7.0, loc="upper right")
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)

    plt.tight_layout(w_pad=2.0)
    fig.savefig(OUT_DIR / "pac_motivation_readout.pdf", bbox_inches="tight", dpi=300)
    fig.savefig(OUT_DIR / "pac_motivation_readout.png", bbox_inches="tight", dpi=200)
    plt.close(fig)


if __name__ == "__main__":
    make_architecture_figure()
    make_motivation_readout_figure()
    print("Generated figures successfully.")
