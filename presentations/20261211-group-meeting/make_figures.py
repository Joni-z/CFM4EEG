"""Figures for the 2026-12-11 group-meeting deck.

All numbers come from slide_tables.json (copied from the audited slide tables)
or are written inline with their source noted. Synthetic panels are labeled.
"""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch, Rectangle

HERE = Path(__file__).parent
OUT = HERE / "figures"
OUT.mkdir(exist_ok=True)
T = json.load(open(HERE / "slide_tables.json"))

INK = "#202124"
GRAY = "#9AA0A6"
LIGHT = "#DADCE0"
ACC = "#2F5597"
ACC2 = "#9DB4DC"
NEG = "#C0504D"
plt.rcParams.update({
    "font.family": "Arial", "font.size": 12, "axes.edgecolor": "#5F6368",
    "axes.labelcolor": INK, "xtick.color": INK, "ytick.color": INK,
    "axes.spines.top": False, "axes.spines.right": False,
    "mathtext.fontset": "dejavusans", "savefig.dpi": 220,
    "savefig.bbox": "tight", "savefig.pad_inches": 0.05,
})


def num(s):
    return float(s.replace("−", "-").replace("+", ""))


def save(fig, name):
    fig.savefig(OUT / f"{name}.png", facecolor="white")
    plt.close(fig)


# 1. PAC concept (synthetic signal)
def pac_concept():
    fs = 1000
    t = np.arange(0, 1.0, 1 / fs)
    theta = np.cos(2 * np.pi * 6 * t)
    env = 0.25 + 0.75 * (1 + theta) / 2
    gamma = env * np.cos(2 * np.pi * 45 * t)
    fig = plt.figure(figsize=(10, 3.4))
    gs = fig.add_gridspec(2, 2, width_ratios=[2.3, 1], hspace=0.35, wspace=0.25)
    a1 = fig.add_subplot(gs[0, 0]); a2 = fig.add_subplot(gs[1, 0], sharex=a1)
    a1.plot(t, theta, color=GRAY, lw=2)
    a1.set_ylabel("slow band\n(phase)", rotation=0, ha="right", va="center")
    a2.plot(t, gamma, color=ACC, lw=1)
    a2.plot(t, env, color=INK, lw=1.2, ls="--")
    a2.set_ylabel("fast band\n(amplitude)", rotation=0, ha="right", va="center")
    for a in (a1, a2):
        a.set_yticks([]); a.spines["left"].set_visible(False)
    plt.setp(a1.get_xticklabels(), visible=False)
    a2.set_xlabel("time (s)")
    a3 = fig.add_subplot(gs[:, 1])
    ph = np.angle(np.exp(1j * 2 * np.pi * 6 * t))
    bins = np.linspace(-np.pi, np.pi, 19)
    idx = np.digitize(ph, bins) - 1
    amp = np.array([env[idx == k].mean() for k in range(18)])
    amp = amp / amp.sum()
    centers = (bins[:-1] + bins[1:]) / 2
    a3.bar(np.degrees(centers), amp, width=18, color=ACC, edgecolor="white")
    a3.set_xticks([-180, 0, 180]); a3.set_yticks([])
    a3.spines["left"].set_visible(False)
    a3.set_xlabel("slow-band phase (deg)")
    a3.set_title("fast amplitude by slow phase", fontsize=12, color=INK)
    save(fig, "01_pac_concept")


