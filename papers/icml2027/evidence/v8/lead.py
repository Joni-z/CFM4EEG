"""Two-row figure template for the paper, measured in printed points.

The upper row pairs a recording with a detail view. The lower row places
the operator, its output and the test-set comparison on separate axes.
"""

import numpy as np
from art import Page, plt, profile
from matplotlib.patches import Circle, FancyArrowPatch

WIDTH, HEIGHT = 486, 175
BLACK, GREY, HAIR = "#16191D", "#4B5057", "#AEB4B9"
SLOW, FAST = "#285B8C", "#B34926"
SHADE = "#F7E9E1"
FONT = {
    "font.family": ["Arial", "DejaVu Sans"],
    "font.size": 6.7,
    "mathtext.fontset": "stix",
    "text.color": BLACK,
}
LETTER, TITLE, LABEL, TICK = 8.4, 7.0, 6.7, 6.4
# (left edge, right edge, top, panel letter, heading)
PANELS = (
    (1, 226, 5, "a", "Spike or sharp wave"),
    (245, 484, 5, "", "Learned frequency bands"),
    (1, 114, 94, "b", "Local moment"),
    (132, 326, 94, "c", "Token rotation"),
    (344, 484, 94, "d", "PAC readout"),
)


def label(g, x, y, text, color=BLACK, align="left", size=LABEL, bold=False):
    g.text(x, y, text, size, color, align, bold)


def frame():
    page = Page(HEIGHT, WIDTH)
    for left, right, y, letter, title in PANELS:
        if letter:
            label(page, left, y - 0.4, letter, size=LETTER, bold=True)
        label(page, left + (11 if letter else 0), y, title, size=TITLE)
    page.line(1, 85, 484, 85, "#A5A9AD", 0.38)
    for x in (123, 335):
        page.line(x, 94, x, 172, "#B7BABD", 0.4)
    return page


def ticks(g, x, width, y, positions, values):
    g.line(x, y, x + width, y, BLACK, 0.45)
    for u, val in zip(positions, values):
        pos = x + width * u
        g.line(pos, y, pos, y + 2, BLACK, 0.45)
        label(g, pos, y + 7, val, align="center", size=TICK)


def raw(g, a):
    """The waveform and the sequence of local magnitudes share the same x scale."""
    label(g, 225, 5, "TUEV, F4–C4", GREY, "right")
    x, width = 30, 191
    ax = g.axes(x, 15, width, 55, (0, 5), (0, 55))
    ax.axvspan(1.75, 3, color="#F0F2F4", lw=0)
    ax.axvspan(*a.bounds, color=SHADE, lw=0)
    ax.plot(a.t, 37 + a.raw * 0.18, color=BLACK, lw=0.63, rasterized=True)
    g.line(25, 29, 25, 38, BLACK, 0.65)
    label(g, 21, 33.5, "50 µV", align="right", size=TICK)
    y = 1000 * abs(a.z)
    step = a.bounds[1] - a.bounds[0]
    for j, value in enumerate(y):
        ax.bar(
            (j + 0.5) * step,
            4.4 * value,
            0.84 * step,
            color=FAST if j == a.p else "#77848F",
            lw=0,
        )
    ax.text(
        a.bounds[1] + 0.08,
        y[a.p] * 4.4,
        f"{y[a.p]:.2f}",
        color=FAST,
        va="center",
        size=TICK,
    )
    label(g, 13, 57, r"$|Z|$", align="center", size=7.6)
    label(g, 13, 65, "×10⁻³", align="center", size=TICK)
    ticks(g, x, width, 70, np.linspace(0, 1, 6), ["0", "1", "2", "3", "4", "5 s"])
    g.line(x + 1.75 * width / 5, 15, x + 3 * width / 5, 15, GREY, 0.55)
    for t in (1.75, 3):
        pos = x + t * width / 5
        g.line(pos, 15, pos, 18, GREY, 0.55)


