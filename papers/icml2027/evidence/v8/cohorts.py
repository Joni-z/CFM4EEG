"""Class profiles and token readouts from existing, public TUEV reports."""

import argparse
import re
from pathlib import Path

import numpy as np
from art import AUDITS, BLUE, INK, LIGHT, PAPER, SLATE, TEAL, VERM, Page, audit, profile
from matplotlib import colors
from matplotlib.patches import Rectangle


def tile(g, x, y, w, h, shade):
    g.fig.add_artist(
        Rectangle(
            (x / g.w, 1 - (y + h) / g.h),
            w / g.w,
            h / g.h,
            transform=g.fig.transFigure,
            lw=0,
            fc=shade,
            zorder=1,
        )
    )


def classes(out):
    """Read across each class, changing denominator only at the marked boundary."""
    data = audit("tuev-source-attribution-20261213")["signal"]
    grid = audit("tuev-mechanism-grid-20261214")["grid"]
    order = ["GPED", "PLED", "SPSW", "EYEM", "ARTF", "BCKG"]
    g = Page(132)
    g.text(121, 7, "MI relative to background", 8.1, ha="center")
    g.text(230, 7, "Gain from adding PAC", 8.1, ha="center")
    g.text(372, 7, "Effective patches per gated unit", 8.1, ha="center")
    g.text(1, 23, "Class")
    g.text(64, 23, "Annots.", 7.2, ha="right")
    pairs = ["delta-beta", "theta-gamma", "alpha-gamma"]
    for i, label in enumerate(["δ–β", "θ–γ", "α–γ"]):
        g.text(85 + i * 35, 23, label, 8.1, ha="center")
    g.text(187, 23, "ΔAUROC   [95% CI]", 7.5)
    g.text(317, 23, "Units", 7.2, ha="right")
    shades = [TEAL, "#91B8B4", "#E1E9E7"]
    for x, col, t in zip((325, 378, 441), shades, ("≥10", "(6, 10)", "≤6")):
        tile(g, x, 19, 9, 7, col)
        g.text(x + 12, 23, t, size=7.35)
    g.text(484, 7, "Sustained", 7.5, TEAL, ha="right")
    g.line(325, 118, 449, 118, SLATE, 0.5)
    for x, label in [(325, "0%"), (387, "50%"), (449, "100%")]:
        g.line(x, 118, x, 120, SLATE, 0.5)
        g.text(x, 126, label, 7, SLATE, ha="center")
    g.text(
        0,
        126,
        "Annots. = test annotations. Each gated unit is one channel in one window.",
        7,
        SLATE,
    )
    g.line(0, 30, 485, 30, color=INK)
    g.line(282, 16, 282, 118, lw=0.55)
    g.line(0, 60, 64, 60, color=LIGHT)
    cmap = colors.LinearSegmentedColormap.from_list(
        "mi", ["#f5f6f7", "#bdd1e3", "#5d8eba", "#173E71"]
    )
    for row, cls in enumerate(order):
        y = 38 + row * 14.6
        g.text(1, y, cls, 7.9, bold=row < 2)
        g.text(62, y, f"{data['n_test'][cls]:,}", 7.5, ha="right")
        for i, key in enumerate(pairs):
            r = data["strength"][key][cls]["ratio"]["value"] if cls != "BCKG" else 1.0
            intensity = min(1, max(0, np.log(r) / np.log(5)))
            x = 85 + i * 35
            tile(g, x - 17, y - 6.8, 34, 13.6, cmap(float(intensity)))
            g.text(
                x, y, f"{r:.2f}", 7.7, "white" if intensity > 0.63 else INK, ha="center"
            )
        if cls != "BCKG":
            est = data["auc"][cls]["increment"]
            lo, hi = est["ci"]
            ci = f"[{lo:.3f}, {hi:.3f}]".replace("0.", ".").replace("-", "−")
            g.text(185, y, f"{est['value']:+.3f}", 7.5, bold=row < 2)
            g.text(219, y, ci, 7.4, SLATE)
        else:
            g.text(226, y, "Reference", 7.4, SLATE, ha="center")
        n = grid["occupancy"]["delta-beta"][cls]["coupled_units"]
        fractions = grid["rule_conditions_post_hoc"]["delta-beta"][cls]["persistence"]
        assert abs(sum(fractions.values()) - 1) < 1e-7
        g.text(316, y, f"{n:,}", 7.45, ha="right")
        x = 325
        for key, shade in zip(("sustained", "intermediate", "brief"), shades):
            width = 124 * fractions[key]
            tile(g, x, y - 4.5, width, 9, shade)
            x += width
        g.text(
            484, y, f"{fractions['sustained']:.1%}", 7.8, TEAL, ha="right", bold=row < 2
        )
    g.save(out, "classes")


