"""Predictions of the models trained with shifted tokens (plan.md, second step and its addendum). Inference only.

    python score2.py SITE CELL      writes pred2/CELL.npz under the run folder (row level, stays on the server)

SITE is 145 (tuev-heldout: the fold models, each on its own held-out patients) or torch (iiic-val, tuev-val and
the two cross-cohort cells tuev-iiic and iiic-tuev: the models trained on the full training set).
Every model of both versions is scored on the plain input, and on the four fixed draws of al_shift.table
with every band shifted together and with the bands misaligned; a version's own shift is the one that is judged.
Training and validation windows only.
"""
import hashlib
import json
import sys
import time
from pathlib import Path

import numpy as np
import torch

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent), str(HERE.parents[2])]
import al_shift as al                                        # noqa: E402
import cross_dataset as cd                                   # noqa: E402
from paclock_bench.models.build import build_model           # noqa: E402

VERSIONS, SEEDS, BATCH, MODES = ("joint", "misaligned"), (0, 1, 2), 256, ("joint", "misaligned")
S = Path("/scratch/zz5070")
D = Path("/data2/zz5070/CFM4EEG-rebuild-20261021")
SITE = {
    "145": dict(out=D / "alignment-20261231", tuev=D / "data/processed/tuev", folds=D / "heldout-20261231/tuev"),
    "torch": dict(out=S / "CFM4EEG-alignment-20261231", tuev=S / "CFM4EEG-rebuild-20261021/data/processed/tuev",
                  iiic=S / "CFM4EEG-rebuild-20261021/data/processed/iiic",
                  patient={("tuev", "train"): (S / "CFM4EEG-eval2-20261231/tuev/folds.npz", "unit"),
                           ("tuev", "val"): (S / "CFM4EEG-structure-20261219/data/tuev/val_patient.npy", None),
                           ("iiic", "train"): (S / "CFM4EEG-iiic-patients-20261231/train_patient.npy", None),
                           ("iiic", "val"): (S / "CFM4EEG-iiic-patients-20261231/val_patient.npy", None)}),
}
# The arrays al_shift.table is keyed by. IIIC training is the full processed array here (4), not the stored
# shared-class subset of the first step (2).
KEY = {("tuev", "train"): 0, ("tuev", "val"): 1, ("iiic", "train"): 4, ("iiic", "val"): 3}
PEOPLE = {("tuev", "train"): 232, ("tuev", "val"): 58, ("iiic", "train"): 862, ("iiic", "val"): 545}


def signals(site, name, s):
    return np.load(site[name] / f"{s}_signals.npy", mmap_mode="r").reshape(-1, 16, cd.LENGTH[name])


def patients(site, name, s, rows):
    path, key = site["patient"][name, s]
    g = (np.load(path)[key] if key else np.load(path)).reshape(-1)
    assert len(g) == rows and len(np.unique(g)) == PEOPLE[name, s], (name, s)
    # TUEV numbers its training and validation patients separately; the two groups share nobody.
    return g + (100000 if (name, s) == ("tuev", "val") else 0)


def build(folder, length, source, version, fold=None):
    state = torch.load(folder / "best.pt", map_location="cpu", weights_only=False)
    cfg = state["config"]
    assert cfg["dataset"] == source and cfg["alignment"] == dict(version=version)
    assert cfg.get("heldout", {}).get("fold") == fold and cfg["model_kwargs"].get("couplet") is None
    net = build_model(cfg, (16, length))
    net.load_state_dict(state["model"])
    return net.cuda().eval()


def run(net, x, rows, key, total):
    """Logits (rows, 1 + modes * draws, classes): plain, then each mode's four draws."""
    patches = x.shape[-1] // 50
    s, places, _ = al.table(total, patches, key)
    kept, out = {}, []
    hook = net.encoder.register_forward_pre_hook(lambda m, a: kept.update(a=a))
    with torch.no_grad():
        for i in range(0, len(rows), BATCH):
            r = rows[i:i + BATCH]
            plain = net(torch.from_numpy(np.asarray(x[r], dtype="f4")).cuda())
            tokens, *rest = kept["a"]
            z = [plain]
            for mode in MODES:
                for d in range(al.DRAWS):
                    h = net.encoder(al.shift(tokens, al.offsets(mode, s[r, d], places[r, d], patches)), *rest)
                    b, c, j, p, w = h.shape
                    z.append(net.head(h.reshape(b, c * j * p, w), (c, j, p)))
            out.append(torch.stack(z, 1).float().cpu())
    hook.remove()
    return torch.cat(out).numpy()