def zoom(g, a, i, j):
    label(g, 483, 5, "1.75–3.00 s", GREY, "right")
    g.line(229, 40, 243, 40, BLACK, 0.52)
    for sign in (-1, 1):
        g.line(240, 40 + sign * 1.5, 243, 40, BLACK, 0.52)
    x, width = 303, 173
    ax = g.axes(x, 15, width, 55, (1.75, 3), (0, 55))
    ax.set_rasterized(True)
    ax.axvspan(*a.bounds, color=SHADE, lw=0)
    ax.axvline(a.t[a.peak], color=GREY, lw=0.55, ls=(0, (1.3, 1.5)))
    ax.axhline(41, lw=0.34, color=HAIR)
    ax.axhline(13, lw=0.34, color=HAIR)
    slow = 41 + 11.3 * a.x[i] / abs(a.x[i]).max()
    carrier = 13 + 11.7 * a.x[j] / a.amp[j].max()
    envelope = 13 + 11.7 * a.amp[j] / a.amp[j].max()
    ax.plot(a.t, slow, lw=0.94, color=SLOW)
    ax.plot(a.t, carrier, color=GREY, lw=0.51)
    ax.plot(a.t, envelope, color=FAST, lw=1.0)
    for series, color in ((slow, SLOW), (envelope, FAST)):
        ax.plot(
            a.t[a.peak], series[a.peak], "o", ms=3.6, color=color, mew=0.5, mec="white"
        )
    label(g, 297, 25, "Slow wave", SLOW, "right")
    label(g, 297, 34, "3.1–4.3 Hz", GREY, "right", TICK)
    label(g, 297, 53, "Fast envelope", FAST, "right")
    label(g, 297, 62, "20.3–27.7 Hz", GREY, "right", TICK)
    ticks(
        g,
        x,
        width,
        70,
        np.linspace(0, 1, 6),
        ["1.75", "2.00", "2.25", "2.50", "2.75", "3.00 s"],
    )


def moment(g, a):
    label(g, 113, 94, "250 ms", GREY, "right", TICK)
    path = 1000 * a.path
    # Equal display scales preserve the measured angle.
    ax = g.axes(1, 104, 113, 69, (-2.3, 6.74), (-4.17, 1.35))
    ax.plot([-2.12, 5.2], [0, 0], lw=0.45, color=GREY)
    ax.plot([0, 0], [-4.1, 1.21], lw=0.45, color=GREY)
    ax.text(5.48, 0, "Re", size=TICK, va="center")
    ax.text(0.24, 0.91, "Im", size=TICK, va="center")
    ax.plot(path.real, path.imag, color=SLOW, lw=0.79)
    ax.plot(path.real[::5], path.imag[::5], "o", color=SLOW, ms=1.9)
    theta = np.angle(path[-1])
    arc = 1.81 * np.exp(1j * np.linspace(0, theta, 32))
    ax.plot(arc.real, arc.imag, lw=0.54, color=FAST)
    ax.add_patch(
        FancyArrowPatch(
            (0, 0),
            (path[-1].real, path[-1].imag),
            color=FAST,
            shrinkA=0,
            shrinkB=0,
            arrowstyle="-|>",
            mutation_scale=6.7,
            lw=0.96,
            zorder=3,
        )
    )
    ax.text(
        1.67, -1.56, f"{np.degrees(theta):.0f}°".replace("-", "−"), color=FAST, size=6.9
    )
    ax.text(0.69, -3.74, r"$Z$", color=FAST, size=7.8)
    ax.text(a.bounds[1] + 0.08, -2.76, "Running sum", color=SLOW, size=LABEL)
    ax.text(a.bounds[1] + 0.08, -3.55, "50 samples", color=GREY, size=TICK)


