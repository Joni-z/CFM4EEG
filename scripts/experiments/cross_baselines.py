"""C2. Run with python -m scripts.experiments.cross_baselines.

Restore only the two shared-cohort adapters from 8f002241 for this experiment.
These recipes differ from the author's native training programs in scripts/rebuild.
"""
import argparse
import hashlib
import json
import time
from pathlib import Path

import numpy as np
import torch
import torch.nn.functional as F
import yaml
from sklearn.metrics import cohen_kappa_score
from torch import nn

from paclock_bench.data.datasets import build_dataloaders
from paclock_bench.models.foundation_host import _cbramod_source, load_weights, WEIGHT_SHA256
from paclock_bench.paths import vendored
from paclock_bench.training.losses import build_loss
from paclock_bench.training.recipe_runtime import make_schedule
from paclock_bench.training.train import build_optimizer, cpu_state_dict, set_seed
from scripts.experiments import cross_dataset as l14
from scripts.rebuild.reve_positions import positions_for

ROOT = Path(__file__).resolve().parents[2]
ARMS = ("reve", "cb_pre", "cb_scratch")
SEEDS = (0, 1, 2)
METHODS = ("token", "native")
BATCHES = {"reve": ("reve",), "all": ARMS}
OTHER = {"tuev": "iiic", "iiic": "tuev"}
# Local Python source is checked before import. No network fallbacks.
FILES = {
    "reve_weights/model.safetensors": "8ecc650619598748286c2457f81f5c6bd12e8bb59db44f7b02af1955c44de8fe",
    "reve_weights/modeling_reve.py": "207a9c51218d806ab317eabf4eb6d3234eabe887f48e541ef5580c4b9b45359f",
    "reve_weights/configuration_reve.py": "8abbf691a2de914dccb692aa42b987d20815b52dc0642b0db1fd216df4ccbbfb",
    "reve_weights/config.json": "5b74a19202d1aaa5d1814b26b720e4184cd0047f28a672834d390318eed05945",
    "reve_positions/positions.json": "f62ca8d7dd4b88e1422ea17348440a41ed0b73b9ff7d12c3b1229492c9b448a5",
    "cbramod/models/cbramod.py": "caa7c5a0e4acd488a6f625b56f7b54dc4e7190d6b68ef5b76dff2cef86874a14",
    "cbramod/models/criss_cross_transformer.py": "90e90b8c98ca7eb543c44e32afc29674d3f71cb090692ad9f82db3a43edf334c",
}


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def configuration(source, arm):
    require(source in OTHER and arm in ARMS, "Unknown C2 arm")
    cfg = yaml.safe_load((ROOT / f"configs/cross_baselines/{source}-{arm}.yaml").read_text())
    require(cfg["dataset"] == source and cfg["arm"] == arm and cfg["evaluate_test"] is False
            and cfg["model"] == ("reve" if arm == "reve" else "cbramod")
            and cfg["pretrained"] is (arm != "cb_scratch") and cfg["select_metric"] == "cohen_kappa"
            and cfg["loader_signal_mode"] == "stored" and cfg["num_classes"] == 6, "C2 configuration")
    return cfg


def match_steps(grid, steps):
    """Adapt only the temporal index after encoding the native window."""
    b, c, h, e = grid.shape
    if h == steps:
        return grid
    x = grid.transpose(2, 3).reshape(b * c, e, h)
    if h > steps:
        x = F.adaptive_avg_pool1d(x, steps)
    else:
        x = F.interpolate(x, size=steps, mode="linear", align_corners=False)
    return x.reshape(b, c, e, steps).transpose(2, 3).contiguous()


class RMSNorm(nn.Module):
    def __init__(self, width):
        super().__init__()
        self.weight = nn.Parameter(torch.ones(width))

    def forward(self, x):
        y = x.float() * torch.rsqrt(x.float().square().mean(-1, keepdim=True) + 1e-6)
        return y.type_as(x) * self.weight


