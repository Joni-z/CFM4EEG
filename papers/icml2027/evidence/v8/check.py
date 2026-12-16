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
    for i, key in enumerate(("s0", "s2")):
        groups = comparison[key]["scopes"]["tokenizer"]["groups"]
        row_names = [
            "PAC (X001-X003)",
            "AAC (X004-X005)",
            "frequency",
            "time_domain",
            "time_frequency",
            "complexity",
            "cross_channel",
        ]
        table = [
            float(row.split("&")[1 + 2 * i].strip(" $"))
            for row in rows.splitlines()
            if re.search(r"& \$[+-]\d\.\d{3}\$", row)
        ]
        assert len(table) == 7
        assert table == [round(groups[k]["delta"], 3) for k in row_names]
        assert all(abs(g["delta"] - (g["a"] - g["b"])) < 1e-10 for g in groups.values())
    print(
        "15 MI ratios, annotation and channel counts, persistence partitions and 14 readout gains agree."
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
    render_check("cohorts.py", ["classes", "readout"])
    if args.trace:
        render_check("trace.py", ["couplet", "bands", "encoding"], args.trace)
        check_trace(args.trace)
    else:
        print("Signal-dependent panels skipped. Supply --trace to check them locally.")
