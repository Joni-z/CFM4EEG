"""Train-only summaries, frozen probe and external scores, no Siena refitting.

Run after the main TUSZ merge. Select columns from its train-only summary.
"""
import argparse
import os
from pathlib import Path

import numpy as np

import cfc_structure_features as sf
import v6_atlas as va
import v6_atlas_features as vf
from cfc_cohort_data import read_json
from cfc_cohort_probe import source
from cfc_cohort_structure import STEP

FEATURES = dict(PBHR=list("PBHR"), fine=[f"fine{i}" for i in range(1, 5)],
                env=[f"env{i}" for i in range(1, 5)])


def target(names):
    n = len(np.load("siena_y.npy"))
    x = np.empty((n, 16, len(names)), dtype="f4")
    idx = [sf.NAMES.index(k) for k in names]
    for k, a in enumerate(range(0, n, STEP)):
        f = Path(f"structure-{k}.npy")
        m = read_json(f.with_suffix(".json"))
        vf.require((m["a"], m["b"], m["sha"], m["names"], m["code"]) ==
                   (a, min(a + STEP, n), vf.sha(f), list(sf.NAMES), vf.sha(sf.__file__)), str(f))
        x[a:a+STEP] = np.load(f)[:, :, idx]
    return x


def summarize(raw, medians):
    miss = (~np.isfinite(raw))
    x = np.where(miss, np.array(medians, dtype="f4"), raw)
    return vf.summarize(x), miss.sum((0, 1)).tolist()


def prepare(root):
    path = root / "CFM4EEG-structure-20261219/data/tusz"
    names = sum(FEATURES.values(), [])
    meta = read_json(path / "summary.json")
    vf.require(meta["code"]["cfc_structure_features.py"] == vf.sha(sf.__file__),
               "source descriptor implementation mismatch")
    f = path / "train_X.npy"
    vf.require(meta["train"] == vf.sha(f), "source digest")
    idx = [meta["names"].index(k) for k in names]
    med = [meta["medians"][j] for j in idx]
    miss = [meta["missing"]["train"][k] for k in names]
    vf.require(np.isfinite(med).all(), "source imputation")
    cols = [6 * j + k for j in idx for k in range(6)]
    train = np.load(f, mmap_mode="r")[:, cols].copy(order="C")
    vf.require(train.shape == (vf.COHORTS["tusz"][0][0], len(cols)), "train shape")
    test, miss_target = summarize(target(names), med)
    np.save("transfer_train.npy", train)
    np.save("transfer_test.npy", test)
    vf.write_json(Path("transfer.json"), dict(names=names, train_missing=miss,
                  target_missing=miss_target, medians=med, code=vf.sha(sf.__file__),
                  source=vf.sha("transfer_train.npy"), target=vf.sha("transfer_test.npy")))


def check(root):
    path = root / "CFM4EEG-structure-20261219/data/tusz"
    meta = read_json(path / "summary.json")
    ours = read_json(Path("transfer.json"))
    idx = [meta["names"].index(k) for k in ours["names"]]
    vf.require([meta["medians"][i] for i in idx] == ours["medians"], "source median drift")
    p = path / "train_X.npy"
    vf.require(meta["train"] == vf.sha(p), "main summaries")
    x = np.load(p, mmap_mode="r")
    y = np.load("transfer_train.npy", mmap_mode="r")
    cols = [j * 6 + k for j in idx for k in range(6)]
    for a in range(0, len(x), 2048):
        vf.require(np.array_equal(x[a:a+2048, cols], y[a:a+2048]), "training feature drift")
    vf.write_json(Path("transfer-check.json"), dict(main=meta["train"], source=vf.sha("transfer_train.npy"),
                  train_shape=list(y.shape), summaries_identical=True, medians_identical=True))


def fit(root, arm):
    x, y, report = source(root, "tusz")
    m = read_json(Path("transfer.json"))
    vf.require(vf.sha("transfer_train.npy") == m["source"] and
               vf.sha("transfer_test.npy") == m["target"], "transfer inputs")
    vf.require(vf.sha("siena_X.npy") == read_json(Path("siena.json"))["sha256_X"], "Siena baseline")
    cols = [m["names"].index(k)*6+j for k in FEATURES[arm] for j in range(6)]
    train = np.column_stack((x[0], np.load("transfer_train.npy")[:, cols]))
    target_x = np.column_stack((np.load("siena_X.npy"), np.load("transfer_test.npy")[:, cols]))
    train, target_x = va.design([train, target_x], "F+P")
    vf.require(report["validation"]["F"]["C"] == .01 and train.shape[1] == 138, "source protocol")
    model = va.fit(train, y[0], .01)
    pred = va.predict(model, target_x, "pr_auc")
    np.save(arm + ".npy", pred)
    vf.write_json(Path(arm + ".json"), dict(features=FEATURES[arm], C=.01, dimensions=train.shape[1],
                  prediction_sha256=vf.sha(arm + ".npy"), iterations=int(model.n_iter_[0]),
                  job=os.environ.get("SLURM_JOB_ID")))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("root", type=Path)
    parser.add_argument("stage", choices=("prepare", "check", *FEATURES))
    args = parser.parse_args()
    if args.stage == "prepare":
        prepare(args.root)
    elif args.stage == "check":
        check(args.root)
    else:
        fit(args.root, args.stage)
