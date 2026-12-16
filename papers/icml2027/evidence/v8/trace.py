"""Render the archived Couplet trace. No signal files or checkpoints are distributed."""

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
from art import BLUE, GOLD, INK, LIGHT, PAPER, SLATE, TEAL, VERM, Page, profile
from matplotlib.patches import Circle, FancyArrowPatch

FS, LENGTH = 200, 50
I, J = 6, 12  # learned pair used in the original operator figure
HASHES = {
    ".npz": "a70cbeb91ef7bb41b6db3a5808dbf3a0126e6f750324ebf2cd090088f98aee72",
    ".json": "e7b172fcfd2f6288ef0c84f765ac9a746e0d4112a4c2eb1ff47ce9d1089cb334",
}


class Trace:
    def __init__(self, path):
        for ext, expected in HASHES.items():
            if (
                hashlib.sha256(path.with_suffix(ext).read_bytes()).hexdigest()
                != expected
            ):
                raise ValueError(
                    "Operator trace does not match the paper's archived example"
                )
        meta = json.loads(path.with_suffix(".json").read_bytes())
        assert meta["config"] == {
            "pac_token_mode": "measured",
            "patch_len": LENGTH,
            "n_bands": 16,
        }
        assert meta["event"]["label"] == 0 and meta["background"]["label"] == 5
        ch, bg = (meta[name]["channel"] for name in ("event", "background"))
        assert ch == 13
        self.ch = ch
        with np.load(path, allow_pickle=False) as f:
            self.raw = f["event_raw"][ch] * 100  # preprocessor stores microvolts / 100
            self.low = f["event_band_low"]
            self.high = f["event_band_high"]
            self.x = f["event_filtered"][ch]
            self.amp = f["event_amplitude"][ch]
            angle = f["event_phase"][ch]
            self.phase = np.exp(1j * angle) * np.minimum(1, self.amp / 1e-6)
            self.matrix = f["event_Z"][ch]
            self.bg = f["background_Z"][bg]
            self.z = self.matrix[:, I, J]
            self.p = int(np.argmax(abs(self.z)))
            self.q = f["event_q"][ch, self.p, J]
            self.h = f["event_h"][ch, self.p, J]
        self.t = np.arange(len(self.raw)) / FS
        self.peak = self.amp[J].argmax()
        assert self.p == 9 and self.peak == 486
        self.bounds = (self.p * LENGTH / FS, (self.p + 1) * LENGTH / FS)
        assert self.q.shape == self.h.shape == (64,)
        np.testing.assert_allclose(abs(self.q), abs(self.h), atol=4e-7)
        a = self.amp.reshape(16, 20, LENGTH)
        ac = a - a.mean(axis=2, keepdims=True)
        u = self.phase.reshape(16, 20, LENGTH)
        # Sum the plotted contributions in time order to check the saved endpoint.
        self.path = np.r_[0j, np.cumsum(ac[J, self.p] * u[I, self.p]) / (100 * LENGTH)]
        np.testing.assert_allclose(self.path[-1], self.z[self.p], atol=1e-9)
        z = np.einsum("ipl,jpl->pij", u, ac) / (100 * LENGTH)
        np.testing.assert_allclose(z, self.matrix, atol=np.finfo(np.float32).eps)
        print("Checked 20 x 16 x 16 moments and 64 coordinate magnitudes.")