# 2. Tang et al. erase grid: family X is top in 6 of 15 cells
def tang_grid():
    models = ["CSBrain", "CBraMod", "LaBraM"]
    tasks = ["MDD", "Sleep", "Siena", "TUSL", "Stress"]
    top = {("CBraMod", "Siena"), ("CBraMod", "TUSL"), ("LaBraM", "MDD"),
           ("LaBraM", "Siena"), ("LaBraM", "TUSL"), ("LaBraM", "Stress")}
    fig, ax = plt.subplots(figsize=(7.2, 2.8))
    for r, m in enumerate(models):
        for c, k in enumerate(tasks):
            on = (m, k) in top
            ax.add_patch(Rectangle((c + 0.05, 2 - r + 0.05), 0.9, 0.9,
                                   color=ACC if on else "#F1F3F4"))
            if on:
                ax.text(c + 0.5, 2 - r + 0.5, "CFC", color="white", ha="center",
                        va="center", fontsize=12, fontweight="bold")
    ax.set_xlim(0, 5); ax.set_ylim(0, 3)
    ax.set_xticks(np.arange(5) + 0.5, tasks)
    ax.set_yticks(np.arange(3) + 0.5, models[::-1])
    ax.tick_params(length=0)
    for s in ax.spines.values():
        s.set_visible(False)
    ax.xaxis.tick_top()
    ax.set_aspect("equal")
    save(fig, "02_tang_grid")


def box(ax, x, y, w, h, text, fc="#F1F3F4", ec="none", color=INK, fs=11, bold=False):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.08",
                                fc=fc, ec=ec, lw=1.2))
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=fs,
            color=color, fontweight="bold" if bold else "normal")


def arrow(ax, x0, y0, x1, y1, color="#5F6368"):
    ax.add_patch(FancyArrowPatch((x0, y0), (x1, y1), arrowstyle="-|>", mutation_scale=12,
                                 color=color, lw=1.2))


# 3. Tokenizer comparison
def tokenizers():
    fig, ax = plt.subplots(figsize=(10, 3.3))
    ax.set_xlim(0, 10); ax.set_ylim(0, 3.3); ax.axis("off")
    ax.text(0, 3.05, "Existing tokenizers", fontsize=12, color=GRAY, fontweight="bold")
    y = 2.1
    box(ax, 0.0, y, 1.3, 0.6, "EEG patch")
    arrow(ax, 1.35, y + 0.3, 1.85, y + 0.3)
    box(ax, 1.9, y, 3.5, 0.6, "spectrum or linear patch embedding")
    arrow(ax, 5.45, y + 0.3, 5.95, y + 0.3)
    box(ax, 6.0, y, 1.1, 0.6, "token")
    ax.text(7.35, y + 0.3, "coupling left to the encoder", va="center", fontsize=11, color=GRAY)
    ax.text(0, 1.45, "CfFT", fontsize=12, color=ACC, fontweight="bold")
    y = 0.45
    xs = [(0.0, 1.3, "EEG"), (1.75, 1.5, "16 Sinc bands"), (3.7, 1.7, "phase  $p_i$\nenvelope  $A_j$"),
          (5.85, 1.75, "local PAC\n$Z_{ij}$ per 0.25 s"), (8.05, 1.95, "rotate envelope +\nwaveform content")]
    for k, (x, w, s) in enumerate(xs):
        box(ax, x, y, w, 0.8, s, fc="#E8EEF7" if k >= 3 else "#F1F3F4",
            color=ACC if k >= 3 else INK, bold=k >= 3)
        if k:
            px, pw, _ = xs[k - 1]
            arrow(ax, px + pw + 0.04, y + 0.4, x - 0.04, y + 0.4)
    save(fig, "03_tokenizers")


# 4. Why PAC: feature-level kappa on TUEV
def why_pac():
    rows = T["s_why_tab"][1:]
    labels = [r[0] for r in rows][::-1]
    vals = [num(r[1]) for r in rows][::-1]
    cols = [ACC if "PAC" in l else (ACC2 if "AAC" in l else GRAY) for l in labels]
    fig, ax = plt.subplots(figsize=(7.5, 3.3))
    ax.barh(labels, vals, color=cols, height=0.62)
    for i, v in enumerate(vals):
        ax.text(max(v, 0) + 0.008, i, f"{v:.3f}", va="center", fontsize=11)
    ax.set_xlim(-0.02, 0.56); ax.set_xlabel("TUEV test Cohen's κ")
    ax.axvline(0, color="#5F6368", lw=0.8)
    ax.tick_params(axis="y", length=0); ax.spines["left"].set_visible(False)
    save(fig, "04_why_pac")


