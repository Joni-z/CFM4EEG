"""Dedicated, opt-in L23 rotation run. Requires an authorized GPU and a new output directory."""
import argparse
import hashlib
import json
import time
from pathlib import Path

import numpy as np
import torch

import train
import readout
import rotation as rot

HERE = Path(__file__).resolve().parent
LABELS = np.repeat([":".join(a) for a in rot.ARMS], len(rot.SEEDS))
SEEDS = np.tile(rot.SEEDS, len(rot.ARMS))
FOLD_SHA = dict(tuev="e8e08f7ab19dab4ddc268684cfdbdd50df6f58e66f92cb64ebfc8200e6460f31",
                iiic="940d121415842436bfb67a1a5cd169c0f1316ab6e9926aa4ed67bc18ff3b9a36")
IIIC_REMOVED = "df39830a99fe815892219c211c017103afdde05b7ae7d28521b84d3f0a948f7b"
SIZES = dict(tuev=(68445, 15487, 5, 232, 71164), iiic=(73637, 15778, 10, 862, 42751))


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def sources():
    return {p.name: digest(p) for p in [*sorted(HERE.glob("*.py")), HERE / "recipe.json"]}


def tables(root, name):
    import score

    folder = root / train.TABLE[name]
    if digest(folder / "folds.npz") != FOLD_SHA[name]:
        raise ValueError(f"Unexpected {name} fold file")
    if name == "iiic" and digest(folder / "removed.npz") != IIIC_REMOVED:
        raise ValueError("Unexpected IIIC removal file")
    folds = dict(np.load(folder / "folds.npz"))
    gone = dict(np.load(folder / "removed.npz"))
    if name == "tuev" and any(gone[f"fold{k}"].size for k in range(4)):
        raise ValueError("TUEV should have no exclusions")
    y = np.load(root / train.FOLDER[name] / "train_labels.npy").reshape(-1)
    train_n, val_n, _, patients, shared_n = SIZES[name]
    val = np.load(root / train.FOLDER[name] / "val_labels.npy").reshape(-1)
    if (len(y), len(val), len(np.unique(folds["unit"])), np.isin(np.r_[y, val], train.SHARED[name]).sum()) != (
            train_n, val_n, patients, shared_n) or not np.array_equal(y, folds["y"]):
        raise ValueError(f"Unexpected {name} labels or patient counts")
    train_g, val_g = [np.load(root / score.PATIENT[name] / f"{part}_patient.npy").reshape(-1)
                      for part in ("train", "val")]
    if (len(train_g), len(val_g)) != (train_n, val_n) or np.intersect1d(train_g, val_g).size:
        raise ValueError(f"Unexpected {name} patient rows or train-validation overlap")
    if not np.array_equal(np.unique(train_g, return_inverse=True)[1], folds["unit"]):
        raise ValueError(f"Unexpected {name} patient order")
    return folds, gone


def split(folds, gone, fold):
    keep = folds["outer"] != fold
    keep[gone[f"fold{fold}"]] = False
    take, held = np.flatnonzero(keep), np.flatnonzero(folds["outer"] == fold)
    if not len(held) or not len(take) or np.intersect1d(folds["unit"][take], folds["unit"][held]).size:
        raise ValueError("Empty fold or patient overlap")
    for key in ("wave", "component"):
        if key in folds and np.intersect1d(folds[key][take], folds[key][held]).size:
            raise ValueError(f"Unexpected {key} overlap")
    return take, held


def stack(name, device):
    recipe = json.loads((HERE / "recipe.json").read_text())["bands"][name]
    torch.manual_seed(0)
    net = train.Stack(rot.ARMS, rot.SEEDS, 355, rot.DC, "token", rot.WIDTH, recipe["dropout"]).to(device)
    net.seeds = rot.SEEDS
    return net, recipe