def signal(g, a):
    g.title("a", 0, 7, "A sharp wave in scalp EEG")
    g.text(213, 7, "TUEV   F4–C4", color=SLATE, ha="right")
    raw = g.axes(1, 17, 212, 44, (0, 5), (-95, 105))
    raw.axvspan(1.75, 3.0, color="#EFF2F3", lw=0)
    raw.axvspan(*a.bounds, color=GOLD, lw=0)
    raw.plot(a.t, a.raw, color=INK, lw=0.68, rasterized=True)
    raw.plot([0.29, 0.29, 0.79], [40, 90, 90], lw=0.95, color=INK)
    raw.text(0.89, 85, "50 µV", size=7.1, ha="left", va="center")
    raw.text(0.59, 53, "0.5 s", size=6.9, ha="center", va="center")
    for left, right in [(1.75, 1), (3.0, 213)]:
        g.line(1 + left * 212 / 5, 61, right, 68, color="#9BA9AE", lw=0.65)
    g.line(1 + 1.75 * 212 / 5, 61, 1 + 3 * 212 / 5, 61, lw=0.65)
    g.text(2, 73, "Slow band", color=BLUE, bold=True)
    g.text(212, 73, "3.1–4.3 Hz", color=BLUE, ha="right")
    ax = g.axes(1, 79, 212, 80, (1.75, 3), (-1.1, 3.32))
    # Keep continuous EEG traces as print-resolution artwork only.
    ax.set_rasterized(True)
    ax.axvspan(*a.bounds, color=GOLD, lw=0)
    ax.axvline(a.t[a.peak], ls=(0, (1.4, 1.6)), lw=0.7, color=INK)
    ax.axhline(2.42, color=LIGHT, lw=0.5)
    ax.plot(a.t, 2.42 + 0.75 * a.x[I] / abs(a.x[I]).max(), c=BLUE, lw=1.15)
    ax.plot(a.t, a.x[J] / a.amp[J].max(), color="#82472D", lw=0.62)
    ax.fill_between(
        a.t,
        -a.amp[J] / a.amp[J].max(),
        a.amp[J] / a.amp[J].max(),
        color=VERM,
        alpha=0.10,
        lw=0,
    )
    ax.plot(a.t, a.amp[J] / a.amp[J].max(), color=VERM, lw=1.12)
    ax.plot(a.t[a.peak], 1, "o", ms=4.4, mec="white", mew=0.6, color=VERM)
    ax.plot(
        a.t[a.peak],
        2.42 + 0.75 * a.x[I, a.peak] / abs(a.x[I]).max(),
        "o",
        ms=4.4,
        mec="white",
        mew=0.6,
        color=BLUE,
    )
    g.text(2, 115.5, "Fast envelope", color=VERM, bold=True)
    g.text(212, 115.5, "20.3–27.7 Hz", ha="right", color=VERM)
    g.line(1, 159, 213, 159, SLATE)
    for t in np.arange(1.75, 3.01, 0.25):
        x = 1 + (t - 1.75) * 212 / 1.25
        g.line(x, 159, x, 161.5, SLATE)
        g.text(
            x,
            168,
            f"{t:.2f}" + (" s" if t == 3 else ""),
            7.2,
            ha={1.75: "left", 3: "right"}.get(t, "center"),
        )


def moment(g, a):
    g.title("b", 229, 7, "Local moment")
    g.text(230, 22, r"One band pair    $|Z|\,(\times 10^{-3})$", 7.3, SLATE)
    ax = g.axes(240, 31, 98, 44, (0, 5), (0, 4))
    ax.axvspan(*a.bounds, color=GOLD, lw=0)
    for v in (0, 2, 4):
        ax.axhline(v, color=LIGHT, lw=0.45, clip_on=False)
        ax.text(-0.19, v, str(v), size=7, ha="right", va="center")
    x, y = (np.arange(len(a.z)) + 0.5) * LENGTH / FS, abs(a.z) * 1000
    for i, (t, v) in enumerate(zip(x, y)):
        col = VERM if i == a.p else SLATE
        ax.plot([t, t], [0, v], lw=1.05, color=col)
        ax.plot(t, v, "o", ms=3 if i != a.p else 4.4, color=col, clip_on=False)
    ax.text(
        2.67, 3.5, f"{y[a.p]:.2f}", size=7.6, color=VERM, va="center", weight="bold"
    )
    for t in (0, 2.5, 5):
        ax.text(
            t,
            -0.66,
            f"{t:g}" + (" s" if t == 5 else ""),
            size=7.2,
            ha="center",
            va="center",
        )
    g.text(230, 97, "Selected 250 ms", size=7.6, bold=True)
    path = 1000 * a.path
    ax = g.axes(231, 104, 105, 69, (-1.9, 5.1), (-4.05, 0.55))
    ax.plot([-1.75, 3.85], [0, 0], lw=0.65, color=SLATE)
    ax.plot([0, 0], [-4.0, 0.5], lw=0.65, color=SLATE)
    ax.text(-1, -0.52, "Im", ha="right", va="center", size=7.1, color=SLATE)
    ax.text(4.02, 0, "Re", ha="left", va="center", size=7.1, color=SLATE)
    ax.plot(path.real, path.imag, color=BLUE, lw=0.85)
    ax.plot(path.real[::5], path.imag[::5], "o", ms=2.1, color=BLUE)
    ax.add_patch(
        FancyArrowPatch(
            (0, 0),
            (path[-1].real, path[-1].imag),
            color=VERM,
            shrinkA=0,
            shrinkB=0,
            mutation_scale=8,
            lw=1.25,
            arrowstyle="-|>",
        )
    )
    ax.text(1.08, -1.29, "Running sum", color=BLUE, size=7.15)
    ax.text(
        1.08,
        -3.17,
        rf"$\angle Z$  {np.angle(path[-1], deg=True):.0f}°",
        color=VERM,
        size=8.1,
        weight="bold",
    )


