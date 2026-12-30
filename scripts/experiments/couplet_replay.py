"""Fit the real and permuted coupling branches on the scores one host logged while training.

A branch trained with `couplet_separate` never changes its host, so its weights follow from
the host's per-step training scores alone. One host training (`log_host_scores: true`) therefore
yields the off, real and perm arms. tests/test_couplet_replay.py checks this against joint training.

Usage: couplet_replay.py <run directory>... [--device cuda]
Writes replay.json (aggregates) and replay_weights.pt next to each run. No test file is opened.
"""
import argparse
import json
from pathlib import Path

import numpy as np
import torch
from torch import nn
from torch.nn import functional as F

from paclock_bench.models.couplet import Couplet, permutation_indices, window_keys
from paclock_bench.paths import expand
from paclock_bench.training.losses import build_loss
from paclock_bench.training.metrics import compute_metrics
from paclock_bench.training.recipe_runtime import make_schedule
from paclock_bench.training.train import build_optimizer

ARMS = ("real", "perm")


class Branch(nn.Module):
    """What build_optimizer needs: one module whose only parameter is the branch weight."""

    def __init__(self, cfg, shape, arm):
        super().__init__()
        self.couplet = Couplet(cfg["dataset"], shape[-1], cfg["num_classes"], arm, cfg["sample_rate"])


def measure(signals, branches, device, batch=256):
    """Raw columns of every window for each arm, and the window keys."""
    columns, keys = {a: [] for a in branches}, []
    for i in range(0, len(signals), batch):
        x = torch.from_numpy(np.array(signals[i:i + batch], dtype=np.float32))
        keys.append(window_keys(x))
        cut = permutation_indices(x).to(device)
        for arm, b in branches.items():
            columns[arm].append(b.couplet.measure(x.to(device), cut if arm == "perm" else None).cpu())
    return {a: torch.cat(v) for a, v in columns.items()}, np.concatenate(keys)


def rows_of(keys, wanted):
    order = np.argsort(keys, kind="stable")
    at = np.searchsorted(keys[order], wanted)
    if (at >= len(keys)).any() or (keys[order][np.minimum(at, len(keys) - 1)] != wanted).any():
        raise ValueError("A logged window is not in the training split")
    return order[at]


def fit(branch, cfg, columns, epochs, criterion):
    """Replay every optimizer step of the branch. Returns its weight after each epoch."""
    optimizer = build_optimizer(branch, cfg)
    scheduler = make_schedule(optimizer, cfg, epochs[0]["steps"])
    weights, size = [], cfg["batch_size"]
    for e in epochs:
        for i in range(0, len(e["y"]), size):
            scores = e["logits"][i:i + size] + F.linear(columns[e["rows"][i:i + size]], branch.couplet.weight)
            optimizer.zero_grad(set_to_none=True)
            criterion(scores, e["y"][i:i + size]).backward()
            if cfg.get("grad_clip"):
                nn.utils.clip_grad_norm_([branch.couplet.weight], cfg["grad_clip"])
            optimizer.step()
            if scheduler is not None:
                scheduler.step()
        weights.append(branch.couplet.weight.detach().clone())
    return weights


def replay(run, train, val, val_labels, device):
    cfg = json.loads((run / "validation_result.json").read_text())["config"]
    curve = json.loads((run / "validation_result.json").read_text())["val_curve"]
    branches = {a: Branch(cfg, train.shape, a).to(device) for a in ARMS}
    raw, keys = measure(train, branches, device)
    raw_val, _ = measure(val, branches, device)
    logged = [np.load(p) for p in sorted(run.glob("host_scores_*.npz"))]
    if len(logged) != cfg["epochs"] or len(curve) != cfg["epochs"]:
        raise ValueError(f"Unfinished host training: {run}")
    epochs = [{"rows": torch.from_numpy(rows_of(keys, z["keys"])), "y": torch.from_numpy(z["y"]).long(),
               "logits": torch.from_numpy(z["logits"]), "steps": int(z["steps"])} for z in logged]
    host_val = [torch.from_numpy(z["val_logits"]) for z in logged]
    score = lambda z: {k: float(v) for k, v in compute_metrics(val_labels, z.numpy(), cfg["num_classes"]).items()}
    out = {"seed": cfg["seed"], "name": cfg["name"], "test_evaluated": False, "arms": {"off": [score(z) for z in host_val]}}
    if any(abs(m["cohen_kappa"] - c) > 1e-8 for m, c in zip(out["arms"]["off"], curve)):
        raise ValueError("Logged validation scores do not reproduce the recorded curve")
    kept = {}
    for arm, b in branches.items():
        b.couplet.set_statistics(raw[arm].to(device))
        b.cpu()
        columns, columns_val = b.couplet.standardize(raw[arm]), b.couplet.standardize(raw_val[arm])
        weights = fit(b, cfg, columns, epochs, build_loss(cfg))
        out["arms"][arm] = [score(z + F.linear(columns_val, w)) for z, w in zip(host_val, weights)]
        kept[arm] = {"weights": weights, **{k: getattr(b.couplet, k) for k in ("fill", "center", "scale")}}
    torch.save(kept, run / "replay_weights.pt")
    (run / "replay.json").write_text(json.dumps(out, indent=1) + "\n")
    return out


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("runs", type=Path, nargs="+")
    parser.add_argument("--device", default="cuda")
    args = parser.parse_args()
    for run in args.runs:
        root = Path(expand(json.loads((run / "validation_result.json").read_text())["config"]["data_root"]))
        load = lambda n: np.load(root / f"{n}.npy", mmap_mode="r")
        result = replay(run, load("train_signals"), load("val_signals"), np.array(load("val_labels")).reshape(-1), args.device)
        print(run, {a: round(max(m["cohen_kappa"] for m in v), 4) for a, v in result["arms"].items()}, flush=True)