def evaluate(net, data, target, take, rows, val):
    """Only called after validation selection in the authorized run. Also used on untrained synthetic fixtures."""
    def logits(dataset, ids, cols=None):
        z = train.predict(net, dataset, rot.ARMS, rot.DC, ids)
        if cols is not None:
            z = z[..., list(cols)]
        return z.half().cpu().numpy()

    pred = dict(val=logits(data, val), oof=logits(data, rows),
                cross=logits(target, target.shared, train.SHARED[data.name]))
    coef = readout.coefficients(net, data, take)
    held = readout.predictions(net, data, rows, coef)
    pred["errors"] = readout.errors(held, data.pac[rows.to(data.home)].cpu().numpy())
    pred["pac_pred"] = readout.predictions(net, target, target.shared, coef)
    pred["pac_target"] = target.pac[target.shared.to(target.home)].cpu().numpy()
    pred["cross_rows"] = target.rows[target.shared.cpu().numpy()]
    for k, a in pred.items():
        if not np.isfinite(a).all():
            raise ValueError(f"Non-finite {k}")
    return dict(pred, rows=rows.cpu().numpy(), arms=LABELS, seeds=SEEDS,
                params=sum(p[0, 0].numel() for p in net.w.values()))


def run(root, out, home):
    import score
    start = time.monotonic()
    tables_by_name = {d: tables(root, d) for d in train.FOLDER}
    for d in train.FOLDER:
        score.tables(root, d)  # Verify availability of the patient arrays before training.
        for s, n in zip(("train", "val"), SIZES[d][:2]):
            a = np.load(root / train.FOLDER[d] / f"{s}_signals.npy", mmap_mode="r")
            if len(a) != n or a.shape[-1] != SIZES[d][2] * 200 or a.size != n * 16 * a.shape[-1]:
                raise ValueError(f"Unexpected {d} {s} waveform shape")
    free, total = torch.cuda.mem_get_info()
    if free < (43 if home == "cuda" else 22) * 10**9:
        raise RuntimeError("Insufficient free GPU memory for the selected cache policy")
    out.mkdir(parents=True, exist_ok=False)
    manifest = dict(sources=sources(), torch=str(torch.__version__), numpy=np.__version__,
                    gpu=torch.cuda.get_device_name(), home=home, folds=FOLD_SHA, removed=IIIC_REMOVED)
    (out / "manifest.json").write_text(json.dumps(manifest, indent=2))
    torch.backends.cuda.matmul.allow_tf32 = True
    torch.cuda.set_per_process_memory_fraction((free - 2.5e9) / total)
    for name, other in (("tuev", "iiic"), ("iiic", "tuev")):
        folds, gone = tables_by_name[name]
        data = train.Cohort(root, name, "bands", set(rot.ARMS), home=home, rotate=True)
        data.name = name
        target = train.Cohort(root, other, "bands", set(rot.ARMS), train.SHARED[other], "cpu", rotate=True)
        target.fit(target.any)
        val = torch.arange(data.train, len(data.y), device="cuda")
        for fold in range(4):
            take, held = split(folds, gone, fold)
            take, rows = torch.from_numpy(take).cuda(), torch.from_numpy(held).cuda()
            data.fit(take)
            net, recipe = stack(name, "cuda")
            lr = torch.full((net.A, net.S), recipe["lr"], device="cuda")
            epoch, curve = train.fit(net, data, rot.ARMS, rot.DC, take, val, lr, train.EPOCHS[name], train.LOOKS[name])
            result = evaluate(net, data, target, take, rows, val)
            path = out / f"{name}-f{fold}.npz"
            with path.with_suffix(".partial").open("xb") as f:
                np.savez(f, **result, epoch=epoch, curve=curve)
            path.with_suffix(".partial").rename(path)
            print(name, fold, f"{time.monotonic()-start:.0f}s, peak {torch.cuda.max_memory_allocated()/1e9:.2f} GB", flush=True)
            del result, net
        del data, target
    import score_rotation
    score_rotation.report(root, out)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("root", type=Path)
    ap.add_argument("out", type=Path)
    ap.add_argument("--home", choices=("cpu", "cuda"), default="cpu")
    ap.add_argument("--approved", action="store_true", required=True, help="Only after the project lead authorizes training")
    args = ap.parse_args()
    run(args.root, args.out, args.home)
