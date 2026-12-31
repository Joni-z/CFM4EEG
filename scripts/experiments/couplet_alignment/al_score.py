"""Predictions of the models without coupling under shifted tokens (plan.md, first step). Inference only.

    python al_score.py score CELL [LIMIT]     writes pred/CELL.npz (row level, stays on this server)
    python al_score.py features COHORT        writes features/COHORT-{seed0,seed1,seed2,random}.npz

CELL is tuev-heldout, tuev-val, iiic-val, tuev-iiic or iiic-tuev (source-target). Training and validation
windows only. LIMIT scores the first rows only, for timing; nothing is written.
"""
import hashlib
import sys
import time
from pathlib import Path

import numpy as np
import torch

import al_shift as al

B = Path("/data2/zz5070/CFM4EEG-rebuild-20261021")
C1, HELD, HERE = B / "c1-score-20261231", B / "heldout-20261231/tuev", Path(__file__).resolve().parent
sys.path[:0] = [str(C1 / "src-7a927985"), str(C1 / "src-7a927985/scripts/experiments")]
import cross_dataset as cd                                   # noqa: E402
from paclock_bench.models.build import build_model           # noqa: E402

FOLDER = dict(tuev=B / "data/processed/tuev", iiic=C1 / "iiic")
NAME = dict(tuev="couplet-split-tuev-unsplit", iiic="couplet-base-iiic")
KEY = {("tuev", "train"): 0, ("tuev", "val"): 1, ("iiic", "train"): 2, ("iiic", "val"): 3}
SEEDS, BATCH = (0, 1, 2), 256


def signals(name, s):
    return np.load(FOLDER[name] / f"{s}_signals.npy", mmap_mode="r").reshape(-1, 16, cd.LENGTH[name])


def build(f, length, source):
    state = torch.load(f, map_location="cpu", weights_only=False)
    assert state["config"]["dataset"] == source and "couplet" not in state["config"]["model_kwargs"]
    assert state["config"]["model_kwargs"]["split"]["arm"] == "unsplit"
    net = build_model(state["config"], (16, length))
    net.load_state_dict(state["model"])
    assert net.couplet is None
    return net.cuda().eval()


def encode(net, x):
    """Plain logits and what enters the encoder."""
    kept = {}
    hook = net.encoder.register_forward_pre_hook(lambda m, a: kept.update(a=a))
    plain = net(x)
    hook.remove()
    return plain, kept["a"]


def head(net, tokens, rest):
    h = net.encoder(tokens, *rest)
    b, c, j, p, d = h.shape
    return net.head(h.reshape(b, c * j * p, d), (c, j, p)), h


def run(net, x, rows, key, total):
    """Logits (rows, 1 + modes * draws, classes): plain first, then each mode's draws."""
    patches = x.shape[-1] // 50
    s, places, _ = al.table(total, patches, key)
    out = []
    with torch.no_grad():
        for i in range(0, len(rows), BATCH):
            r = rows[i:i + BATCH]
            plain, (tokens, *rest) = encode(net, torch.from_numpy(np.asarray(x[r], dtype="f4")).cuda())
            assert tokens.shape[2:4] == (al.BANDS, patches)
            if i == 0:
                assert torch.equal(head(net, tokens, rest)[0], plain)
            z = [plain]
            for mode in al.MODES:
                for d in range(al.DRAWS):
                    off = al.offsets(mode, s[r, d], places[r, d], patches)
                    z.append(head(net, al.shift(tokens, off), rest)[0])
            out.append(torch.stack(z, 1).float().cpu())
    return torch.cat(out).numpy()


