"""Classwise δ–β coupling, incremental discrimination and persistence in TUEV."""

from common import BLUE, GREEN, GREY, INK, RUST, draw_interval, export, label, plt, read


def sources():
    """Align annotation-level contrasts and channel-level descriptive shares by class."""
    signal = read("tuev-source-attribution-20261213")["signal"]
    grid = read("tuev-mechanism-grid-20261214")["grid"]
    order = ("GPED", "PLED", "SPSW", "EYEM", "ARTF", "BCKG")
    specs = (
        (0.127, 0.193, "(a)  MI ratio", (0, 5.8), [1, 3, 5], 1),
        (0.407, 0.205, "(b)  ΔAUROC", (-0.011, 0.042), [0, 0.02, 0.04], 0),
        (0.718, 0.145, "(c)  Sustained", (0, 0.67), [0, 0.30, 0.60], 0),
    )
    fig = plt.figure(figsize=(6.75, 1.59))
    label(fig, 0.002, 0.94, "Class", 7.5, "left", bold=True)
    label(fig, 0.109, 0.94, "Rows", 7.5, "right", bold=True)
    label(fig, 0.998, 0.94, "Gated", 7.5, "right", bold=True)
    for col, (left, width, heading, limits, ticks, null) in enumerate(specs):
        ax = fig.add_axes([left, 0.139, width, 0.737])
        ax.set(xlim=limits, ylim=(-0.5, 5.5), xticks=ticks, yticks=[])
        ax.tick_params(pad=1.6)
        ax.axvline(null, color=GREY, lw=0.8, ls="--")
        label(fig, left + width * 0.57, 0.94, heading, 8.2, bold=True)
        if col == 2:
            ax.set_xticklabels([f"{t:.0%}" for t in ticks])
        for y, name in enumerate(reversed(order)):
            fy = 0.139 + 0.737 * (y + 0.5) / 6
            color, marker = (RUST, "o") if y >= 4 else (BLUE, "s")
            if col == 0:
                label(fig, 0.002, fy, name, 7.7, "left", INK, y >= 4)
                label(fig, 0.109, fy, f"{signal['n_test'][name]:,}", 7.25, "right")
            if col < 2:
                if name == "BCKG":
                    label(fig, left + width / 2, fy, "Reference", 7.2, color=GREY)
                    continue
                est = (
                    signal["strength"]["delta-beta"][name]["ratio"]
                    if col == 0
                    else signal["auc"][name]["increment"]
                )
                draw_interval(ax, y, est, color, marker)
                val = format(est["value"], ".2f" if col == 0 else "+.3f")
                label(fig, left + width + (0.052 if col == 0 else 0.070), fy, val, 7.5, "right")
            else:
                val = grid["rule_conditions_post_hoc"]["delta-beta"][name]["persistence"]["sustained"]
                n = grid["occupancy"]["delta-beta"][name]["coupled_units"]
                ax.barh(y, val, height=0.48, color=GREEN)
                label(fig, 0.919, fy, f"{val:.1%}", 7.4, "right")
                label(fig, 0.998, fy, f"{n:,}", 7.4, "right")
    return fig


if __name__ == "__main__":
    export(sources)
