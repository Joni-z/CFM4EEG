"""Figure 1. Compare waveform and spatial labels at three stages of IIIC validation."""

from common import (
    BLUE,
    GREEN,
    GREY,
    INK,
    RUST,
    draw_interval,
    export,
    label,
    plt,
    primary,
    rule,
)


def overview():
    """Draw the two-by-two label design and prespecified paired AUROC contrasts."""
    d = primary()
    fig = plt.figure(figsize=(6.75, 1.64))
    label(fig, 0.128, 0.936, "(a)  IIIC validation", 8.2, bold=True)
    for i, name in enumerate(["PD", "RDA"]):
        label(fig, 0.121 + 0.089 * i, 0.763, name, bold=True)
    for r, (name, prefix) in enumerate([("Lateral", "L"), ("General", "G")]):
        y = 0.578 - r * 0.318
        label(fig, 0.067, y, name, 7.4, "right")
        for c, suffix in enumerate(["PD", "RDA"]):
            x = 0.121 + 0.089 * c
            label(fig, x, y + 0.048, prefix + suffix, 8.3, bold=True)
            label(fig, x, y - 0.057, f"{d['class_counts'][2 + r + 2 * c]:,}", 7.6, color=GREY)
    for y in (0.703, 0.42, 0.122):
        rule(fig, 0.005, y, 0.252, y)
    for x in (0.076, 0.166):
        rule(fig, x, 0.83, x, 0.122)
    rows = (
        ("B-F", "Add left–right power", BLUE, "o"),
        ("MI-B", "Add whole-window MI", BLUE, "o"),
        ("measured-identity", "Rotated − identity", GREEN, "s"),
        ("measured-content", "After − before rotation", GREEN, "s"),
        ("logit_measured-logit_identity", "Rotated − identity", RUST, "D"),
    )
    yy = [0.725, 0.621, 0.429, 0.325, 0.125]
    for y, name, color in zip(
        [0.823, 0.527, 0.223], ["Signal probes", "Token probes", "Classifier margins"], [BLUE, GREEN, RUST]
    ):
        label(fig, 0.277, y, name, 7.5, "left", color, True)
    for y, (_, name, _, _) in zip(yy, rows):
        label(fig, 0.277, y, name, 7.25, "left")
    for col, (key, name) in enumerate([("morphology", "(b)  Waveform"), ("spatial", "(c)  Spatial")]):
        x = 0.473 + 0.268 * col
        ax = fig.add_axes([x, 0.083, 0.177, 0.746])
        ax.set(xlim=(-0.04, 0.10), ylim=(0.083, 0.829), yticks=[], xticks=[-0.04, 0, 0.04, 0.08])
        ax.set_xticklabels(["−.04", "0", ".04", ".08"])
        ax.tick_params(pad=1.1)
        ax.axvline(0, color=GREY, lw=0.8, ls="--")
        label(fig, x + 0.113, 0.936, name + "  ΔAUROC", 7.8, bold=True)
        for y, (contrast, _, color, marker) in zip(yy, rows):
            est = d["auc"][key]["contrasts"][contrast]
            draw_interval(ax, y, est, color, marker, size=4.6)
            label(fig, x + 0.252, y, f"{est['value']:+.4f}".replace("-", "−"), 7.6, "right", INK)
    return fig


if __name__ == "__main__":
    export(overview)