def token(g, a):
    g.title("c", 353, 7, "Token rotation")
    ax = g.axes(351, 14, 106, 97, (-1.95, 2.29), (-1.94, 1.94))
    ax.plot([-1.87, 1.86], [0, 0], lw=0.55, color=SLATE)
    ax.plot([0, 0], [-1.82, 1.86], lw=0.55, color=SLATE)
    ax.text(0.12, 1.68, "Im", color=SLATE, size=6.9, va="center")
    ax.text(1.76, -0.32, "Re", color=SLATE, size=6.9, ha="center")
    # Track the largest input coordinate, chosen solely by pre-rotation magnitude.
    k = np.argmax(abs(a.q))
    q, h = a.q[k], a.h[k]
    ax.add_patch(
        Circle((0, 0), abs(q), lw=0.62, fc="none", ec="#9FAAAE", ls=(0, (2, 2)))
    )
    theta = np.linspace(0, np.angle(h / q), 40)
    arc = q * np.exp(1j * theta)
    ax.plot(arc.real, arc.imag, color=VERM, lw=1.05)
    ax.add_patch(
        FancyArrowPatch(
            (arc[-9].real, arc[-9].imag),
            (h.real, h.imag),
            color=VERM,
            mutation_scale=8,
            lw=1,
            arrowstyle="-|>",
        )
    )
    ax.scatter(a.q.real, a.q.imag, s=8, edgecolor=INK, facecolor="white", lw=0.65)
    ax.scatter(a.h.real, a.h.imag, s=9, color=TEAL, lw=0.24, edgecolor="white")
    ax.plot(q.real, q.imag, "o", mfc="white", mec=VERM, mew=1.05, ms=4.8)
    ax.plot(h.real, h.imag, "o", mfc=VERM, mec="white", mew=0.5, ms=5)
    ax.text(
        -1.94,
        -1.58,
        f"{np.angle(h / q, deg=True):+.0f}°",
        color=VERM,
        size=7.6,
        weight="bold",
    )
    ax.plot(1.52, 1.3, "o", ms=3.8, mfc="white", mec=INK, mew=0.8)
    ax.plot(1.52, 0.74, "o", ms=3.8, color=TEAL)
    g.text(444, 30, r"$q$  before", color=INK, size=7.8)
    g.text(444, 44, r"$h$  after", color=TEAL, size=7.8, bold=True)
    g.text(444, 84, "12 bands", color=SLATE, size=7.1)
    g.text(444, 95, "64 angles", color=SLATE, size=7.1)
    g.title("d", 353, 121, "TUEV PAC readout  R²")
    g.text(402, 135, "Identity", 7.2, SLATE, ha="center")
    g.text(459, 135, "Rotation", 7.2, TEAL, ha="center")
    for y, seed, estimates in zip((149, 164), (0, 2), profile()):
        est = estimates["PAC (X001-X003)"]
        g.text(354, y, f"Seed {seed}", size=7.4)
        g.text(402, y, f"{est['b']:.3f}", 8, ha="center")
        g.line(419, y, 441, y, SLATE, 0.75)
        g.line(438, y - 2, 441, y, SLATE, 0.75)
        g.line(438, y + 2, 441, y, SLATE, 0.75)
        g.text(459, y, f"{est['a']:.3f}", 8, TEAL, ha="center", bold=True)