# 6. Algorithm box
def algorithm():
    fig, ax = plt.subplots(figsize=(10, 3.6))
    ax.axis("off"); ax.set_xlim(0, 10); ax.set_ylim(0, 3.6)
    ax.add_patch(Rectangle((0, 0), 6.55, 3.6, fc="white", ec="#5F6368", lw=1))
    ax.text(0.15, 3.32, "Algorithm  CfFT token for band $j$, patch $p$ (0.25 s)", fontsize=12, fontweight="bold", va="center")
    ax.plot([0, 6.55], [3.08, 3.08], color="#5F6368", lw=0.8)
    lines = [
        r"1  $z_b = \mathrm{Hilbert}(x_b)$,   $A_b=|z_b|$,   $p_b=z_b/|z_b|$",
        r"2  $Z_{ij}=\frac{1}{c\,L}\sum_{t\in p}\,(A_j(t)-\bar A_j)\,p_i(t)$,   $i<j$",
        r"3  $\alpha_{ij}=|Z_{ij}|\,/\,\sum_{i'<j}|Z_{i'j}|$,   $\eta_{ij}=Z_{ij}^{*}/|Z_{ij}|$",
        r"4  $\mathbf{u}_j=\sum_{i<j}\alpha_{ij}\,\eta_{ij}\,\mathbf{p}_i$",
        r"5  $\mathbf{q}_j=\mathbf{a}_j+i\,\mathbf{w}_j$   (envelope, waveform)",
        r"6  $\mathbf{h}_j=\mathbf{q}_j\odot\mathbf{u}_j/|\mathbf{u}_j|$  $\rightarrow$  token $[\mathrm{Re}\,\mathbf{h}_j,\ \mathrm{Im}\,\mathbf{h}_j]$",
    ]
    for k, s in enumerate(lines):
        ax.text(0.2, 2.78 - k * 0.5, s, fontsize=12.5, va="center", color=INK)
    # rotation sketch
    cx, cy, r = 8.3, 1.75, 1.25
    ax.add_patch(plt.Circle((cx, cy), r, fill=False, ec=LIGHT, lw=1))
    ax.plot([cx - r - 0.2, cx + r + 0.2], [cy, cy], color=LIGHT, lw=0.8)
    ax.plot([cx, cx], [cy - r - 0.2, cy + r + 0.2], color=LIGHT, lw=0.8)
    a0, a1 = np.radians(20), np.radians(95)
    arrow(ax, cx, cy, cx + r * np.cos(a0), cy + r * np.sin(a0), color=GRAY)
    arrow(ax, cx, cy, cx + r * np.cos(a1), cy + r * np.sin(a1), color=ACC)
    th = np.linspace(a0, a1, 40)
    ax.plot(cx + 0.55 * np.cos(th), cy + 0.55 * np.sin(th), color=ACC, lw=1.2)
    ax.text(cx + r * np.cos(a0) + 0.08, cy + r * np.sin(a0), r"$q_{jk}$", color=GRAY, fontsize=13, va="center")
    ax.text(cx + r * np.cos(a1) - 0.05, cy + r * np.sin(a1) + 0.18, r"$h_{jk}$", color=ACC, fontsize=13, ha="center")
    ax.text(cx + 0.12, cy + 0.68, r"$\arg u_{jk}$", color=ACC, fontsize=12)
    ax.text(cx + r + 0.25, cy - 0.12, "Re", fontsize=10, color=GRAY)
    ax.text(cx + 0.06, cy + r + 0.22, "Im", fontsize=10, color=GRAY)
    ax.text(cx, 0.05, "norm-preserving rotation, no fusion parameters", ha="center", fontsize=11, color=INK)
    save(fig, "06_algorithm")


