"""Four-second prefix pretraining. Restrict access to training EEG and the verified patient map."""
import argparse
import copy
import hashlib
import json
import math
import os
from pathlib import Path
import re
import time

import numpy as np
import torch
from torch import nn
import yaml

from paclock_bench.models.build import build_model
from paclock_bench.training.train import set_seed, atomic_json
from paclock_bench.training.addon import load_init_checkpoint

BASE = Path(__file__).resolve().parents[3] / "configs/couplet"
RECIPE = {"tuev": "split/tuev-unsplit.yaml", "isruc": "base/isruc.yaml"}
SHAPES = {"tuev": (68445, 16, 1000), "isruc": (69420, 6, 6000)}
MANIFEST = {"tuev": "5fd1f6a4162aecc165a53a9de38832f5e9c81e02c2e201704ee41032c184f661",
            "isruc": "bb08a6596a766d4ced275edeb9a6ce362703092198f2ad1967ee1ea2f53063d8"}
STEP, LIMIT = 200, 10000


def require(cond, reason):
    if not cond:
        raise ValueError(reason)


def sha(file):
    return hashlib.sha256(file.read_bytes()).hexdigest()


def config(name, seed):
    cfg = yaml.safe_load((BASE / RECIPE[name]).read_text())
    kw = cfg["model_kwargs"]
    require(seed in range(3) and cfg["dataset"] == name and cfg["sample_rate"] == 200
            and cfg.get("loader_signal_mode", "stored") == "stored" and not cfg["evaluate_test"]
            and cfg["checkpoint_selection"] == "validation_best" and cfg["epochs"] == 20
            and kw["tokenizer_mode"] == "split" and kw["split"]["arm"] == "unsplit"
            and kw["freq_mixer"] == "none" and kw["space_over_bands"] and not kw.get("couplet")
            and kw["d_model"] == 128 and cfg["batch_size"] == 32 and not cfg["amp"], "wrong recipe")
    return dict(cfg, seed=seed)


def training_units(name, folder, manifest):
    if name == "tuev":
        # Use the training fold archive, without reading class labels.
        file = folder / "folds.npz"
        require(sha(file) == "e8e08f7ab19dab4ddc268684cfdbdd50df6f58e66f92cb64ebfc8200e6460f31", "TUEV folds")
        with np.load(file, allow_pickle=False) as a:
            unit = a["unit"]
    else:
        file = folder / "isruc_train_patient.npy"
        log = folder / "prep-isruc-363516.out"
        require(sha(file) == "1f91d8c93300a450c40cafed1a99dfb62477fb5770b52bdd98966e602837b9ba"
                and sha(log) == "1a123c6c431b536b5ae753432f9343cd184c6940bee7dfaf7d321871d97e3d3e",
                "ISRUC map")
        unit = np.load(file, allow_pickle=False).reshape(-1)
        found = re.findall(r"sub\s+(\d+) \[train\] \((\d+), 20, 6, 6000\) dropped_tail=(\d+)", log.read_text())
        rows = sorted(tuple(map(int, row)) for row in found)
        spec = manifest["splits"]["train"]
        require([i for i, _, _ in rows] == sorted(map(int, spec["subjects"]))
                and sum(t for _, _, t in rows) == spec["discarded_tail_samples"]
                and np.array_equal(unit, np.repeat(np.arange(len(rows)), [n*20 for _, n, _ in rows])),
                "ISRUC order")
    expected = 232 if name == "tuev" else 78
    require(unit.shape == (SHAPES[name][0],) and len(np.unique(unit)) == expected, "patient count")
    return unit, sha(file)


