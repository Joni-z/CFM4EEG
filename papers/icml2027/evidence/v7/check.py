"""Verify the new paper tables, reported contrasts and plots using only archived aggregates."""

import argparse
import hashlib
import json
import math
import re
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
PAPER = HERE.parents[1]
AUDITS = PAPER.parents[1] / "experiments" / "audits"
IIIC = AUDITS / "iiic-shape"
TEX = (PAPER / "main.tex").read_text()
PAIRS = ("2v4", "3v5", "morphology", "2v3", "4v5", "spatial")
PLOTS = ("overview", "sources", "robustness", "confusion", "decisions")


def load(name):
    return json.loads((IIIC / f"{name}.json").read_bytes())


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def numbers(label):
    block = TEX.split(r"\label{" + label + "}", 1)[1].split(r"\end{tabular", 1)[0]
    return [
        [float(match) for match in re.findall(r"[-+]?[\d]*\.\d+|\d+", line.split("&", 1)[1].replace(",", ""))]
        for line in block.splitlines()
        if "&" in line and re.search(r"\d\.\d{4}|[+-]\.\d{4}|\d,\d{3}", line)
    ]


def check_sources():
    report = load("report")
    switches = load("switches")
    fits = load("refit")
    models = load("checks/models")
    bootstrap = load("checks/bootstrap")
    check = load("checks/refit")
    plan = digest(AUDITS / "iiic-shape-plan-20261215.md")
    assert plan == report["plan_sha256"] == fits["plan"] == bootstrap["plan"] == check["plan"]
    assert switches["provenance"]["report_sha256"] == digest(IIIC / "report.json") == bootstrap["report"]
    assert digest(IIIC / "refit.json") == check["merged_sha256"]
    assert digest(IIIC / "checks/models.json") == report["model_receipt_sha256"]
    assert digest(IIIC / "checks/signal.json") == report["signal_receipt_sha256"]
    assert check["status"] == bootstrap["status"] == "passed" and not models["test_evaluated"]
    assert fits["completed"] == fits["accepted_prefix"] == report["n_bootstrap"] == 2000
    assert check["converged"] == 20000 and not fits["failures"]
    assert report["primary_scheme"] == "block368"
    assert report["classes"] == switches["classes"] == ["Other", "SZ", "LPD", "GPD", "LRDA", "GRDA"]
    assert sum(models["class_counts"]["train"]) == 73637
    assert models["class_counts"]["val"] == report["analyses"]["block368"]["class_counts"]
    print("IIIC plan and model, signal, bootstrap, refit and decision receipts agree.")
    return report, switches, fits


def check_tables(report):
    original = report["analyses"]["block368"]
    a = original["auc"]
    keys = ("F", "B", "MI", "identity", "content", "measured", "logit_identity", "logit_measured")
    expected = [[round(a[p]["scores"][key]["value"], 4) for p in PAIRS] for key in keys]
    for subset in ("n_train", "n_val"):
        expected.append([report["probe_fits"][p][subset] for p in PAIRS if "v" in p])
    assert expected == numbers("tab:iiic-auc")
    sensitivity = []
    for mode in ("block368", "block736", "primary_no_flat"):
        d = report["analyses"][mode]
        contrasts = d["auc"]["morphology"]["contrasts"]
        row = [
            contrasts["measured-identity"],
            contrasts["logit_measured-logit_identity"],
            d["kappa"]["difference"],
        ]
        sensitivity.append([round(v, 4) for e in row for v in (e["value"], *e["ci"])])
        for i, name in ((0, "morphology"), (3, "spatial")):
            for contrast, est in d["auc"][name]["contrasts"].items():
                x, y = contrast.split("-")
                pair_scores = [d["auc"][p]["scores"] for p in PAIRS[i : i + 2]]
                mean = sum(s[x]["value"] - s[y]["value"] for s in pair_scores) / 2
                assert math.isclose(est["value"], mean, abs_tol=1e-12)
    assert sensitivity == numbers("tab:iiic-sensitivity")
    print("48 AUROCs, 8 pair counts, 27 sensitivity fields and paired mean differences agree.")


