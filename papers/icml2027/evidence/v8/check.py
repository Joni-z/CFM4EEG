"""Check graphics against archived reports, optionally including the local signal trace."""

import argparse
import hashlib
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
PAPER = HERE.parents[1]
AUDITS = PAPER.parents[1] / "experiments" / "audits"
TEX = (PAPER / "main.tex").read_text()
FIGURES = ["couplet", "classes", "bands", "encoding", "readout"]


def data(key):
    return json.loads((AUDITS / f"{key}.json").read_bytes())


def render_check(script, names, *input_paths):
    with tempfile.TemporaryDirectory() as dest:
        subprocess.run(
            [sys.executable, HERE / script, *input_paths, "--out", dest], check=True
        )
        for name in names:
            pdf = f"v8_{name}.pdf"
            expected = (PAPER / "figures" / pdf).read_bytes()
            assert (Path(dest) / pdf).read_bytes() == expected, pdf
            print(pdf, hashlib.sha256(expected).hexdigest()[:16], "matches")


def check_tables():
    signal = data("tuev-source-attribution-20261213")["signal"]
    grid = data("tuev-mechanism-grid-20261214")["grid"]
    assert grid["n"] == signal["n_test"] and sum(grid["n"].values()) == 29421
    groups = grid["occupancy"]["delta-beta"]
    assert sum(groups[cls]["coupled_units"] for cls in grid["n"]) == 52202
    for cls, n in grid["n"].items():
        count = groups[cls]["coupled_units"]
        assert groups[cls]["units"] == 16 * n
        shares = grid["rule_conditions_post_hoc"]["delta-beta"][cls]["persistence"]
        assert sum(round(count * rate) for rate in shares.values()) == count
        if cls == "BCKG":
            continue
        rows = TEX.split(r"\label{new:tab:app-origins-strength}")[1].split(
            r"\end{tabular}"
        )[0]
        row = next(x for x in rows.splitlines() if x.startswith(cls + " &"))
        ratios = [float(x) for x in re.findall(r"& (\d+\.\d\d) ", row)]
        assert ratios == [
            round(signal["strength"][k][cls]["ratio"]["value"], 2)
            for k in ("delta-beta", "theta-gamma", "alpha-gamma")
        ]
    comparison = data("feature-profile-tuev-20261213")["compare"]
    rows = TEX.split(r"\label{new:tab:profile}")[1].split(r"\end{tabular*}")[0]
    for key in ("s0", "s2"):
        archive = comparison[key]["scopes"]["tokenizer"]["groups"]
        assert all(
            abs(g["delta"] - (g["a"] - g["b"])) < 1e-10 for g in archive.values()
        )
    groups = comparison["s2"]["scopes"]["tokenizer"]["groups"]
    row_names = [
        "PAC (X001-X003)",
        "AAC (X004-X005)",
        "frequency",
        "time_domain",
        "time_frequency",
        "complexity",
        "cross_channel",
    ]
    table = [row for row in rows.splitlines() if re.search(r"& \$[+-]\d\.\d{3}\$", row)]
    for row, name in zip(table, row_names, strict=True):
        g = groups[name]
        values = [float(v) for v in re.findall(r"[+-]?\d\.\d{3}", row)]
        assert values == [round(x, 3) for x in (g["delta"], *g["ci"])]
    pac = groups[row_names[0]]
    abstract = TEX.split(r"\begin{abstract}")[1].split(r"\end{abstract}")[0]
    caption = TEX.split(r"\label{fig:couplet}")[0].rsplit(r"\caption", 1)[1]
    assert all(f"{pac[k]:.3f}" in abstract for k in ("a", "b"))
    assert all(f"{v:.3f}" in caption for v in (pac["delta"], *pac["ci"]))
    print(
        "15 MI ratios, counts, persistence, 7 gains and intervals, and lead scores agree."
    )


def check_selected_pair():
    """Check the printed group contrasts, swapped inputs and per-class intervals."""
    source = data("tuev-source-attribution-20261213")["token"]["s2"]["tokenizer"]
    mechanism = data("tuev-mechanism-grid-20261214")
    swaps = mechanism["same_class_swap"]["s2"]
    classes = ["SPSW", "GPED", "PLED", "BCKG", "EYEM", "ARTF"]
    arms = ["real", "identity", "same_class", "shuffled"]
    table = TEX.split(r"\label{new:tab:swap}")[1].split(r"\end{tabular")[0]
    assert "Real & Identity & Same-class & Random" in table
    rows = [r for r in table.splitlines() if r.startswith(("Cohen", "Recall"))]
    figure = TEX.split(r"\label{new:fig:swap}")[0].rsplit(r"\begin{figure}", 1)[1]
    for i, arm in enumerate(arms, 1):
        stats = swaps["overall"][arm]["kappa"]
        for x in (stats["value"], *stats["ci"]):
            assert f"({i},{x:.3f})" in figure
    expected = [swaps["overall"][arm]["kappa"]["value"] for arm in arms]
    assert [f"{x:.3f}" for x in expected] == re.findall(r"0\.\d{3}", rows[0])
    within = TEX.split(r"\label{new:fig:within-class}")[0].rsplit(r"\begin{figure}", 1)[
        1
    ]
    for i, (cls, row) in enumerate(zip(classes, rows[1:], strict=True)):
        assert row.startswith("Recall " + cls + " ")
        recall = swaps["classes"][cls]["recall"]
        assert re.findall(r"0\.\d{3}", row) == [
            f"{recall[arm]['value']:.3f}" for arm in arms
        ]
        for key, offset in (("rotation", 0.16), ("identity", -0.16)):
            stats = source[cls][key]
            y = 6 - i + offset
            actual = re.findall(
                r"\((0\.\d{3}), " + re.escape(f"{y:.2f}") + r"\)", within
            )
            assert actual == [f"{x:.3f}" for x in (*stats["ci"], stats["value"])]
    print(
        "Four swap conditions, six class recalls and 12 within-class intervals agree."
    )


def check_trace(path):
    import numpy as np

    with np.load(path, allow_pickle=False) as arrays:
        m = arrays["event_Z"][13, 9, :12, 12]
        q, h = (arrays["event_" + k][13, 9, 12] for k in ("q", "h"))
        k = np.argmax(abs(q))
        assert round(np.angle(m[6], deg=True)) == -85
        assert round(np.angle(h[k] / q[k], deg=True)) == 47
        assert f"{abs(m[6]) / sum(abs(m)):.1%}" == "17.6%"
        assert f"{abs(m[6]) * 1000:.2f}" == "3.68"
        for index, pair in [(6, (3.1, 4.3)), (12, (20.3, 27.7))]:
            actual = tuple(
                round(float(arrays[f"event_band_{x}"][index]), 1)
                for x in ("low", "high")
            )
            assert actual == pair
        for s in (r"-85^\circ", r"47^\circ", r"17.6\%", "2.43"):
            assert s in TEX, s
    print(
        "Band edges, moment angle, largest-coordinate rotation and displayed source weight agree."
    )


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run checks without Python optimization.")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--trace", type=Path, help="Private operator_trace.npz with adjacent JSON"
    )
    args = parser.parse_args()
    assert re.findall(r"\{figures/v8_([a-z]+)\.pdf\}", TEX) == FIGURES
    check_tables()
    check_selected_pair()
    render_check("cohorts.py", ["classes", "readout"])
    if args.trace:
        render_check("trace.py", ["couplet", "bands", "encoding"], args.trace)
        check_trace(args.trace)
    else:
        print("Signal-dependent panels skipped. Supply --trace to check them locally.")