def split(unit, key, n):
    people = np.unique(unit)
    require(unit.ndim == 1 and unit.shape == key.shape and 0 < n < len(people), "bad split")
    hold = np.isin(unit, np.random.default_rng(0).permutation(people)[:n])
    drop = ~hold & np.isin(key, key[hold])

    def first(mask):
        rows = np.flatnonzero(mask)
        return np.sort(rows[np.unique(key[mask], return_index=True)[1]])

    train, val = first(~hold & ~drop), first(hold)
    require(len(train) and len(val) and not np.intersect1d(unit[train], unit[val]).size
            and not np.intersect1d(key[train], key[val]).size, "empty set or overlap")
    return train, val, dict(people=len(people), held_people=n, rows=len(unit), held_rows=int(hold.sum()),
                            excluded=int(drop.sum()), fit_distinct=len(train), held_distinct=len(val))


def separate(x):
    require(x.ndim == 3 and x.size(-1) == 1000, "expected last five seconds")
    past, future = x[..., :800].contiguous(), x[..., 800:].contiguous()
    powers = torch.stack((future.square().mean(-1), future.diff(dim=-1).square().mean(-1)), -1)
    return past, (powers + 1e-8).log()


def inputs(cfg, folder):
    name = cfg["dataset"]
    root = Path(os.path.expandvars(cfg["data_root"]))
    manifest = json.loads((root / "manifest.json").read_text())
    require(sha(root / "manifest.json") == MANIFEST[name]
            and manifest["protocol"]["normalization"] == "div100", "units")
    unit, digest = training_units(name, folder, manifest)
    x = np.load(root / "train_signals.npy", mmap_mode="r", allow_pickle=False)
    require(x.dtype == np.float32 and not (root / "train_rows.npy").exists(), "storage")
    if name == "isruc":
        require(x.shape == (3471, 20, 6, 6000), "ISRUC sequence layout")
        x = x.reshape(SHAPES[name])
    require(x.shape == SHAPES[name], "training shape")
    # Read the stored file linearly, even for the strided last five seconds of ISRUC.
    # Do not retain a view into the mmap for a second random-access pass over the file.
    parts = np.empty((*x.shape[:2], 1000), dtype=x.dtype)
    for offset in range(0, len(x), 512):
        stop = min(offset + 512, len(x))
        block = np.array(x[offset:stop], copy=True)
        parts[offset:stop] = block[..., -1000:]
    del block, x
    key = np.empty(len(parts), dtype="V32")
    for i, row in enumerate(parts):
        key[i] = hashlib.sha256(np.ascontiguousarray(row)).digest()
    fit, held, meta = split(unit, key, 23 if name == "tuev" else 8)
    meta.update(manifest=MANIFEST[name], unit_sha256=digest, waveform_sha256=hashlib.sha256(key).hexdigest(),
                fit_order=hashlib.sha256(fit).hexdigest(), held_order=hashlib.sha256(held).hexdigest())
    a, b = [separate(torch.from_numpy(np.ascontiguousarray(parts[idx]))) for idx in (fit, held)]
    mean = a[1].mean((0, 1))
    sd = a[1].std((0, 1), unbiased=False)
    require(torch.isfinite(sd).all() and (sd > 0).all(), "constant target")
    for _, labels in (a, b):
        labels.sub_(mean).div_(sd)
    return a, b, meta


class Predict(nn.Module):
    def __init__(self):
        super().__init__()
        self.project = nn.Linear(128, 2)

    def forward(self, tokens, shape):
        c, bands, patches = shape
        return self.project(tokens.reshape(len(tokens), c, bands*patches, 128).mean(2))


def predictor(cfg):
    modified = copy.deepcopy(cfg)
    modified["model_kwargs"]["augmentations"] = []
    model = build_model(modified, (SHAPES[cfg["dataset"]][1], 800))
    model.head = Predict()
    return model