# 7. Two-axis encoder
def encoder():
    fig, ax = plt.subplots(figsize=(10, 3.4))
    ax.axis("off"); ax.set_xlim(0, 10); ax.set_ylim(0, 3.4)
    rows, colsn = 8, 10
    x0, y0, cw, ch = 0.4, 0.35, 0.26, 0.3
    for r in range(rows):
        for c in range(colsn):
            fc = "#F1F3F4"
            if r == 5:
                fc = ACC2
            if c == 6:
                fc = "#E8EEF7" if r != 5 else ACC
            ax.add_patch(Rectangle((x0 + c * cw, y0 + r * ch), cw * 0.92, ch * 0.88, fc=fc, ec="none"))
    ax.annotate("", (x0 + colsn * cw + 0.05, y0 - 0.15), (x0, y0 - 0.15),
                arrowprops=dict(arrowstyle="-|>", color="#5F6368"))
    ax.text(x0 + colsn * cw / 2, y0 - 0.33, "patches  P = 20", ha="center", fontsize=11)
    ax.annotate("", (x0 - 0.15, y0 + rows * ch + 0.05), (x0 - 0.15, y0),
                arrowprops=dict(arrowstyle="-|>", color="#5F6368"))
    ax.text(x0 - 0.3, y0 + rows * ch / 2, "electrodes × bands\n16 × 16", ha="right", va="center", fontsize=11, rotation=90)
    ax.text(x0 + colsn * cw + 0.15, y0 + 5 * ch + ch / 2, "time attention", color=ACC, va="center", fontsize=11)
    ax.text(x0 + 6 * cw + cw / 2, y0 + rows * ch + 0.12, "electrode × band attention", color=ACC, ha="center", fontsize=11)
    bx = 5.6
    blocks = ["temporal attention (RoPE)", "joint electrode × band attention", "feed-forward"]
    ax.add_patch(Rectangle((bx - 0.15, 0.95), 3.3, 1.95, fc="none", ec="#5F6368", lw=1, ls="--"))
    ax.text(bx + 3.25, 2.75, "× 6", fontsize=13, fontweight="bold", color=INK)
    for k, s in enumerate(blocks):
        box(ax, bx, 2.3 - k * 0.6, 3.0, 0.45, s, fc="#E8EEF7" if k < 2 else "#F1F3F4", color=INK)
    box(ax, bx, 0.2, 3.0, 0.5, "mean pool → classifier", fc="#F1F3F4")
    arrow(ax, bx + 1.5, 0.93, bx + 1.5, 0.74)
    ax.text(bx + 3.55, 0.45, "d = 128, 4 heads\n1.22M parameters", fontsize=11, color=INK, va="center")
    save(fig, "07_encoder")


# 8. Benchmark: parameters vs kappa
def bench():
    rows = T["s_bench_tab"][1:]
    names = ["BIOT", "EEGPT", "TFM-Tokenizer", "LaBraM-Base", "CBraMod", "REVE-Base", "CSBrain", "CfFT"]
    params = [3.2, 25, 1.9, 5.8, 4.0, 69, 4.9, 1.22]
    fig, axes = plt.subplots(1, 2, figsize=(10, 3.5))
    for ax, col, lab in [(axes[0], 1, "TUEV κ"), (axes[1], 3, "ISRUC κ")]:
        for n, p, r in zip(names, params, rows):
            if r[col] in ("—", ""):
                continue
            v = num(r[col]); ours = n == "CfFT"
            ax.scatter(p, v, s=110 if ours else 55, color=ACC if ours else GRAY,
                       marker="*" if ours else "o", zorder=3)
            dx = 1.12
            off, ha = (dx, 0.0015 if n == "CSBrain" else 0), "left"
            if n == "CBraMod":
                off, ha = (0.85, 0), "right"
            ax.text(p * off[0], v + off[1], n, fontsize=10.5 if not ours else 11.5, va="center", ha=ha,
                    color=ACC if ours else INK, fontweight="bold" if ours else "normal")
        ax.set_xscale("log"); ax.set_xlabel("parameters (M, log scale)"); ax.set_ylabel(lab)
        ax.set_xticks([1, 3, 10, 30, 100], ["1", "3", "10", "30", "100"])
        ax.set_xlim(0.8, 250)
    axes[0].set_ylim(0.5, 0.73); axes[1].set_ylim(0.71, 0.775)
    fig.tight_layout(w_pad=3)
    save(fig, "08_bench")


