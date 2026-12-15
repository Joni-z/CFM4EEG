"""Post hoc IIIC sensitivity after the primary atlas disclosed training-median fills.

No test prediction is refitted. Keep only complete test windows, without
compressing resampling blocks. Report this separately from the fixed plan.
"""
import argparse
import json
from pathlib import Path

import numpy as np
from sklearn.metrics import cohen_kappa_score

if __package__:
    from . import v6_atlas as atlas
else:
    import v6_atlas as atlas

vf = atlas.vf


def main(root, out):
    d = "iiic"
    data, features = vf.paths(root, d)
    run = out / d
    report = json.loads((run / "report.json").read_text())
    approved = json.loads((run / "validation.json").read_text())
    vf.require(vf.sha(run / "report.json") == approved["report_sha256"], "Primary report changed")
    vf.require(vf.sha(run / "predictions.npz") == report["prediction_sha256"], "Predictions changed")
    vf.require(vf.sha(run / "bootstrap.npz") == report["bootstrap"]["sha256"], "Draws changed")
    split = report["inputs"]["splits"]["test"]
    for name, expected in split["source_sha256"].items():
        path = data / name if name in ("test_labels.npy", "test_signals.npy") else features / name
        if name == "mi.npy":
            path = run / name
        vf.require(vf.sha(path) == expected, name)
    x, missing, medians = vf.existing(features, "test", json.loads((features / "qc.json").read_text()))
    joint = (x == np.array(medians, dtype="f4")).all(-1)
    vf.require(missing == split["missing_by_feature"] == [int(joint.sum())] * 19, "Ambiguous missing mask")
    raw = np.load(data / "test_signals.npy", mmap_mode="r")
    vf.require(np.all(np.ptp(raw[joint], axis=-1) == 0), "Non-flat imputed channel")
    keep = ~joint.any(1)
    y = np.load(data / "test_labels.npy").ravel()
    classes = atlas.CLASSES[d]
    sizes = {name: dict(all=int((y == i).sum()), complete=int(((y == i) & keep).sum()))
             for i, name in enumerate(classes)}
    groups = (np.arange(len(y)) // 368)[keep]
    draws = np.load(run / "bootstrap.npz")["draws"]
    pred = np.load(run / "predictions.npz")
    estimates, samples = {}, {}
    for arm in ("F", "F+P"):
        p = pred[arm][keep]
        estimates[arm] = cohen_kappa_score(y[keep], p)
        samples[arm] = atlas.kappa_bootstrap(y[keep], p, groups, draws)
        for row, estimate in zip(draws[:10], samples[arm][:10]):
            np.testing.assert_allclose(cohen_kappa_score(y[keep], p, sample_weight=row[groups]), estimate,
                                       rtol=0, atol=1e-12)
    delta = atlas.interval(estimates["F+P"] - estimates["F"], samples["F+P"] - samples["F"])
    ratios = atlas.label_map(d, y[keep], np.load(run / "mi.npy")[keep], groups, draws)["delta-beta"]
    result = dict(analysis="Exploratory complete-window sensitivity, unchanged models",
                  report_sha256=approved["report_sha256"], code_sha256=vf.sha(__file__),
                  n_test=len(y), n_complete=int(keep.sum()), imputed_channels=int(joint.sum()),
                  classes=sizes, scores=estimates, increment=delta, delta_beta=ratios)
    vf.write_json(run / "complete_test.json", result)
    print(result)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root", required=True, type=Path)
    p.add_argument("--out", required=True, type=Path)
    a = p.parse_args()
    main(a.root, a.out)
