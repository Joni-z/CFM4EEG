"""Paired post hoc counts. Opposite sides are disjoint sets of validation windows."""

from common import BLUE, GREEN, GREY, INK, RUST, export, label, plt, read, rule


def decisions():
    """Use identical count axes, stacked by the incorrect model's prediction."""
    data = read("iiic-shape/switches")["by_true_class"]
    rows = ("LPD", "LRDA", "GPD", "GRDA")
    kinds = [
        ("Other", "Other", "#526B7A"),
        ("SZ", "SZ", "#78528D"),
        ("space", "Spatial", BLUE),
        ("waveform", "Waveform", RUST),
        ("both", "Both", GREEN),
    ]
    fig = plt.figure(figsize=(6.75, 1.99))
    label(fig, 0.005, 0.93, "True", 7.7, "left", bold=True)
    label(fig, 0.966, 0.93, "Net", 7.7, bold=True)
    for left, key, name in [
        (0.08, "lost_to", "(a)  Only identity correct"),
        (0.51, "recovered_from", "(b)  Only rotation correct"),
    ]:
        ax = fig.add_axes([left, 0.244, 0.38, 0.613])
        ax.set(xlim=(0, 500), ylim=(-0.5, 3.5), xticks=range(0, 501, 100), yticks=[])
        ax.tick_params(pad=1.3)
        ax.grid(axis="x", lw=0.5, color="#dae2e7")
        ax.set_axisbelow(True)
        label(fig, left + 0.19, 0.93, name, 8, bold=True)
        for y, cls in enumerate(reversed(rows)):
            cy = 0.244 + 0.613 * (y + 0.5) / 4
            if key == "lost_to":
                label(fig, 0.005, cy, cls, 7.8, "left")
            line = data[cls]
            x = 0
            for kind, _, color in kinds:
                val = line[key][kind]
                ax.barh(y, val, height=0.61, left=x, color=color, lw=0)
                x += val
            ax.text(x + 9, y, f"{x}", ha="left", va="center", fontsize=7.3, color=INK, clip_on=False)
            if key == "recovered_from":
                delta = x - sum(line["lost_to"].values())
                label(fig, 0.966, cy, f"{delta:+d}".replace("-", "−"), 7.7, bold=True)
    rule(fig, 0.934, 0.24, 0.934, 0.863)
    label(fig, 0.005, 0.055, "Other model’s error", 7.5, "left", GREY)
    for x, (_, txt, color) in zip([0.26, 0.399, 0.502, 0.65, 0.84], kinds):
        ax.plot(x, 0.055, "s", ms=6, color=color, transform=fig.transFigure, clip_on=False)
        label(fig, x + 0.015, 0.055, txt, 7.45, "left")
    return fig


if __name__ == "__main__":
    export(decisions)