# 9. Token-level readout, rotation vs none
def readtok():
    t = T["s_readtok_tab"]
    groups = [("TUEV", 1), ("CHB-MIT, seed 0", 3), ("CHB-MIT, seed 2", 5)]
    pairs = ["δ–β", "θ–γ", "α–γ"]
    fig, axes = plt.subplots(1, 3, figsize=(10, 3.2), sharey=True)
    x = np.arange(3); w = 0.36
    for ax, (g, r) in zip(axes, groups):
        rot = [num(v) for v in t[r][2:]]; nor = [num(v) for v in t[r + 1][2:]]
        ax.bar(x - w / 2, nor, w, color=LIGHT, label="no rotation")
        ax.bar(x + w / 2, rot, w, color=ACC, label="rotation")
        for i in range(3):
            ax.text(x[i] - w / 2, nor[i] + 0.006, f"{nor[i]:.2f}", ha="center", fontsize=9, color="#5F6368")
            ax.text(x[i] + w / 2, rot[i] + 0.006, f"{rot[i]:.2f}", ha="center", fontsize=9, color=ACC)
        ax.set_xticks(x, pairs); ax.set_title(g, fontsize=12)
        ax.tick_params(axis="x", length=0)
    axes[0].set_ylabel("frozen-token PAC readout R²")
    axes[0].legend(frameon=False, fontsize=10.5, loc="upper right")
    fig.tight_layout()
    save(fig, "09_readtok")


# 10. Encoder-level readout across 7 TUEV checkpoints
def readenc():
    rows = T["s_readenc_tab"][1:]
    labels = [r[0] for r in rows][::-1]
    fig, ax = plt.subplots(figsize=(9, 3.6))
    marks = [("δ–β", "o"), ("θ–γ", "s"), ("α–γ", "^")]
    for k, (p, m) in enumerate(marks):
        vals = [num(r[k + 1]) for r in rows][::-1]
        for i, v in enumerate(vals):
            ours = labels[i].startswith("CfFT")
            ax.scatter(v, i, marker=m, s=60, color=ACC if ours else GRAY,
                       label=p if i == 0 else None, zorder=3)
    for i, l in enumerate(labels):
        ax.axhline(i, color="#F1F3F4", lw=6, zorder=0)
    ax.set_yticks(range(len(labels)), labels)
    for tl in ax.get_yticklabels():
        if tl.get_text().startswith("CfFT"):
            tl.set_color(ACC); tl.set_fontweight("bold")
    ax.set_xlabel("encoder PAC readout R² (TUEV test)")
    ax.tick_params(axis="y", length=0); ax.spines["left"].set_visible(False)
    leg = ax.legend(frameon=False, loc="lower right", fontsize=10.5)
    for h in leg.legend_handles:
        h.set_color(INK)
    ax.set_xlim(0.1, 0.65)
    save(fig, "10_readenc")


# 11. Clinical effect of rotation
def rotclin():
    rows = T["s_rotclin_tab"][1:]
    labels = [r[0] for r in rows][::-1]
    d = [num(r[3]) for r in rows][::-1]
    fig, axes = plt.subplots(1, 2, figsize=(10, 3.4), gridspec_kw={"width_ratios": [1.6, 1]})
    ax = axes[0]
    ax.barh(labels, d, color=[ACC if v > 0 else NEG for v in d], height=0.6)
    ax.axvline(0, color="#5F6368", lw=0.8)
    for i, v in enumerate(d):
        ax.text(v + (0.003 if v > 0 else -0.003), i, f"{v:+.3f}", va="center",
                ha="left" if v > 0 else "right", fontsize=10.5)
    ax.set_xlim(-0.09, 0.1); ax.set_title("CfFT, two-axis encoder", fontsize=12)
    ax.set_xlabel("rotation − no rotation")
    ax.tick_params(axis="y", length=0); ax.spines["left"].set_visible(False)
    ax = axes[1]
    # BIOT host, means over three seeds (host-transfer-audit-20261204.md)
    bl = ["CHB-MIT PR-AUC", "IIIC κ", "TUEV κ"]; bd = [-0.164, 0.118, 0.201]
    ax.barh(bl, bd, color=[ACC if v > 0 else NEG for v in bd], height=0.5)
    ax.axvline(0, color="#5F6368", lw=0.8)
    for i, v in enumerate(bd):
        ax.text(v + (0.008 if v > 0 else -0.008), i, f"{v:+.3f}", va="center",
                ha="left" if v > 0 else "right", fontsize=10.5)
    ax.set_xlim(-0.34, 0.3); ax.set_title("Frontend inside BIOT", fontsize=12)
    ax.set_xlabel("rotation − no rotation")
    ax.tick_params(axis="y", length=0); ax.spines["left"].set_visible(False)
    fig.tight_layout(w_pad=2.5)
    save(fig, "11_rotclin")


