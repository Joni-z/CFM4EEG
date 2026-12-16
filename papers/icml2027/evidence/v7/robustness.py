"""Pair-specific validation contrasts under fixed fits and training resampling."""

from common import (
    BLUE,
    GREEN,
    GREY,
    RUST,
    draw_interval,
    export,
    label,
    plt,
    primary,
    read,
)


def robustness():
    """Show waveform AUROC changes for both PD/RDA contrasts and their equal mean."""
    d = primary()
    fits = read("iiic-shape/refit")["contrasts"]
    fig = plt.figure(figsize=(6.75, 2.21))
    comparisons = [
        ("MI-B", "Whole-window MI"),
        ("measured-identity", "Rotated vs. identity"),
        ("measured-content", "After vs. before"),
    ]
    for n, (key, heading) in enumerate(
        [("2v4", "(a)  LPD vs. LRDA"), ("3v5", "(b)  GPD vs. GRDA"), ("morphology", "(c)  Waveform mean")]
    ):
        left = 0.213 + 0.266 * n
        ax = fig.add_axes([left, 0.165, 0.219, 0.694])
        ax.set(xlim=(-0.06, 0.135), ylim=(-0.51, 3.54), xticks=[-0.04, 0, 0.04, 0.08, 0.12], yticks=[])
        ax.set_xticklabels(["−.04", "0", ".04", ".08", ".12"])
        ax.tick_params(pad=1.5)
        ax.axvline(0, color=GREY, lw=0.8, ls="--")
        label(fig, left + 0.109, 0.938, heading, 8, bold=True)
        for i, (comp, name) in enumerate(comparisons):
            y = 3 - i
            draw_interval(ax, y + 0.135, d["auc"][key]["contrasts"][comp], BLUE)
            draw_interval(ax, y - 0.135, fits[comp][key], GREEN, "s", "median")
            if n == 0:
                label(fig, 0.005, 0.165 + 0.694 * (y + 0.51) / 4.05, name, 7.55, "left")
        if n == 0:
            label(fig, 0.005, 0.165 + 0.694 * 0.51 / 4.05, "Classifier margins", 7.55, "left")
        draw_interval(ax, 0, d["auc"][key]["contrasts"]["logit_measured-logit_identity"], RUST, "D")
    label(fig, 0.005, 0.046, "ΔAUROC", 7.7, "left", bold=True)
    for x, c, m, txt in [
        (0.22, BLUE, "o", "Fixed probes"),
        (0.443, GREEN, "s", "Refitted probes (median)"),
        (0.783, RUST, "D", "Fixed classifiers"),
    ]:
        ax.plot(x, 0.046, m, color=c, ms=4.1, transform=fig.transFigure, clip_on=False)
        label(fig, x + 0.015, 0.046, txt, 7.4, "left")
    return fig


if __name__ == "__main__":
    export(robustness)