class Baseline(nn.Module):
    def __init__(self, cfg):
        super().__init__()
        d = cfg["dataset"]
        n = l14.LENGTH[d]
        opts = cfg["model_kwargs"]
        self.reve = cfg["model"] == "reve"
        for rel, expected in FILES.items():
            if rel.startswith(cfg["model"]):
                require(sha(Path(vendored(rel))) == expected, f"Unexpected source or weights: {rel}")
        if self.reve:
            from transformers import AutoModel
            from safetensors.torch import load_file
            folder = Path(vendored("reve_weights"))
            self.encoder = AutoModel.from_pretrained(str(folder), trust_remote_code=True,
                                                     local_files_only=True, use_safetensors=True)
            state = load_file(str(folder / "model.safetensors"))
            local = self.encoder.state_dict()
            require(local.keys() == state.keys() and all(torch.equal(local[k], v) for k, v in state.items()),
                    "Incomplete REVE initialization")
            self.register_buffer("positions", positions_for(d, 16))
            self.steps = 1 + (n - self.encoder.patch_size) // (self.encoder.patch_size - self.encoder.overlap_size)
            width = 16 * self.steps * self.encoder.embed_dim
            self.head = nn.Sequential(nn.Flatten(1), RMSNorm(width), nn.Dropout(opts["dropout"]), nn.Linear(width, 6))
        else:
            folder = Path(vendored("cbramod"))
            self.encoder = _cbramod_source(folder).CBraMod()
            if cfg["pretrained"]:
                weights = load_weights("cbramod", folder / "pretrained_weights/pretrained_weights.pth",
                                       WEIGHT_SHA256["cbramod"])
                self.encoder.load_state_dict(weights, strict=True)
            self.encoder.proj_out = nn.Identity()
            self.steps = n // 200
            h = opts["classifier_hidden_dim"]
            self.head = nn.Sequential(nn.Flatten(1), nn.Linear(16 * n, h), nn.ELU(), nn.Dropout(opts["dropout"]),
                                      nn.Linear(h, 200), nn.ELU(), nn.Dropout(opts["dropout"]), nn.Linear(200, 6))
        require(sum(p.numel() for p in self.parameters()) == cfg["parameters"], "Historical parameter mismatch")

    def backbone_parameters(self):
        return self.encoder.parameters()

    def head_parameters(self):
        return self.head.parameters()

    def forward(self, x):
        require(x.ndim == 3 and x.shape[1] == 16 and x.shape[2] in l14.LENGTH.values(), "Unexpected window")
        if self.reve:
            grid = self.encoder(x, self.positions.unsqueeze(0).expand(len(x), -1, -1))
        else:
            grid = self.encoder(x.reshape(len(x), 16, -1, 200))
        return self.head(match_steps(grid, self.steps))


def native_logits(net, x, source):
    """Call the unchanged source model on two halves or one repeated waveform."""
    require(x.shape[-1] == l14.LENGTH[OTHER[source]], "Unexpected native target length")
    if source == "tuev":
        first, last = x.chunk(2, dim=-1)
        return (net(first.contiguous()) + net(last.contiguous())) * .5
    return net(torch.cat((x, x), dim=-1))


def source_folder(data, d):
    directory = data / d
    require(sha(directory / "manifest.json") == configuration(d, "reve")["manifest_sha256"], "Wrong manifest")
    return directory


