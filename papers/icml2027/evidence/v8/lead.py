"""Figure 1. Link an event to one token, then compare held-out PAC readout.

All placements are in printed points. The last plot reads the cohort audit
independently of the illustrated event. Only the traces are rasterized, as
in the original artwork, to keep the private arrays out of the public PDF.
"""

import numpy as np
from art import Page, plt, profile
from matplotlib.patches import Circle, FancyArrowPatch

WIDTH, HEIGHT = 486, 129
INK, GREY, HAIR = "#19212A", "#4A565F", "#B8C2CB"
SLOW, FAST = "#225C99", "#B5431A"
FONT = {
    "font.family": "STIXGeneral",
    "font.size": 8,
    "mathtext.fontset": "stix",
    "text.color": INK,
}


def label(g, x, y, text, color=INK, ha="center", size=8):
    g.text(x, y, text, size, color, ha)


def signal(g, a, i, j):
    """Same time axis for the bipolar lead and both learned bands."""
    x, width, bottom = 52, 143, 112
    lo, hi = 1.75, 3.0

    def at(t):
        return x + (t - lo) * width / (hi - lo)

    start, end = map(at, a.bounds)
    peak = a.t[a.peak]
    ax = g.axes(x, 13, width, bottom - 13, (lo, hi), (bottom, 13))
    ax.set_rasterized(True)
    ax.axvspan(*a.bounds, color="#F9EDE4", lw=0)
    ax.axvline(peak, ymin=0.14, ymax=0.91, color=GREY, lw=0.54, ls=(0, (1.45, 1.5)))
    slow = 61 - 12 * a.x[i] / abs(a.x[i]).max()
    env = 95 - 13 * a.amp[j] / a.amp[j].max()
    carrier = 95 - 13 * a.x[j] / a.amp[j].max()
    ax.plot(a.t, 29 - a.raw * 0.18, color=INK, lw=0.72)
    ax.plot(a.t, slow, lw=1.02, color=SLOW)
    ax.plot(a.t, carrier, color="#737D85", lw=0.52)
    ax.plot(a.t, env, lw=1.03, color=FAST)
    for series, color in ((slow, SLOW), (env, FAST)):
        ax.plot(peak, series[a.peak], "o", ms=4.0, color=color, mew=0.6, mec="white")
    label(g, at(peak) + 6, 81, f"{peak:.2f} s", FAST, "left", 7.4)

    g.line(start, 11, end, 11, GREY, 0.53)
    for t in (start, end):
        g.line(t, 11, t, 14, GREY, 0.53)
    label(g, (start + end) / 2, 5, f"{1000 * (a.bounds[1] - a.bounds[0]):.0f} ms")
    label(g, 46, 24, "EEG", ha="right")
    label(g, 46, 33, "F4–C4", GREY, "right", 7.4)
    g.line(x + 2, 19, x + 2, 28, INK, 0.73)
    label(g, x + 6, 19, "50 µV", GREY, "left", 7.2)
    for y, name, color, k in [
        (61, "Slow wave", SLOW, i),
        (95, "Fast envelope", FAST, j),
    ]:
        label(g, 46, y - 4.5, name, color, "right")
        label(g, 46, y + 5, f"{a.low[k]:.1f}–{a.high[k]:.1f} Hz", GREY, "right", 7.25)
    g.line(x, bottom, x + width, bottom, GREY, 0.55)
    for t in np.arange(lo, hi + 0.01, 0.25):
        g.line(at(t), bottom, at(t), bottom + 2.2, GREY, 0.52)
        label(g, at(t), bottom + 8.5, f"{t:.2f}" + (" s" if t == hi else ""), size=7.4)