# 12. Injection design study
def inject():
    rows = T["s_inject_tab"][1:]
    labels = [r[0] for r in rows]
    k = [num(r[1]) for r in rows]; b = [num(r[2]) for r in rows]
    x = np.arange(len(labels)); w = 0.36
    fig, ax = plt.subplots(figsize=(8.5, 3.4))
    ax.bar(x - w / 2, k, w, color=[ACC if i == 3 else GRAY for i in x], label="κ")
    ax.bar(x + w / 2, b, w, color=[ACC2 if i == 3 else LIGHT for i in x], label="balanced acc.")
    for i in x:
        ax.text(i - w / 2, k[i] + 0.004, f"{k[i]:.3f}", ha="center", fontsize=10)
        ax.text(i + w / 2, b[i] + 0.004, f"{b[i]:.3f}", ha="center", fontsize=10)
    ax.set_xticks(x, ["no coupling", "AAC rotation", "PAC rotation", "PAC coefficients\nadded"])
    ax.set_ylim(0.5, 0.73); ax.tick_params(axis="x", length=0)
    ax.set_ylabel("TUEV test")
    ax.legend(frameon=False, ncol=2, loc="upper left", fontsize=10.5)
    save(fig, "12_inject")


# 13. Feature-profile readout: what rotation adds and what it leaves alone
def feature_profile():
    # feature_profile_tables.json holds the group tables of the two compare.json
    # files of experiments/audits/feature-profile-tuev-20261213.md.
    table = json.load(open(HERE / "feature_profile_tables.json"))
    names = {"PAC (X001-X003)": "PAC", "AAC (X004-X005)": "AAC", "frequency": "frequency",
             "time_domain": "time\ndomain", "time_frequency": "time–\nfrequency",
             "complexity": "complexity", "cross_channel": "cross-\nchannel"}
    fig, ax = plt.subplots(figsize=(9.5, 3.8))
    x = np.arange(len(names))
    for seed, offset, color in (("s0", -0.14, ACC), ("s2", 0.14, ACC2)):
        groups = table["seeds"][seed]["tokenizer"]
        delta = np.array([groups[g]["delta"] for g in names])
        low = np.array([groups[g]["ci"][0] for g in names])
        high = np.array([groups[g]["ci"][1] for g in names])
        ax.errorbar(x + offset, delta, yerr=[delta - low, high - delta], fmt="o", color=color, ms=7,
                    lw=1.8, capsize=3.5, label=f"seed {seed[1:]}")
    ax.axhline(0, color="#5F6368", lw=0.8)
    ax.axhline(-table["margin"], color=NEG, lw=1.1, ls="--")
    ax.text(len(names) - 0.45, -table["margin"], f"−{table['margin']:.2f} margin", color=NEG, fontsize=10.5,
            va="bottom", ha="right")
    ax.axvline(1.5, color=LIGHT, lw=0.8)
    ax.set_xticks(x, list(names.values()))
    ax.tick_params(axis="x", length=0)
    ax.set_xlim(-0.5, len(names) - 0.5)
    ax.set_ylabel("ΔR², rotation − no rotation\n(tokenizer, 95% CI)")
    ax.legend(frameon=False, ncol=2, loc="upper right", fontsize=10.5)
    save(fig, "13_feature_profile")