def fit(net, cfg, train, val, device):
    opt = build_optimizer(net, cfg)
    schedule = make_schedule(opt, cfg, len(train))
    loss_fn = build_loss(cfg)
    best, curve, weights = -np.inf, [], None
    for epoch in range(cfg["epochs"]):
        net.train()
        for x, y in train:
            opt.zero_grad(set_to_none=True)
            loss = loss_fn(net(x.to(device)), y.to(device))
            loss.backward()
            nn.utils.clip_grad_norm_(net.parameters(), cfg["grad_clip"], error_if_nonfinite=True)
            opt.step()
            schedule.step()
        net.eval()
        with torch.no_grad():
            z = torch.cat([net(x.to(device)).cpu() for x, _ in val]).numpy()
        require(np.isfinite(z).all(), "Nonfinite source validation logits")
        k = float(cohen_kappa_score(val.dataset.labels.reshape(-1), z.argmax(1)))
        require(np.isfinite(k), "Invalid validation kappa")
        curve.append(k)
        print("source epoch", epoch + 1, "validation kappa", k, flush=True)
        if k > best:
            best, weights = k, cpu_state_dict(net)
        elif cfg["patience"] and epoch - int(np.argmax(curve)) >= cfg["patience"]:
            break
    return weights, curve


def train(cfg, seed, data, folder):
    folder.mkdir(parents=True, exist_ok=False)
    set_seed(seed)
    d = cfg["dataset"]
    path = source_folder(data, d)
    loaders = build_dataloaders(dict(cfg, data_root=str(path)), include_test=False)
    tr, va, unused, info = loaders
    require(unused is None and tuple(info["input_shape"]) == (16, l14.LENGTH[d]), "Invalid source split")
    net = Baseline(cfg).cuda()
    start = time.monotonic()
    weights, curve = fit(net, cfg, tr, va, "cuda")
    ckpt = folder / "best.pt"
    torch.save(weights, ckpt)
    result = dict(config=cfg, seed=seed, best_val=max(curve), epoch=int(np.argmax(curve)) + 1, validation=curve,
                  sha256=sha(ckpt), script_sha256=sha(Path(__file__)), seconds=time.monotonic() - start,
                  test_evaluated=False)
    (folder / "validation_result.json").write_text(json.dumps(result, indent=2) + "\n")


@torch.no_grad()
def predict(net, x, indices, device, half=False, digest=None):
    values = []
    for i in range(0, len(indices), 64):
        block = np.ascontiguousarray(x[indices[i:i + 64]], dtype="f2" if half else "f4")
        if digest is not None:
            digest.update(block)
        if net is not None:
            values.append(net(torch.from_numpy(block.astype("f4", copy=False)).to(device)).cpu().numpy())
    if net is not None:
        z = np.concatenate(values)
        require(z.shape == (len(indices), 6) and np.isfinite(z).all(), "Invalid six-class scores")
        return z


def signals(folder, name, split):
    require(split in ("train", "val"), "Unsupported split")
    x = np.load(folder / f"{split}_signals.npy", mmap_mode="r")
    require(x.shape[1:] == (16, l14.LENGTH[name]) and len(x) == len(l14.labels(folder, split)), "Invalid split")
    return x


def target_pass(folder, source, net=None, device="cpu", cached=False):
    """Bind row numbers, class order and every scored input byte across hosts."""
    target = OTHER[source]
    rows, y = l14.shared(folder, target)
    digest = hashlib.sha256(y.astype("<i8").tobytes())
    values, gaps = [], {}
    half = target == "iiic"
    for s, idx in rows.items():
        x = signals(folder, target, s)
        require(x.dtype == (np.float16 if half and cached else np.float32), "Unexpected target precision")
        ids = np.load(folder / f"{s}_rows.npy")[idx] if half and cached else idx
        digest.update(ids.astype("<i8").tobytes())
        if half and net is not None:
            probe = idx[:200] if s == "train" else np.arange(200)
            exact = predict(net, x, probe, device)
            rounded = predict(net, x, probe, device, half=True)
            gaps[s] = float(np.abs(exact - rounded).max())
            require(gaps[s] < .02, "IIIC float16 probe failed")
        z = predict(net, x, idx, device, half, digest)
        if z is not None:
            values.append(z[:, list(l14.SHARED[source])])
    return (np.concatenate(values) if values else None), digest.hexdigest(), gaps


