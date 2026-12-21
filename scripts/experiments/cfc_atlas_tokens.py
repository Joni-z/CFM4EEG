"""E7: do trained networks without any coupling input still miss these relations?

    python cfc_atlas_tokens.py ROOT OUT COHORT embed|probe

embed  penultimate embedding of the frozen two-axis model with rotation off
probe  add coupling columns to that embedding, against permuted columns

The network has fitted the training split, so its training embeddings are not
comparable with held-out ones. Probes are therefore fitted and scored on
validation and test patients together, in ten patient-disjoint folds.
"""
import argparse
import json
import os
import sys
from pathlib import Path

import numpy as np
import torch

if __package__:
    from . import cfc_atlas_probe as probe, cfc_atlas_report as rep
else:
    import cfc_atlas_probe as probe
    import cfc_atlas_report as rep

vf = probe.vf
MODELS = {
    "tuev": "CFM4EEG-inject-20261205/runs/tuev-twoaxis_inject_identity_torch_20261205/seed2",
    "iiic": "CFM4EEG-identity-20261203/runs/iiic-twoaxis_identity_torch_20261203/seed0",
    "isruc": "CFM4EEG-identity-20261203/runs/isruc-twoaxis_identity_torch_20261203/seed0",
    "tusz": "CFM4EEG-identity-20261203/runs/tusz-twoaxis_identity_torch_20261203/seed0",
}
CODE = "CFM4EEG-identity-20261203/source"
GRID = (1e-6, 1e-5, 1e-4, 1e-3, 1e-2, 1e-1)


@torch.no_grad()
def embed(root, out, dataset):
    sys.path.insert(0, str(root / CODE))
    from paclock_bench.models.build import build_model
    from paclock_bench.models.paclock.head import ClassificationHead

    path = root / MODELS[dataset] / "best.pt"
    saved = torch.load(path, map_location="cpu", weights_only=False)
    cfg = saved["config"]
    vf.require(cfg["dataset"] == dataset, "wrong checkpoint")
    folder = out / dataset / "tokens"
    folder.mkdir(exist_ok=True)
    data, _ = vf.paths(root, dataset)
    record = dict(checkpoint=str(path), sha256=vf.sha(path), best_val=saved.get("best_val"), job=os.getenv("SLURM_JOB_ID"))
    model = None
    for s in ("val", "test"):
        x = np.load(data / f"{s}_signals.npy", mmap_mode="r")
        x = x.reshape(-1, *x.shape[-2:])
        y = np.load(data / f"{s}_labels.npy").reshape(-1).astype(int)
        if model is None:
            model = build_model(cfg, tuple(x.shape[1:]))
            model.load_state_dict(saved["model"], strict=True)
            model.eval().cuda()
            vf.require(model.frontend.pac_token_mode == "identity", "rotation must be off")
            head = next(m for m in model.modules() if isinstance(m, ClassificationHead))
            caught = {}
            head.proj.register_forward_pre_hook(lambda _, v: caught.__setitem__("x", v[0]))
        z, e = [], []
        for a in range(0, len(x), 64):
            z.append(model(torch.as_tensor(np.array(x[a:a + 64]), device="cuda").float()).float().cpu())
            e.append(caught["x"].float().flatten(1).cpu())
        z, e = torch.cat(z).numpy(), torch.cat(e).numpy()
        two = np.c_[np.zeros(len(z)), z] if z.shape[1] == 1 else z
        record[s] = dict(metric=rep.metric(dataset, y, two)[0], width=e.shape[1], n=len(e))
        np.savez(folder / f"{s}.npz", embedding=e, logits=two)
        print(dataset, s, record[s], record["best_val"], flush=True)
    vf.write_json(folder / "embed.json", record)


def groups(split, count=10):
    """Patient folds in which every training part contains every class."""
    for seed in range(200):
        fold = np.random.default_rng([rep.SEED, seed]).permutation(split.n) % count
        if all((split.count[fold != f].sum(0) > 0).all() for f in range(count)):
            return fold[split.g]
    raise ValueError("no usable patient folds")


def run(root, out, dataset):
    cohort = probe.Cohort(root, out, dataset)
    splits = rep.load(root, out, dataset)
    split = rep.pool(splits)
    folder = out / dataset / "tokens"
    device = cohort.device
    rows = {s: torch.as_tensor(np.flatnonzero(splits[s].keep), device=device) for s in ("val", "test")}
    base = {}
    for s in rows:
        with np.load(folder / f"{s}.npz") as z:
            base[s] = torch.as_tensor(z["embedding"], device=device).double()[rows[s]]
    base = torch.cat([base["val"], base["test"]])
    y, fold = torch.as_tensor(split.y, device=device), torch.as_tensor(groups(split), device=device)
    pool = dict(probe.candidates())
    chosen = json.loads((out / dataset / "probe/selection.json").read_text())["chosen"]
    plan = {t: lambda a, t=t: [probe.strength(t, a)] for t in probe.MAIN}
    plan["four"] = lambda a: [probe.strength(t, a) for t in probe.MAIN]
    if chosen:
        plan["selected"] = lambda a: [pool[k](a) for k in chosen]

    def score(blocks, c):
        x = base if not blocks else torch.cat([base, torch.cat([cohort.matrix(blocks, s, rows[s]) for s in rows])], 1)
        z = torch.empty(len(y), cohort.k, dtype=torch.float64, device=device)
        for f in fold.unique():
            train, other = x[fold != f], x[fold == f]
            mean, sd = train.mean(0), train.std(0, unbiased=False)
            sd = torch.where(sd > 1e-9, sd, 1.)
            theta, _ = probe.fit((train - mean) / sd, y[fold != f], cohort.k, c)
            z[fold == f] = probe.logits(theta, (other - mean) / sd)
        return z.cpu().numpy()

    grid = {c: score([], c) for c in GRID}
    inner = {c: probe.balanced_loss(torch.as_tensor(z), y.cpu(), cohort.k) / np.log(2) for c, z in grid.items()}
    c = min(inner, key=inner.get)
    arms = {"base": grid[c], **{f"{k}|{a}": score(make(a), c) for k, make in plan.items() for a in ("real", "perm")}}
    loss = {k: rep.softmax_loss(z, split.y) for k, z in arms.items()}
    result = dict(dataset=dataset, C=c, grid={str(k): v for k, v in inner.items()}, chance=float(np.log2(cohort.k)),
                  chosen=chosen, patients=split.n, model=json.loads((folder / "embed.json").read_text()),
                  source={**probe.source(), Path(rep.__file__).name: vf.sha(rep.__file__),
                          Path(__file__).name: vf.sha(__file__)},
                  scores={k: dict(metric=rep.metric(dataset, split.y, z)[0],
                                  bits=float((split.table(loss[k]).sum(0) / split.point).mean()))
                          for k, z in arms.items()},
                  relations={k: dict(total=split.gain(loss["base"] - loss[f"{k}|real"]),
                                     specific=split.gain(loss[f"{k}|perm"] - loss[f"{k}|real"])) for k in plan})
    vf.write_json(out / dataset / "tokens.json", result)
    print(json.dumps(result["scores"]), json.dumps(result["relations"]))


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("root", type=Path)
    p.add_argument("out", type=Path)
    p.add_argument("dataset", choices=tuple(MODELS))
    p.add_argument("stage", choices=("embed", "probe"))
    a = p.parse_args()
    (embed if a.stage == "embed" else run)(a.root, a.out, a.dataset)