def select(curve):
    """Keep the earliest minimum, but use a separate 0.5% reference for patience."""
    require(all(math.isfinite(r["held"]) for r in curve) and 1 <= len(curve) <= LIMIT // STEP + 1
            and [r["step"] for r in curve] == list(range(0, len(curve) * STEP, STEP)), "bad curve")
    best, ref, stale = None, math.inf, 0
    for row in curve[1:]:
        if best is None or row["held"] < best["held"]:
            best = row
        if row["held"] <= .995 * ref:
            ref, stale = row["held"], 0
        else:
            stale += 1
    return (best["step"] if best else None), stale >= 4 or curve[-1]["step"] == LIMIT


def batches(pair, generator):
    x, y = pair
    while True:
        for idx in torch.randperm(len(x), generator=generator).split(32):
            yield x[idx], y[idx]


@torch.no_grad()
def loss(model, held, device):
    model.eval()
    x, y = held
    total = 0.
    for a, b in zip(x.split(32), y.split(32), strict=True):
        total += (model(a.to(device))-b.to(device)).square().sum().item()
    model.train()
    return total / y.numel()


def transfer(cfg, checkpoint, out):
    """Rebuild all length-dependent buffers and leave the complete classification head at its original seed."""
    name = cfg["dataset"]
    set_seed(cfg["seed"])
    model = build_model(cfg, SHAPES[name][1:])
    head = {k: v.clone() for k, v in model.state_dict().items() if k.startswith("head.")}
    proof = load_init_checkpoint(model, checkpoint, sorted(head))
    require(head and all(torch.equal(model.state_dict()[k], v) for k, v in head.items()), "classifier changed")
    fine = dict(cfg, init_checkpoint=str(checkpoint.resolve()), init_new_parameters=sorted(head))
    with (out / "finetune.yaml").open("x") as f:
        yaml.safe_dump(fine, f, sort_keys=False)
    return proof


def run(name, seed, folder, out):
    start = time.monotonic()
    out.mkdir(parents=True, exist_ok=False)
    cfg = config(name, seed)
    fit, held, binding = inputs(cfg, folder)
    set_seed(seed)
    device = cfg["device"]
    model = predictor(cfg).to(device)
    optim = torch.optim.AdamW(model.parameters(), lr=1e-4, weight_decay=.05)
    stream = batches(fit, torch.Generator().manual_seed(seed))
    curve = []
    info = dict(dataset=name, seed=seed, job=os.environ.get("SLURM_JOB_ID"), source=sha(Path(__file__)),
                recipe=sha(BASE / RECIPE[name]), binding=binding, curve=curve)
    for step in range(0, LIMIT+1, STEP):
        total = count = 0
        for _ in range(STEP if step else 0):
            x, y = next(stream)
            optim.zero_grad(set_to_none=True)
            err = (model(x.to(device))-y.to(device)).square().mean()
            if not torch.isfinite(err):
                raise FloatingPointError("nonfinite prediction loss")
            err.backward()
            nn.utils.clip_grad_norm_(model.parameters(), 1., error_if_nonfinite=True)
            optim.step()
            total += err.item() * y.numel()
            count += y.numel()
        curve.append(dict(step=step, train=total/count if count else None, held=loss(model, held, device),
                          seconds=time.monotonic()-start))
        best, done = select(curve)
        if best == step:
            state = {k: v.detach().cpu() for k, v in model.state_dict().items() if not k.startswith("head.")}
            torch.save({"model": state, "step": step}, out/f"init-{step}.pt")
        info["best"] = best
        atomic_json(out/"progress.json", info)
        print(json.dumps(curve[-1], allow_nan=False), flush=True)
        if done:
            break
    checkpoint = out/f"init-{best}.pt"
    info["init_sha256"] = sha(checkpoint)
    info["transfer"] = transfer(cfg, checkpoint, out)
    info["seconds"] = time.monotonic() - start
    atomic_json(out/"complete.json", info)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("name", choices=RECIPE)
    ap.add_argument("seed", type=int, choices=range(3))
    ap.add_argument("folder", type=Path)
    ap.add_argument("out", type=Path)
    run(**vars(ap.parse_args()))
