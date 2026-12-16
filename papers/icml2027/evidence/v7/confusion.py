"""IIIC validation argmax outcomes with a common scale and explicit counts."""

import numpy as np
from common import INK, export, label, plt, primary, read
from matplotlib.colors import LinearSegmentedColormap


def confusion():
    """Show both six-class confusion matrices, normalized within true classes."""
    d = primary()
    fig = plt.figure(figsize=(6.75, 2.96))
    colors = LinearSegmentedColormap.from_list("ink", ["#ffffff", "#b6d9e8", "#006394", "#002e4c"])
    labels = read("iiic-shape/report")["classes"]
    for left, key, heading in [(0.064, "identity", "(a)  Identity"), (0.563, "measured", "(b)  Rotation")]:
        ax = fig.add_axes([left, 0.119, 0.431, 0.723])
        matrix = np.array(d["confusions"][key])
        rates = np.asarray(d["row_percent"][key])
        np.testing.assert_allclose(rates, 100 * matrix / matrix.sum(axis=1, keepdims=True))
        ax.imshow(rates, aspect="auto", cmap=colors, vmin=0, vmax=100, interpolation="none")
        ax.set_xticks(range(6), labels)
        ax.set_yticks(range(6), labels)
        ax.xaxis.tick_top()
        ax.tick_params(which="both", pad=1.7, length=0, labelsize=7.2)
        ax.spines["bottom"].set_visible(False)
        label(fig, left + 0.2155, 0.965, heading, 8.2, bold=True)
        for i, j in np.ndindex(matrix.shape):
            rate = rates[i, j]
            color = "white" if rate >= 50 else INK
            text = "<0.1%" if 0 < rate < 0.05 else f"{rate:.1f}%"
            ax.text(j, i - 0.16, text, color=color, ha="center", va="center", weight="bold", fontsize=7.05)
            ax.text(j, i + 0.17, f"{matrix[i, j]:,}", color=color, ha="center", va="center", fontsize=7)
    label(fig, 0.5, 0.052, "Rows give the true label. Columns give the six-class prediction.", 7.7)
    return fig


if __name__ == "__main__":
    export(confusion)
