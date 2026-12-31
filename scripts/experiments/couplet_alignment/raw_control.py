"""Band misalignment applied to the raw EEG, so that every model sees the same input (plan-control.md).

    python raw_control.py test                       identities on synthetic windows, CPU
    python raw_control.py score SOURCE CODE SEED     writes raw/SOURCE-CODE-SEED-{own,target}.npz (stays on the server)
    python raw_control.py report                     writes raw-summary.json, no row-level content

Models come from the inventory of the transfer comparison (trunk-transfer). Inference on training and validation
windows only.
"""
import json
import os
import sys
import time
from pathlib import Path

import numpy as np
import torch

import al_shift as al

EDGES, RATE, PATCH, MODES = (4, 8, 13, 30), 200, 50, ("joint", "misaligned")
BASE = Path("/data2/zz5070/CFM4EEG-rebuild-20261021")
RUNS, OUT = BASE / "trunk-transfer-20261231", BASE / "alignment-20261231/raw"
KEY = {("tuev", "train"): 0, ("tuev", "val"): 1, ("iiic", "train"): 2, ("iiic", "val"): 3}
CELLS = {("iiic", "own"): "iiic-val", ("tuev", "own"): "tuev-val", ("tuev", "target"): "tuev-iiic", ("iiic", "target"): "iiic-tuev"}


def move(spectrum, off, n):
    """spectrum (B, C, F) of windows with n samples, off (B, bands) in patches: each band moves later by its own amount."""
    f = torch.arange(spectrum.shape[-1], device=spectrum.device)
    band = torch.bucketize(f * RATE / n, torch.tensor(EDGES, device=f.device, dtype=torch.float), right=True)
    samples = torch.as_tensor(off, device=f.device).long()[:, band] * PATCH
    angle = -2 * torch.pi * ((f * samples) % n) / n
    return torch.fft.irfft(spectrum * torch.polar(torch.ones_like(angle), angle)[:, None], n=n)


def test():
    rng = np.random.default_rng(0)
    for n in (1000, 2000):
        p = n // PATCH
        x = torch.from_numpy(rng.standard_normal((64, 16, n))).double().cumsum(-1)
        x = x - x.mean(-1, keepdim=True)
        size = x.abs().max()
        s, places, _ = al.table(64, p, 9)
        X = torch.fft.rfft(x)
        torch.set_default_dtype(torch.float64)
        assert (move(X, np.zeros((64, 5), int), n) - x).abs().max() < 1e-9 * size
        for d in range(al.DRAWS):
            j = move(X, al.offsets("joint", s[:, d], places[:, d], p), n)
            rolled = torch.stack([torch.roll(a, int(k) * PATCH, -1) for a, k in zip(x, s[:, d])])
            assert (j - rolled).abs().max() < 1e-9 * size
            off = al.offsets("misaligned", s[:, d], places[:, d], p)
            m = move(X, off, n)
            M = torch.fft.rfft(m)
            assert (M.abs() - X.abs()).abs().max() < 1e-9 * X.abs().max()                 # same power spectrum
            f = torch.arange(X.shape[-1]) * RATE / n
            band = np.digitize(f.numpy(), EDGES)
            for b in range(5):                                                             # each band is itself, moved
                keep = torch.from_numpy(band == b)
                mine, was = torch.fft.irfft(M * keep, n=n), torch.fft.irfft(X * keep, n=n)
                want = torch.stack([torch.roll(a, int(k) * PATCH, -1) for a, k in zip(was, off[:, b])])
                assert (mine - want).abs().max() < 1e-9 * size
            assert (m - j).abs().max() > .05 * size
        torch.set_default_dtype(torch.float32)
        a = move(torch.fft.rfft(x.float()), al.offsets("joint", s[:, 0], places[:, 0], p), n)
        assert (a - torch.stack([torch.roll(v, int(k) * PATCH, -1) for v, k in zip(x.float(), s[:, 0])])).abs().max() < 1e-5 * size
        print(n, "ok", flush=True)


@torch.no_grad()
def run(net, x, rows, key, columns=None, batch=256):
    """Predicted class per window: plain, then the draws of joint and of misaligned."""
    n, total = x.shape[-1], len(x)
    p = n // PATCH
    s, places, _ = al.table(total, p, key)
    out = []
    for i in range(0, len(rows), batch):
        r = rows[i:i + batch]
        v = torch.from_numpy(np.asarray(x[r], dtype="f4")).cuda()
        spectrum, z = torch.fft.rfft(v), [net(v)]
        for mode in MODES:
            for d in range(al.DRAWS):
                z.append(net(move(spectrum, al.offsets(mode, s[r, d], places[r, d], p), n)))
        z = torch.stack(z, 1).float()
        out.append((z if columns is None else z[..., list(columns)]).argmax(-1).to(torch.int8).cpu())
    return torch.cat(out).numpy()