def stages():
    source = (AUDITS / "cfc-stage-comparison-20261116.md").read_text()
    text = source.split("## TUEV", 1)[1].split("## CHB-MIT", 1)[0].replace("**", "")
    result = {}
    for model, name in [
        ("CfFT", "Couplet"),
        ("TFM", "TFM-Tok."),
        ("CBraMod", "CBraMod"),
        ("LaBraM", "LaBraM"),
    ]:
        match = re.search(
            rf"^\| {model} \| (\d\.\d+) → (\d\.\d+) \|", text, re.MULTILINE
        )
        result[name] = tuple(map(float, match.groups()))
    return result


def readout(out):
    """All-target differences, one-pair layer readouts and gated error contrasts."""
    g = Page(133)
    g.text(0, 7, "Rotation − identity", 8.1)
    g.text(168, 7, "Frozen representations", 8.1)
    g.text(330, 7, "Rotation − identity by signal group", 8.1)
    g.text(0, 24, "Token ΔR²", 7.4)
    for x, seed in [(91, 0), (133, 2)]:
        g.text(x, 24, f"Seed {seed}", ha="center")
    cmap = colors.LinearSegmentedColormap.from_list(
        "delta", ["#FAFAF6", "#9FCEC4", "#00564F"]
    )
    rows = [
        ("PAC (X001-X003)", "PAC"),
        ("AAC (X004-X005)", "AAC"),
        ("frequency", "Frequency"),
        ("time_domain", "Time domain"),
        ("time_frequency", "Time–freq."),
        ("complexity", "Complexity"),
        ("cross_channel", "Cross-channel"),
    ]
    for col, values in enumerate(profile()):
        for i, (key, label) in enumerate(rows):
            x, y = 91 + col * 42, 38 + i * 14.25
            if col == 0:
                g.text(0, y, label, 7.55, bold=i == 0)
            gain = values[key]["delta"]
            assert 0 < gain < 0.18
            tile(g, x - 20.4, y - 6.55, 40.8, 13.1, cmap(gain / 0.18))
            g.text(
                x,
                y,
                f"{gain:+.3f}",
                7.5,
                "white" if gain > 0.13 else INK,
                ha="center",
                bold=i == 0,
            )
    g.line(0, 30, 154, 30, INK)
    g.text(168, 24, "δ–β PAC   R²", 7.5)
    g.text(193, 126, "Token", 7.5, ha="center")
    g.text(254, 126, "Encoder", 7.5, ha="center")
    yy = lambda v: 117 - 129 * v
    for x in [193, 254]:
        g.line(x, yy(0), x, yy(0.64), LIGHT)
    for i, (name, (token, enc)) in enumerate(stages().items()):
        y1, y2 = yy(token), yy(enc)
        col = (TEAL, SLATE, BLUE, INK)[i]
        dy1 = (4, -4, -1.6, 1.6)[i]
        dy2 = (-2.5, 2.5, 0, 0)[i]
        g.text(188, y1 + dy1, f"{token:.3f}", 7.05, col, ha="right")
        g.line(193, y1, 254, y2, col, 1.55 if i == 0 else 0.95)
        for x, y in [(193, y1), (254, y2)]:
            g.line(x, y, x, y, col, 0, marker="o", markersize=3.7, mec="white", mew=0.4)
        g.text(259, y2 + dy2, f"{enc:.3f}", 7.1, col)
        g.text(283, y2 + dy2, name, 7.2, col, bold=i == 0)
    g.text(331, 24, "PAC   ΔR²", 7.4)
    details = audit("tuev-mechanism-grid-20261214")["grid"]["token_readout_delta_beta"]
    groups = [
        ("T", "Transient"),
        ("unassigned", "Unassigned"),
        ("W", "Waveform"),
        ("uncoupled", "Below gate"),
    ]
    ax = g.axes(385, 32, 98, 83, (-0.035, 0.19), (-0.55, 3.55))
    for t in (0, 0.08, 0.16):
        ax.axvline(t, color=LIGHT if t else SLATE, lw=0.5)
        ax.text(t, -1.05, f"{t:g}", size=7.15, va="center", ha="center")
    for name, y, marker, color, x in [
        ("s0", 0.15, "o", BLUE, 389),
        ("s2", -0.15, "s", VERM, 441),
    ]:
        g.line(x, 24, x, 24, color, 0, marker=marker, markersize=3.8)
        g.text(x + 6, 24, f"Seed {name[1]}", 7.2, color)
        for i, (key, label) in enumerate(groups):
            center = 3 - i
            if name == "s0":
                ax.text(-0.045, center, label, size=7.4, ha="right", va="center")
            d = details[name][key]["delta"]
            lo, hi = d["ci"]
            assert -0.035 < lo <= d["value"] <= hi < 0.19
            ax.plot([lo, hi], [center + y] * 2, lw=1.05, color=color)
            ax.plot(
                d["value"], center + y, marker, ms=4, mew=0.45, mec="white", color=color
            )
    g.save(out, "readout")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, default=PAPER / "figures")
    output = p.parse_args().out
    classes(output)
    readout(output)