def planes(g, a):
    """Two equal-aspect panels, with the same coordinate followed across them."""
    label(g, 325, 94, "12 bands, 64 coordinates", GREY, "right", TICK)
    k = np.argmax(abs(a.q))
    q, h = a.q[k], a.h[k]
    radius = abs(q)
    delta = np.angle(h / q)
    for x, z, marker, color, name in [
        (138, a.q, q, BLACK, r"Before  $q$"),
        (244, a.h, h, SLOW, r"After  $h$"),
    ]:
        ax = g.axes(x, 103, 71, 63, (-2.13, 2.13), (-1.89, 1.89))
        ax.plot([-1.85, 1.85], [0, 0], lw=0.44, color=HAIR)
        ax.plot([0, 0], [-1.82, 1.82], lw=0.44, color=HAIR)
        ax.add_patch(
            Circle(
                (0, 0),
                radius,
                edgecolor="#9BA2AA",
                facecolor="none",
                ls=(0, (1.6, 1.6)),
                lw=0.48,
            )
        )
        ax.scatter(
            z.real, z.imag, s=6.4, color=color, edgecolor="white", linewidth=0.25
        )
        ax.text(0.14, 1.64, "Im", size=6.4, va="center", color=GREY)
        ax.text(1.83, -0.35, "Re", size=6.4, ha="center", color=GREY)
        ax.plot([0, marker.real], [0, marker.imag], lw=0.78, color=FAST)
        if z is a.h:
            arc = q * np.exp(1j * np.linspace(0, delta, 40))
            ax.plot(arc.real, arc.imag, lw=0.95, color=FAST)
            ax.plot(q.real, q.imag, "o", mfc="white", mec=FAST, mew=0.75, ms=3.55)
            ax.text(-2.06, -1.52, f"{np.degrees(delta):+.0f}°", size=6.9, color=FAST)
        ax.plot(marker.real, marker.imag, "o", mfc=FAST, mec="white", mew=0.45, ms=4.0)
        label(g, x + 35.5, 170.1, name, align="center")
    g.line(212, 134.5, 238, 134.5, BLACK, 0.56)
    for sign in (-1, 1):
        g.line(234.8, 134.5 + sign * 1.5, 238, 134.5, BLACK, 0.56)
    label(g, 225, 126, r"$\times\,e^{i\theta_k}$", BLACK, "center", 8.1)


def gains(g):
    label(g, 483, 94, "29,421 annotations", GREY, "right", TICK)
    x, width = 373, 106
    ax = g.axes(x, 113, width, 49, (0, 0.28), (0, 49))
    for y, seed, estimates in zip((35, 12), (0, 2), profile()):
        est = estimates["PAC (X001-X003)"]
        before, after = est["b"], est["a"]
        label(g, x - 5, 162 - y, f"Seed {seed}", align="right", size=TICK)
        ax.plot([before, after], [y, y], color=GREY, lw=0.78)
        for val, col, fill in ((before, BLACK, "white"), (after, SLOW, SLOW)):
            ax.plot(val, y, "o", mec=col, mfc=fill, mew=0.8, ms=4.3)
            ax.text(
                val,
                y + 7.3,
                f"{val:.3f}",
                color=col,
                ha="center",
                va="center",
                size=LABEL,
            )
    for x0, text, color, fill in [
        (377, "Identity", BLACK, "white"),
        (428, "Rotation", SLOW, SLOW),
    ]:
        g.line(
            x0,
            108,
            x0,
            108,
            color,
            0,
            marker="o",
            ms=3.6,
            mec=color,
            mfc=fill,
            mew=0.75,
        )
        label(g, x0 + 5, 108, text, color, size=TICK)
    ticks(g, x, width, 162, [0, 0.1 / 0.28, 0.2 / 0.28], ["0", "0.1", "0.2"])
    label(g, 482, 169, "R²", align="right", size=TICK)


def compose(event, i, j):
    """Assemble independent panels. Keep the dimensions and replace each renderer as needed."""
    g = frame()
    raw(g, event)
    zoom(g, event, i, j)
    moment(g, event)
    planes(g, event)
    gains(g)
    return g


def hero(event, out, i, j):
    with plt.rc_context(FONT):
        compose(event, i, j).save(out, "couplet")
