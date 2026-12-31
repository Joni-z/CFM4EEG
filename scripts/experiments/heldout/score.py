"""Score the held rows, bind the original base, and save reusable training logits."""
import argparse
from copy import deepcopy
import functools
import json
from pathlib import Path

import numpy as np
import torch
from sklearn.metrics import cohen_kappa_score

from paclock_bench.data.datasets import WindowDataset
from paclock_bench.models import couplet
from paclock_bench.models.build import build_model
from paclock_bench.paths import expand
from ..cross_dataset import LENGTH
from .folds import (SEEDS, FOLDS, config, digest, encoder_rows, fold_config, load_folds,
                    require, units)


def save_json(path, values):
    with path.open("x") as file:
        json.dump(values, file, allow_nan=False, indent=1)
        file.write("\n")


def save_npz(path, **arrays):
    with path.open("xb") as file:
        np.savez(file, **arrays)


def data(name, split):
    require(split in ("train", "val"), "closed split")
    ds = WindowDataset(expand(config(name)["data_root"]), split, preload=False)
    require(ds.rows is None and ds.shape == (16, LENGTH[name]), "different input layout")
    return ds.signals, ds.labels.reshape(-1).astype(int)


def read_base(run, recipe, seed):
    rec = json.loads((run / "validation_result.json").read_text())
    cfg = dict(recipe, seed=seed)
    curve = np.asarray(rec["val_curve"])
    require(rec["config"] == cfg and rec["seed"] == seed and rec["test_evaluated"] is False,
            "config or split mismatch")
    require(rec["stopped_by"] in ("epochs", "patience") and len(curve) == rec["epochs_run"]
            and rec["best_val_index"] == int(curve.argmax()) and rec["best_val"] == curve.max(),
            "wrong epoch")
    if "heldout" in recipe:
        end = next((j+1 for j in range(7, 20) if j < len(curve) and j-curve[:j+1].argmax() >= 7), 20)
        require(len(curve) == end, "unexpected early stopping")
    else:
        require(len(curve) == 20, "incomplete base")
    state = torch.load(run / "best.pt", map_location="cpu", weights_only=False)
    require(state["config"] == cfg and state["best_val"] == rec["best_val"]
            and state["tag"] == rec["best_val_tag"], "wrong selected checkpoint")
    return state, dict(epoch=rec["best_val_index"] + 1, ran=len(curve), kappa=rec["best_val"],
                       seconds=rec["wall_time_sec"], sha256=digest(run / "best.pt"))


def build(state, length, device, transfer=False):
    model = build_model(state["config"], (16, length))
    weights = dict(state["model"])
    if transfer and model.couplet is not None:
        weights["couplet._extra_state"] = model.couplet.signature
    model.load_state_dict(weights, strict=True)
    return model.to(device).eval()


def batches(x, rows, batch=128):
    for i in range(0, len(rows), batch):
        index = rows[i:i+batch]
        yield index, torch.from_numpy(np.asarray(x[index], dtype="f4"))


@torch.no_grad()
def run(model, x, rows, device):
    logits = torch.cat([model(raw.to(device)).float().cpu() for _, raw in batches(x, rows)]).numpy()
    require(logits.shape == (len(rows), 6) and np.isfinite(logits).all(), "invalid predictions")
    return logits


def check_validation(logits, y, audit):
    k = float(cohen_kappa_score(y, logits.argmax(1)))
    require(abs(k - audit["kappa"]) < .003, f"validation replay {k} vs {audit['kappa']}")
    audit["replay"] = k


@torch.no_grad()
def measure(name, out, split, device, mapping):
    x, y = data(name, split)
    real = couplet.Couplet(name, LENGTH[name], 6, "real").to(device)
    perm = couplet.Couplet(name, LENGTH[name], 6, "perm").to(device)
    values = dict(real=[], perm=[])
    zero = np.empty(len(y), bool)
    for rows, raw in batches(x, np.arange(len(y))):
        zero[rows] = ~np.any(raw.numpy(), axis=(1, 2))
        signal = raw.to(device)
        values["real"].append(real.measure(signal).cpu())
        values["perm"].append(perm.measure(signal, couplet.permutation_indices(raw).to(device)).cpu())
    if split == "train" and name == "iiic":
        require(zero.sum() == 813, "IIIC zero count")
    save_npz(out / f"columns-{split}.npz", y=y, zero=zero, unit=units(name, split, len(y), mapping),
             **{key: torch.cat(value).numpy() for key, value in values.items()})