# 14. Source map: PAC in the signal, in the tokens and in use, per TUEV class
def source_map():
    # Read from the committed audit JSON (experiments/audits/tuev-source-attribution-20261213.json).
    audit = json.load(open(HERE.parents[1] / "experiments/audits/tuev-source-attribution-20261213.json"))
    order = ["SPSW", "GPED", "PLED", "BCKG", "EYEM", "ARTF"]
    source = {c: s for s, members in audit["sources"].items() for c in members}
    color = {"pathological": NEG, "normal": GRAY, "non-brain": ACC}
    y = {c: i for i, c in enumerate(order[::-1])}
    fig, axes = plt.subplots(1, 3, figsize=(12.5, 3.9), sharey=True)

    def bar(ax, c, value, dy=0.0, marker="o", filled=True):
        ax.errorbar(value["value"], y[c] + dy, xerr=[[value["value"] - value["ci"][0]], [value["ci"][1] - value["value"]]],
                    fmt=marker, ms=6.5, lw=1.6, capsize=3, color=color[source[c]],
                    mfc=color[source[c]] if filled else "white")

    ax = axes[0]
    for c in order:
        if c == "BCKG":
            ax.plot(1, y[c], "o", ms=6.5, color=color["normal"])
            continue
        bar(ax, c, audit["signal"]["strength"]["delta-beta"][c]["ratio"], 0.14)
        bar(ax, c, audit["signal"]["strength"]["theta-gamma"][c]["ratio"], -0.14, filled=False)
    ax.axvline(1, color="#5F6368", lw=0.8)
    ax.set_xscale("log")
    ax.set_xticks([1, 2, 4], ["1", "2", "4"]); ax.minorticks_off()
    ax.set_xlabel("PAC in the signal\n(median Tort MI ÷ background)")
    ax.plot([], [], "o", color=INK, label="δ→β"); ax.plot([], [], "o", color=INK, mfc="white", label="θ→γ")
    ax.legend(frameon=False, fontsize=10, loc="lower center", bbox_to_anchor=(0.5, 1.0), ncol=2, handletextpad=0.2)

    ax = axes[1]
    for seed, marker, dy in (("s0", "o", 0.2), ("s2", "s", -0.2)):
        for c in order:
            row = audit["token"][seed]["tokenizer"][c]
            bar(ax, c, row["rotation"], dy + 0.07, marker)
            bar(ax, c, row["identity"], dy - 0.07, marker, filled=False)
    ax.set_xlabel("PAC readable from tokens\n(readout R², tokenizer)")
    ax.plot([], [], "o", color=INK, label="rotation"); ax.plot([], [], "o", color=INK, mfc="white", label="no rotation")
    ax.legend(frameon=False, fontsize=10, loc="lower center", bbox_to_anchor=(0.5, 1.0), ncol=2, handletextpad=0.2)

    ax = axes[2]
    for seed, marker, dy in (("s0", "o", 0.14), ("s2", "s", -0.14)):
        for c in order:
            bar(ax, c, audit["use"][seed]["classes"][c]["recall"]["real_minus_shuffled"], dy, marker)
    ax.axvline(0, color="#5F6368", lw=0.8)
    ax.set_xlabel("PAC in use\n(recall, real − shuffled coupling)")
    ax.plot([], [], "o", color=INK, label="seed 0"); ax.plot([], [], "s", color=INK, label="seed 2")
    ax.legend(frameon=False, fontsize=10, loc="lower center", bbox_to_anchor=(0.5, 1.0), ncol=2, handletextpad=0.2)

    axes[0].set_yticks(list(y.values()), list(y.keys()))
    for label in axes[0].get_yticklabels():
        label.set_color(color[source[label.get_text()]])
    for ax in axes:
        ax.tick_params(axis="y", length=0)
        for edge in (1.5, 2.5):
            ax.axhline(edge, color=LIGHT, lw=0.8)
    for name, at in (("pathological", 4), ("normal", 2), ("non-brain", 0.5)):
        axes[0].text(-0.3, at, name, transform=axes[0].get_yaxis_transform(), rotation=90, ha="center", va="center",
                     fontsize=10.5, color=color[name])
    fig.tight_layout(w_pad=1.5)
    save(fig, "14_source_map")