def score(source, code, seed):
    sys.path[:0] = [str(RUNS), str(RUNS / "src")]
    os.chdir(RUNS)                                                         # its paths are relative
    import run as rr                                                       # the transfer comparison's own loader
    from sklearn.metrics import cohen_kappa_score
    cd, start = rr.cd, time.time()
    item, = [r for r in json.loads((RUNS / "inventory.json").read_text())
             if r["scored_plan"] and (r["dataset"], r["code"], r["seed"]) == (source, code, int(seed))]
    state, name, C1 = rr.load_checkpoint(item), f"{source}-{code}-{seed}", rr.REFERENCE
    OUT.mkdir(exist_ok=True)
    x, y = rr.signals(source, "val"), cd.labels(rr.FOLDERS[source], "val")
    g = (np.load(C1 / "tuev/val_patient.npy") if source == "tuev" else
         np.load(C1 / "iiic_patient/val_patient.npy")[np.load(rr.FOLDERS["iiic"] / "val_rows.npy")])
    z = run(rr.build(state, source), x, np.arange(len(y)), KEY[source, "val"])
    k = cohen_kappa_score(y, z[:, 0])
    print(name, "own validation", round(k, 4), "recorded", round(item["kappa"], 4), round(time.time() - start), "s", flush=True)
    assert abs(k - item["kappa"]) < 3e-3 and len(y) == len(g)
    np.savez(OUT / f"{name}-own.npz", y=y, g=g, z=z)
    target = "iiic" if source == "tuev" else "tuev"
    rows, y = cd.shared(rr.FOLDERS[target], target)
    where = {s: rows[s] if target == "tuev" else np.load(rr.FOLDERS[target] / f"{s}_rows.npy")[rows[s]] for s in rows}
    folder = "tuev" if target == "tuev" else "iiic_patient"
    g = np.concatenate([np.load(C1 / folder / f"{s}_patient.npy")[where[s]] for s in rows])
    net = rr.build(state, target)
    z = np.concatenate([run(net, rr.signals(target, s), rows[s], KEY[target, s], cd.SHARED[source]) for s in rows])
    stored = np.load(RUNS / "replay" / f"{name}-target.npy").argmax(1)
    same = float((z[:, 0] == stored).mean())
    print(name, "transfer, same class as stored", same, round(time.time() - start), "s", flush=True)
    assert same > .999 and len(y) == len(g) == len(z)
    np.savez(OUT / f"{name}-target.npz", y=y, g=g, z=z)


def counts(f, k):
    d = np.load(f)
    g = np.unique(d["g"], return_inverse=True)[1]
    c = np.zeros((g.max() + 1, 9, k, k))
    for j in range(9):
        np.add.at(c[:, j], (g, d["y"], d["z"][:, j]), 1)
    return c, d["y"], d["g"]


def report():
    from al_report import interval, kappa, recall
    result = {}
    for (source, part), cell in CELLS.items():
        k = 6 if part == "own" else 3
        files = {}
        for f in sorted(OUT.glob(f"{source}-*-{part}.npz")):
            _, code, seed, _ = f.stem.split("-")
            files.setdefault(code, {})[int(seed)] = f
        weight, arm, first, rec = None, {}, None, {}
        for code, by in files.items():
            for seed, f in by.items():
                c, y, g = counts(f, k)
                if first is None:
                    first, n = (y, g), len(c)
                    weight = np.concatenate([np.ones((1, n)), np.random.default_rng(0).multinomial(n, np.full(n, 1 / n), 4000)])
                assert np.array_equal(first[0], y) and np.array_equal(first[1], g)
                c = (weight @ c.reshape(n, -1)).reshape(-1, 9, k, k)
                v, r = kappa(c), recall(c)[0]
                arm[code, seed] = dict(plain=v[:, 0], joint=v[:, 1:5].mean(1), misaligned=v[:, 5:].mean(1))
                rec[code, seed] = (r[1:5].mean(0) - r[5:].mean(0)).tolist()
        out = dict(windows=len(first[0]), patients=n, models={}, against_base={})
        mean = lambda code, a: np.mean([arm[code, s][a] for s in files[code]], 0)
        drop = {(c, s): v["joint"] - v["misaligned"] for (c, s), v in arm.items()}
        for code, by in files.items():
            d = np.mean([drop[code, s] for s in by], 0)
            seeds = [float(drop[code, s][0]) for s in by]
            lo = interval(d)[1]
            out["models"][code] = dict(
                seeds=list(by), **{a: float(mean(code, a)[0]) for a in ("plain", "joint", "misaligned")},
                drop=interval(d), drop_seeds=seeds, share=float(d[0] / mean(code, "joint")[0]),
                recall_drop=np.mean([rec[code, s] for s in by], 0).tolist(),
                relies=bool(len(by) == 3 and d[0] >= .05 and min(seeds) > 0 and lo > 0))
        for code, by in files.items():
            both = sorted(set(by) & set(files["base"]))
            if code == "base" or not both:
                continue
            diff = [drop["base", s] - drop[code, s] for s in both]
            d, seeds = interval(np.mean(diff, 0)), [float(v[0]) for v in diff]
            verdict = ("base relies more" if d[0] >= .05 and min(seeds) > 0 and d[1] > 0 else
                       "no more than the control" if d[2] < .05 else "undecided")
            lead = {a: interval(np.mean([arm["base", s][a] - arm[code, s][a] for s in both], 0)) for a in MODES}
            out["against_base"][code] = dict(seeds=both, D=d, D_seeds=seeds, lead=lead,
                                             verdict=verdict if len(both) == 3 else "listed only")
        result[cell] = out
    (OUT.parent / "raw-summary.json").write_text(json.dumps(result, indent=1))
    for cell, r in result.items():
        for code, v in r["models"].items():
            print(cell, code, v["seeds"], *(round(v[a], 3) for a in ("plain", "joint", "misaligned")),
                  "drop", [round(q, 3) for q in v["drop"]], "share", round(v["share"], 2), "relies", v["relies"])
        for code, v in r["against_base"].items():
            print("   base -", code, "D", [round(q, 3) for q in v["D"]], [round(q, 3) for q in v["D_seeds"]], v["verdict"])


if __name__ == "__main__":
    dict(test=test, score=score, report=report)[sys.argv[1]](*sys.argv[2:])
