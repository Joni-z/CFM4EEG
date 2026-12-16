"""Render the archived Couplet trace. No signal files or checkpoints are distributed."""

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
from art import BLUE, INK, LIGHT, PAPER, SLATE, TEAL, VERM, Page
from lead import hero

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
    hero(event, args.out, I, J)
    bands(event, args.out)
    encoding(event, args.out)