def mechanism_grid():
    # Read from the committed audit JSON (experiments/audits/tuev-mechanism-grid-20261214.json); delta-beta pair.
    audit = json.load(open(HERE.parents[1] / "experiments/audits/tuev-mechanism-grid-20261214.json"))
    grid = audit["grid"]
    rows = [("N", "nested"), ("W", "waveform"), ("T", "transient"), ("unassigned", "none of\nthe three")]
    sources = ["pathological", "normal", "non-brain"]
    color = {"pathological": NEG, "normal": GRAY, "non-brain": ACC}
    pair = "delta-beta"
    fig, axes = plt.subplots(1, 3, figsize=(12.5, 3.9), gridspec_kw=dict(width_ratios=[1, 1, 1.15]))

    def cells(ax, get, title, vmax):
        values = np.array([[get(r, s)["value"] for s in sources] for r, _ in rows])
        ax.imshow(values, cmap="Blues", vmin=0, vmax=vmax, aspect="auto")
        for i, (r, _) in enumerate(rows):
            for j, s in enumerate(sources):
                v = get(r, s)
                dark = v["value"] > 0.6 * vmax
                ax.text(j, i - 0.1, f"{100 * v['value']:.0f}%", ha="center", va="center", fontsize=15,
                        color="white" if dark else INK)
                ax.text(j, i + 0.26, f"{100 * v['ci'][0]:.0f}–{100 * v['ci'][1]:.0f}", ha="center", va="center",
                        fontsize=9.5, color="white" if dark else "#5F6368")
        ax.set_xticks(range(3), sources); ax.set_yticks(range(len(rows)), [name for _, name in rows])
        ax.axhline(2.5, color="white", lw=3)
        for label in ax.get_xticklabels():
            label.set_color(color[label.get_text()])
        ax.tick_params(length=0)
        for spine in ax.spines.values():
            spine.set_visible(False)
        ax.set_title(title, fontsize=12, color=INK)

    cells(axes[0], lambda r, s: grid["occupancy"][pair][s]["rows"][r],
          "Share of each source's\ncoupled δ→β units", 0.85)
    cells(axes[1], lambda r, s: grid["pac_share"][pair][s]["of_test_total"][r],
          "Share of all δ→β PAC\n(Tort MI) on the test set", 0.3)

    ax = axes[2]
    targets = [("pathological", NEG), ("non-brain", ACC)]
    names = [("all-windows", "all windows")] + [(r, name) for r, name in rows] + [("uncoupled", "no coupled\nchannel")]
    for t, (target, c) in enumerate(targets):
        for i, (r, _) in enumerate(names):
            entry = grid["label_information"][pair]["auc"][target][r]
            if not entry["reported"]:
                if t == 0:
                    ax.text(0.52, len(names) - 1 - i, "too few windows", fontsize=9.5, color=GRAY, va="center")
                continue
            v = entry["auc"]
            ax.errorbar(v["value"], len(names) - 1 - i + (0.14 if t == 0 else -0.14),
                        xerr=[[v["value"] - v["ci"][0]], [v["ci"][1] - v["value"]]], fmt="o", ms=6.5, lw=1.6,
                        capsize=3, color=c, label=target if i == 0 else None)
    ax.axvline(0.5, color="#5F6368", lw=0.8)
    ax.axhline(len(names) - 1.5, color=LIGHT, lw=0.8)
    ax.set_yticks(range(len(names)), [name for _, name in names][::-1])
    ax.tick_params(axis="y", length=0)
    ax.set_xlabel("PAC label information within the row\n(AUC against background, cross-fitted)")
    ax.legend(frameon=False, fontsize=10, loc="lower center", bbox_to_anchor=(0.5, 1.0), ncol=2, handletextpad=0.2)
    fig.tight_layout(w_pad=1.5)
    save(fig, "15_mechanism_grid")


if __name__ == "__main__":
    pac_concept(); tang_grid(); tokenizers(); why_pac(); algorithm(); encoder()
    bench(); readtok(); readenc(); rotclin(); inject(); feature_profile(); source_map(); mechanism_grid()