def score(cfg, seed, data, folder, output):
    r = json.loads((folder / "validation_result.json").read_text())
    ckpt = folder / "best.pt"
    require(r["config"] == cfg and r["seed"] == seed and r["test_evaluated"] is False and
            r["sha256"] == sha(ckpt) and r["script_sha256"] == sha(Path(__file__)) and
            r["best_val"] == max(r["validation"]) and r["epoch"] == np.argmax(r["validation"]) + 1,
            "Checkpoint mismatch")
    net = Baseline(cfg)
    net.load_state_dict(torch.load(ckpt, map_location="cpu", weights_only=True), strict=True)
    net.cuda().eval()
    source = cfg["dataset"]
    own = source_folder(data, source)
    y = l14.labels(own, "val")
    z = predict(net, signals(own, source, "val"), np.arange(len(y)), "cuda")
    k = float(cohen_kappa_score(y, z.argmax(1)))
    require(abs(k - r["best_val"]) < .003, "Source kappa mismatch")
    target = source_folder(data, OTHER[source])
    token, digest, token_gaps = target_pass(target, source, net, "cuda")
    native, check, native_gaps = target_pass(target, source, lambda x: native_logits(net, x, source), "cuda")
    require(check == digest, "Target changed between methods")
    gaps = np.array([list(token_gaps.values()), list(native_gaps.values())])
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("xb") as stream:
        np.savez(stream, token=token, native=native, gaps=gaps, digest=digest, source=source, arm=cfg["arm"], seed=seed,
                 kappa=k, best_val=r["best_val"], checkpoint=r["sha256"], recipe=cfg["recipe_id"])
    print("reproduced", k, "probe", gaps, "target rows per method", len(token), flush=True)


def comparison(folders, cache, source, scores, c1, batch="all"):
    target = OTHER[source]
    arms = BATCHES[batch]
    methods = tuple(f"{arm}_{method}" for arm in arms for method in METHODS)
    if target == "iiic":
        require(all((cache / "iiic_patient" / f"{s}_patient.npy").is_file() for s in ("train", "val")),
                "C2 requires IIIC patient maps")
    _, digest, _ = target_pass(folders[target], source, cached=True)
    published = json.loads((c1 / "cross-dataset.json").read_text())
    require("checks" in published and "own_validation" in published, "Expected a window-family report")
    with np.load(c1 / f"logits-{source}-{target}.npz") as files:
        require(set(files.files) == {f"{a}{s}" for a in l14.ARMS for s in SEEDS}, "Incomplete C1")
        controls = dict(files)
    reproduced = l14.direction(folders, cache, source, target, SEEDS, logits=controls)
    require(reproduced["unit"] == "patient", "C2 requires patient clusters")
    require(reproduced == published[f"{source}->{target}"], "C1 replay mismatch")
    z = {f"real{s}": controls[f"real{s}"] for s in SEEDS}
    runs = {}
    for arm in arms:
        cfg = configuration(source, arm)
        for seed in SEEDS:
            key = f"{arm}{seed}"
            with np.load(scores / f"{source}-{arm}-{seed}.npz") as data:
                require(data["digest"].item() == digest and data["source"].item() == source and
                        data["arm"].item() == arm and data["seed"].item() == seed and
                        data["recipe"].item() == cfg["recipe_id"] and
                        abs(data["kappa"].item() - data["best_val"].item()) < .003, "Wrong target or model")
                gaps = data["gaps"]
                require(gaps.shape == (len(METHODS), 2 if target == "iiic" else 0)
                        and ((gaps >= 0) & (gaps < .02)).all(), "Invalid precision check")
                for method in METHODS:
                    z[f"{arm}_{method}{seed}"] = data[method]
                runs[key] = {k: data[k].item() for k in ("kappa", "best_val", "recipe", "checkpoint")}
                runs[key]["probe_gaps"] = dict(zip(METHODS, gaps.tolist()))
    result = l14.direction(folders, cache, source, target, SEEDS, logits=z, comparators=methods)
    result["c1_controls"] = reproduced
    result["source_validation"] = runs
    result["target_sha256"] = digest
    # One choice per baseline and direction, on raw three-seed means. First wins ties.
    selected = {}
    for arm in arms:
        key = max((f"{arm}_{method}" for method in METHODS), key=result["kappa_mean"].get)
        selected[arm] = dict(variant=key, kappa=result["kappa_mean"][key], delta=result["delta"][key])
    result["selected"] = selected
    result["pending"] = [a for a in ARMS if a not in arms]
    result["leads_batch"] = all(v["delta"] > 0 for v in selected.values())
    result["leads_all"] = None if result["pending"] else result["leads_batch"]
    return result