def score(name, out, base, seed, device):
    f, audit = load_folds(name, out)
    root = Path(expand(config(name)["data_root"]))
    require(audit["manifest"] == digest(root / "manifest.json")
            and audit["labels"] == digest(root / "train_labels.npy"), "different training data")
    x, y = data(name, "train")
    vx, vy = data(name, "val")
    require(np.array_equal(y, f["y"]), "training order")
    state, full = read_base(base, config(name), seed)
    model = build(state, LENGTH[name], device)
    val = run(model, vx, np.arange(len(vy)), device)
    check_validation(val, vy, full)
    seen = run(model, x, np.arange(len(y)), device)
    del model
    scores = np.full_like(seen, np.nan)
    records = []
    for i in FOLDS:
        cfg = fold_config(name, i, audit["sha256"])
        folder = out / "runs" / cfg["name"] / f"seed{seed}"
        state, rec = read_base(folder, cfg, seed)
        fit, drop = encoder_rows(f, i)
        progress = json.loads((folder / "progress.json").read_text())
        require(progress["class_counts"]["train"] == np.bincount(y[fit], minlength=6).tolist(),
                "wrong training population")
        model = build(state, LENGTH[name], device)
        check_validation(run(model, vx, np.arange(len(vy)), device), vy, rec)
        idx = np.flatnonzero(f["outer"] == i)
        require(np.isnan(scores[idx]).all(), "already scored")
        scores[idx] = run(model, x, idx, device)
        del model
        records.append(dict(fold=i, fit=len(fit), held=len(idx), removed=len(drop), **rec))
    require(np.isfinite(scores).all(), "incomplete OOF")
    path = out / f"oof-seed{seed}.npz"
    save_npz(path, logits=scores, seen=seen, val=val, y=y, val_y=vy, outer=f["outer"],
             inner=f["inner"], seed=seed, fold_sha256=audit["sha256"])
    save_json(out / f"score-seed{seed}.json", dict(dataset=name, seed=seed, full=full,
              folds=records, oof_sha256=digest(path), fold_sha256=audit["sha256"]))


def package(state, head):
    """Add only the existing Couplet state. Preserve the original base tensors exactly."""
    cfg = deepcopy(state["config"])
    name, _, arm = head.signature
    require(cfg == dict(config(name), seed=cfg["seed"]), "not an unmodified full base")
    cfg["model_kwargs"]["couplet"] = arm
    cfg["name"] = f"couplet-heldout-{name}-{arm}"
    model = dict(state["model"])
    require(not any(k.startswith("couplet.") for k in model), "unexpected coupling")
    model.update({"couplet."+k: v for k, v in head.state_dict().items()})
    return dict(config=cfg, model=model, purpose="fixed base plus train-only Couplet")


def check_state(state, reloaded):
    for k, v in state["model"].items():
        w = reloaded["model"][k]
        require(v.dtype == w.dtype and torch.equal(v, w), f"changed base tensor: {k}")
    require(all(k in state["model"] or k.startswith("couplet.") for k in reloaded["model"]),
            "unknown extra state")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("stage", choices=("columns", "score"))
    ap.add_argument("name", choices=LENGTH)
    ap.add_argument("out", type=Path)
    ap.add_argument("--base", type=Path, help="Full base directory including seed")
    ap.add_argument("--mapping", type=Path)
    ap.add_argument("--device", default="cuda")
    ap.add_argument("--seed", type=int, choices=SEEDS)
    args = ap.parse_args()
    if args.stage == "columns":
        couplet._cut = functools.lru_cache(maxsize=20000)(couplet._cut)
        for split in ("train", "val"):
            measure(args.name, args.out, split, args.device, args.mapping)
    else:
        require(args.base is not None and args.seed is not None, "missing base or seed")
        score(args.name, args.out, args.base, args.seed, args.device)
