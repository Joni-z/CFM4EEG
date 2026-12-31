"""Learn fixed Couplet heads using only source training rows, then score source validation."""
import argparse
import json
from pathlib import Path

import numpy as np
import torch

from ..cross_dataset import LENGTH
from .fit import RIDGE, apply_layer, cross_fit, fit_layer
from .folds import SEEDS, config, digest, load_folds, require
from .score import (build, check_state, data, package, read_base, run, save_json, save_npz)


def learn(name, out, base, seed):
    f, audit = load_folds(name, out)
    scores = out / f"oof-seed{seed}.npz"
    rec = json.loads((out / f"score-seed{seed}.json").read_text())
    require(rec["oof_sha256"] == digest(scores) and rec["fold_sha256"] == audit["sha256"], "stale scores")
    state, full = read_base(base, config(name), seed)
    require(full["sha256"] == rec["full"]["sha256"], "base changed")
    with np.load(scores) as file:
        raw = dict(file)
    with np.load(out / "columns-train.npz") as file:
        train = dict(file)
    with np.load(out / "columns-val.npz") as file:
        val = dict(file)
    y = f["y"]
    require(np.array_equal(raw["y"], y) and np.array_equal(train["y"], y)
            and np.array_equal(train["unit"], f["unit"])
            and np.array_equal(val["y"], raw["val_y"])
            and all(np.array_equal(raw[k], f[k]) for k in ("inner", "outer")), "score/column mismatch")
    model_root = out / "models" / f"seed{seed}"
    model_root.mkdir(parents=True, exist_ok=True)
    pred, log = {}, {}
    for arm in ("real", "perm"):
        x = train[arm]
        for mode, z in (("oof", raw["logits"]), ("seen", raw["seen"])):
            key = f"{mode}_{arm}"
            head, log[key] = fit_layer(name, arm, x, z, y, f.get("wave", f["component"]),
                                       np.arange(len(y)), f["outer"])
            bundle = package(state, head)
            path = model_root / f"{key}.pt"
            with path.open("xb") as file:
                torch.save(bundle, file)
            saved = torch.load(path, map_location="cpu", weights_only=False)
            check_state(state, saved)
            replay = build(saved, LENGTH[name], "cpu")
            manual = apply_layer(head, val[arm], raw["val"])
            require(np.array_equal(apply_layer(replay.couplet, val[arm], raw["val"]), manual), "head changed")
            pred[key] = manual
            log[key]["sha256"] = digest(path)
            print(seed, key, "fitted", flush=True)
        for ref in (False, True):
            key = ("reference_" if ref else "strict_") + arm
            pred[key], log[key] = cross_fit(name, arm, x, raw["logits"], f, ref)
            print(seed, key, "fitted", flush=True)
    save_npz(out / f"pred-seed{seed}.npz", **pred)
    save_json(out / f"fit-seed{seed}.json", dict(grid=RIDGE, seed=seed, name=name, fits=log))


def replay(name, out, seed, device):
    """Compare direct checkpoint inference with factored scores over every validation row."""
    vx, vy = data(name, "val")
    audit = json.loads((out / f"fit-seed{seed}.json").read_text())
    gaps = {}
    with np.load(out / f"pred-seed{seed}.npz") as pred:
        for mode in ("oof", "seen"):
            for arm in ("real", "perm"):
                key = f"{mode}_{arm}"
                path = out / "models" / f"seed{seed}" / f"{key}.pt"
                require(digest(path) == audit["fits"][key]["sha256"], "bad model hash")
                saved = torch.load(path, map_location="cpu", weights_only=False)
                net = build(saved, LENGTH[name], device)
                actual = run(net, vx, np.arange(len(vy)), device)
                gap = float(np.abs(actual - pred[key]).max())
                diff = int((actual.argmax(1) != pred[key].argmax(1)).sum())
                require(gap < 1.e-4 and diff == 0, f"{key} replay gap {gap}, mismatches {diff}")
                gaps[key] = dict(gap=gap, flips=diff, count=len(vy))
                del net
    save_json(out / f"replay-seed{seed}.json", gaps)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("stage", choices=("learn", "replay"))
    ap.add_argument("name", choices=LENGTH)
    ap.add_argument("out", type=Path)
    ap.add_argument("--base", type=Path)
    ap.add_argument("--seed", type=int, choices=SEEDS, required=True)
    ap.add_argument("--device", default="cuda")
    args = ap.parse_args()
    if args.stage == "learn":
        learn(args.name, args.out, args.base, args.seed)
    else:
        replay(args.name, args.out, args.seed, args.device)