def rotation(g, a, j):
    """Track just one coordinate. Both vectors share the same origin and scale."""
    k = np.argmax(abs(a.q))
    q, h = a.q[k], a.h[k]
    radius = abs(q)
    delta = np.angle(h / q)
    g.line(205, 63, 247, 63, GREY, 0.75)
    for sign in (-1, 1):
        g.line(243, 63 + sign * 1.85, 247, 63, GREY, 0.75)
    label(g, 226, 54, "Align phases", size=8.1)
    label(g, 226, 72, f"{j} slow bands", GREY, size=7.4)

    label(g, 304, 6, "One token coordinate", size=8.1)
    # Use actual coordinates, without reorienting the complex plane.
    ax = g.axes(255, 14, 98, 98, (-2, 2), (-2, 2))
    ax.add_patch(Circle((0, 0), radius, lw=0.72, facecolor="none", edgecolor=HAIR))
    ax.axhline(0, color=HAIR, lw=0.45)
    ax.axvline(0, color=HAIR, lw=0.45)
    ax.text(1.96, -0.15, "Re", color=GREY, size=7, ha="right", va="top")
    ax.text(0.12, 1.93, "Im", color=GREY, size=7, va="top")
    for z, color, fill in ((q, INK, "white"), (h, SLOW, SLOW)):
        ax.plot([0, z.real], [0, z.imag], color=color, lw=1.15)
        ax.plot(z.real, z.imag, "o", mec=color, mew=0.95, ms=4.3, mfc=fill, zorder=5)
    arc = q * np.exp(1j * np.linspace(0, delta, 50))
    ax.plot(arc.real, arc.imag, lw=1.35, color=FAST)
    ax.add_patch(
        FancyArrowPatch(
            (arc[-12].real, arc[-12].imag),
            (arc[-4].real, arc[-4].imag),
            shrinkA=0,
            shrinkB=0,
            color=FAST,
            arrowstyle="-|>",
            mutation_scale=7,
            lw=0.8,
        )
    )
    ax.text(-0.7, 0.19, r"Before $q_k$", ha="center", color=INK, size=7.5)
    ax.text(-1.46, -1.71, r"After $h_k$", va="center", color=SLOW)
    ax.text(-1.28, -0.5, f"{np.degrees(delta):+.0f}°", color=FAST, size=8.1)
    label(g, 304, 120, r"$|q_k|=|h_k|$", size=9)


def readout(g):
    """Separate models, matched within each seed, tested on the whole cohort."""
    x0, x1, top, bottom = 392, 460, 16, 112
    label(g, (x0 + x1) / 2, 7, r"PAC readout (mean clipped $R^2$)", size=8.0)
    g.line(362, 4, 362, 124, HAIR, 0.42)
    for x in (x0, x1):
        g.line(x, top + 2, x, bottom, HAIR, 0.52)
    for seed, estimates, color in zip((0, 2), profile(), (SLOW, GREY)):
        est = estimates["PAC (X001-X003)"]
        identity, rotation = est["b"], est["a"]
        y0, y1 = [bottom - (bottom - top) * val / 0.26 for val in (identity, rotation)]
        g.line(x0, y0, x1, y1, color, 1.02)
        for x, y, value, off, ha in [
            (x0, y0, identity, -5, "right"),
            (x1, y1, rotation, 5, "left"),
        ]:
            g.line(
                x,
                y,
                x,
                y,
                color,
                0,
                marker="o",
                ms=4.3,
                mec=color,
                mfc="white" if x == x0 else color,
                mew=0.93,
            )
            shift = (2 if seed == 0 else -2) if x == x1 else 0
            label(g, x + off, y + shift, f"{value:.3f}", color, ha, 7.5)
        label(
            g,
            (x0 + x1) / 2 + (8 if seed == 0 else -8),
            (y0 + y1) / 2,
            f"Seed {seed}",
            color,
            "left" if seed == 0 else "right",
            7.7,
        )
    label(g, x0, 120, "No rotation")
    label(g, x1, 120, "Rotation")


def compose(event, i, j):
    g = Page(HEIGHT, WIDTH)
    signal(g, event, i, j)
    rotation(g, event, j)
    readout(g)
    return g


def hero(event, out, i, j):
    with plt.rc_context(FONT):
        compose(event, i, j).save(out, "couplet")
