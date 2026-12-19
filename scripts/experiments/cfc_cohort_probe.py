"""Fixed probes for CHB-MIT grid sensitivity and TUSZ to Siena transfer.

Run in private scratch with v6 scripts and outputs of cfc_cohort_data.py.
Only export aggregate JSONs. Predictions are private.
"""
import sys
from pathlib import Path

import numpy as np

import v6_atlas as va
import v6_atlas_features as vf
from cfc_cohort_data import read_json

MASKS = {"val": "072fb03fe566c80bcf489e46a709f7cd1c9aeb1b7dbda73826531b76a4e7dd08",
         "test": "be4d4481c441159b1ac74786ae02c91ddf32e803fb528f85f5c12c6bf54fe7ce"}


def source(root, dataset):
    data = vf.paths(root, dataset)[0]
    vf.check_manifest(data, dataset)
    ref = root / "CFM4EEG-v6-atlas-20261215/results" / dataset
    report = read_json(ref / "report.json")
    vf.require(vf.sha(ref / "report.json") == read_json(ref / "validation.json")["report_sha256"],
               "changed v6 report")
    x, y = [], []
    for split in vf.SPLITS:
        sy, sx = data / f"{split}_labels.npy", ref / f"{split}_summaries.npy"
        meta = report["inputs"]["splits"][split]
        vf.require(vf.sha(sy) == meta["source_sha256"][sy.name] and
                   vf.sha(sx) == meta["summary_sha256"], "changed inputs")
        x.append(np.load(sx, mmap_mode="r"))
        y.append(np.load(sy).ravel())
        vf.require(x[-1].shape == (len(y[-1]), 114), "columns")
    return x, y, report


def score_grid(y, pred, split):
    path = Path(f"old-{split}-natural-grid-mask.npy")
    vf.require(vf.sha(path) == MASKS[split], "changed CHB mask")
    mask = np.load(path)
    vf.require(mask.shape == y.shape and mask.dtype == bool and np.all(y[~mask] == 1)
               and int((~mask).sum()) == {"val": 90, "test": 162}[split], "invalid CHB mask")
    both = {}
    for name, m in [("enriched", np.ones_like(mask)), ("natural", mask)]:
        a, b = [va.score(y[m], p[m], "pr_auc") for p in pred]
        both[name] = dict(n=int(m.sum()), positive=int(y[m].sum()), F=a, F_MI=b, delta=b - a)
    return both


def fit_baseline(root, dataset):
    x, y, report = source(root, dataset)
    c = {"tusz": .01, "chbmit": .1}[dataset]
    vf.require(report["validation"]["F"]["C"] == c, "wrong C")
    if dataset == "tusz":
        path = Path("siena_X.npy")
        vf.require(vf.sha(path) == read_json(Path("siena.json"))["sha256_X"], "Siena input")
        x.append(np.load(path))
    replay, preds = {}, []
    for name in ("F", "F+P"):
        train, *other = va.design(x, name)
        model = va.fit(train, y[0], c)
        print(dataset, name, model.n_iter_)
        pred = [va.predict(model, v, "pr_auc") for v in other]
        val = va.score(y[1], pred[0], "pr_auc")
        test = va.score(y[2], pred[1], "pr_auc")
        error = max(abs(val - report["validation"][name]["score"]),
                    abs(test - report["test"]["scores"][name]["value"]))
        vf.require(error < 1e-7, (name, error, val, test))
        replay[name] = dict(val=val, test=test, error=error)
        preds.append(pred)
        del train, other
    out = dict(source_replay=replay, C=c)
    if dataset == "chbmit":
        out["masks"] = MASKS
        for i, split in enumerate(("val", "test")):
            out[split] = score_grid(y[i + 1], [p[i] for p in preds], split)
    else:
        np.savez("baseline.npz", F=preds[0][-1], F_MI=preds[1][-1])
        out["prediction_sha256"] = vf.sha("baseline.npz")
    vf.write_json(Path(dataset + "-baseline.json"), out)


if __name__ == "__main__":
    fit_baseline(Path(sys.argv[1]), sys.argv[2])
