"""E7: do trained networks without any coupling input still miss these relations?

    python cfc_atlas_tokens.py ROOT OUT COHORT embed|probe

embed  penultimate embedding of the frozen two-axis model with rotation off
probe  add coupling columns to that embedding, against permuted columns

The network has fitted the training split, so its training embeddings are not
comparable with held-out ones. Probes are therefore fitted on validation
patients: five patient folds score the validation split, all of it the test.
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


def groups(split, count=5):
    """Patient folds in which every training part contains every class."""
    for seed in range(200):
        fold = np.random.default_rng([rep.SEED, seed]).permutation(split.n) % count
        if all((split.count[fold != f].sum(0) > 0).all() for f in range(count)):
            return fold[split.g]
    raise ValueError("no usable patient folds")


def run(root, out, dataset):
    cohort = probe.Cohort(root, out, dataset)
    splits = rep.load(root, out, dataset)
    folder = out / dataset / "tokens"
    base = {}
    for s in ("val", "test"):
        with np.load(folder / f"{s}.npz") as z:
            base[s] = torch.as_tensor(z["embedding"], device=cohort.device).double()
    y = {s: torch.as_tensor(cohort.labels(s), device=cohort.device) for s in base}
    fold = torch.as_tensor(groups(splits["val"]), device=cohort.device)
    pool = dict(probe.candidates())
    chosen = json.loads((out / dataset / "probe/selection.json").read_text())["chosen"]
    plan = {t: lambda a, t=t: [probe.strength(t, a)] for t in probe.MAIN}
    plan["four"] = lambda a: [probe.strength(t, a) for t in probe.MAIN]
    if chosen:
        plan["selected"] = lambda a: [pool[k](a) for k in chosen]

    def score(blocks, c):
        x = {s: base[s] if not blocks else torch.cat([base[s], cohort.matrix(blocks, s)], 1) for s in base}

        def one(train, labels, other):
            mean, sd = train.mean(0), train.std(0, unbiased=False)
            sd = torch.where(sd > 1e-9, sd, 1.)
            theta, _ = probe.fit((train - mean) / sd, labels, cohort.k, c)
            return probe.logits(theta, (other - mean) / sd)

        z = torch.empty(len(y["val"]), cohort.k, dtype=torch.float64, device=cohort.device)
        for f in range(5):
            z[fold == f] = one(x["val"][fold != f], y["val"][fold != f], x["val"][fold == f])
        return dict(val=z.cpu().numpy(), test=one(x["val"], y["val"], x["test"]).cpu().numpy())

    grid = {}
    for c in (1e-4, 1e-3, 1e-2, 1e-1):
        z = score([], c)
        grid[c] = (probe.balanced_loss(torch.as_tensor(z["val"]), y["val"].cpu(), cohort.k), z)
    c = min(grid, key=lambda k: grid[k][0])
    arms = {"base": grid[c][1]}
    for name, make in plan.items():
        for a in ("real", "perm"):
            arms[f"{name}|{a}"] = score(make(a), c)
    loss = {k: {s: rep.softmax_loss(z[s], splits[s].y) for s in z} for k, z in arms.items()}

    def gain(a, b):
        return {s: splits[s].gain(loss[b][s] - loss[a][s]) for s in ("val", "test")}

    result = dict(dataset=dataset, C=c, chosen=chosen, model=json.loads((folder / "embed.json").read_text()),
                  source={**probe.source(), Path(__file__).name: vf.sha(__file__)},
                  scores={k: {s: dict(metric=rep.metric(dataset, splits[s].y, z[s])[0],
                                      bits=float((splits[s].table(loss[k][s]).sum(0) / splits[s].point).mean()))
                              for s in z} for k, z in arms.items()},
                  relations={k: dict(total=gain(f"{k}|real", "base"), specific=gain(f"{k}|real", f"{k}|perm"))
                             for k in plan})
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