def check_text(report, fits):
    a = report["analyses"]["block368"]["auc"]
    body = TEX.split(r"\section{From Waveform Labels to Decisions}")[1].split(r"\subsection{Benchmarks}")[0]
    for scope, key in (
        ("morphology", "measured-identity"),
        ("morphology", "measured-content"),
        ("spatial", "measured-identity"),
        ("morphology_minus_spatial", "measured-identity"),
        ("morphology", "logit_measured-logit_identity"),
    ):
        est = a[scope]["contrasts"][key]
        for v in (est["value"], *est["ci"]):
            assert f"{v:.4f}" in body, (scope, key, v)
    for key in ("measured-identity", "measured-content"):
        row = fits["contrasts"][key]["morphology"]
        for v in (row["median"], *row["ci"]):
            assert f"{v:+.4f}" in TEX, (key, v)
    signal = json.loads((AUDITS / "tuev-source-attribution-20261213.json").read_bytes())["signal"]
    grid = json.loads((AUDITS / "tuev-mechanism-grid-20261214.json").read_bytes())["grid"]
    assert grid["n"] == signal["n_test"] and sum(grid["n"].values()) == 29421
    assert sum(grid["occupancy"]["delta-beta"][n]["coupled_units"] for n in grid["n"]) == 52202
    for cls in ("GPED", "PLED"):
        assert format(signal["strength"]["delta-beta"][cls]["ratio"]["value"], ".2f") in TEX
        assert format(signal["auc"][cls]["increment"]["value"], "+.3f") in TEX
        value = grid["rule_conditions_post_hoc"]["delta-beta"][cls]["persistence"]["sustained"]
        assert f"{100 * value:.1f}\\%" in TEX
    print("IIIC main-text contrasts, refit intervals and TUEV source totals agree.")


def check_decisions(report, switches):
    d = report["analyses"]["block368"]
    assert sum(d["class_counts"][2:]) == 9785 and d["n"] == 15778
    for i, cls in enumerate(report["classes"]):
        row = switches["by_true_class"][cls]
        matrix = row["identity_by_measured"]
        assert list(map(sum, matrix)) == d["confusions"]["identity"][i]
        assert list(map(sum, zip(*matrix))) == d["confusions"]["measured"][i]
        if i < 2:
            continue
        for k, values in (("lost_to", matrix[i]), ("recovered_from", list(zip(*matrix))[i])):
            assert [row[k][n] for n in ("Other", "SZ", "waveform", "space", "both")] == [
                values[0],
                values[1],
                values[i + 2 if i < 4 else i - 2],
                values[i ^ 1],
                values[7 - i],
            ]
    lateral = [switches["by_true_class"][c] for c in ("LPD", "LRDA")]
    assert sum(sum(x["lost_to"].values()) for x in lateral) == 785
    assert sum(sum(x["recovered_from"].values()) for x in lateral) == 209
    assert sum(x["lost_to"]["Other"] + x["lost_to"]["SZ"] for x in lateral) == 421
    assert sum(x["lost_to"]["waveform"] for x in lateral) == 125
    assert sum(d["confusions"]["identity"][4][:2]) == 737
    for model in ("identity", "measured"):
        assert f"{d['kappa'][model]['value']:.4f}" in TEX
        for dest in ("other_sz", "spatial", "morphology", "both"):
            assert format(d["destinations"][model][dest]["value"] * 100, ".2f") + r"\%" in TEX
    print("Both confusion matrices, paired margins and focal error counts agree.")


def check_plots():
    with tempfile.TemporaryDirectory() as out:
        for name in PLOTS:
            pdf = f"v7_{name}.pdf"
            assert TEX.count("{figures/" + pdf + "}") == 1
            subprocess.run(
                [sys.executable, str(HERE / f"{name}.py"), "--out", out],
                check=True,
                stdout=subprocess.DEVNULL,
            )
            assert digest(Path(out) / pdf) == digest(PAPER / "figures" / pdf), pdf
            print(f"{pdf} matches byte for byte.")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run without -O. These checks require assertions.")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--skip-plots", action="store_true")
    args = parser.parse_args()
    report, switches, fits = check_sources()
    check_tables(report)
    check_text(report, fits)
    check_decisions(report, switches)
    if not args.skip_plots:
        check_plots()