def recorded(folder, version, z, y):
    """The first draw of the version's own shift is what the trainer selected on: its kappa must come back."""
    from sklearn.metrics import cohen_kappa_score
    want = json.loads((folder / "validation_result.json").read_text())["best_val"]
    got = cohen_kappa_score(y, z[:, 1 + MODES.index(version) * al.DRAWS].argmax(1))
    print(folder.parent.name, folder.name, "validation kappa", round(got, 4), "recorded", round(want, 4), flush=True)
    assert abs(got - want) < 3e-3, (folder, got, want)


def score(where, cell):
    site, begin, out = SITE[where], time.time(), {}
    runs = site["out"] / "runs"
    source, target = cell.split("-")
    if target == "heldout":
        f = np.load(site["folds"] / "folds.npz", allow_pickle=False)
        x, y = signals(site, "tuev", "train"), f["y"]
        assert np.array_equal(y, cd.labels(site["tuev"], "train"))
        out.update(y=y, g=f["component"], fold_sha256=hashlib.sha256((site["folds"] / "folds.npz").read_bytes()).hexdigest())
        xv, yv = signals(site, "tuev", "val"), cd.labels(site["tuev"], "val")
        for v in VERSIONS:
            for seed in SEEDS:
                z = np.full((len(y), 1 + len(MODES) * al.DRAWS), -1, "i1")
                for fold in range(4):
                    folder = runs / f"alignment-tuev-{v}-fold{fold}" / f"seed{seed}"
                    net = build(folder, 1000, "tuev", v, fold)
                    recorded(folder, v, run(net, xv, np.arange(len(yv)), KEY["tuev", "val"], len(yv)), yv)
                    rows = np.flatnonzero(f["outer"] == fold)
                    z[rows] = run(net, x, rows, KEY["tuev", "train"], len(y)).argmax(-1)
                assert (z >= 0).all()
                out[f"{v}{seed}"] = z
                print(cell, v, seed, round(time.time() - begin), "s", flush=True)
    elif target == "val":
        x, y = signals(site, source, "val"), cd.labels(site[source], "val")
        out.update(y=y, g=patients(site, source, "val", len(y)))
        for v in VERSIONS:
            for seed in SEEDS:
                folder = runs / f"alignment-{source}-{v}" / f"seed{seed}"
                z = run(build(folder, cd.LENGTH[source], source, v), x, np.arange(len(y)), KEY[source, "val"], len(y))
                recorded(folder, v, z, y)
                out[f"{v}{seed}"] = z.argmax(-1).astype("i1")
                print(cell, v, seed, round(time.time() - begin), "s", flush=True)
    else:
        rows, y = cd.shared(site[target], target)
        g = [patients(site, target, s, len(cd.labels(site[target], s)))[rows[s]] for s in rows]
        out.update(y=y, g=np.concatenate(g))
        for v in VERSIONS:
            for seed in SEEDS:
                net = build(runs / f"alignment-{source}-{v}" / f"seed{seed}", cd.LENGTH[target], source, v)
                z = [run(net, signals(site, target, s), rows[s], KEY[target, s], len(cd.labels(site[target], s)))
                     [..., list(cd.SHARED[source])] for s in rows]
                out[f"{v}{seed}"] = np.concatenate(z).argmax(-1).astype("i1")
                print(cell, v, seed, round(time.time() - begin), "s", flush=True)
    (site["out"] / "pred2").mkdir(exist_ok=True)
    np.savez(site["out"] / "pred2" / f"{cell}.npz", **out)
    print(cell, "done", round(time.time() - begin), "s", flush=True)


if __name__ == "__main__":
    torch.backends.cuda.matmul.allow_tf32 = False
    score(sys.argv[1], sys.argv[2])
