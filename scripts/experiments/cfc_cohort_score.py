"""Paired, whole-patient bootstrap on existing predictions, no refits."""
import sys
from pathlib import Path

import numpy as np

import v6_atlas as va
import v6_atlas_features as vf
from cfc_cohort_data import read_json


def evaluate(y, groups, predictions):
    groups = np.unique(groups, return_inverse=True)[1].ravel()
    n = 1 + int(groups.max())
    draws = np.random.default_rng(1219).multinomial(n, np.full(n, 1 / n), size=2000)
    report = dict(n=len(y), positive=int(y.sum()), patients=n)
    mixed = [groups == k for k in range(n) if len(np.unique(y[groups == k])) > 1]
    report["patients_with_both_classes"] = len(mixed)
    for metric in ("pr_auc", "auroc"):
        pts = {k: va.score(y, p, metric) for k, p in predictions.items()}
        boots = va.boot_scores(y, predictions, metric, groups, draws)
        by_subject = {k: np.array([va.score(y[m], p[m], metric) for m in mixed])
                      for k, p in predictions.items()}
        for k, p in predictions.items():
            for i in (0, 117, 915):
                if np.isfinite(boots[k][i]):
                    manual = va.score(y, p, metric, weight=draws[i, groups])
                    vf.require(abs(boots[k][i] - manual) < 1e-12, "bootstrap check")
        out = dict(scores={k: va.interval(pts[k], boots[k]) for k in predictions})
        pairs = [("F_MI", "F")]
        if "PBHR" in pts:
            pairs.extend([("PBHR", "F_MI"), ("fine", "F_MI"), ("env", "F_MI"),
                          ("PBHR", "fine"), ("PBHR", "env")])
        for a, b in pairs:
            d = by_subject[a] - by_subject[b]
            out[a + "_vs_" + b] = dict(**va.interval(pts[a] - pts[b], boots[a] - boots[b]),
                                       patients_positive=int((d > 0).sum()),
                                       patients_negative=int((d < 0).sum()),
                                       median_subject_delta=float(np.median(d)))
        report[metric] = out
    return report


def main(mode):
    orig = read_json(Path("siena.json"))
    for name in ("y", "groups"):
        vf.require(vf.sha("siena_" + name + ".npy") == orig["sha256_" + name], name)
    vf.require(vf.sha("audited.npz") == read_json(Path("annotations.json"))["output_sha256"], "labels")
    raw = np.load("siena_y.npy")
    ids = np.load("siena_groups.npy")
    checked = np.load("audited.npz")
    keep = checked["keep"]
    vf.require(vf.sha("baseline.npz") ==
               read_json(Path("tusz-baseline.json"))["prediction_sha256"], "predictions")
    preds = dict(np.load("baseline.npz"))
    if mode == "structure":
        for arm in ("PBHR", "fine", "env"):
            path = Path(arm + ".npy")
            vf.require(vf.sha(path) == read_json(path.with_suffix(".json"))["prediction_sha256"],
                       "prediction digest")
            preds[arm] = np.load(path)
    out = {}
    for name, y, mask in (("audited", checked["y"], keep), ("cached", raw, np.ones_like(keep))):
        print(name, mode)
        out[name] = evaluate(y[mask], ids[mask], {k: v[mask] for k, v in preds.items()})
        print(out[name]["pr_auc"]["F_MI_vs_F"])
    vf.write_json(Path(mode + "-score.json"), out)


if __name__ == "__main__":
    main(sys.argv[1])