def smoke():
    """Synthetic windows only. Check the historical source path and one optimizer update."""
    for source in OTHER:
        for arm in ARMS:
            set_seed(0)
            cfg = configuration(source, arm)
            net = Baseline(cfg).eval()
            x = torch.randn(2, 16, l14.LENGTH[source])
            y = torch.randn(2, 16, l14.LENGTH[OTHER[source]])
            with torch.no_grad():
                grid = (net.encoder(x, net.positions.unsqueeze(0).expand(len(x), -1, -1)) if net.reve
                        else net.encoder(x.reshape(len(x), 16, -1, 200)))
                require(torch.equal(net.head(grid), net(x)), "Source adapter changed logits")
                for out in (net(y), native_logits(net, y, source)):
                    require(out.shape == (2, 6) and torch.isfinite(out).all(), "Target forward")
            net.train()
            optimizer = build_optimizer(net, cfg)
            initial = net.head[-1].weight.detach().clone()
            loss = build_loss(cfg)(net(x), torch.tensor([0, 2]))
            loss.backward()
            nn.utils.clip_grad_norm_(net.parameters(), cfg["grad_clip"], error_if_nonfinite=True)
            optimizer.step()
            require(not torch.equal(initial, net.head[-1].weight), "No classifier update")
            print("PASS", source, arm, cfg["parameters"], "source exact, token and native targets", tuple(out.shape),
                  "finite backward and optimizer step", flush=True)
            del net, loss, optimizer


def main():
    p = argparse.ArgumentParser(description=__doc__)
    commands = p.add_subparsers(dest="cmd", required=True)
    commands.add_parser("smoke")
    for stage in ("train", "score"):
        parser = commands.add_parser(stage)
        parser.add_argument("source", choices=OTHER)
        parser.add_argument("arm", choices=ARMS)
        parser.add_argument("seed", type=int, choices=SEEDS)
        parser.add_argument("data", type=Path, help="Full processed root, train/val only")
        parser.add_argument("out", type=Path, help="New C2 runs and scores root")
    parser = commands.add_parser("report")
    for name in ("tuev", "cache", "scores", "c1", "output"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--batch", choices=BATCHES, required=True)
    args = p.parse_args()
    if args.cmd == "smoke":
        smoke()
    elif args.cmd == "report":
        folders = dict(tuev=args.tuev, iiic=args.cache / "iiic")
        result = {f"{s}->{t}": comparison(folders, args.cache, s, args.scores, args.c1, args.batch)
                  for s, t in OTHER.items()}
        with args.output.open("x") as f:
            json.dump(result, f, indent=2, allow_nan=False)
            f.write("\n")
    else:
        require(torch.cuda.is_available(), "Use an assigned GPU for training or scoring")
        cfg = configuration(args.source, args.arm)
        folder = args.out / "runs" / f"{args.source}-{args.arm}" / f"seed{args.seed}"
        if args.cmd == "train":
            train(cfg, args.seed, args.data, folder)
        else:
            score(cfg, args.seed, args.data, folder,
                  args.out / "scores" / f"{args.source}-{args.arm}-{args.seed}.npz")


if __name__ == "__main__":
    main()