def hero(a, out):
    g = Page(175)
    signal(g, a)
    moment(g, a)
    token(g, a)
    g.save(out, "couplet")


def bands(a, out):
    """Display the selected target across every patch and its 12 source bands."""
    from matplotlib.colors import LinearSegmentedColormap, PowerNorm
    from matplotlib.patches import Rectangle

    g = Page(137)
    cmap = LinearSegmentedColormap.from_list(
        "moment", ["#fbfaf5", "#d5e7e7", "#6eacb9", "#245b86", "#201a49"]
    )
    norm = PowerNorm(0.5, vmin=0, vmax=4)
    g.title("a", 0, 7, "Sharp wave")
    g.title("b", 175, 7, "Background")
    g.title("c", 351, 7, "Source weights")
    g.text(351, 23, "Sharp wave, 2.25–2.50 s", 7.6)
    ctr = (a.high[:J] + a.low[:J]) / 2
    for x, matrix in ((0, a.matrix), (175, a.bg)):
        z = abs(matrix[:, :J, J].T) * 1e3
        assert z.shape == (12, 20) and z.max() < 4
        ax = g.axes(x + 24, 25, 139, 78, (0, 20), (0, 12))
        ax.pcolormesh(z, cmap=cmap, norm=norm, lw=0, antialiased=False)
        g.text(x, 18, "Hz", 6.9, SLATE)
        for i in (0, 3, I, 9, 11):
            g.text(x + 20, 103 - (i + 0.5) * 6.5, f"{ctr[i]:.1f}", 7, ha="right")
        g.line(x + 24, 103, x + 163, 103, SLATE)
        for t in range(6):
            xx = x + 24 + t * 139 / 5
            g.line(xx, 103, xx, 105.5, SLATE)
            g.text(xx, 111, str(t) + (" s" if t == 5 else ""), 7, ha="center")
        if x == 0:
            ax.add_patch(
                Rectangle((a.p, 0), 1, J, fill=False, ec=VERM, lw=0.85, clip_on=False)
            )
            ax.add_patch(
                Rectangle(
                    (a.p + 0.1, I + 0.1), 0.8, 0.8, fill=False, ec="white", lw=0.85
                )
            )
            ax.plot(a.p + 0.5, I + 0.5, "o", ms=2.6, color="white")
            g.text(
                24 + (a.p + 0.5) * 139 / 20,
                18,
                "250 ms",
                7.1,
                VERM,
                ha="center",
                bold=True,
            )
    g.text(23, 126, r"Moment magnitude   $|Z_{ij}|\,(\times 10^{-3})$", 7.6)
    cb = g.axes(161, 120, 177, 6, (0, 1), (0, 1))
    cb.imshow(
        np.linspace(0, 1, 256)[None, :], aspect="auto", extent=(0, 1, 0, 1), cmap=cmap
    )
    for value in (0, 0.25, 1, 2, 4):
        x = 161 + np.sqrt(value / 4) * 177
        g.line(x, 126, x, 127.7, SLATE, 0.55)
        g.text(x, 132.5, f"{value:g}", 6.8, ha="center")
    z = abs(a.matrix[a.p, :J, J])
    w = z / z.sum()
    assert w.argmax() == I
    ax = g.axes(369, 33, 113, 78, (-0.55, 11.55), (0, 0.21))
    for h in (0, 0.1, 0.2):
        ax.axhline(h, lw=0.55, color=LIGHT, zorder=0)
        g.text(365, 111 - 78 * h / 0.21, f"{h:.0%}", 7, ha="right")
    for k, v in enumerate(w):
        ax.bar(k, v, color=VERM if k == I else BLUE, width=0.76, lw=0)
    ax.text(
        I + 0.67,
        w[I],
        f"{w[I]:.1%}",
        va="center",
        fontsize=7.5,
        color=VERM,
        weight="bold",
    )
    for i in (0, 3, I, 9, 11):
        x = 369 + (i + 0.55) * 113 / 12.1
        g.text(x, 118, f"{ctr[i]:.1f}", 7.1, VERM if i == I else INK, ha="center")
    g.text(425, 130, "Source centre (Hz)", size=7.5, ha="center")
    g.save(out, "bands")