def score(cell, limit=None):
    source, target = cell.split("-")
    out, begin = {}, time.time()
    if target == "heldout":
        sha = hashlib.sha256((HELD / "folds.npz").read_bytes()).hexdigest()
        f = np.load(HELD / "folds.npz", allow_pickle=False)
        x, y = signals("tuev", "train"), f["y"]
        assert np.array_equal(y, cd.labels(FOLDER["tuev"], "train"))
        people, merged = len(np.unique(f["unit"])), len(np.unique(f["component"]))
        print("patients", people, "merged groups", merged, flush=True)
        out.update(y=y, g=f["component"])
        for seed in SEEDS:
            with np.load(HELD / f"oof-seed{seed}.npz") as raw:
                assert raw["seed"].item() == seed and raw["fold_sha256"].item() == sha
                assert all(np.array_equal(raw[k], f[k]) for k in ("y", "outer", "inner"))
                stored = raw["logits"]
            z = np.zeros((len(y), 1 + len(al.MODES) * al.DRAWS, 6), "f4")
            for fold in range(4):
                rows = np.flatnonzero(f["outer"] == fold)[:limit]
                net = build(HELD / "runs" / f"heldout-tuev-fold{fold}" / f"seed{seed}" / "best.pt", 1000, "tuev")
                z[rows] = run(net, x, rows, KEY["tuev", "train"], len(y))
                # The stored held-out scores of the arm without coupling come back before any shift is read.
                gap = float(np.abs(z[rows, 0] - stored[rows]).max())
                same = float((z[rows, 0].argmax(1) == stored[rows].argmax(1)).mean())
                print(cell, "seed", seed, "fold", fold, "gap to stored", gap, "same class", same,
                      round(time.time() - begin), "s", flush=True)
                assert gap < 2e-2 and same > .999, (gap, same)
            out[f"z{seed}"] = z.argmax(-1).astype("i1")
    elif target == "val":
        x, y = signals(source, "val"), cd.labels(FOLDER[source], "val")
        g = (np.load(C1 / "tuev/val_patient.npy") if source == "tuev" else
             np.load(C1 / "iiic_patient/val_patient.npy")[np.load(FOLDER["iiic"] / "val_rows.npy")])
        assert len(x) == len(y) == len(g)
        out.update(y=y, g=g)
        rows = np.arange(len(y))[:limit]
        for seed in SEEDS:
            f = C1 / "models" / NAME[source] / f"seed{seed}"
            z = run(build(f / "best.pt", cd.LENGTH[source], source), x, rows, KEY[source, "val"], len(y)).argmax(-1)
            if limit is None:
                import json
                from sklearn.metrics import cohen_kappa_score
                want = json.loads((f / "validation_result.json").read_text())["best_val"]
                k = cohen_kappa_score(y, z[:, 0])
                print(cell, "seed", seed, "own validation kappa", round(k, 4), "recorded", round(want, 4), flush=True)
                assert abs(k - want) < 3e-3
            out[f"z{seed}"] = z.astype("i1")
            print(cell, "seed", seed, round(time.time() - begin), "s", flush=True)
    else:
        rows, y = cd.shared(FOLDER[target], target)
        if target == "tuev":
            g = np.concatenate([np.load(C1 / "tuev" / f"{s}_patient.npy")[rows[s]] for s in rows])
        else:
            where = {s: np.load(FOLDER[target] / f"{s}_rows.npy")[rows[s]] for s in rows}
            g = np.concatenate([np.load(C1 / "iiic_patient" / f"{s}_patient.npy")[where[s]] for s in rows])
        out.update(y=y, g=g)
        for seed in SEEDS:
            net = build(C1 / "models" / NAME[source] / f"seed{seed}" / "best.pt", cd.LENGTH[target], source)
            z = []
            for s in rows:
                x = signals(target, s)
                z.append(run(net, x, rows[s][:limit], KEY[target, s], len(x))[..., list(cd.SHARED[source])])
            out[f"z{seed}"] = np.concatenate(z).argmax(-1).astype("i1")
            print(cell, "seed", seed, round(time.time() - begin), "s", flush=True)
    if limit is None:
        (HERE / "pred").mkdir(exist_ok=True)
        np.savez(HERE / "pred" / f"{cell}.npz", **out)
    print(cell, "done", round(time.time() - begin), "s", flush=True)


def features(name):
    """Frozen representations of the validation rows: the summary of the atlas cache, the vector before the
    classifier and the per-band means."""
    x = signals(name, "val")
    (HERE / "features").mkdir(exist_ok=True)
    for tag in (*SEEDS, "random"):
        f = C1 / "models" / NAME[name] / f"seed{0 if tag == 'random' else tag}" / "best.pt"
        if tag == "random":
            state = torch.load(f, map_location="cpu", weights_only=False)
            torch.manual_seed(0)
            net = build_model(state["config"], (16, cd.LENGTH[name])).cuda().eval()
        else:
            net = build(f, cd.LENGTH[name], name)
        out = dict(summary=[], pooled=[], band=[])
        with torch.no_grad():
            for i in range(0, len(x), BATCH):
                _, (tokens, *rest) = encode(net, torch.from_numpy(np.asarray(x[i:i + BATCH], dtype="f4")).cuda())
                h = head(net, tokens, rest)[1]                      # (B, C, bands, P, D)
                z = h.mean(2)                                        # as the atlas cache: (B, C, time, D)
                out["summary"].append(torch.cat([z.mean(2).flatten(1), z.std(2).mean(1)], 1))
                out["pooled"].append(net.head.norm(h.flatten(1, 3).mean(1)))
                out["band"].append(h.mean((1, 3)).flatten(1))
        out = {k: torch.cat(v).float().cpu().numpy().astype("f2" if k != "pooled" else "f4") for k, v in out.items()}
        np.savez(HERE / "features" / f"{name}-{tag if tag == 'random' else f'seed{tag}'}.npz",
                 y=cd.labels(FOLDER[name], "val"), **out)
        print(name, tag, {k: v.shape for k, v in out.items()}, flush=True)


if __name__ == "__main__":
    torch.backends.cuda.matmul.allow_tf32 = False
    if sys.argv[1] == "features":
        features(sys.argv[2])
    else:
        score(sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else None)