def encoding(a, out):
    """Show the same 64 coordinates in two bases and the support of both attentions."""
    g = Page(122)
    g.title("a", 0, 7, "One fast-band token")
    g.text(166, 7, r"$\|q\|=\|h\|=$" + f"{np.linalg.norm(a.h):.2f}", 7.6, SLATE)
    k = np.argmax(abs(a.q))
    for col, (value, label, color) in enumerate(
        [(a.q, "Before   q", INK), (a.h, "After   h", TEAL)]
    ):
        x = 20 + 122 * col
        g.text(x + 55, 23, label, 8.1, color, ha="center", bold=True)
        for row, (part, name) in enumerate(((value.real, "Re"), (value.imag, "Im"))):
            y = 32 + row * 40
            if col == 0:
                g.text(0, y + 17, name, 7.6, SLATE)
            ax = g.axes(x, y, 110, 34, (-0.9, 63.9), (-1.65, 1.65))
            ax.axhline(0, lw=0.5, color="#97A2A5")
            ax.vlines(np.arange(64), 0, part, color=color, lw=1.07)
            ax.vlines(k, 0, part[k], color=VERM, lw=1.55)
            ax.plot(k, part[k], "o", color=VERM, ms=2.9, clip_on=False)
        for index, label in ((0, "1"), (63, "64")):
            g.text(x + 110 * index / 63, 115, label, 7, SLATE, ha="center")
        g.text(x + 55, 115, "Coordinate", 7.2, SLATE, ha="center")
    g.line(130, 72, 130, 72 + 34 / 3.3, SLATE, 0.8)
    g.text(132, 77, "1", 6.7, SLATE)
    g.title("b", 270, 7, "Two attention steps per block")
    # Both displays are indexing diagrams, never attention values.
    g.text(270, 23, "Time", 8, bold=True)
    g.text(307, 23, "20 patches at fixed lead and band", 7.5)
    ax = g.axes(270, 31, 210, 10.5, (-0.5, 19.5), (-0.5, 0.5))
    for j in range(20):
        ax.plot(
            j, 0, "o", color=VERM if j == a.p else BLUE, ms=6.2 if j == a.p else 4.8
        )
    # The orange query remains at the selected patch for joint attention.
    cx = 270 + 10.5 * (a.p + 0.5)
    g.line(cx, 42, cx, 49, SLATE, 0.7)
    g.line(cx - 2.2, 47, cx, 49.5, SLATE, 0.7)
    g.line(cx + 2.2, 47, cx, 49.5, SLATE, 0.7)
    g.text(270, 63, "Lead × band", 8, bold=True)
    g.text(270, 77, "256 tokens at", 7.6)
    g.text(270, 88, "a fixed patch", 7.6)
    g.text(270, 107, "2.25–2.50 s", 7.5, VERM)
    ax = g.axes(cx - 29, 52, 58, 58, (-0.6, 15.6), (15.6, -0.6))
    u, v = np.meshgrid(np.arange(16), np.arange(16))
    ax.scatter(u, v, s=4.5, color=TEAL, linewidths=0)
    ax.plot(J, a.ch, "o", color=VERM, ms=4.9, mec="white", mew=0.75)
    g.text(cx, 117, "16 bands", 7.1, ha="center")
    g.text(cx + 36, 80, "16 leads", 7.1, ha="center", rotation=90)
    g.text(420, 63, "6 blocks", 8, bold=True)
    g.text(420, 82, "Mean pool", 7.6)
    g.text(420, 94, "Layer norm", 7.6)
    g.text(420, 106, "Linear head", 7.6)
    g.save(out, "encoding")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("trace", type=Path)
    parser.add_argument("--out", type=Path, default=PAPER / "figures")
    args = parser.parse_args()
    event = Trace(args.trace)
    hero(event, args.out)
    bands(event, args.out)
    encoding(event, args.out)
